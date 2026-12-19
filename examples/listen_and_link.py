"""Fetch one experimental recording, save it as the original WAV, verify it is lossless and
show every recognizer output linked to it.

Run:  pip install datasets  &&  python examples/listen_and_link.py
"""
import hashlib

from datasets import Audio, load_dataset

REPO = "kayas/numerical-asr-fidelity-audio"
rec = load_dataset(REPO, "recordings", split="test").cast_column("audio", Audio(decode=False))
stimuli = load_dataset(REPO, "stimuli", split="test").to_pandas()
decodes = load_dataset(REPO, "decodes", split="test").to_pandas()

row = next(r for r in rec if r["kind"] == "arithmetic" and r["arm"] == "MA")
wav = row["audio"]["bytes"]
assert hashlib.sha256(wav).hexdigest() == row["recording_sha256"], "not the original file"
name = row["recording_sha256"][:16] + ".wav"
with open(name, "wb") as fh:
    fh.write(wav)
print(f"saved {name}: {row['spoken_text']!r}")
print(f"spoken answer {row['spoken_answer']}, context makes {row['context_correct_answer']} correct")
print("manifest entries:", list(stimuli[stimuli.recording_sha256 == row["recording_sha256"]].stimulus_id))
linked = decodes[decodes.recording_sha256 == row["recording_sha256"]]
print(linked[["recognizer", "run", "transcript", "value_class"]].to_string(index=False))
