#!/bin/sh
# Rebuild the original Phase 04 and Phase 05A input folders from the audio dataset and
# verify every SHA-256 against the original manifests.
# Requires: huggingface_hub (for the download) and pyarrow.
set -e
if command -v hf >/dev/null 2>&1; then
  hf download kayas/numerical-asr-fidelity-audio --repo-type dataset --revision v1.0.1 --local-dir naf-audio
else
  huggingface-cli download kayas/numerical-asr-fidelity-audio --repo-type dataset --revision v1.0.1 --local-dir naf-audio
fi
python naf-audio/tools/reconstruct.py naf-audio naf-rebuilt
