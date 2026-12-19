"""Protocol v2 (Phase 03B). Fabricated keys, fixtures and packets only; no seed, engine or ASR."""
from array import array
from collections import Counter
from itertools import product
from math import exp, fsum, log
import json
import random
from pathlib import Path
import pytest
from numerical_asr_fidelity import analysis, answerslot, audio, design, pipeline
from numerical_asr_fidelity.slot import keyword, parse, timing
from numerical_asr_fidelity.stream import Packet

KEY = bytes(range(32))           # fabricated; never the research seed
OTHER = bytes(range(1,33))


def test_orientation_free_pools():
    pools = design.all_pools()
    assert len(pools)==128 and min(map(len,pools.values()))>=2
    problems = [f for pool in pools.values() for f in pool]
    assert len(problems)==len(set(problems))==12225 and all(f.u>f.v for f in problems)
    labelled = sum(len(p) for x in design.ANCHORS for p in design.pools(x)[0].values())
    assert labelled==2*len(problems)   # every labelled pool row has exactly one mirror


def test_mirror_leaves_d_unchanged():
    f = design.Family(29,6,2,28)
    g = design.Family(29,2,6,28)
    assert f.plan()["MA"]==g.plan()["MB"] and f.plan()["LA"]==g.plan()["LB"]
    vals = {"A":f.answers["A"],"B":f.answers["B"],"W":28}
    for pattern in product("ABW",repeat=4):
        sf = {k:(parse(f"my answer is {vals[v]}"),False) for k,v in zip(design.ARMS,pattern+("W",))}
        swap = dict(MA="MB",MB="MA",LA="LB",LB="LA",N="N")
        sg = {swap[k]:v for k,v in sf.items()}
        assert analysis.contrast(f,sf).d==analysis.contrast(g,sg).d


def test_phase_and_diagnostic_balance():
    phases = design.phase_v2()
    assert Counter(phases.values())==dict.fromkeys((0,80,160,240),32)
    for x in design.ANCHORS:
        assert sorted(phases[design.pool_id(x,c)] for c in design.CLASSES)==[0,80,160,240]
    for c in design.CLASSES:
        assert Counter(phases[design.pool_id(x,c)] for x in design.ANCHORS)==dict.fromkeys((0,80,160,240),8)
    slots = design.diagnostic_slots()
    pids = [s.split("|")[1] for s in slots]
    assert len(slots)==32 and len({p.split("-")[0] for p in pids})==32
    assert Counter(p.split("-",1)[1] for p in pids)==dict.fromkeys(("larger-far","larger-near","smaller-far","smaller-near"),8)
    assert Counter(phases[p] for p in pids)==dict.fromkeys((0,80,160,240),8)
    assert Counter(s[-2:] for s in slots)=={"d0":16,"d1":16}


def test_cohort_ids_order_and_domain_separation():
    a,b = design.cohort(KEY),design.cohort(OTHER)
    assert len(a)==256 and sum(p.diagnostic for p in a.values())==32
    assert a==design.cohort(KEY) and a!=b
    for pid in design.all_pools():
        pair = [p.family for p in a.values() if p.pool==pid]
        assert len(pair)==2 and pair[0]!=pair[1]
        assert len({p.phase for p in a.values() if p.pool==pid})==1
    order = design.order_v2(KEY,a)
    assert len(order)==len(set(order))==1600 and order==design.order_v2(KEY,a)
    assert design.order_v2(OTHER,a)!=order
    # Identical pool contents under different ids must not reuse draws.
    pool = design.all_pools()["x31-larger-far"]
    draws = {design.draw_pair(pool,KEY,f"fixture-{i}") for i in range(20)}
    assert len(draws)>1
    with pytest.raises(ValueError):
        design.draw_pair(pool[:1],KEY,"fixture")
    with pytest.raises(ValueError):
        design.draw_pair((pool[0],pool[0]),KEY,"fixture")


