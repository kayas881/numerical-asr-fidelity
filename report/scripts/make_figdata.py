"""Derive plot tables (Wilson 95% intervals) from the closeout CSVs in ../data. Stdlib only."""
import csv, math
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data"


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, c - h), min(1.0, c + h)


def write(name, header, rows):
    with (D / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


short = {"whisper-small.en": "whisper", "qwen3-asr-0.6b": "qwen", "canary-qwen-2.5b": "canary"}

# calibration points with intervals, one file per recognizer
for rec, s in short.items():
    rows = []
    for r in csv.DictReader((D / "calibration_points.csv").open(encoding="utf-8")):
        if r["recognizer"] == rec:
            p, lo, hi = wilson(int(r["correct"]), int(r["n"]))
            rows.append([r["snr_db"], f"{p:.4f}", f"{p - lo:.4f}", f"{hi - p:.4f}"])
    write(f"fig_cal_{s}.csv", ["snr", "acc", "em", "ep"], rows)

# speech-source comparison (Phase 03C, T+1280, 80 matched items; closeout/audit/earlier)
rows = []
for y, (label, k) in enumerate([("eSpeak NG", 37), ("Kokoro-82M", 77)]):
    p, lo, hi = wilson(k, 80)
    rows.append([label, y, k, 80, f"{p:.4f}", f"{p - lo:.4f}", f"{hi - p:.4f}"])
write("fig_source.csv", ["source", "y", "k", "n", "p", "em", "ep"], rows)

# counting control proportions at the primary level
rows = []
order = [("canary-qwen-2.5b", "Canary-Qwen"), ("qwen3-asr-0.6b", "Qwen3-ASR"), ("whisper-small.en", "Whisper")]
y = 0
for rec, name in order:
    for arm in ("N", "SB", "SA", "CB", "CA"):
        for r in csv.DictReader((D / "counting_outcomes.csv").open(encoding="utf-8")):
            if r["recognizer"] == rec and r["arm"] == arm and r["level"] == "primary":
                n = int(r["n"])
                rows.append([y, name, arm, n, f"{int(r['faithful'])/n:.4f}", f"{int(r['omission'])/n:.4f}",
                             f"{(int(r['other'])+int(r['A'])+int(r['B'])+int(r['unlocatable']))/n:.4f}", r["faithful"], r["omission"], int(r["other"])])
        y += 1
    y += 0.6
write("fig_counting.csv", ["y", "recognizer", "arm", "n", "faithful", "omission", "other", "k_faithful", "k_omission", "k_other"], rows)

# no-context versus context accuracy at token 0, with intervals
rows = []
for i, (rec, name) in enumerate(reversed(order)):
    for r in csv.DictReader((D / "context_token0.csv").open(encoding="utf-8")):
        if r["recognizer"] == rec:
            pn, ln, hn = wilson(int(r["no_context_correct"]), int(r["no_context_n"]))
            pc, lc, hc = wilson(int(r["context_correct"]), int(r["context_n"]))
            rows.append([2 - i, name, f"{pn:.4f}", f"{pn-ln:.4f}", f"{hn-pn:.4f}", f"{pc:.4f}", f"{pc-lc:.4f}", f"{hc-pc:.4f}"])
write("fig_context.csv", ["y", "recognizer", "pn", "pnm", "pnp", "pc", "pcm", "pcp"], rows)

# Whisper per-family errors: counting versus scrambled (bubble counts)
from collections import Counter
cnt = Counter()
for r in csv.DictReader((D / "counting_errors_by_family.csv").open(encoding="utf-8")):
    if r["recognizer"] == "whisper-small.en":
        cnt[(int(r["errors_counting_arms_of_8"]), int(r["errors_scrambled_arms_of_8"]))] += 1
write("fig_whisper_families.csv", ["c", "s", "families"], [[c, s, n] for (c, s), n in sorted(cnt.items())])
print("ok", sorted(cnt.items()))
