"""Kaggle kernel entry point for Canary-Qwen-2.5B (Phase 04).

Installs NeMo at the pinned commit, snapshots the pinned model revision, checks
the input manifest, runs the engineering clip once and then the 144 inputs twice
via phase04_decode.py. Writes everything to /kaggle/working.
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
    data = os.path.dirname(glob.glob("/kaggle/input/**/manifest.json", recursive=True)[0])
    log = dict(start=time.time(), data=data)
    sh(sys.executable, "-m", "pip", "install", "-q", f"nemo_toolkit[asr,tts] @ git+https://github.com/NVIDIA/NeMo.git@{NEMO_COMMIT}")
    # Kaggle image ships torchao 0.10.0, which peft (LoRA loading in NeMo SALM) rejects; peft
    # only needs torchao when it is installed, so remove it (environment fix, kernel v2).
    sh(sys.executable, "-m", "pip", "uninstall", "-y", "torchao")
    log["install_s"] = time.time()-t0
    from huggingface_hub import snapshot_download
    path = snapshot_download(REPO, revision=REVISION, local_dir="/kaggle/temp/canary")
    log["model_path"], log["download_s"] = path, time.time()-t0-log["install_s"]
    sh("nvidia-smi")
    sh(sys.executable, "-m", "pip", "freeze")
    code = os.path.join(data, "phase04_decode.py")
    sh(sys.executable, code, "canary-qwen-2.5b", data, path, f"{OUT}/engineering-canary-qwen-2.5b.jsonl", "--engineering")
    t1 = time.time()
    sh(sys.executable, code, "canary-qwen-2.5b", data, path, f"{OUT}/canary-qwen-2.5b.jsonl")
    log["decode_s"], log["total_s"] = time.time()-t1, time.time()-t0
    with open(f"{OUT}/kaggle-log.json", "w") as f:
        json.dump(log, f, indent=1)


if __name__ == "__main__":
    main()
