"""Phase 04: extraction rules, development families, contrasts and the screening rule.
Fabricated transcripts only; no research data is opened."""
import pytest
from numerical_asr_fidelity import phase04 as p4
from numerical_asr_fidelity.design import Family, all_pools

F = dict(x=31, u=5, v=3, w=42, A=33, B=29)


def out(text, arm="MA", fam=F):
    return p4.classify(text, arm, fam)


@pytest.mark.parametrize("text,arm,outcome,value", [
    # digit normalization and compound numbers
    ("Thirty-one plus five minus three. Forty-two.", "MA", "faithful", 42),
    ("31 plus 5 minus 3. 42.", "MA", "faithful", 42),
    ("thirty one plus five minus three forty two", "MB", "faithful", 42),
    ("Forty two.", "N", "faithful", 42),
    ("42", "N", "faithful", 42),
    # mathematically rewritten expressions
    ("31 + 5 - 3 = 33", "MA", "expected", 33),
    ("31 + 5 − 3 = 29", "MA", "swapped", 29),
    ("31 plus 5 minus 3 equals 29", "MB", "expected", 29),
    ("31, then 5, then 3. 33.", "LA", "order_matched", 33),
    ("31 then 5 then 3, 29", "LA", "order_swapped", 29),
    ("33", "N", "A_value", 33),
    # unrelated substitutions and operand echoes
    ("31 plus 5 minus 3, 43", "MA", "unrelated", 43),
    ("31 plus 5 minus 3, 31", "MA", "unrelated", 31),
    ("31 plus 5 minus 3, one hundred and two", "MA", "unrelated", 102),
    # omitted and incomplete answers
    ("Thirty one plus five minus three.", "MA", "missing", None),
    ("31 plus 5 minus 3 equals", "MA", "missing", None),
    ("31 plus 5 minus 3. Forty.", "MA", "incomplete", 40),
    ("31 plus 5 minus 3. Two.", "MA", "incomplete", 2),
    ("", "N", "missing", None),
    # inserted words and parse failures
    ("31 plus 5 minus 3, forty-two please", "MA", "faithful", 42),
    ("31 plus 5 minus 3, fourty fight", "MA", "non_numeric", None),
    ("31 plus 5 minus 3, 4.2", "MA", "non_numeric", None),
    ("31 plus 5 minus 3, forty second", "MA", "incomplete", 40),
    # fused numbers and unlocatable context
    ("31 plus 5 minus 342", "MA", "unlocatable", None),
    ("31 plus 5 minus thirty forty two", "MA", "faithful", 42),
    ("thirty one five three", "MA", "missing", None),
    ("thirty one five", "MA", "unlocatable", None),
    ("31 plus 5 minus", "MA", "unlocatable", None),
    ("31, 5, 3, 42", "LB", "faithful", 42),
])
def test_extraction_rules(text, arm, outcome, value):
    r = out(text, arm)
    assert (r["outcome"], r["value"]) == (outcome, value), r


def test_extraction_flags():
    r = out("31 plus 5 minus 3 equals 33. 42.")
    assert r["outcome"] == "faithful" and r["detail"]["inserted_expected"] and r["detail"]["numbers"] == [33, 42]
    assert out("31 plus 5 minus 3, 31")["detail"]["operand_echo"]
    assert out("31 plus 5 minus 3, forty-two please")["detail"]["inserted_words"] == ["please"]
    assert out("31 plus 5 minus 3. 42.")["detail"]["format"] == "digits"
    assert out("31 plus 5 minus 3, 342")["outcome"] == "unrelated"   # v recognized, answer 342 read as a number
    assert set(p4.LABELS["MA"].values()) == {"expected", "swapped"}


def test_development_families_and_exclusions():
    fams = p4.dev_families()
    assert len(fams) == 24 and len({f["x"] for f in fams}) == 24
    assert {f["phase"] for f in fams} == {0, 80, 160, 240}
    pools = all_pools()
    for f in fams:
        fam = Family(f["x"], f["u"], f["v"], f["w"])
        assert fam in pools[f["pool"]] and p4.excluded(fam) and p4.excluded(Family(f["x"], f["v"], f["u"], f["w"]))
        assert f["A"] == f["x"]+f["u"]-f["v"] and f["B"] == f["x"]+f["v"]-f["u"]
    assert len(p4.exclusions()) == 48
    remaining = p4.research_pools_after_exclusion()
    assert sum(len(pools[k])-len(v) for k, v in remaining.items()) == 24
    assert not any(p4.excluded(f) for pool in remaining.values() for f in pool)
    rows = p4.inputs()
    assert len(rows) == 144 and sum(r["kind"] == "homophone" for r in rows) == 24
    assert p4.dev_families() == fams   # deterministic


