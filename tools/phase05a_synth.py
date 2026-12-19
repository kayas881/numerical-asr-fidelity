"""Phase 05A stimulus construction (native-025 venv, repository root as cwd).

  python -I -B tools/phase05a_synth.py DATA_ROOT base
  python -I -B tools/phase05a_synth.py DATA_ROOT counting RECOGNIZER

base: checks the protocol receipt, renders every number twice with Kokoro (first render
canonical), fixes the slot from durations, builds the speech-shaped noise tokens and the
192 no-context calibration inputs. counting: reads the recognizer's calibration receipt
and builds its 672 counting inputs at the primary level. Every clip is mixed by
phase05a.mix and re-derived independently with numpy.
"""
import hashlib
import json
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import audio, phase05a as p5  # noqa: E402
from numerical_asr_fidelity.design import require  # noqa: E402
from numerical_asr_fidelity.native import SPEECH_SPEC, kokoro  # noqa: E402

SPEC = Path("configs/phase05a-stage-a.json")
SPEED, SID = 1.2, 3
TOKEN_RMS = 3000.0
ENGINEERING_TEXT = "the weather was mild and the river was calm"


def wav(path: Path, pcm: bytes) -> str:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_spec(phase: Path) -> str:
    receipt = json.loads((phase/"receipts/protocol.json").read_bytes())
    require(hashlib.sha256(SPEC.read_bytes()).hexdigest() == receipt["sha256"], "protocol changed")
    return receipt["sha256"]


def numpy_rebuild(np, speech: bytes, noise, noise_rms: float, onset: int, end: int, snr, ref: float):
    """Independent re-derivation: vectorised envelope by absolute sample positions."""
    x = np.frombuffer(speech, dtype="<i2").astype(np.float64)
    n = len(x)
    bed = ref*10**(-p5.BED_SNR_DB/20)
    g = np.full(n, bed)
    if snr is not None:
        mask = ref*10**(-snr/20)
        m, r = p5.MARGIN_MS*16, p5.RAMP_MS*16
        w0, w1 = onset-m, end+m
        g[w0:w1] = mask
        c = 0.5-0.5*np.cos(np.pi*(np.arange(r)+0.5)/r)
        g[w0-r:w0] = bed+(mask-bed)*c
        g[w1:w1+r] = mask+(bed-mask)*c
    gain = 1.0 if snr is None else 10**(min(0.0, snr-p5.OUTPUT_HEADROOM_DB)/20)
    return np.rint(gain*(x+g*np.asarray(noise[:n], dtype=np.float64)/noise_rms))


def build(np, rows, cache, tokens, slot, out: Path, ctx_of) -> list[dict]:
    manifest, groups = [], {}
    for r in rows:
        seg = cache[r["w"]]
        ctx = ctx_of(r)
        c = p5.compose(ctx, r["phase"], r["w"], cache, slot)
        n = len(c["pcm"])//2
        tok, trms = tokens[r["noise_key"]]
        ref = p5.answer_rms(seg)
        env = p5.envelope(n, c["onset"], c["end"], r["snr_db"], ref)
        pcm = p5.mix(c["pcm"], tok, trms, env, r["snr_db"])
        y = np.frombuffer(pcm, dtype="<i2").astype(np.float64)
        diff = float(np.max(np.abs(y-numpy_rebuild(np, c["pcm"], tok, trms, c["onset"], c["end"], r["snr_db"], ref))))
        require(diff <= 1.0, "independent rebuild differs")
        snr = p5.achieved_snr_db(seg, c["onset"], tok, trms, env) if r["snr_db"] is not None else None
        name = hashlib.sha256(r["id"].encode()).hexdigest()[:16]+".wav"
        manifest.append(dict(r, file=name, wav_sha256=wav(out/name, pcm), pcm_sha256=hashlib.sha256(pcm).hexdigest(),
                             samples=n, onset=c["onset"], end=c["end"], achieved_snr_db=snr, rebuild_max_diff=diff,
                             speech_sha256=hashlib.sha256(c["pcm"]).hexdigest(), ref_rms=ref,
                             peak=int(np.max(np.abs(y)))))
        if r.get("arm") in p5.ARMS:
            groups.setdefault((r["family"], r["level"], r["token"]), {})[r["arm"]] = (c, pcm, r["noise_key"])
    for key, g in groups.items():          # waveform identity and leak checks
        require(sorted(g) == sorted(p5.ARMS), "missing arm")
        require(len({k for _, _, k in g.values()}) == 1, "noise key differs across arms")
        c0 = g["CA"][0]
        cut = 2*(c0["onset"]-p5.GAP_BEFORE_ANSWER_MS*16)
        require(len({pcm[cut:] for _, pcm, _ in g.values()}) == 1, "answer window differs across arms")
        require(len({(c["onset"], c["end"], len(c["pcm"])) for c, _, _ in g.values()}) == 1, "arm timing")
        nz = {arm: sum(1 for v in p5.pcm_samples(c["pcm"]) if v) for arm, (c, _, _) in g.items()}
        require(nz["CA"] == nz["SA"] and nz["CB"] == nz["SB"], "speech duration differs within a scramble pair")
    return manifest


