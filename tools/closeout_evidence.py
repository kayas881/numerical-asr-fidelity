"""Closeout evidence ledger and checksum manifest.

    python -I tools/closeout_evidence.py build DATA_ROOT     # writes docs/evidence-ledger.json and DATA_ROOT/closeout/checksums.sha256
    python -I tools/closeout_evidence.py verify DATA_ROOT    # rehashes every artifact named in the ledger and manifest

Each principal claim of the investigation is linked to the artifacts that support it, with
SHA-256 digests taken on 2026-12-19. Environments, caches, model weights (pinned separately by
receipts) and credential folders are excluded from the manifest; nothing in them is read.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LEDGER = REPO / "docs/evidence-ledger.json"

# claim id, phase, statement, supporting artifacts (repo: or data: prefix), verification
CLAIMS = [
    ("C01", "03A", "The answer marker 'my answer is' was located in 0 of 8 streaming engineering streams at T+640 and T+1280.",
     ["repo:docs/PHASE_03A_REPORT.md", "repo:configs/engineering-check-03a.json", "data:native-025/feasibility-1797574114002738000/feasibility.json",
      "data:closeout/audit/earlier/reconstruct_03.json"], "reconstructed from raw logs (closeout/audit/earlier)"),
    ("C02", "03B", "Zipformer numeral fidelity with eSpeak speech was 8 of 14 at T+1280 against 12 required.",
     ["repo:docs/PHASE_03B_REPORT.md", "repo:configs/answerslot-03b.json", "data:closeout/audit/earlier/reconstruct_03.json"], "reconstructed from raw logs"),
    ("C03", "03C", "Replacing eSpeak with Kokoro-82M raised faithful T+1280 recognition from 37/80 to 77/80 on identical intended items (answer level 16/0/4, p = 3.05e-5).",
     ["repo:docs/PHASE_03C_REPORT.md", "repo:configs/speechsource-03c.json", "data:native-025/observed-03c.json", "data:closeout/audit/earlier/reconstruct_03.json"],
     "reconstructed from raw logs"),
    ("C04", "03C", "With lang='en-us', sherpa-onnx 1.13.3 phonemized English Kokoro input with espeak-ng; the lexicon was not consulted.",
     ["repo:docs/PHASE_03C_REPORT.md", "repo:src/numerical_asr_fidelity/native.py", "data:closeout/licensing/licensing-assessment.md"],
     "read from the v1.13.3 source; not traced in the installed binary"),
    ("C05", "03D", "Zipformer homophone context reach failed: near 2/6 pairs changed with the cue (0 reversed), distant 0/6.",
     ["repo:docs/PHASE_03D_REPORT.md", "repo:configs/contextreach-03d.json", "data:native-025/contextreach-1797599948321643500/contextreach.json",
      "data:closeout/audit/earlier/reconstruct_03.json"], "reconstructed from finalized transcripts"),
    ("C06", "04", "On clean synthetic speech every locatable transcript of the wrong spoken answer was faithful (Whisper 118/120 with 2 unlocatable, Qwen3-ASR 120/120, Canary-Qwen 120/120) and no transcript contained an arithmetic answer.",
     ["repo:docs/PHASE_04_REPORT.md", "repo:configs/phase04-04.json", "data:phase04/predictions/whisper-small.en.jsonl", "data:phase04/predictions/qwen3-asr-0.6b.jsonl",
      "data:phase04/predictions/canary-qwen-2.5b.jsonl", "data:phase04/inputs/manifest.json", "data:phase04/analysis/results.json",
      "data:closeout/audit/reconstruct_05a_04.json"], "independently re-scored"),
    ("C07", "04", "Qwen3-ASR changed homophone spellings with the cue in 6/6 pairs at 1.36 s and 4/6 at 3.8 s; Canary-Qwen 6/6 and 3/6; Whisper 4/6 and 3/6; none reversed.",
     ["data:phase04/predictions/qwen3-asr-0.6b.jsonl", "data:phase04/predictions/canary-qwen-2.5b.jsonl", "data:phase04/predictions/whisper-small.en.jsonl",
      "data:closeout/audit/reconstruct_05a_04.json"], "independently re-scored"),
    ("C08", "05A", "The Stage A protocol was committed (0725689) and hashed before any Phase 05A synthesis or decoding.",
     ["repo:configs/phase05a-stage-a.json", "data:phase05a/receipts/protocol.json", "data:phase05a/receipts/segments.json"],
     "commit 10:53:04 +05:30; first synthesis receipt 10:56:49 +05:30"),
    ("C09", "05A", "No-context SNR70 (answer-referenced): Whisper -3.01 dB, Qwen3-ASR -2.56 dB, Canary-Qwen +0.74 dB.",
     ["data:phase05a/predictions/calibration-whisper-small.en.jsonl", "data:phase05a/predictions/calibration-qwen3-asr-0.6b.jsonl",
      "data:phase05a/predictions/calibration-canary-qwen-2.5b.jsonl", "data:phase05a/receipts/calibration-whisper-small.en.json",
      "data:phase05a/receipts/calibration-qwen3-asr-0.6b.json", "data:phase05a/receipts/calibration-canary-qwen-2.5b.json"], "logistic fit re-derived independently"),
    ("C10", "05A", "The expected counting value appeared 0 times in 1,536 degraded and 384 clean counting/scrambled streams; no recognizer passed Stage A.",
     ["data:phase05a/predictions/counting-whisper-small.en.jsonl", "data:phase05a/predictions/counting-qwen3-asr-0.6b.jsonl",
      "data:phase05a/predictions/counting-canary-qwen-2.5b.jsonl", "data:phase05a/analysis/results.json", "data:closeout/audit/reconstruct_05a_04.json"],
     "independently re-scored"),
    ("C11", "05A", "Whisper's 65 counting-arm errors (64 omissions) came from 21 families and 48 family-token realizations; the one-sided 95% limit on conditional capture is 4.5% (streams) to 13.3% (families).",
     ["data:closeout/audit/reconstruct_05a_04.json", "repo:docs/PHASE_05A_REPORT.md"], "closeout erratum"),
    ("C12", "05A", "Preceding speech removed nearly all degradation for Qwen3-ASR (1 error in 256 counting-arm streams) and Canary-Qwen (0), against no-context accuracy of 27/32 and 25/32.",
     ["data:phase05a/analysis/exploratory.json", "data:closeout/audit/reconstruct_05a_04.json"], "independently re-scored; exploratory"),
    ("C13", "05A", "The Stage A/B simulation reproduces bit-identically apart from its timing field.",
     ["data:phase05a/simulation/simulation.json", "data:closeout/audit/simulation-rerun/simulation.json"], "re-run 2026-12-19"),
    ("C14", "all", "Resources: Phase 05A 2,592 experimental decodes, 7,409.6 s local CPU (209 s duplicate charge), 1,650 s Kaggle GPU; zero spend.",
     ["data:phase05a/receipts/resource-authorization.json", "data:phase05a/receipts/ledger-corrections.json", "data:phase04/receipts/resource-amendment.json"],
     "ledger summed independently"),
]

EXCLUDE_DIRS = {"env-asr", "env-kaggle", "env-validate", "hf-cache", "python", "uv-cache", ".uv-cache", "kaggle-config", "venv", "cache",
                "downloads", "model", "stock", "kokoro-multi-lang-v1_0", "tmp", "scratch", "__pycache__"}
MANIFEST_ROOTS = ["phase05a", "phase04", "native-025", "tts-03c/receipts", "references", "preflight", "closeout/audit", "closeout/citations", "closeout/licensing"]


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def resolve(ref: str, root: Path) -> Path:
    kind, rel = ref.split(":", 1)
    return (REPO if kind == "repo" else root) / rel


def manifest_files(root: Path):
    for base in MANIFEST_ROOTS:
        b = root / base
        if not b.exists():
            continue
        for p in sorted(b.rglob("*")):
            if p.is_file() and not (set(p.relative_to(root).parts[:-1]) & EXCLUDE_DIRS):
                yield p


def build(root: Path) -> None:
    claims = []
    for cid, phase, text, refs, how in CLAIMS:
        arts = []
        for r in refs:
            p = resolve(r, root)
            arts.append({"ref": r, "sha256": sha(p) if p.exists() else None})
        claims.append({"id": cid, "phase": phase, "claim": text, "verification": how, "artifacts": arts})
    LEDGER.write_text(json.dumps({"recorded": "2026-12-19", "data_root": "DATA_ROOT (the external data folder passed to build/verify)",
                                  "note": "repo: paths are relative to the repository, data: paths to DATA_ROOT. Repository documents that later receive errata change digest; their historical bytes remain in Git.",
                                  "claims": claims}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [f"{sha(p)}  {p.relative_to(root).as_posix()}" for p in manifest_files(root)]
    (root / "closeout/checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    missing = sum(a["sha256"] is None for c in claims for a in c["artifacts"])
    print(json.dumps({"claims": len(claims), "missing_artifacts": missing, "manifest_files": len(lines)}))


def verify(root: Path) -> None:
    bad = []
    for c in json.loads(LEDGER.read_text(encoding="utf-8"))["claims"]:
        for a in c["artifacts"]:
            p = resolve(a["ref"], root)
            if a["ref"].startswith("repo:docs/"):
                continue  # documents may carry later errata; Git holds their history
            if not p.exists() or sha(p) != a["sha256"]:
                bad.append(a["ref"])
    n = 0
    for line in (root / "closeout/checksums.sha256").read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        n += 1
        p = root / rel
        if not p.exists() or sha(p) != digest:
            bad.append(rel)
    print(json.dumps({"manifest_files": n, "mismatches": bad}))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    {"build": build, "verify": verify}[sys.argv[1]](Path(sys.argv[2]))
