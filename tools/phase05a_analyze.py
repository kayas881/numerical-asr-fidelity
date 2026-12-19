"""Phase 05A evaluation (repository venv; reads predictions and manifests only).

  python -B tools/phase05a_analyze.py DATA_ROOT calibrate RECOGNIZER
  python -B tools/phase05a_analyze.py DATA_ROOT final

calibrate: classifies the recognizer's 192 no-context calibration decodes, applies the
prespecified calibration rule and writes receipts/calibration-RECOGNIZER.json (once).
final: classifies everything, applies the Stage A gate and writes analysis/results.json
and analysis/tables.md.
"""
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import phase05a as p5  # noqa: E402
from numerical_asr_fidelity.design import require  # noqa: E402


def predictions(path: Path) -> tuple[dict, dict]:
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    header = lines[0]
    require(header.get("header") is True, "prediction header")
    preds = {x["id"]: x for x in lines[1:]}
    require(len(preds) == len(lines)-1, "duplicate prediction id")
    return header, preds


def manifest(folder: Path) -> tuple[dict, str]:
    blob = (folder/"manifest.json").read_bytes()
    return json.loads(blob), hashlib.sha256(blob).hexdigest()


def classify_rows(rows: list[dict], preds: dict, fams: dict) -> list[dict]:
    out = []
    for r in rows:
        text = preds[r["id"]]["text"]
        if r["kind"] == "calibration" or r.get("arm") == "N":
            f = fams.get(r.get("family"))
            c = p5.classify(text, "N", r["w"], f and f["A"], f and f["B"])
        else:
            f = fams[r["family"]]
            c = p5.classify(text, r["arm"], r["w"], f["A"], f["B"], f["context"][r["arm"]])
        out.append(dict(r, text=text, **c))
    return out


def calibration_rows(data: Path, name: str):
    phase = data/"phase05a"
    man, msha = manifest(phase/"inputs/calibration")
    header, preds = predictions(phase/f"predictions/calibration-{name}.jsonl")
    require(header["manifest_sha256"] == msha and header["recognizer"] == name, "prediction/manifest mismatch")
    require(set(preds) == {r["id"] for r in man["inputs"]}, "calibration predictions incomplete")
    return classify_rows(man["inputs"], preds, {}), header


def calibrate(data: Path, name: str) -> dict:
    rows, header = calibration_rows(data, name)
    grid = [dict(item=r["item"], snr_db=r["snr_db"], correct=r["value_class"] == "W") for r in rows if r["level"] == "grid"]
    res = p5.calibrate(grid)
    res["snr70_ci95"] = p5.bootstrap_snr70(grid)
    clean = [r for r in rows if r["level"] == "clean"]
    res["clean_accuracy"] = sum(r["value_class"] == "W" for r in clean)/len(clean)
    res.update(recognizer=name, spec_sha256=json.loads((data/"phase05a/receipts/protocol.json").read_bytes())["sha256"],
               predictions_sha256=hashlib.sha256((data/f"phase05a/predictions/calibration-{name}.jsonl").read_bytes()).hexdigest())
    with open(data/f"phase05a/receipts/calibration-{name}.json", "x") as f:
        json.dump(res, f, indent=1)
    return res


def logistic(fit: dict, s: float) -> float:
    return 1/(1+math.exp(-(fit["b0"]+fit["b1"]*s)))