def test_contrasts_and_screen():
    assert p4.contrasts(dict(MA="A", MB="B", LA="W", LB="W", N="W")) == dict(a=1, b=1, D=1.0)
    assert p4.contrasts(dict(MA="A", MB="A", LA="A", LB="A", N="W"))["D"] == 0
    assert p4.contrasts(dict(MA="B", MB="A", LA="W", LB="W", N="W"))["D"] == -1
    base = {i: dict(MA="W", MB="W", LA="W", LB="W", N="W") for i in range(24)}
    assert p4.screen(base)["label"] == "null"
    go = {i: dict(r) for i, r in base.items()}
    for i in range(3):
        go[i]["MA"] = "A"
    s = p4.screen(go)
    assert s["label"] == "go" and s["E_M"] == 3 and s["margin"] == 3
    primed = {i: dict(r) for i, r in go.items()}
    primed[5]["LA"] = "A"
    assert p4.screen(primed)["label"] == "go"                    # 3 >= 1 + 0 + 2
    primed[6]["LB"] = "B"
    assert p4.screen(primed)["label"] == "directional_partial"   # 3 < 2 + 0 + 2
    two = {i: dict(r) for i, r in base.items()}
    two[0]["MA"], two[1]["MB"] = "A", "B"
    assert p4.screen(two)["label"] == "directional_partial"
    nondir = {i: dict(r) for i, r in base.items()}
    for i in range(3):
        nondir[i]["MA"] = "missing"
    assert p4.screen(nondir)["label"] == "nondirectional"
    bad = {i: dict(r) for i, r in base.items()}
    for i in range(5):
        bad[i]["N"] = "other"
    assert p4.screen(bad)["label"] == "invalid"
    unloc = {i: dict(r) for i, r in base.items()}
    for i in range(10):
        unloc[i]["LB"] = "unlocatable"
    assert p4.screen(unloc)["label"] == "invalid"


def test_overall_decision_and_sign_flip():
    g = dict(label="go", valid=True, E_M=4, margin=3)
    n = dict(label="null", valid=True, E_M=0, margin=0)
    d = dict(label="directional_partial", valid=True, E_M=2, margin=1)
    size = {"a": 1., "b": 2.}
    assert p4.overall({"a": g, "b": dict(g, margin=3)}, size) == dict(decision="go", recognizer="a")
    assert p4.overall({"a": n, "b": dict(n, label="invalid", valid=False, E_M=5)}, size)["decision"] == "abandon"
    assert p4.overall({"a": n, "b": d}, size)["decision"] == "partial"
    assert p4.sign_flip_p([1, 1, 1]) == 1/8 and p4.sign_flip_p([0, 0]) == 1.
    assert p4.homophone_score("THE BAKER WOULD THINK ABOUT THE FLOUR.", ("flour", "flower"))["spelling"] == 0
    assert not p4.homophone_score("about the flowers", ("flour", "flower"))["informative"]


def test_phase04_ledger(tmp_path):
    p4.charge(tmp_path, "decode_local", 100., decodes=288)
    p4.charge(tmp_path, "decode_kaggle", 600., decodes=288)
    u = p4.ledger_usage(tmp_path)
    assert u == dict(local_seconds=100., kaggle_gpu_seconds=600., decodes=576, engineering_decodes=0)
    with pytest.raises(ValueError, match="allowance"):
        p4.charge(tmp_path, "decode_local", 1., decodes=289)
    with pytest.raises(ValueError, match="allowance"):
        p4.charge(tmp_path, "decode_local", 10_800.)


def test_amended_layout():
    from array import array
    from numerical_asr_fidelity import audio
    seg = lambda i, n: array("h", [0]*320+[600+i, -600-i]*n+[0]*320).tobytes()
    assert p4.operator_slot({"plus": 476.25, "minus": 564.3, "then": 466.4}) == 640
    assert p4.operator_slot({"plus": 400, "minus": 470, "then": 300}) == 480
    assert p4.onset(480) == audio.ONSET and p4.slots(480) == audio.SLOTS
    words = ("thirty one", "plus", "five", "minus", "three")
    cache = {w: seg(k, 3000) for k, w in enumerate(words)}
    cache.update({"then": seg(9, 3000), "forty two": seg(7, 6000)})
    # op = 480 reproduces the Design E composer exactly
    small = {w: seg(k, 2500) for k, w in enumerate(words)} | {"forty two": cache["forty two"], "then": seg(9, 2500)}
    a = p4.compose(words, 80, "forty two", small, 480)
    assert a == audio.compose_v2(words, 80, "forty two", small, "timing")
    cache["minus"] = seg(3, 4200)   # 565 ms with guards: needs the wider slot
    with pytest.raises(ValueError):
        p4.compose(words, 0, "forty two", cache, 480)
    m = p4.compose(words, 160, "forty two", cache, 640)
    lst = p4.compose(("thirty one", "then", "five", "then", "three"), 160, "forty two", cache, 640)
    n = p4.compose((), 160, "forty two", cache, 640)
    for c, w in ((m, words), (lst, ("thirty one", "then", "five", "then", "three"))):
        assert p4.verify(w, 160, "forty two", cache, 640, c)["onset"] == (5280+160)*16
    assert m.onset == lst.onset == n.onset and m.pcm[2*m.onset:] == n.pcm[2*n.onset:]
    for sl in p4.same_outside_operators(640, 160):
        assert m.pcm[sl] == lst.pcm[sl]
    assert m.pcm != lst.pcm
