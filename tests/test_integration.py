"""Disjoint synthetic engineering records only, without a native decoder."""
from dataclasses import replace
from array import array
import json
import pytest
from numerical_asr_fidelity import analysis, audio, design, pipeline, resources, stream
from numerical_asr_fidelity.preflight import Dummy


def test_one_excluded_anchor():
    traces = {"twenty nine":"twɛnti naɪn","six":"sɪks","two":"tu","plus":"plʌs","minus":"maɪnəs",
              "then":"ðɛn","my answer is":"maɪ ænsɚ ɪz","twenty eight":"twɛnti eɪt",
              "thirty three":"θɝti θɹi","twenty five":"twɛnti faɪv"}
    cache = {k:array("h",[0]*320+[550+i,-550-i]*640+[0]*320).tobytes() for i,k in enumerate(traces)}
    f = design.Family(29,6,2,28)
    assert f.x not in design.ANCHORS
    clips,records = audio.build_family(f,160,cache,traces)
    assert len(clips)==15 and len(records)==3
    with pytest.raises(ValueError):
        audio.build_family(f,0,cache,traces|{"twenty eight":"twɛnti naɪn"})


def test_linear_percentiles():
    assert analysis.bootstrap_summary([0]*20000)=={"ci":[0.,0.],"zero":1.}
    assert analysis.bootstrap_summary(list(reversed(range(20000))))["ci"]==pytest.approx([499.975,19499.025])
    with pytest.raises(ValueError):
        analysis.bootstrap_summary([1])


def test_packet_receipt(tmp_path):
    clip = audio.Clip(bytes(640*80),320,16*320)
    log,info = pipeline.observe(clip,Dummy,tmp_path,tmp_path/"fixture","control")
    assert len(log)==80 and len(info["times"])==80
    assert len((tmp_path/"fixture"/"packets.jsonl").read_text().splitlines())==80
    assert json.loads((tmp_path/"charge-0000.json").read_text())["samples"]==80*320
    with pytest.raises(ValueError):
        pipeline.observe(replace(clip,end=320),Dummy,tmp_path,tmp_path/"bad","control")
    with pytest.raises(ValueError):
        pipeline.panel({},Dummy,tmp_path,tmp_path)


def test_adapter_creates_fresh_state():
    class Engine:
        def create_stream(self):
            return object()
    engine = Engine()
    assert stream.Online(engine).state is not stream.Online(engine).state
    assert stream.SETTINGS["num_threads"]==2 and stream.SETTINGS["provider"]=="cpu"
    assert not stream.SETTINGS["enable_endpoint_detection"]


def test_ledger_join_without_decoding():
    # Fabricated cohort with excluded or out-of-range anchors and tiny packet ledgers.
    # Any n works; 40 families, 8 with A/B diagnostics. No audio or recognition.
    xs = [*range(4,31),40,50,58,60,67,68,69,70,71,72,73,74,75][:40]
    planned = {f"naf02|fixture-{x}|d0":design.Planned(f"naf02|fixture-{x}|d0",f"fixture-{x}",
                                                      design.Family(x,3,1,x+5),0,i<8)
               for i,x in enumerate(xs)}
    assert not set(design.ANCHORS)&set(xs)
    def constant(text):
        return [stream.Packet(n*320,(text,) if n==2 else (),text if n>=2 else "",
                              0,0,n*20000000) for n in range(1,68)]
    rows = {design.stream_id(fid,k,r):(320,960,constant(str(p.family.answers[r])))
            for fid,p in planned.items() for k in design.ARMS for r in p.responses}
    assert len(rows)==40*5+8*2*5
    def process():
        return analysis.evaluate(planned,rows,method="timing",construction_verified=True,control_passed=True)
    r = process()
    assert (r["faithful"],r["faithful_w"],r["n_n"])==(56,40,56) and sum(r["table"].values())==3*280
    assert r["resolved"]==dict.fromkeys(design.ARMS[:4],40)
    first = next(iter(planned))
    assert r["details"][design.stream_id(first,"N","W")]["expected"] is None
    assert r["summary"]["decision"]=="inconclusive" and r["summary"]["n"]==40
    assert r["summary"]["secondary"]["groups"]==40
    key = design.stream_id(first,"MB","W")
    extra = rows[key][2][2]
    rows[key][2][2] = replace(extra,updates=(extra.text,))  # one extra decoder step
    with pytest.raises(ValueError,match="timing"):
        process()
    with pytest.raises(ValueError,match="duplicate or missing"):
        analysis.evaluate(planned,dict(list(rows.items())[1:]),method="timing",
                          construction_verified=True,control_passed=True)


def test_control_worker_rejects_mutation(tmp_path):
    from numerical_asr_fidelity.control import ORDER
    clips = {}
    for i,j in ORDER:
        start = (3040+i*80)*16
        end = start+320
        clips[i,j] = audio.Clip(bytes(2*(end+20480)),start,end)
    c = clips[0,1]
    clips[0,1] = replace(c,pcm=c.pcm[:-1]+b"x")
    with pytest.raises(ValueError,match="control timing"):
        pipeline.panel(clips,Dummy,tmp_path,tmp_path)
    assert not list(tmp_path.iterdir())


def test_partial_stream_cannot_commit_from_polling():
    class OneStep:
        pending = False
        delivered = False
        def accept(self,data,rate):
            self.pending = not self.delivered
        def ready(self):
            return self.pending
        def step(self):
            self.delivered = True
            self.pending = False
            return "my answer is 27"
    d = stream.diagnostics(stream.replay(bytes(74*640),OneStep),640,3200,27,(24,29))
    assert d["commit"] is None
    assert d["pre_onset"]["faithful"] and d["horizons"][640][1]


def test_supplied_vocabulary_does_not_fix_unsupported_forms():
    from numerical_asr_fidelity.slot import parse
    assert parse("twenty seven my answer is 16, seven").value is None
    assert parse("answer twenty seven my answer is 16").state=="ambiguous_anchor"


def test_dependency_guard(tmp_path):
    with pytest.raises(ValueError,match="package versions"):
        resources.initialize({"packages":{"absent-naf-engineering-fixture":{"version":"1"}}},tmp_path)
    with pytest.raises(ValueError):
        resources.synthesis_receipt(tmp_path/"fake",tmp_path/"lib",tmp_path)
    args = resources.synthesis_args(tmp_path/"exe","six",True)
    assert "--ipa=3" in args and "-q" in args and "en-us" in args
    with pytest.raises(ValueError):
        resources.synthesis_args(tmp_path/"exe","-v other")
