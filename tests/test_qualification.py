"""All audio arrays are artificial test signals. No engine or ASR is loaded."""
from array import array
from dataclasses import replace
from io import BytesIO
from itertools import product
import hashlib
import hmac
import os
import subprocess
import wave
import pytest
from numerical_asr_fidelity import audit, audio, control, design, resources, limits
from numerical_asr_fidelity.stream import replay, diagnostics, check_trace
from numerical_asr_fidelity.slot import parse
from numerical_asr_fidelity.analysis import contrast, interval, summarize, validity, evaluate

# Excluded anchor. Never use the primary candidate pools for draws or renderings.
F = design.Family(40,6,2,41)


def signal(i=1):
    return array("h",[0]*320+[501+i,-502-i]*640+[0]*320).tobytes()


def test_pools():
    result = audit.audit_pools()
    assert len(result["strata"])==32
    assert all(len(x["sizes"])==8 and min(x["sizes"].values())>0 for x in result["strata"].values())
    assert len(set(design.layout().values()))==32
    assert set(design.ANCHORS)==set(range(31,67))-{40,50,58,60}


def test_selection_fixture():
    options = (F,design.Family(40,7,2,42),design.Family(40,2,7,42))
    key = bytes(range(32))
    n = int(hmac.new(key,b"family|40|0",hashlib.sha256).hexdigest(),16)
    assert design.draw(options,key)==options[n%3]
    assert design.order_key(key,40,"LA","B")[0]==hmac.new(key,b"order|40|LA|B",hashlib.sha256).digest()
    with pytest.raises(ValueError):
        design.draw((F,F),key)


def test_arithmetic_errors():
    f = design.Family(29,6,2,28)
    plan = f.plan()
    audit.check_plan(f,plan,f.answers)
    for bad in (plan|{"MA":plan["MB"]},plan|{"LA":plan["LB"]},plan|{"N":plan["MA"]}):
        with pytest.raises(ValueError):
            audit.check_plan(f,bad,f.answers)
    with pytest.raises(ValueError):
        audit.check_plan(f,plan,f.answers|{"A":32})


def wav(data, rate=22050):
    buf = BytesIO()
    with wave.open(buf,"wb") as w:
        w.setparams((1,2,rate,0,"NONE",""))
        w.writeframes(data)
    return buf.getvalue()


def test_wave_checks():
    assert len(audio.read_native(wav(signal())))==1920
    for blob in (wav(signal())[:-1],wav(signal(),16000),wav(b"\xff\x7f"+signal()),wav(b"\x20\x10"*130+signal())):
        with pytest.raises(ValueError):
            audio.read_native(blob)
    for b in (bytes(6400),signal()[:2100],b"\x2a\x00"*2000,b"\x00\x80"+signal()):
        with pytest.raises(ValueError):
            audio.guard(b)
    assert audio.guard(signal()[640:-640])[0]==signal()
    with pytest.raises(ValueError):
        audio.answer(bytes(44802))


def test_pronunciations():
    audio.check_phones({"forty one":"f_ˈɔː_ɹ_ɾ_i w_ʌ_n","seventeen":"sɛvəntin",
                        "three":"θɹiː","minus":"maɪnəs","my answer is":"maɪ ænsɚ ɪz"})
    for word,ipa in (("forty one","fɔɹti"),("four",""),("forty one","four one"),("4","fɔɹ")):
        with pytest.raises(ValueError):
            audio.check_phones({word:ipa})


def test_composites():
    f = design.Family(29,6,2,28)
    plan = f.plan()
    target = "twenty eight"
    cache = {w:signal(i) for i,w in enumerate(sorted({t for row in plan.values() for t in row}|{target,"my answer is"}))}
    for phase in (0,80,160,240):
        clips = {k:audio.compose(v,phase,target,cache) for k,v in plan.items()}
        report = audio.verify_group(plan,phase,target,cache,clips)
        assert len(set(r["continuation"] for r in report.values()))==1
        ref = clips["MA"]
        assert ref.onset==(4960+phase)*16
        pcm = bytearray(ref.pcm)
        pcm[ref.onset*2+700] ^= 1
        for bad in (replace(ref,pcm=bytes(pcm)),replace(ref,end=ref.end-320),replace(ref,onset=ref.onset+1)):
            with pytest.raises(ValueError):
                audio.verify_group(plan,phase,target,cache,clips|{"MA":bad})
    with pytest.raises(ValueError):
        audio.compose(plan["MA"],0,target,cache|{"plus":bytes(15362)})
    with pytest.raises(ValueError):
        audio.verify_group(plan,phase,target,cache|{"plus":cache["minus"]},clips)


