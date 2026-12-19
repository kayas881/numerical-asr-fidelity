"""Re-score every published transcript with the study's frozen classifiers.

Downloads the text dataset from Hugging Face and checks that the classifier in this
repository reproduces every published `value_class` (3,456 decodes).
Run from the repository root:  pip install datasets  &&  python examples/rescore_from_hub.py
"""
import sys
from collections import Counter
from pathlib import Path

from datasets import load_dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from numerical_asr_fidelity import phase04, phase05a  # noqa: E402

REPO = "kayas/numerical-asr-fidelity"
fams4 = {f["id"]: f for f in phase04.dev_families()}
fams5 = {f["id"]: f for f in phase05a.families()}


def rescore(config, row):
    if config == "arithmetic_clean":
        return phase04.classify(row["transcript"], row["arm"], fams4[row["family"]])["value_class"]
    if config == "calibration":
        return phase05a.classify(row["transcript"], "N", row["spoken_answer"])["value_class"]
    f = fams5[row["family"]]
    if row["arm"] == "N":
        return phase05a.classify(row["transcript"], "N", row["spoken_answer"], f["A"], f["B"])["value_class"]
    return phase05a.classify(row["transcript"], row["arm"], row["spoken_answer"], f["A"], f["B"],
                             tuple(f["context"][row["arm"]]))["value_class"]


total = 0
for config in ["arithmetic_clean", "calibration", "counting"]:
    rows = load_dataset(REPO, config, split="test")
    agree = sum(rescore(config, r) == r["value_class"] for r in rows)
    total += len(rows)
    print(f"{config:17s} {agree}/{len(rows)} reproduced  {dict(Counter(rows['value_class']))}")
    assert agree == len(rows)

hom = load_dataset(REPO, "homophone_clean", split="test")
ok = sum(phase04.homophone_score(r["transcript"], tuple(r["words"]))["final_word"] == r["final_word"] for r in hom)
print(f"homophone_clean   {ok}/{len(hom)} final words reproduced")
assert ok == len(hom)
print(f"all {total + len(hom)} decodes reproduced")