def final(data: Path) -> dict:
    phase = data/"phase05a"
    fams = {f["id"]: f for f in p5.families()}
    out = dict(spec_sha256=json.loads((phase/"receipts/protocol.json").read_bytes())["sha256"], recognizers={})
    per_gate = {}
    cals = {}
    for name in p5.RECOGNIZERS:
        rec = out["recognizers"][name] = {}
        pfile = phase/f"predictions/calibration-{name}.jsonl"
        if not pfile.exists():
            rec["status"] = "calibration not decoded"
            continue
        rows, header = calibration_rows(data, name)
        cal = json.loads((phase/f"receipts/calibration-{name}.json").read_bytes())
        cals[name] = cal
        by_level = {}
        for r in rows:
            key = "clean" if r["level"] == "clean" else f"{r['snr_db']:+.0f}"
            by_level.setdefault(key, Counter())[r["value_class"]] += 1
        ach = {}
        for r in rows:
            if r["snr_db"] is not None:
                ach.setdefault(f"{r['snr_db']:+.0f}", []).append(r["achieved_snr_db"])
        rec["calibration"] = dict(receipt=cal, classes_by_level={k: dict(v) for k, v in by_level.items()},
                                  achieved_snr_mean={k: sum(v)/len(v) for k, v in ach.items()}, env=header["env"],
                                  examples=[dict(id=r["id"], text=r["text"], cls=r["value_class"]) for r in rows
                                            if r["value_class"] != "W"][:12])
        cfolder = phase/f"inputs/counting-{name}"
        cfile = phase/f"predictions/counting-{name}.jsonl"
        if cal["status"] not in ("fit", "fallback") or not cfile.exists():
            rec["status"] = "counting not run" if cal["status"] in ("fit", "fallback") else "not calibrated"
            per_gate[name] = dict(calibration_status=cal["status"]) if cal["status"] not in ("fit", "fallback") else {}
            continue
        man, msha = manifest(cfolder)
        header, preds = predictions(cfile)
        require(header["manifest_sha256"] == msha and set(preds) == {r["id"] for r in man["inputs"]}, "counting predictions")
        crow = classify_rows(man["inputs"], preds, fams)
        table = {}
        for r in crow:
            if r["arm"] == "N":
                continue
            k = "clean" if r["level"] == "clean" else r["token"]
            table.setdefault(r["family"], {}).setdefault(k, {})[r["arm"]] = r["value_class"]
        nrows = [r for r in crow if r["arm"] == "N"]
        nacc = sum(r["value_class"] == "W" for r in nrows)/len(nrows)
        per_gate[name] = dict(calibration_status=cal["status"], table=table, n_accuracy=nacc)
        outcome = {}
        for r in crow:
            outcome.setdefault(f"{r['arm']}|{r['level']}", Counter())[r["outcome"]] += 1
        flags = Counter()
        for r in crow:
            d = r["detail"]
            flags["context_error"] += bool(d.get("context_error"))
            flags["extra_numbers"] += bool(d.get("extra_numbers"))
        ach = [r["achieved_snr_db"] for r in crow if r["achieved_snr_db"] is not None]
        rec["counting"] = dict(primary_db=man["primary_db"], n_accuracy=nacc, outcome_by_arm_level={k: dict(v) for k, v in outcome.items()},
                               flags=dict(flags), achieved_snr=dict(mean=sum(ach)/len(ach), min=min(ach), max=max(ach)),
                               env=header["env"],
                               examples=[dict(id=r["id"], text=r["text"], cls=r["value_class"]) for r in crow
                                         if r["level"] == "primary" and r["value_class"] in ("A", "B")][:16],
                               other_examples=[dict(id=r["id"], text=r["text"], cls=r["value_class"]) for r in crow
                                               if r["level"] == "primary" and r["value_class"] not in ("A", "B", "W")][:12])
    g = p5.gate(per_gate)
    out["gate"] = g
    shared = {}
    for a, ca in cals.items():
        if ca.get("fit", {}).get("b1"):
            shared[a] = {b: dict(primary_db=cb.get("primary_db"), fitted_accuracy=(logistic(ca["fit"], cb["primary_db"])
                                 if cb.get("primary_db") is not None else None)) for b, cb in cals.items()}
    out["shared_physical_snr"] = shared
    (phase/"analysis").mkdir(exist_ok=True)
    (phase/"analysis/results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    lines = ["| recognizer | calibration | primary dB | SNR70 95% CI | clean acc | N acc | E_C/U_C/E_S (n) | mean T [95% CI] | p (Holm) | G1 | G2 | G3 | pass |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name in p5.RECOGNIZERS:
        st = g["recognizers"][name]
        cal = cals.get(name, {})
        ci = cal.get("snr70_ci95")
        row = [name, cal.get("status", "-"), str(cal.get("primary_db")), f"{ci[0]:.1f} to {ci[1]:.1f}" if ci and ci[0] == ci[0] else "-",
               f"{cal['clean_accuracy']:.2f}" if cal else "-"]
        if "summary" in st:
            s = st["summary"]
            row += [f"{st['n_accuracy']:.2f}", f"{s['E_C']}/{s['U_C']}/{s['E_S']} ({s['n_counting']})",
                    f"{st['mean_t']:+.3f} [{st['ci95'][0]:+.3f}, {st['ci95'][1]:+.3f}]", f"{st['p']:.4f} ({st['p_holm']:.4f})",
                    "pass" if all(st["g1"].values()) else "fail", "pass" if all(st["g2"].values()) else "fail",
                    "pass" if all(st["g3"].values()) else "fail", "yes" if st["passed"] else "no"]
        else:
            row += ["-"]*7+["no"]
        lines.append("| "+" | ".join(row)+" |")
    lines.append(f"\nGate: {g['recommendation']}")
    (phase/"analysis/tables.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print("\n".join(lines))
    return out


def main() -> None:
    data, mode = Path(sys.argv[1]), sys.argv[2]
    if mode == "calibrate":
        print(json.dumps(calibrate(data, sys.argv[3]), indent=1, default=str))
    elif mode == "final":
        final(data)
    else:
        raise SystemExit("mode")


if __name__ == "__main__":
    main()
