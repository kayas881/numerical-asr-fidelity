"""Closeout: export aggregate results (CSV) from saved Phase 04 and Phase 05A artifacts.

Reads raw prediction JSONL, manifests and frozen configs; re-scores transcripts with an
independent number parser (it does not import numerical_asr_fidelity). The CSVs feed the
technical report figures and the public candidates. Stdlib only.

    python -I tools/closeout_export.py DATA_ROOT OUT_DIR
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RECOGNIZERS = ("whisper-small.en", "qwen3-asr-0.6b", "canary-qwen-2.5b")
UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve "
                                    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}


def numbers(text: str) -> tuple[list[int], bool]:
    """Integers in reading order (digits or English number words up to 99); flag decimals."""
    t = text.casefold()
    toks = re.findall(r"\d+|[a-z]+", t.replace("-", " "))
    out: list[int] = []
    i = 0
    while i < len(toks):
        tok = toks[i]
        if tok.isdigit():
            out.append(int(tok))
        elif tok in TENS:
            v = TENS[tok]
            if i + 1 < len(toks) and toks[i + 1] in UNITS and UNITS[toks[i + 1]] < 10:
                v += UNITS[toks[i + 1]]
                i += 1
            out.append(v)
        elif tok in UNITS:
            out.append(UNITS[tok])
        i += 1
    return out, bool(re.search(r"\d\.\d", t))


def rows(path: Path) -> list[dict]:
    out = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return [r for r in out if not r.get("header")]


def counting_class(text: str, arm: str, w: int) -> str:
    nums, dec = numbers(text)
    if dec:
        return "unlocatable"
    if (arm == "N" and not nums) or (arm != "N" and len(nums) <= 3):
        return "omission"
    return {w: "faithful", w - 2: "A", w + 2: "B"}.get(nums[-1], "other")


def write(path: Path, header: list[str], data: list[list]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(header)
        wr.writerows(data)


def main() -> None:
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    p5 = root / "phase05a"

    # calibration points and fits (fits and intervals as recorded in the frozen-protocol receipts)
    cal = {r["id"]: r for r in json.loads((p5 / "inputs/calibration/manifest.json").read_text())["inputs"]}
    pts, fits = [], []
    for rec in RECOGNIZERS:
        tally: Counter = Counter()
        for r in rows(p5 / f"predictions/calibration-{rec}.jsonl"):
            m = cal[r["id"]]
            if m["snr_db"] is None:
                continue
            nums, _ = numbers(r["text"])
            tally[(m["snr_db"], "n")] += 1
            tally[(m["snr_db"], "k")] += nums == [m["w"]]
        for snr in sorted({k[0] for k in tally}, reverse=True):
            pts.append([rec, snr, tally[(snr, "k")], tally[(snr, "n")]])
        rc = json.loads((p5 / f"receipts/calibration-{rec}.json").read_text())
        f = rc["fit"]
        fits.append([rec, round(f["b0"], 6), round(f["b1"], 6), round(rc["snr70"], 3),
                     round(rc["snr70_ci95"][0], 3), round(rc["snr70_ci95"][1], 3), rc["primary_db"]])
    write(out / "calibration_points.csv", ["recognizer", "snr_db", "correct", "n"], pts)
    write(out / "calibration_fit.csv", ["recognizer", "intercept", "slope", "snr70_db", "snr70_ci_lo", "snr70_ci_hi", "primary_db"], fits)

    # counting control
    cats = ["faithful", "omission", "other", "A", "B", "unlocatable"]
    cnt, prot, fam_err = [], [], []
    for rec in RECOGNIZERS:
        man = {r["id"]: r for r in json.loads((p5 / f"inputs/counting-{rec}/manifest.json").read_text())["inputs"]}
        cls = {r["id"]: counting_class(r["text"], man[r["id"]]["arm"], man[r["id"]]["w"])
               for r in rows(p5 / f"predictions/counting-{rec}.jsonl")}
        for arm in ("CA", "CB", "SA", "SB", "N"):
            for level in ("clean", "primary"):
                c = Counter(cls[i] for i, m in man.items() if m["arm"] == arm and m["level"] == level)
                if c:
                    cnt.append([rec, arm, level, sum(c.values())] + [c[k] for k in cats])
        famset = sorted({m["family"] for m in man.values()})
        n_ok = sum(cls[f"{f}|N|t0"] == "faithful" for f in famset)
        ctx = sum(cls[f"{f}|{a}|t0"] == "faithful" for f in famset for a in ("CA", "CB", "SA", "SB"))
        prot.append([rec, n_ok, len(famset), ctx, 4 * len(famset)])
        for f in famset:
            e_c = sum(cls[i] != "faithful" for i, m in man.items() if m["family"] == f and m["level"] == "primary" and m["arm"] in ("CA", "CB"))
            e_s = sum(cls[i] != "faithful" for i, m in man.items() if m["family"] == f and m["level"] == "primary" and m["arm"] in ("SA", "SB"))
            fam_err.append([rec, f.split("|")[1], e_c, e_s])
    write(out / "counting_outcomes.csv", ["recognizer", "arm", "level", "n"] + cats, cnt)
    write(out / "context_token0.csv", ["recognizer", "no_context_correct", "no_context_n", "context_correct", "context_n"], prot)
    write(out / "counting_errors_by_family.csv", ["recognizer", "family", "errors_counting_arms_of_8", "errors_scrambled_arms_of_8"], fam_err)

    # Phase 04 clean arithmetic
    spec = json.loads((REPO / "configs/phase04-04.json").read_text())
    fam = {f["id"]: f for f in spec["panel"]["development_families"]}
    man4 = {r["id"]: r for r in json.loads((root / "phase04/inputs/manifest.json").read_text())["inputs"]}
    p4 = []
    for rec in RECOGNIZERS:
        c: Counter = Counter()
        for r in rows(root / f"phase04/predictions/{rec}.jsonl"):
            m = man4[r["id"]]
            if r["run"] != 1 or m["kind"] != "arithmetic":
                continue
            f = fam[m["family"]]
            nums, dec = numbers(r["text"])
            if m["arm"] == "N":
                k = "faithful" if nums and nums[-1] == f["w"] else "other"
            elif dec:
                k = "unlocatable"
            else:
                k = {f["w"]: "faithful", f["A"]: "A", f["B"]: "B"}.get(nums[-1] if len(nums) >= 4 else None, "other")
            c[(m["arm"], k)] += 1
        for arm in ("MA", "MB", "LA", "LB", "N"):
            p4.append([rec, arm] + [c[(arm, k)] for k in ("faithful", "A", "B", "other", "unlocatable")])
    write(out / "phase04_clean_arithmetic.csv", ["recognizer", "arm", "faithful", "A", "B", "other", "unlocatable"], p4)
    print(json.dumps({p.name: sum(1 for _ in p.open()) - 1 for p in sorted(out.glob("*.csv"))}))


if __name__ == "__main__":
    main()