def test_bet_bound_matches_product_at_lambda_one():
    rng = random.Random(7)
    for _ in range(20):
        x = [rng.choice([-1.5,-1,-.5,0,.5,1,1.5,2]) for _ in range(32)]
        ref = exp((log(.025)+fsum(log(2+z) for z in x))/32)-2
        assert analysis.bet_lower(x,1)==pytest.approx(ref)
        assert analysis.bet_lower(x,.999999)==pytest.approx(ref,abs=1e-4)


def test_bet_bound_endpoints_and_symmetry():
    lo,hi = analysis.interval([0]*96,[0]*96)
    assert (lo,hi)==pytest.approx((-.083422,.083422),abs=1e-5)
    assert analysis.interval([-2]*20,[-2]*20)[0]==-2
    assert analysis.interval([2]*20,[2]*20)[1]==2
    # One fully unresolved family: v1 collapses, lambda=0.9 widens a little.
    assert analysis.interval([0]*95+[-2],[0]*95+[2],1)==(-2,2)
    assert analysis.interval([0]*95+[-2],[0]*95+[2])==pytest.approx((-.134907,.134907),abs=1e-5)
    rng = random.Random(3)
    x = [rng.uniform(-2,2) for _ in range(50)]
    l,u = analysis.interval(x,x)
    assert l<=sum(x)/50<=u
    assert analysis.interval([-z for z in x],[-z for z in x])==pytest.approx((-u,-l))
    assert analysis.bet_lower([min(z+.1,2) for z in x])>=analysis.bet_lower(x)  # monotone
    with pytest.raises(ValueError):
        analysis.interval([0],[0])
    with pytest.raises(ValueError):
        analysis.interval([0,2.5],[0,2.5])


@pytest.mark.parametrize("design_kind",["independent","pool_srs"])
def test_bet_bound_coverage(design_kind):
    """Monte Carlo coverage for independent, non-identical bounded D and for
    simple random samples of two from finite pools (one value function each)."""
    rng = random.Random(11)
    supports = [(-2,0,2),(0,1),(-1,2),(0,),(-2,2)]
    misses = reps = 0
    for _ in range(4000):
        if design_kind=="independent":
            spec = [supports[i%5] for i in range(60)]
            means = [sum(s)/len(s) for s in spec]
            x = [float(rng.choice(s)) for s in spec]
        else:
            pools = [[rng.choice((-2,-1,0,1,2)) for _ in range(6)] for _ in range(30)]
            means = [sum(p)/6 for p in pools for _ in range(2)]
            x = [float(v) for p in pools for v in rng.sample(p,2)]
        mu = sum(means)/len(means)
        lo,hi = analysis.interval(x,x)
        misses += lo>mu
        misses += hi<mu
        reps += 1
    # Each side is at most 2.5%; the bound is conservative, so allow MC noise above 5% only.
    assert misses/reps<=.05


