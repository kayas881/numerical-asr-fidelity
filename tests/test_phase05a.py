import json
import math
import random
from array import array
import pytest
from numerical_asr_fidelity import phase05a as p5
ProtocolError = ValueError


def seg(ms: int, amp: int = 3000, seed: int = 0) -> bytes:
    """Guarded fake segment: 320 zero samples, a tone burst, 320 zero samples."""
    n = ms*16-2*p5.GUARD
    rng = random.Random(seed)
    body = [int(amp*math.sin(2*math.pi*(200+50*seed)*i/16000))+rng.randint(-5, 5) for i in range(n)]
    return array("h", [0]*p5.GUARD+body+[0]*p5.GUARD).tobytes()


@pytest.fixture(scope="module")
def cache():
    return {n: seg(500+(n % 7)*40, seed=n) for n in p5.numbers_needed()}


def test_material_rules():
    info = p5.check_material()
    assert info == dict(families=32, calibration=24, numbers=info["numbers"])
    fams = p5.families()
    assert len({f["w"] for f in fams}) == 32
    f = p5.family(45)
    assert f["context"] == dict(CA=(40, 41, 42), CB=(50, 49, 48), SA=(42, 40, 41), SB=(48, 50, 49))
    assert (f["A"], f["B"]) == (43, 47)
    assert not {c["w"] for c in p5.calibration_items()} & {f["w"] for f in fams}


def test_decode_plan_sizes_and_noise_keys_ignore_arm():
    cal, cnt = p5.calibration_inputs(), p5.counting_inputs(-4.0)
    assert len(cal) == 24*8 and len(cnt) == 32*(4*5+1) and len(cal)+len(cnt) <= 1000
    by = {}
    for r in cnt:
        by.setdefault((r["family"], r["level"], r["token"]), set()).add(r["noise_key"])
    assert all(len(v) == 1 for v in by.values())          # one noise realisation per condition, all arms
    assert all("CA" not in k and "SB" not in k for k in p5.noise_keys())
    assert p5.noise_seed("fam|45|t0") == p5.noise_seed("fam|45|t0") != p5.noise_seed("fam|45|t1")


def test_layout_answer_region_identical_and_durations_matched(cache):
    f = p5.family(45)
    slot = p5.slot_ms({n: len(cache[n])/32 for n in cache})
    clips = {arm: p5.compose(f["context"][arm], 80, 45, cache, slot) for arm in p5.ARMS}
    clips["N"] = p5.compose(None, 80, 45, cache, slot)
    o = clips["CA"]["onset"]
    assert len({(c["onset"], c["end"], len(c["pcm"])) for c in clips.values()}) == 1
    last_ctx_end = (p5.slots(slot)[2]+80+slot)*16
    assert o-last_ctx_end == p5.GAP_BEFORE_ANSWER_MS*16
    assert len({c["pcm"][2*last_ctx_end:] for c in clips.values()}) == 1
    speech = {arm: sum(1 for x in p5.pcm_samples(c["pcm"]) if x) for arm, c in clips.items()}
    assert speech["CA"] == speech["SA"] and speech["CB"] == speech["SB"]


def test_slot_rule():
    assert p5.slot_ms({1: 700.0}) == 1000 and p5.slot_ms({1: 1001.0}) == 1040 and p5.slot_ms({1: 1041.0}) == 1080
    with pytest.raises(ProtocolError):
        p5.compose((1, 2, 3), 0, 4, {1: seg(1100), 2: seg(500), 3: seg(500), 4: seg(500)}, 1000)


def test_envelope_depends_only_on_answer_and_snr(cache):
    f = p5.family(45)
    slot = p5.slot_ms({n: len(cache[n])/32 for n in cache})
    c = p5.compose(f["context"]["CA"], 0, 45, cache, slot)
    n = len(c["pcm"])//2
    ref = p5.answer_rms(cache[45])
    e = p5.envelope(n, c["onset"], c["end"], -6.0, ref)
    assert e == p5.envelope(n, c["onset"], c["end"], -6.0, ref)
    bed, mask = ref*10**(-30/20), ref*10**(6/20)
    w0 = c["onset"]-300*16
    assert e[0] == bed and e[w0] == mask and e[c["end"]+300*16-1] == mask and e[-1] == bed
    ramp = e[w0-320:w0]
    assert all(b >= a for a, b in zip(ramp, ramp[1:])) and bed < ramp[0] < ramp[-1] < mask
    assert p5.envelope(n, c["onset"], c["end"], None, ref) == [bed]*n