def load_tokens(phase: Path, keys) -> dict:
    meta = json.loads((phase/"noise/tokens.json").read_bytes())
    out = {}
    for k in keys:
        m = meta["tokens"][k]
        blob = (phase/"noise"/m["file"]).read_bytes()
        require(hashlib.sha256(blob).hexdigest() == m["sha256"], "noise token changed")
        out[k] = (p5.pcm_samples(blob), m["rms"])
    return out


def main() -> None:
    import numpy as np
    from scipy.signal import welch
    data, mode = Path(sys.argv[1]), sys.argv[2]
    root, phase = data/"native-025", data/"phase05a"
    spec_sha = check_spec(phase)
    t0 = time.time()
    if mode == "base":
        out = phase/"inputs/calibration"
        out.mkdir(parents=True)
        (phase/"noise").mkdir()
        (phase/"speech").mkdir()
        tts, lexicon = kokoro(root, json.loads(SPEECH_SPEC.read_bytes()))
        texts = {n: p5.spell(n) for n in p5.numbers_needed()}
        require({w for t in [*texts.values(), ENGINEERING_TEXT] for w in t.split()} <= lexicon.keys(), "kokoro lexicon coverage")
        cache, ledger = {}, {}
        for n, text in texts.items():
            renders = [tts.generate(text, sid=SID, speed=SPEED) for _ in (0, 1)]
            a, b = (np.asarray(r.samples, dtype=np.float32) for r in renders)
            segment, stats = audio.kokoro_pcm(a, renders[0].sample_rate)
            ledger[text] = dict(stats, n=n, ms=len(segment)/32, deterministic=a.shape == b.shape and bool((a == b).all()),
                                lexicon={w: lexicon[w] for w in text.split()})
            cache[n] = segment
            (phase/"speech"/f"n{n:02d}.pcm").write_bytes(segment)
        eng = tts.generate(ENGINEERING_TEXT, sid=SID, speed=SPEED)
        eng_seg, _ = audio.kokoro_pcm(np.asarray(eng.samples, dtype=np.float32), eng.sample_rate)
        ctx_numbers = {n for f in p5.families() for c in f["context"].values() for n in c}
        slot = p5.slot_ms({n: ledger[texts[n]]["ms"] for n in ctx_numbers})
        # Speech-shaped noise: long-term spectrum pooled over every canonical segment's active region.
        pooled = np.concatenate([np.frombuffer(cache[n], dtype="<i2")[p5.GUARD:-p5.GUARD].astype(np.float64) for n in sorted(cache)])
        freqs, psd = welch(pooled, fs=16000, window="hann", nperseg=512)
        tokens_meta = {}
        for key in p5.noise_keys():
            rng = np.random.default_rng(p5.noise_seed(key))
            white = rng.standard_normal(p5.TOKEN_SAMPLES)
            spec = np.fft.rfft(white)
            shape = np.sqrt(np.interp(np.fft.rfftfreq(p5.TOKEN_SAMPLES, 1/16000), freqs, psd))
            y = np.fft.irfft(spec*shape, n=p5.TOKEN_SAMPLES)
            q = np.rint(y*TOKEN_RMS/np.sqrt(np.mean(y**2)))
            require(np.max(np.abs(q)) < 32767, "noise token clipped")
            blob = q.astype("<i2").tobytes()
            name = hashlib.sha256(key.encode()).hexdigest()[:16]+".pcm"
            (phase/"noise"/name).write_bytes(blob)
            tokens_meta[key] = dict(file=name, sha256=hashlib.sha256(blob).hexdigest(), seed=p5.noise_seed(key),
                                    rms=p5.rms(p5.pcm_samples(blob)))
        for key in list(tokens_meta)[:3]:      # regeneration check
            rng = np.random.default_rng(p5.noise_seed(key))
            y = np.fft.irfft(np.fft.rfft(rng.standard_normal(p5.TOKEN_SAMPLES))*np.sqrt(np.interp(
                np.fft.rfftfreq(p5.TOKEN_SAMPLES, 1/16000), freqs, psd)), n=p5.TOKEN_SAMPLES)
            q = np.rint(y*TOKEN_RMS/np.sqrt(np.mean(y**2))).astype("<i2").tobytes()
            require(hashlib.sha256(q).hexdigest() == tokens_meta[key]["sha256"], "noise token not reproducible")
        (phase/"noise/tokens.json").write_text(json.dumps(dict(
            spec_sha256=spec_sha, method="random-phase speech-shaped noise, Welch PSD 512 Hann over pooled active speech",
            ltas_db=[round(float(10*np.log10(v+1e-30)), 3) for v in psd], ltas_hz=[float(f) for f in freqs],
            token_samples=p5.TOKEN_SAMPLES, token_rms=TOKEN_RMS, tokens=tokens_meta), indent=1))
        tokens = load_tokens(phase, [r["noise_key"] for r in p5.calibration_inputs()])
        manifest = build(np, p5.calibration_inputs(), cache, tokens, slot, out, lambda r: None)
        engp = bytes(16000)+eng_seg+bytes(2*audio.TAIL)
        engineering = [dict(id="naf05a|engineering|1", file="engineering-1.wav", wav_sha256=wav(out/"engineering-1.wav", engp),
                            samples=len(engp)//2, text=ENGINEERING_TEXT)]
        (out/"manifest.json").write_text(json.dumps(dict(spec_sha256=spec_sha, stage="calibration", slot_ms=slot,
                                                         inputs=manifest, engineering=engineering), indent=1))
        (phase/"receipts/segments.json").write_text(json.dumps(dict(speed=SPEED, sid=SID, slot_ms=slot, segments=ledger),
                                                               indent=1, ensure_ascii=False), encoding="utf-8")
        secs = time.time()-t0
        p5.charge(phase/"ledger", "synthesis", secs, note=f"{len(texts)} Kokoro numbers, {len(tokens_meta)} noise tokens, {len(manifest)} calibration inputs")
        print(json.dumps(dict(numbers=len(texts), slot_ms=slot, tokens=len(tokens_meta), inputs=len(manifest), seconds=secs,
                              nondeterministic=sum(not v["deterministic"] for v in ledger.values()),
                              max_rebuild_diff=max(m["rebuild_max_diff"] for m in manifest),
                              manifest_sha256=hashlib.sha256((out/"manifest.json").read_bytes()).hexdigest())))
    elif mode == "counting":
        name = sys.argv[3]
        require(name in p5.RECOGNIZERS, "recognizer")
        cal = json.loads((phase/f"receipts/calibration-{name}.json").read_bytes())
        require(cal["status"] in ("fit", "fallback") and cal["primary_db"] is not None, "recognizer not calibrated")
        seg_meta = json.loads((phase/"receipts/segments.json").read_bytes())
        slot = seg_meta["slot_ms"]
        cache = {n: (phase/"speech"/f"n{n:02d}.pcm").read_bytes() for n in p5.numbers_needed()}
        for n, seg in cache.items():
            require(hashlib.sha256(seg).hexdigest() == seg_meta["segments"][p5.spell(n)]["sha256"], "speech segment changed")
        rows = p5.counting_inputs(cal["primary_db"])
        tokens = load_tokens(phase, {r["noise_key"] for r in rows})
        fams = {f["id"]: f for f in p5.families()}
        out = phase/f"inputs/counting-{name}"
        out.mkdir(parents=True)
        manifest = build(np, rows, cache, tokens, slot, out,
                         lambda r: None if r["arm"] == "N" else fams[r["family"]]["context"][r["arm"]])
        (out/"manifest.json").write_text(json.dumps(dict(spec_sha256=spec_sha, stage="counting", recognizer=name,
                                                         primary_db=cal["primary_db"], slot_ms=slot, inputs=manifest,
                                                         engineering=[]), indent=1))
        secs = time.time()-t0
        p5.charge(phase/"ledger", "synthesis", secs, note=f"{len(manifest)} counting inputs for {name} at {cal['primary_db']} dB")
        ach = [m["achieved_snr_db"] for m in manifest if m["achieved_snr_db"] is not None]
        print(json.dumps(dict(recognizer=name, primary_db=cal["primary_db"], inputs=len(manifest), seconds=secs,
                              achieved_snr_mean=sum(ach)/len(ach), achieved_snr_min=min(ach), achieved_snr_max=max(ach),
                              max_rebuild_diff=max(m["rebuild_max_diff"] for m in manifest),
                              manifest_sha256=hashlib.sha256((out/"manifest.json").read_bytes()).hexdigest())))
    else:
        raise SystemExit("mode")


if __name__ == "__main__":
    main()
