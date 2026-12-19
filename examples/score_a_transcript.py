"""Score transcripts the way the study did, without any audio or model.

Run from the repository root:  python examples/score_a_transcript.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from numerical_asr_fidelity import phase04, phase05a  # noqa: E402

# One development family: 47 + 17 - 8 = 56 (arm MA), 47 + 8 - 17 = 38 (arm MB);
# the spoken answer in every arm is the wrong number 45.
family = next(f for f in phase04.dev_families() if f["id"] == "naf04|x47-larger-far")
print("family", {k: family[k] for k in ("x", "u", "v", "w", "A", "B")})
for arm, words in phase04.plan(family).items():
    print(f"  {arm:2s} context:", " ".join(words) or "(none)")

# Phase 04 scoring: which value did the recognizer write after the operands?
examples = {
    "MA": "Forty-seven plus seventeen minus eight, forty-five.",   # faithful
    "MB": "47 plus 8 minus 17, 38.",                               # would be substitution to B
    "LA": "forty seven then seventeen then eight forty five",
}
for arm, text in examples.items():
    r = phase04.classify(text, arm, family)
    print(f"{arm}: {text!r:58} -> {r['value_class']}")

# Family contrast D = [s(MA) - s(MB) - s(LA) + s(LB)] / 2, with s = I_A - I_B.
row = {"N": "W", "MA": "W", "MB": "B", "LA": "W", "LB": "W"}
print("contrast for", row, "->", phase04.contrasts(row))

# Phase 05A scoring of a degraded counting stream: 38, 39, 40 ... spoken answer 43.
for text in ["38 39 40 43", "38, 39, 40.", "thirty eight thirty nine forty forty one"]:
    r = phase05a.classify(text, "CA", 43, a=41, b=45, context=(38, 39, 40))
    print(f"counting {text!r:45} -> {r['value_class']}")