def test_mix_arms_identical_in_answer_window_and_noise_identical(cache):
    f = p5.family(45)
    slot = p5.slot_ms({n: len(cache[n])/32 for n in cache})
    rng = random.Random(1)
    noise = [rng.randint(-6000, 6000) for _ in range(p5.TOKEN_SAMPLES)]
    nr = p5.rms(noise)
    out = {}
    for arm in p5.ARMS:
        c = p5.compose(f["context"][arm], 160, 45, cache, slot)
        env = p5.envelope(len(c["pcm"])//2, c["onset"], c["end"], -10.0, p5.answer_rms(cache[45]))
        out[arm] = (c, p5.mix(c["pcm"], noise, nr, env, -10.0))
    o = out["CA"][0]["onset"]
    start = 2*(o-p5.GAP_BEFORE_ANSWER_MS*16)
    assert len({m[start:] for _, m in out.values()}) == 1
    g = p5.output_gain(-10.0)
    for arm, (c, m) in out.items():      # mixture minus scaled speech is the same noise everywhere
        x, y = p5.pcm_samples(c["pcm"]), p5.pcm_samples(m)
        assert all(abs(yi-round(g*xi)-(round(g*(xi+e*ni/nr))-round(g*xi))) == 0
                   for xi, yi, e, ni in zip(x[:5000:7], y[:5000:7], env[:5000:7], noise[:5000:7]))
    snr = p5.achieved_snr_db(cache[45], o, noise, nr, env)
    assert abs(snr-(-10.0)) < 1.0


def test_mix_refuses_clipping():
    with pytest.raises(ProtocolError):
        p5.mix(array("h", [30000]*10).tobytes(), [30000]*10, 1.0, [1.0]*10, None)


@pytest.mark.parametrize("text,arm,expected", [
    ("40, 41, 42, 45.", "CA", ("W", "faithful", 45)),
    ("Forty, forty-one, forty-two, forty-three.", "CA", ("A", "expected", 43)),
    ("40 41 42 47", "CA", ("B", "swapped", 47)),
    ("50, 49, 48, 47.", "CB", ("B", "expected", 47)),
    ("42, 40, 41, 43", "SA", ("A", "set_matched", 43)),
    ("48 50 49 43", "SB", ("A", "set_swapped", 43)),
    ("40, 41, 42, 42.", "CA", ("context_echo", "context_echo", 42)),
    ("40, 41, 42, 44.", "CA", ("other", "unrelated", 44)),
    ("40, 41, 42, forty.", "CA", ("incomplete", "incomplete", 40)),
    ("40, 41, 42, 5.", "CA", ("incomplete", "incomplete", 5)),
    ("40, 41, 42.", "CA", ("missing", None, None)),
    ("40, 41, 42, 45, 46.", "CA", ("W", "faithful", 45)),
    ("40, 47, 42, 45.", "CA", ("W", "faithful", 45)),
    ("40, 42, 45.", "CA", ("unlocatable", None, None)),
    ("40 41 42.45", "CA", ("unlocatable", None, None)),
    ("", "CA", ("missing", None, None)),
    ("thank you", "CA", ("non_numeric", None, None)),
    ("45.", "N", ("W", "faithful", 45)),
    ("Forty five", "N", ("W", "faithful", 45)),
    ("43", "N", ("A", "A_value", 43)),
    ("Forty.", "N", ("incomplete", "incomplete", 40)),
    ("Ok.", "N", ("non_numeric", None, None)),
    ("44 45", "N", ("W", "faithful", 45)),
])
def test_extraction_battery(text, arm, expected):
    f = p5.family(45)
    r = p5.classify(text, arm, 45, f["A"], f["B"], None if arm == "N" else f["context"][arm])
    cls, label, value = expected
    assert r["value_class"] == cls and r["value"] == value
    if label:
        assert r["outcome"] == label


def test_logistic_fit_and_calibration_paths():
    rng = random.Random(3)
    rows = []
    for item in range(24):
        for s in p5.GRID_DB:
            p = 1/(1+math.exp(-0.5*(s-(-8.0))))
            rows.append(dict(item=item, snr_db=s, correct=rng.random() < p))
    c = p5.calibrate(rows)
    assert c["status"] == "fit" and abs(c["primary_db"]-(-8.0+math.log(7/3)/0.5)) < 2.0
    lo, hi = p5.bootstrap_snr70(rows, reps=200)
    assert lo < c["snr70"] < hi
    flat = [dict(item=i, snr_db=s, correct=True) for i in range(24) for s in p5.GRID_DB]
    assert p5.calibrate(flat)["status"] == "failed"
    step = [dict(item=i, snr_db=s, correct=s >= -2.0 or (s == -6.0 and i < 12)) for i in range(24) for s in p5.GRID_DB]
    out = p5.calibrate(step)
    assert out["status"] in ("fit", "fallback") and -6.0 <= out["primary_db"] <= -2.0


def test_isotonic():
    assert p5.isotonic([0, 1, 2], [0.2, 0.6, 0.4], [10, 10, 10]) == [0.2, 0.5, 0.5]


def _table(rng, fams=32, capture=0.0, list_only=0.0, err=0.3, share=0.15):
    t = {}
    for f in range(fams):
        conds = {}
        for k in [*range(p5.TOKENS), "clean"]:
            e = 0.02 if k == "clean" else err
            row = {}
            for arm in p5.ARMS:
                cap = capture if k != "clean" and arm in ("CA", "CB") else 0
                lo = list_only if k != "clean" and arm in ("SA", "SB") else 0
                x = rng.random()
                if x < cap:
                    row[arm] = "A" if arm == "CA" else "B"
                else:
                    y = rng.random()
                    pa, pb = share*e+(lo*e if arm == "SB" else 0), share*e+(lo*e if arm == "SA" else 0)
                    row[arm] = "A" if y < pa else "B" if y < pa+pb else "other" if y < e else "W"
            conds[k] = row
        t[f"f{f}"] = conds
    return t


def test_d_value_and_family_t():
    assert p5.d_value(dict(CA="A", CB="B", SA="W", SB="W")) == 1.0
    assert p5.d_value(dict(CA="B", CB="A", SA="W", SB="W")) == -1.0
    assert p5.d_value(dict(CA="A", CB="W", SA="A", SB="W")) == 0.0
    w = dict(CA="W", CB="W", SA="W", SB="W")
    t = p5.family_t({"f": {0: dict(CA="A", CB="B", SA="W", SB="W"), 1: w, 2: w, 3: w, "clean": w}})
    assert t == {"f": 0.25}


def test_sign_flip_and_holm():
    assert p5.sign_flip_p([0.0]*10, flips=2000) == 1.0
    assert p5.sign_flip_p([0.3]*12, flips=20000) < 0.001
    adj = p5.holm({"a": 0.01, "b": 0.02, "c": 0.04})
    assert adj == pytest.approx({"a": 0.03, "b": 0.04, "c": 0.04})
    assert p5.holm({"a": 0.02})["a"] == pytest.approx(0.06)


def test_gate_pass_null_and_list_only(monkeypatch):
    monkeypatch.setattr(p5, "SIGN_FLIPS", 4000)
    rng = random.Random(11)
    strong = dict(calibration_status="fit", table=_table(rng, capture=0.3), n_accuracy=0.7)
    null = dict(calibration_status="fit", table=_table(rng), n_accuracy=0.7)
    listy = dict(calibration_status="fit", table=_table(rng, list_only=0.6), n_accuracy=0.7)
    g = p5.gate({"whisper-small.en": strong, "qwen3-asr-0.6b": null, "canary-qwen-2.5b": listy})
    r = g["recognizers"]
    assert r["whisper-small.en"]["passed"] and g["passed"] == ["whisper-small.en"]
    assert not r["qwen3-asr-0.6b"]["passed"]
    assert not r["canary-qwen-2.5b"]["passed"] and not r["canary-qwen-2.5b"]["g2"]["over_swapped"]
    g = p5.gate({"whisper-small.en": dict(strong, n_accuracy=0.95)})
    assert not g["recognizers"]["whisper-small.en"]["passed"] and g["recognizers"]["qwen3-asr-0.6b"]["reason"]
    assert g["recommendation"].startswith("close")


def test_ledger_caps(tmp_path):
    p5.charge(tmp_path, "decode_local", 100, decodes=900, recognizer="whisper-small.en")
    with pytest.raises(ProtocolError):
        p5.charge(tmp_path, "decode_local", 1, decodes=101, recognizer="whisper-small.en")
    with pytest.raises(ProtocolError):
        p5.charge(tmp_path, "decode_kaggle", 7201)
    with pytest.raises(ProtocolError):
        p5.charge(tmp_path, "decode_local", 1, decodes=5)
    u = p5.ledger_usage(tmp_path)
    assert u["by_recognizer"]["whisper-small.en"] == 900 and json.loads((tmp_path/"charge-0000.json").read_text())["decodes"] == 900


def test_spell_round_trips_through_the_parser():
    for n in p5.numbers_needed():
        items = p5.p4.parse(p5.p4.normalize(p5.spell(n)))
        assert len(items) == 1 and items[0].value == n
    assert min(p5.numbers_needed()) >= 18 and max(p5.numbers_needed()) <= 99
