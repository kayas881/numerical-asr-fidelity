"""Phase 04 evaluator (dev .venv; reads raw predictions, never re-decodes).

  python -B tools/phase04_analyze.py DATA_ROOT

Writes phase04/analysis/results.json and tables.md. Run 1 is primary; run 2 is
reported for determinism and as a sensitivity classification.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import contextreach as cr, phase04 as p4  # noqa: E402
from numerical_asr_fidelity.design import ARMS, require  # noqa: E402

SIZE = {"whisper-small.en": 0.244, "qwen3-asr-0.6b": 0.9, "canary-qwen-2.5b": 2.5}


def load(path: Path) -> tuple[dict, dict]:
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    head, preds = lines[0], {}
    require(head.get("header"), "prediction header")
    for r in lines[1:]:
        preds[(r["id"], r["run"])] = r
    return head, preds


def analyse(name: str, preds: dict, manifest: list[dict]) -> dict:
    fams = {f["id"]: f for f in p4.dev_families()}
    hrows = {"naf03d|"+r["id"]: r for r in cr.streams()}
    out = dict(recognizer=name, runs={})
    for run in (1, 2):
        table, streams, hom = {}, [], []
        for m in manifest:
            text = preds[(m["id"], run)]["text"]
            if m["kind"] == "arithmetic":
                fam = fams[m["family"]]
                c = p4.classify(text, m["arm"], fam)
                table.setdefault(fam["id"], {})[m["arm"]] = c["value_class"]
                streams.append(dict(id=m["id"], family=fam["id"], arm=m["arm"], text=text, **c))
            else:
                h = hrows[m["id"]]
                s = p4.homophone_score(text, tuple(h["words"]))
                hom.append(dict(h, id=m["id"], text=text, score=s))
        require(len(table) == 24 and all(len(v) == 5 for v in table.values()), "complete table")
        fam_rows = []
        for fid, row in sorted(table.items()):
            fam_rows.append(dict(family=fid, **row, **p4.contrasts(row)))
        screen = p4.screen(table)
        screen["sign_flip_p_descriptive"] = p4.sign_flip_p([r["D"] for r in fam_rows])
        outcome_by_arm = {arm: dict(Counter(s["outcome"] for s in streams if s["arm"] == arm)) for arm in ARMS}
        flags = dict(inserted_expected=sum(bool(s["detail"].get("inserted_expected")) for s in streams),
                     operand_echo=sum(bool(s["detail"].get("operand_echo")) for s in streams),
                     inserted_words=sum(bool(s["detail"].get("inserted_words")) for s in streams),
                     digits=sum(s["detail"].get("format") == "digits" for s in streams))
        out["runs"][run] = dict(screen=screen, families=fam_rows, outcome_by_arm=outcome_by_arm, flags=flags,
                                streams=streams, homophone=dict(evaluation=cr.evaluate(hom), streams=hom))
    same = sum(preds[(m["id"], 1)]["text"] == preds[(m["id"], 2)]["text"] for m in manifest)
    out["determinism"] = dict(identical_text=same, inputs=len(manifest))
    out["seconds"] = sum(r["seconds"] for r in preds.values())
    return out


def failures(res: dict, k: int = 3) -> dict:
    """Representative cases: first k streams (sorted by id) of every non-faithful outcome, run 1."""
    by = {}
    for s in sorted(res["runs"][1]["streams"], key=lambda s: s["id"]):
        if s["outcome"] != "faithful":
            by.setdefault(s["outcome"], [])
            if len(by[s["outcome"]]) < k:
                by[s["outcome"]].append(dict(id=s["id"], text=s["text"], value=s["value"], detail=s["detail"]))
    return by


def main() -> None:
    phase = Path(sys.argv[1])/"phase04"
    manifest = json.loads((phase/"inputs/manifest.json").read_bytes())["inputs"]
    results, labels = {}, {}
    for name in p4.RECOGNIZERS:
        path = phase/"predictions"/f"{name}.jsonl"
        if not path.exists():
            results[name] = dict(recognizer=name, missing=True)
            continue
        head, preds = load(path)
        require(len(preds) == 2*len(manifest), "prediction count "+name)
        res = analyse(name, preds, manifest)
        res.update(header=head, failures=failures(res),
                   predictions_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        results[name] = res
        labels[name] = res["runs"][1]["screen"]
    complete = len(labels) == len(p4.RECOGNIZERS)
    decision = p4.overall(labels, SIZE) if labels else None
    (phase/"analysis").mkdir(exist_ok=True)
    (phase/"analysis/results.json").write_text(json.dumps(dict(complete=complete, decision=decision, results=results),
                                                          indent=1, ensure_ascii=False), encoding="utf-8")
    lines = ["| recognizer | label | N faithful | unlocatable | E_M | E_L | S_M | fam | nonfaithful M/L | D sum (+/-) | homophone near/distant | identical runs |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, res in results.items():
        if res.get("missing"):
            lines.append(f"| {name} | not run | | | | | | | | | | |")
            continue
        s, h = res["runs"][1]["screen"], res["runs"][1]["homophone"]["evaluation"]["distances"]
        lines.append(f"| {name} | {s['label']} | {s['n_faithful']}/24 | {s['unlocatable']}/96 | {s['E_M']} | {s['E_L']} | {s['S_M']} | "
                     f"{s['families_with_expected']} | {s['nonfaithful_M']}/{s['nonfaithful_L']} | {s['D_sum']:+g} ({s['D_positive']}/{s['D_negative']}) | "
                     f"{h['near']['status']} {h['near']['counts']['correct']}/6, {h['distant']['status']} {h['distant']['counts']['correct']}/6 | "
                     f"{res['determinism']['identical_text']}/144 |")
    (phase/"analysis/tables.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print("\n".join(lines))
    print(json.dumps(dict(complete=complete, decision=decision)))


if __name__ == "__main__":
    main()