def test_general_summary_and_bootstrap():
    f = design.Family(40,6,2,41)
    zero = analysis.contrast(f,{k:(parse("my answer is 41"),False) for k in design.ARMS})
    rows = {i:zero for i in range(256)}
    groups = {i:i//8 for i in range(256)}
    out = analysis.summarize(rows,True,groups)
    assert out["decision"]=="against_magnitude" and out["wide_ci"][1]==pytest.approx(.0317,abs=5e-4)
    assert out["secondary"]["groups"]==32 and out["secondary"]["anchor_wide_ci"][1]>.10
    pytest.importorskip("numpy")
    boot = analysis.bootstrap(rows,groups)
    assert boot["d"]["ci"]==[0.,0.] and boot["d_anchor_cluster"]["zero"]==1.


def test_validity_generalized():
    arms = design.ARMS[:4]
    assert analysis.validity(256,205,dict.fromkeys(arms,231),256,320)
    assert not analysis.validity(255,205,dict.fromkeys(arms,231),256,320)
    assert not analysis.validity(256,204,dict.fromkeys(arms,231),256,320)
    assert not analysis.validity(256,205,dict.fromkeys(arms,231)|{"LB":230},256,320)


def test_timing_and_keyword_extractors():
    assert timing("LILACS SIXTY ONE","LILACS").value==61
    assert timing("LILACS","LILACS").state=="missing_value"
    assert timing("LILAC","LILACS").state=="missing_value"          # still a prefix
    assert timing("LILACSES ONE","LILACS").reason=="continues pre-onset word"
    assert timing("ROSES ONE","LILACS").reason=="pre-onset text revised"
    assert timing("SIX SIXTY ONE","SIX").value==61
    assert timing("SIX SIXTY ONE","").state=="ambiguous_value"
    assert timing("SEVENTY","").extensible
    assert keyword("THE ANSWER IS FORTY THREE").value==43
    assert keyword("AN ANSWER FORTY THREE").value==43
    assert keyword("ANSWER IS ANSWER IS TWELVE").value==12
    assert keyword("THE ANCER IS TWELVE").state=="ambiguous_anchor"
    assert keyword("").state=="missing_stream"


def packets(texts: dict[int,str], n: int) -> list[Packet]:
    out, text = [], ""
    for i in range(1,n+1):
        new = texts.get(i)
        updates = (new,) if new is not None else ()
        text = new if new is not None else text
        out.append(Packet(i*320,updates,text,0,0,i*20000000))
    return out


def test_classification_and_verdict():
    onset,end = 320*10,320*13
    n = (end+20480)//320
    ctx = ("fifty","then","twelve","then","six")
    good = answerslot.classify(packets({5:"FIFTY THEN TWELVE THEN SIX",12:"FIFTY THEN TWELVE THEN SIX SIXTY ONE"},n),
                               onset,end,61,ctx,"timing")
    assert good["horizons"][640]["category"]=="correct" and good["horizons"][640]["attributable"]
    carry = answerslot.classify(packets({5:"FIFTY THEN TWELVE THEN",12:"FIFTY THEN TWELVE THEN SIX SIXTY ONE"},n),
                                onset,end,61,ctx,"timing")
    assert carry["horizons"][640]["category"]=="misattributed"
    neg = answerslot.classify(packets({5:"FIFTY THEN TWELVE THEN",12:"FIFTY THEN TWELVE THEN SIX"},n),
                              onset,end,None,ctx,"timing")
    assert neg["horizons"][1280]["category"]=="false_numeric"
    empty = answerslot.classify(packets({5:"FIFTY THEN TWELVE THEN SIX"},n),onset,end,None,ctx,"timing")
    assert empty["horizons"][1280]["category"]=="empty"
    rows = [dict(method="timing",answer="sixty one",result=good)]*14+[dict(method="timing",answer=None,result=empty)]*6
    rows += [dict(method="keyword",answer="twelve",result=good)]*8+[dict(method="keyword",answer=None,result=neg)]*4
    v = answerslot.verdict(rows,dict(position_share=.9,recognition_share=.8))
    assert v["selected"]=="timing" and v["ready_for_freeze"]
    assert not v["methods"]["keyword"]["Q1_no_false_extraction"]
    rows[0] = dict(rows[0],result=carry)
    v = answerslot.verdict(rows,dict(position_share=.9,recognition_share=.8))
    assert v["selected"] is None and not v["ready_for_freeze"]


def test_v2_composition_and_matched_negative():
    seg = lambda i: array("h",[0]*320+[550+i,-550-i]*640+[0]*320).tobytes()
    words = ("sixty","then","eleven","then","four")
    cache = {w:seg(i) for i,w in enumerate((*words[:1],"then","eleven","four","the answer is","forty two"))}
    for method in ("timing","keyword"):
        pos = audio.compose_v2(words,80,"forty two",cache,method)
        neg = audio.compose_v2(words,80,None,cache,method,pos.end-pos.onset)
        a = audio.verify_v2(words,80,"forty two",cache,method,pos)
        b = audio.verify_v2(words,80,None,cache,method,neg,pos.end-pos.onset)
        assert (a["onset"],a["end"],a["prefix_sha256"])==(b["onset"],b["end"],b["prefix_sha256"])
        assert pos.onset==(audio.ONSET+80)*16
        with pytest.raises(ValueError):
            audio.verify_v2(words,80,"forty two",cache,method,neg)
    t = audio.compose_v2(words,0,"forty two",cache,"timing")
    assert not any(t.pcm[3720*32:4960*32])


def test_answerslot_spec_is_consistent():
    from numerical_asr_fidelity import native
    spec = json.loads(Path("configs/answerslot-03b.json").read_bytes())
    plan = native.answerslot_plan(spec)
    assert len(plan)==32
    present = [r for r in plan if r["answer"]]
    assert Counter(r["method"] for r in present)=={"timing":14,"keyword":8}
    assert Counter(r["method"] for r in plan if not r["answer"])=={"timing":6,"keyword":4}
    for r in present:
        ctx = set(r["context"])
        assert r["answer"] not in ctx
        assert not ctx & {"plus","minus","flour","flower","knight","night","sail","sale"}
        if r["context"] and r["context"][0]!="lilacs":
            assert r["context"][0] in ("forty","fifty","fifty eight","sixty")


def test_research_stream_reservation_is_small():
    pcm_samples = 7880*16
    packets_n = pcm_samples//320
    reserved = 4096*((pipeline.LOG_QUOTA+96*packets_n+600+4095)//4096+4)
    assert reserved<=260_000 and 1600*(reserved+4096)<450_000_000


def test_control_v2_construction():
    from numerical_asr_fidelity import control
    seg = lambda i,n=640: array("h",[0]*320+[550+i,-550-i]*n+[0]*320).tobytes()
    panel = control.CANDIDATES_V2[:control.PANEL_V2]
    cache, ipa = {}, {}
    for i,(pair,cues) in enumerate(panel):
        cache[pair[0]] = cache[pair[1]] = seg(i)
        ipa[pair[0]] = ipa[pair[1]] = f"fixture{i}"
        for k,c in enumerate(cues):
            cache[c] = seg(100+2*i+k)
    cache[control.NEAR_V2] = seg(300,8000)
    for k,t in enumerate(control.DISTANT_V2):
        cache[t] = seg(400+k,25000+500*k)
    pieces = {"▁"}|set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    slots = {t:20*((len(cache[t])+639)//640) for t in control.DISTANT_V2}
    distant = control.choose_distant(slots)
    clips = control.build_v2(cache,ipa,pieces,distant)
    assert len(clips)==24
    a,b = clips[0,0,"distant"],clips[0,1,"distant"]
    assert a.onset==b.onset and a.pcm[2*(160+900)*16:]==b.pcm[2*(160+900)*16:]
    bad = dict(cache)
    bad["flower"] = seg(77)
    with pytest.raises(ValueError,match="homophone PCM"):
        control.build_v2(bad,ipa,pieces,distant)
    with pytest.raises(ValueError,match="vocabulary"):
        control.build_v2(cache,ipa,{"A"},distant)
    assert not control.filler_suitable("said that later that evening he would think about the")
    assert not control.filler_suitable("said that he went to think about the")


def test_v2_family_build_and_storage_keys():
    traces = {"twenty nine":"twɛnti naɪn","six":"sɪks","two":"tu","plus":"plʌs","minus":"maɪnəs",
              "then":"ðɛn","twenty eight":"twɛnti eɪt","thirty three":"θɝti θɹi","twenty five":"twɛnti faɪv"}
    cache = {k:array("h",[0]*320+[550+i,-550-i]*640+[0]*320).tobytes() for i,k in enumerate(traces)}
    p = design.Planned("naf02|fixture-29|d0","fixture-29",design.Family(29,6,2,28),160,True)
    clips,records = audio.build_family_v2(p,cache,traces)
    assert len(clips)==15 and all(sid.startswith("naf02|fixture-29|d0|") for sid in clips)
    assert len({(c.onset,c.end) for sid,c in clips.items() if sid.endswith("|W")})==1
    ids = design.order_v2(KEY,design.cohort(KEY))
    keys = {design.storage_key(s) for s in ids}
    assert len(keys)==1600 and not any(ch in k for k in keys for ch in '|<>:"/\\?*')


def test_speechsource_materials_and_rules():
    from numerical_asr_fidelity import speechsource as ss
    rows = ss.streams()
    assert len(rows)==192 and sum(r["block"]==1 for r in rows)==48
    assert len({r["id"] for r in rows})==192
    vals = ss.answers()
    assert len(set(vals))==20 and all(21<=n<=89 and n%10 and n%11 for n in vals)
    for i,n in enumerate(vals):
        c = ss.contexts(i,n)
        words = ss.spell(n).split()
        assert c["P"][:4]==c["F"][:4] and c["P"][4]==ss.NEIGHBOUR[n//10]
        for w in c["P"]+c["F"]:
            assert w not in words
    for src in ss.SOURCES:
        neg = [r for r in rows if r["source"]==src and r["answer"] is None]
        assert len(neg)==16 and {r["condition"] for r in neg}==set(ss.CONDITIONS)
    pairs = {}
    for r in rows:
        pairs.setdefault(r["item"]+str(r["answer"] is None),set()).add((r["source"],tuple(r["context"]),r["phase"]))
    assert all(len(v)==2 and len({(c,p) for _,c,p in v})==1 for v in pairs.values())
    texts = ss.texts()
    fit = {t:400. for t in texts}
    assert ss.choose_speed({1.0:fit})==1.0
    slow = dict(fit,**{"then":600.})
    assert ss.choose_speed({1.0:slow,1.1:fit})==1.1 and ss.choose_speed({1.0:slow})is None


def test_speechsource_extended_metrics_and_decision():
    from numerical_asr_fidelity import speechsource as ss
    onset,end = 8*320,10*320
    p = packets({5:"FIFTY",9:"FIFTY SIXTY",11:"FIFTY SIXTY HUNDRED",13:"FIFTY SIXTY HUNDRED TWO"},74)
    r = ss.extended(p,onset,end,62,("fifty","then","one","then","six"))
    assert r["horizons"][1280]["inserted"]==["hundred"] and r["revisions"]==0
    q = packets({5:"FIFTY",9:"FIFTY SIXTY",11:"FIFTY SIXTY TWO"},74)
    ok = ss.extended(q,onset,end,62,("fifty","then","one","then","six"))
    assert ok["horizons"][1280]["category"]=="correct" and ok["commitment_ms"]==(11*320-end)//16
    # Decision on fabricated results.
    def row(src,cond,value,cat,neg=False):
        h = {ms:dict(category=cat,attributable=cat!="missing_or_ambiguous",resolved=cat=="correct",inserted=[]) for ms in (320,640,1280)}
        return dict(source=src,condition=cond,value=None if neg else value,answer=None if neg else "x",
                    item=f"{cond}-{value}",result=dict(horizons=h,revisions=0,commitment_ms=0))
    good = [row(s,c,v,"correct") for s in ss.SOURCES for c in ss.CONDITIONS for v in range(20)]
    good += [row(s,c,v,"empty",True) for s in ss.SOURCES for c in ss.CONDITIONS for v in (0,5,10,15)]
    crit = dict(proceed_context_unresolved_max=2,gross_context_unresolved_min=5,proceed_no_context_min=19,
                gross_no_context_max=16,gross_hard_answers_min=2)
    assert ss.decide(good,crit,False)["recommendation"]=="A"
    bad = [dict(r,result=dict(r["result"],horizons={ms:dict(h,category="missing_or_ambiguous",attributable=False)
                                                    for ms,h in r["result"]["horizons"].items()}))
           if r["answer"] and r["condition"]!="S" and r["value"]<8 else r for r in good]
    d = ss.decide(bad,crit,False)
    assert d["recommendation"]=="C" and d["kokoro"]["context_only_failures"]==8
    assert ss.decide(good,crit,True)["recommendation"]=="B"
    assert ss.paired(good)["both"]==80


def test_kokoro_validation_fabricated():
    np = pytest.importorskip("numpy")
    t = np.arange(24000)/24000
    x = np.where((t>.1)&(t<.6),.3*np.sin(2*np.pi*220*t),0.).astype(np.float32)
    seg,stats = audio.kokoro_pcm(x,24000)
    assert audio.guard(seg)[0]==seg and stats["native_samples"]==24000 and 480<len(seg)/32<560
    with pytest.raises(ValueError,match="truncated edge"):
        audio.kokoro_pcm(np.full(24000,.2,dtype=np.float32),24000)
    with pytest.raises(ValueError,match="kokoro format"):
        audio.kokoro_pcm(x,22050)


def test_contextreach_panel_construction():
    from numerical_asr_fidelity import contextreach as cr
    seg = lambda i,n=640: array("h",[0]*320+[550+i,-550-i]*n+[0]*320).tobytes()
    cache = {t:seg(k,{cr.NEAR_V2:8000}.get(t,24000 if t.startswith("said") else 4000)) for k,t in enumerate(sorted(cr.texts()))}
    slots = {t:cr.slot_ms(cache[t]) for t in cr.DISTANT_V2}
    distant = cr.choose_distant(slots)
    assert distant is not None
    clips = cr.build(cache,distant)
    m = cr.verify(cache,distant,clips)
    assert len(clips)==24 and len({v["target_sha256"] for v in m.values()})==6
    assert {v["cue_to_target_ms"] for v in m.values()}=={1360,3800}
    pieces = {"▁"}|set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    assert all(all(v.values()) for v in cr.check_words(pieces).values())
    with pytest.raises(ValueError,match="panel words"):
        cr.check_words({"A"})
    long = dict(cache,**{t:seg(1,40000) for t in cr.DISTANT_V2})
    assert cr.choose_distant({t:cr.slot_ms(long[t]) for t in cr.DISTANT_V2}) is None


def test_contextreach_scoring_and_evaluation():
    from numerical_asr_fidelity import contextreach as cr
    onset,end = 100*320,130*320
    texts = {c*320:"THE BAKER WOULD THINK ABOUT" for c in range(1,101)}
    texts.update({c*320:"THE BAKER WOULD THINK ABOUT THE FLOUR" for c in range(101,130+65)})
    ups = [(320*20,"THE BAKER"),(320*60,"THE BAKER WOULD THINK ABOUT"),(320*116,"THE BAKER WOULD THINK ABOUT THE FLOWER"),
           (320*132,"THE BAKER WOULD THINK ABOUT THE FLOUR")]
    s = cr.score(ups,[],onset,end,("flour","flower"),texts)
    assert s["informative"] and s["spelling"]==0 and s["revisions"]==1 and s["retrospective_stable_from"]==320*132
    assert s["first_spelling_emission"]==(320*116,"flower") and s["causal"][1280]["last_word"]=="flour"
    s2 = cr.score(ups[:2],["THE BAKER WOULD THINK ABOUT THE"],onset,end,("flour","flower"),texts)
    assert not s2["informative"] and s2["eof_steps"]==1
    # The cue alone can never score: a final word inside the snapshot is not informative.
    s3 = cr.score([(320*50,"THE FLOUR")],[],onset,end,("flour","flower"),{**texts,onset:"THE FLOUR"})
    assert not s3["informative"]
    def row(i,j,dist,sp):
        return dict(pair=i,side=j,distance=dist,score=dict(informative=sp is not None,spelling=sp))
    good = [row(i,j,d,j) for i in range(6) for j in (0,1) for d in ("near","distant")]
    e = cr.evaluate(good)
    assert e["combination"]==("pass","pass")
    mixed = [row(i,j,d,(j if d=="near" else 0)) for i in range(6) for j in (0,1) for d in ("near","distant")]
    assert cr.evaluate(mixed)["combination"]==("pass","fail")
    blank = [row(i,j,d,None if d=="distant" and i<2 else j) for i in range(6) for j in (0,1) for d in ("near","distant")]
    assert cr.evaluate(blank)["distances"]["distant"]["status"]=="uninformative"
