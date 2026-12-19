"""Phase 04 offline decoding. Standalone (runs locally and in a Kaggle kernel).

  python phase04_decode.py RECOGNIZER INPUT_DIR MODEL_PATH OUT.jsonl [--engineering]

INPUT_DIR holds manifest.json and one 16 kHz mono 16-bit WAV per input. Every
input is decoded twice: run 1 over all inputs in manifest order, then run 2.
Settings are fixed by configs/phase04-04.json; nothing here is tuned.
"""
import hashlib
import json
import platform
import sys
import time
import wave
from pathlib import Path

SETTINGS = {
    "whisper-small.en": dict(dtype="float32", device="cpu", num_beams=1, do_sample=False, max_new_tokens=128, prompt=None),
    "qwen3-asr-0.6b": dict(dtype="float32", device="cpu", greedy="generation_config do_sample=false", max_new_tokens=512,
                           context="", language="English"),
    "canary-qwen-2.5b": dict(dtype="float32", device="cuda", max_new_tokens=128,
                             prompt="Transcribe the following: {audio_locator_tag}"),
}


def read(path: Path):
    import numpy as np
    with wave.open(str(path), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 16000), path
        pcm = w.readframes(w.getnframes())
    return np.frombuffer(pcm, dtype="<i2").astype(np.float32)/32768.0


def load(name: str, model_path: str):
    import torch
    torch.manual_seed(0)
    if name == "whisper-small.en":
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        proc = WhisperProcessor.from_pretrained(model_path)
        model = WhisperForConditionalGeneration.from_pretrained(model_path, torch_dtype=torch.float32).eval()

        def run(path: Path, audio):
            feats = proc(audio, sampling_rate=16000, return_tensors="pt", return_attention_mask=True)
            with torch.no_grad():
                ids = model.generate(feats.input_features, attention_mask=feats.attention_mask, num_beams=1,
                                     do_sample=False, max_new_tokens=128)
            return dict(text=proc.batch_decode(ids, skip_special_tokens=True)[0],
                        raw=proc.batch_decode(ids, skip_special_tokens=False)[0])
        return run
    if name == "qwen3-asr-0.6b":
        from qwen_asr import Qwen3ASRModel
        model = Qwen3ASRModel.from_pretrained(model_path, dtype=torch.float32, device_map="cpu",
                                              max_inference_batch_size=1, max_new_tokens=512)

        def run(path: Path, audio):
            r = model.transcribe(audio=(audio, 16000), context="", language="English")[0]
            return dict(text=r.text, raw=None, language=r.language)
        return run
    if name == "canary-qwen-2.5b":
        from nemo.collections.speechlm2.models import SALM
        model = SALM.from_pretrained(model_path).to(torch.float32).cuda().eval()

        def run(path: Path, audio):
            prompt = [[{"role": "user", "content": f"Transcribe the following: {model.audio_locator_tag}",
                        "audio": [str(path)]}]]
            with torch.no_grad():
                ids = model.generate(prompts=prompt, max_new_tokens=128)
            return dict(text=model.tokenizer.ids_to_text(ids[0].cpu()), raw=[int(i) for i in ids[0].cpu()])
        return run
    raise SystemExit("unknown recognizer")


def main() -> None:
    name, folder, model_path, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    engineering = "--engineering" in sys.argv
    manifest = json.loads((folder/"manifest.json").read_bytes())
    rows = manifest["engineering"] if engineering else manifest["inputs"]
    audio = {}
    for r in rows:
        blob = (folder/r["file"]).read_bytes()
        assert hashlib.sha256(blob).hexdigest() == r["wav_sha256"], r["id"]
        audio[r["id"]] = read(folder/r["file"])
    import torch
    env = dict(python=platform.python_version(), torch=torch.__version__, platform=platform.platform(),
               cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
               threads=torch.get_num_threads())
    for mod in ("transformers", "qwen_asr", "nemo", "numpy"):
        try:
            env[mod] = __import__(mod).__version__
        except Exception as e:  # recorded, not fatal
            env[mod] = f"unavailable: {type(e).__name__}"
    t0 = time.time()
    run = load(name, model_path)
    load_s = time.time()-t0
    runs = 1 if engineering else 2
    with out.open("x", encoding="utf-8") as f:
        f.write(json.dumps(dict(header=True, recognizer=name, settings=SETTINGS[name], model_path=model_path,
                                env=env, load_seconds=load_s, engineering=engineering,
                                manifest_sha256=hashlib.sha256((folder/"manifest.json").read_bytes()).hexdigest()))+"\n")
        for k in range(1, runs+1):
            for r in rows:
                t = time.time()
                res = run(folder/r["file"], audio[r["id"]])
                f.write(json.dumps(dict(recognizer=name, id=r["id"], run=k, seconds=time.time()-t, **res),
                                   ensure_ascii=False)+"\n")
                f.flush()
    print(json.dumps(dict(recognizer=name, decodes=runs*len(rows), seconds=time.time()-t0)))


if __name__ == "__main__":
    main()
