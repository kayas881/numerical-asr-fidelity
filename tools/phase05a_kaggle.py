"""Kaggle kernel entry point for Canary-Qwen-2.5B (Phase 05A).

Same environment as Phase 04 (NeMo at the pinned commit, torchao removed, pinned model
revision). Decodes every Phase 05A manifest found under /kaggle/input once via
phase05a_decode.py (engineering clip first when the manifest has one). Writes
everything to /kaggle/working.
"""
import glob
import json
import os
import subprocess
import sys
import time

NEMO_COMMIT = "94c2cfbc68ef2f1d8abe82518a9d9d0336ba8b97"
REPO, REVISION = "nvidia/canary-qwen-2.5b", "b1469e1bba1cfe140205529c79c434ca47180960"
OUT = "/kaggle/working"


def sh(*cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def main() -> None:
    t0 = time.time()
    manifests = sorted(glob.glob("/kaggle/input/**/manifest.json", recursive=True))
    code = [p for p in glob.glob("/kaggle/input/**/phase05a_decode.py", recursive=True)][0]
    log = dict(start=time.time(), manifests=manifests, decode_s={})
    sh(sys.executable, "-m", "pip", "install", "-q", f"nemo_toolkit[asr,tts] @ git+https://github.com/NVIDIA/NeMo.git@{NEMO_COMMIT}")
    sh(sys.executable, "-m", "pip", "uninstall", "-y", "torchao")      # as Phase 04 kernel v2
    log["install_s"] = time.time()-t0
    from huggingface_hub import snapshot_download
    path = snapshot_download(REPO, revision=REVISION, local_dir="/kaggle/temp/canary")
    log["model_path"], log["download_s"] = path, time.time()-t0-log["install_s"]
    sh("nvidia-smi")
    sh(sys.executable, "-m", "pip", "freeze")
    for m in manifests:
        folder = os.path.dirname(m)
        stage = json.load(open(m))["stage"]
        t1 = time.time()
        if json.load(open(m)).get("engineering"):
            sh(sys.executable, code, "canary-qwen-2.5b", folder, path, f"{OUT}/engineering-{stage}-canary-qwen-2.5b.jsonl", "--engineering")
        sh(sys.executable, code, "canary-qwen-2.5b", folder, path, f"{OUT}/{stage}-canary-qwen-2.5b.jsonl")
        log["decode_s"][stage] = time.time()-t1
    log["total_s"] = time.time()-t0
    with open(f"{OUT}/kaggle-log.json", "w") as f:
        json.dump(log, f, indent=1)


if __name__ == "__main__":
    main()