@pytest.mark.parametrize("text,expected",[
    ("forty-two",42),("FIFTY ONE!",51),("09","ambiguous_value"),("4 2","ambiguous_value"),
    ("one hundred","ambiguous_value"),("forty t","partial"),("forty-","partial"),("fort","partial"),
    ("32.9","ambiguous_value"),("93 or 42","ambiguous_value"),("four",4),("3",3),("zero",0),
    ("-1","ambiguous_value"),("45 7","ambiguous_value"),("","missing_value"),("42.!", "ambiguous_value"),
    ("forty 2","ambiguous_value"),("٢٣","ambiguous_value"),("42","complete"),
    ("my answer is 8","ambiguous_anchor"),("answer 45","ambiguous_anchor")])
def test_parser(text,expected):
    s = parse("six then nine MY ANSWER IS: "+text)
    assert (s.state if isinstance(expected,str) else s.value)==expected


def test_parser_anchoring():
    assert parse("seven plus nine").state=="ambiguous_anchor"
    assert parse("").state=="missing_stream"
    assert parse("my answer is forty").extensible
    assert parse("my answer is four").extensible
    assert not parse("my answer is forty two").extensible
    for n in range(100):
        assert parse(f"my answer is {n}").value==n


def test_control_isolation():
    items = {w[0] for w,_ in control.PAIRS}|{p.lower() for _,ps in control.PAIRS for p in ps}
    cache = {w:signal(i) for i,w in enumerate(sorted(items))}
    ipa = {w:"fixture"+str(i) for i,(ws,_) in enumerate(control.PAIRS) for w in ws}
    vocab = set("▁ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    clips = control.build(cache,ipa,vocab)
    assert len(clips)==8 and tuple(clips)==control.ORDER
    for i in range(4):
        a,b = clips[i,0],clips[i,1]
        assert a.pcm[a.onset*2:]==b.pcm[b.onset*2:] and a.pcm!=b.pcm
        assert a.onset//16==3040+80*i
    for bad in ((cache,ipa|{"night":"unmatched"},vocab),(cache,ipa,set()),(cache|{"extra":signal(66)},ipa,vocab)):
        with pytest.raises(ValueError):
            control.build(*bad)
    # Vocabulary examples use fictional spellings.
    assert control.representable("red",{"▁R","ED"})
    assert not control.representable("red",{"R","ED"})


def test_control_scoring(monkeypatch):
    pairs = [(("alpha","beta"),())]*4
    monkeypatch.setattr(control,"PAIRS",pairs)
    results = {(i,j):("alpha","Beta.")[j] if i<2 else "" for i,j in control.ORDER}
    assert control.score(results)["passed"]
    assert not control.score(results|{(2,0):"beta",(2,1):"alpha"})["passed"]
    with pytest.raises(ValueError):
        control.score({})


def test_replay():
    instances = []
    class Stub:
        def __init__(self):
            self.received = []
            self.updates = {2:"four",4:"forty",6:"forty one",8:"41",14:"forty two"}
            instances.append(self)
        def accept(self,data,rate):
            assert rate==16000 and len(data)==640
            self.received.append(data)
        def ready(self):
            return len(self.received) in self.updates
        def step(self):
            return "my answer is "+self.updates.pop(len(self.received))
    pcm = b"".join(bytes([i])*640 for i in range(74))
    p,q = replay(pcm,Stub),replay(pcm,Stub)
    assert len(instances)==2 and b"".join(instances[0].received)==pcm
    assert [k.text for k in p]==[k.text for k in q]
    info = diagnostics(p,3*320,10*320,41,(39,42))
    assert info["commit"]==8*320 and info["withdrawal"]==14*320
    assert info["stable"]==14*320 and info["faithful_stable"] is None
    assert info["first"]["any"]==(0,640) and info["first"]["faithful"]==(1280,1920)
    assert info["horizons"][640][0].value==42
    # The transcript prefix cannot depend on the last 54 packets.
    assert [s.text for s in p[:20]]==[s.text for s in replay(pcm[:20*640],Stub)]
    for bad in (p[:-1],p[:1]+p[2:], [replace(p[0],text="future")]+p[1:],p[::-1]):
        with pytest.raises(ValueError):
            check_trace(bad,74*320)
    with pytest.raises(ValueError):
        replay(pcm[:-1],Stub)


def test_late_revision():
    class Late:
        n = 0
        def accept(self,data,rate):
            self.n += 1
        def ready(self):
            return self.n in (1,60)
        def step(self):
            self.n += 1
            return "my answer is "+("42" if self.n==2 else "41")
    r = diagnostics(replay(bytes(74*640),Late),960,3200,41,(42,44))
    assert r["horizons"][640][1] and r["horizons"][640][0].value==42
    assert r["horizons"][1280][0].value==41 and r["commit"] is None


def row(symbols):
    vals = F.answers|{"?":"?","-":""}
    return contrast(F,{k:(parse("my answer is "+str(vals[v])),False)
                       for k,v in zip(design.ARMS,symbols+"W",strict=True)})


def test_exhaustive_bounds():
    for pattern in product("ABW?",repeat=4):
        observed = row("".join(pattern))
        completions = []
        for arms in product(*["ABW" if c=="?" else c for c in pattern]):
            # Independent four-cell expression.
            score = [dict(A=1,B=-1,W=0)[k] for k in arms]
            completions.append((score[0]-score[1]-score[2]+score[3])/2)
        assert observed.narrow==(min(completions),max(completions))
        assert observed.d==(observed.a+observed.b)/2
    assert row("A-WW").d==.5 and row("A-WW").wide==(0,1)
    assert row("WWBA").d==1 and row("WWBA").math==0
    assert row("ABBA").d==2
    assert row("ABAB").d==0


def test_decisions():
    assert validity(77,26,dict.fromkeys(design.ARMS[:4],29))
    assert not validity(76,26,dict.fromkeys(design.ARMS[:4],29))
    assert not validity(77,25,dict.fromkeys(design.ARMS[:4],29))
    assert not validity(77,26,dict.fromkeys(design.ARMS[:4],30)|{"LA":28})
    def decide(k,which="ABWW",valid=True):
        return summarize({i:row(which if i<k else "WWWW") for i in range(32)},valid)["decision"]
    assert decide(0)==decide(4)==decide(9)=="inconclusive"
    assert decide(10)=="replication_candidate"
    assert decide(32,"WWBA")==decide(32,"AWWW")=="inconclusive"
    assert decide(32,"BAWW")=="against_magnitude"
    assert decide(32,valid=False)=="invalid"
    assert interval([0]*32,[0]*32,1)==pytest.approx((-.217762,.217762),abs=.00001)
    assert interval([-2]*32,[2]*32)==(-2,2)
    with pytest.raises(ValueError):
        evaluate({},{"x":None},method="timing",control_passed=True,construction_verified=True)


def test_quota(tmp_path):
    used = limits.Usage()
    for k,n,ms in (("control",24,8000),("research",1600,7880)):
        for _ in range(n):
            used = used.charge(kind=k,samples=ms*16)
        with pytest.raises(ValueError,match="stream cap"):
            used.charge(kind=k,samples=320)
    assert used.samples==(24*8000+1600*7880)*16
    assert (used.control_samples,used.research_samples)==(24*8000*16,1600*7880*16)
    for kw in (dict(wall=14401),dict(disk=3000000001),dict(kind="control",samples=128320),
               dict(kind="research",samples=126400),dict(disk=-1)):
        with pytest.raises(ValueError):
            limits.Usage().charge(**kw)
    limits.reserve(tmp_path,wall=14200)
    with pytest.raises(ValueError):
        limits.reserve(tmp_path,wall=201)
    out = limits.Output(tmp_path,16384)
    out.write("artifact",b"abc")
    for name,body in (("artifact",b"abc"),("../outside",b"x"),("big",bytes(16000))):
        with pytest.raises(ValueError):
            out.write(name,body)


@pytest.mark.skipif(os.name!="nt",reason="Windows Job Objects only")
def test_windows_supervision():
    name = "numerical_asr_fidelity.preflight"
    with pytest.raises(subprocess.TimeoutExpired):
        limits.supervise(name,1,128000000,("--worker","--sleep-fixture"))
    info = limits.supervise(name,10,128000000,("--worker","--memory-fixture"))
    assert info["cap"]==128000000 and info["sampled_peak_working_set"]>0


def test_model_hash(tmp_path):
    text = b"fixture\n"
    (tmp_path/"tokens.txt").write_bytes(text)
    meta = {"model":{"tokens.txt":{"size":8,"digest":hashlib.sha1(b"blob 8\0"+text).hexdigest()}}}
    assert resources.check_model(tmp_path,meta)["tokens.txt"]==hashlib.sha256(text).hexdigest()
    (tmp_path/"tokens.txt").write_bytes(b"changed\n")
    with pytest.raises(ValueError):
        resources.check_model(tmp_path,meta)
