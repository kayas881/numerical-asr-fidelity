"""Phase 04 stimulus construction (native-025 venv, repository root as cwd).

  python -I -B tools/phase04_synth.py DATA_ROOT

Requires the hashed specification receipt. Synthesizes each Kokoro text once
(two renders; the first is canonical), builds the 120 arithmetic inputs with the
Design E timing layout (operator slots widened by spec amendment 1), rebuilds the 24 Phase 03D homophone inputs from their
stored segments (byte-identical), and writes WAVs plus manifest.json.
"""
import hashlib
import json
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import audio, contextreach as cr, phase04 as p4  # noqa: E402
from numerical_asr_fidelity.design import require, spelling  # noqa: E402
from numerical_asr_fidelity.native import SPEECH_SPEC, kokoro  # noqa: E402

SPEC = Path("configs/phase04-04.json")
ENGINEERING_TEXT = p4.ENGINEERING_TEXT
SPEED, SID = 1.2, 3
HOMOPHONE_RUN = "contextreach-1797599948321643500"


def wav(path: Path, pcm: bytes) -> str:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    import numpy as np
    data = Path(sys.argv[1])
    root, phase = data/"native-025", data/"phase04"
    receipt = json.loads((phase/"receipts/spec-amendment-1.json").read_bytes())
    blob = SPEC.read_bytes()
    require(hashlib.sha256(blob).hexdigest() == receipt["sha256"], "specification changed")
    spec = json.loads(blob)
    out = phase/"inputs"
    out.mkdir()
    t0 = time.time()
    tts, lexicon = kokoro(root, json.loads(SPEECH_SPEC.read_bytes()))
    texts = sorted(p4.texts() | {ENGINEERING_TEXT})
    require(texts == sorted(spec["panel"]["kokoro_texts"]), "text plan")
    require({w for t in texts for w in t.split()} <= lexicon.keys(), "kokoro lexicon coverage")
    cache, ledger = {}, {}
    for text in texts:
        renders = [tts.generate(text, sid=SID, speed=SPEED) for _ in (0, 1)]
        a, b = (np.asarray(r.samples, dtype=np.float32) for r in renders)
        segment, stats = audio.kokoro_pcm(a, renders[0].sample_rate)
        ledger[text] = dict(stats, ms=len(segment)/32, deterministic=a.shape == b.shape and bool((a == b).all()),
                            second_samples=len(b), lexicon={w: lexicon[w] for w in text.split()})
        cache[text] = segment
        (out/("kokoro-"+hashlib.sha256(text.encode()).hexdigest()[:16]+".pcm")).write_bytes(segment)
    op = p4.operator_slot({w: ledger[w]["ms"] for w in ("plus", "minus", "then")})   # amendment 1, durations only
    rows, manifest = {r["id"]: r for r in p4.inputs()}, []
    fams = {f["id"]: f for f in p4.dev_families()}
    clips = {}
    for fam in fams.values():
        plan = p4.plan(fam)
        target = spelling(fam["w"])
        group = {}
        for arm, words in plan.items():
            c = p4.compose(words, fam["phase"], target, cache, op)
            rec = p4.verify(words, fam["phase"], target, cache, op, c)
            group[arm] = (c, rec)
        require(len({(c.onset, c.end) for c, _ in group.values()}) == 1, "arm timing")
        require(len({c.pcm[2*c.onset:] for c, _ in group.values()}) == 1, "answer PCM differs across arms")
        for side in "AB":
            a_, b_ = group["M"+side][0].pcm, group["L"+side][0].pcm
            for sl in p4.same_outside_operators(op, fam["phase"]):
                require(a_[sl] == b_[sl], "confounded context")
        for arm, (c, rec) in group.items():
            clips[f"{fam['id']}|{arm}"] = (c, rec)
    # Homophone controls: byte-identical rebuild from the Phase 03D stored segments.
    old = root/HOMOPHONE_RUN
    seg = json.loads((old/"segments.json").read_bytes())
    hcache = {t: (old/("kokoro-"+hashlib.sha256(t.encode()).hexdigest()[:16]+".pcm")).read_bytes() for t in cr.texts()}
    hclips = cr.build(hcache, seg["distant"])
    old_manifest = json.loads((old/"manifest.json").read_bytes())["streams"]
    for sid, c in hclips.items():
        require(hashlib.sha256(c.pcm).hexdigest() == old_manifest[sid]["sha256"], "homophone input differs from Phase 03D")
        clips["naf03d|"+sid] = (c, dict(onset=c.onset, end=c.end, sha256=old_manifest[sid]["sha256"]))
    for iid, r in rows.items():
        c, rec = clips[iid]
        name = hashlib.sha256(iid.encode()).hexdigest()[:16]+".wav"
        manifest.append(dict(r, file=name, pcm_sha256=hashlib.sha256(c.pcm).hexdigest(), wav_sha256=wav(out/name, c.pcm),
                             samples=len(c.pcm)//2, onset=c.onset, end=c.end))
    eng = bytes(16000)+cache[ENGINEERING_TEXT]+bytes(2*audio.TAIL)   # 0.5 s, sentence, 1.28 s; not panel material
    engineering = [dict(id="naf04|engineering|1", file="engineering-1.wav", wav_sha256=wav(out/"engineering-1.wav", eng),
                        samples=len(eng)//2, text=ENGINEERING_TEXT)]
    (out/"manifest.json").write_text(json.dumps(dict(spec_sha256=receipt["sha256"], operator_slot_ms=op, inputs=manifest,
                                                     engineering=engineering), indent=1))
    (phase/"receipts/segments.json").write_text(json.dumps(dict(speed=SPEED, sid=SID, segments=ledger), indent=1,
                                                           ensure_ascii=False), encoding="utf-8")
    secs = time.time()-t0
    p4.charge(phase/"ledger", "synthesis", secs, note=f"{len(texts)} Kokoro texts, {len(manifest)} inputs")
    print(json.dumps(dict(texts=len(texts), inputs=len(manifest), seconds=secs,
                          manifest_sha256=hashlib.sha256((out/"manifest.json").read_bytes()).hexdigest())))


if __name__ == "__main__":
    main()
