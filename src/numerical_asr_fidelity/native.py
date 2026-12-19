"""Native engineering qualification only. Fixtures independent of the planned study."""
from pathlib import Path
import ctypes as c
import json
import sys
import time
import os
import hashlib
import subprocess
import wave
from array import array
from io import BytesIO
from . import audio, resources
from .design import require
from .slot import parse

# Isolated dictionary checks, never joined to form arithmetic. Excluded-anchor
# phonetic examples probe both short and long cardinals.
WORDS = list(audio.IPA)[:-3]+["my answer is","twenty nine","twenty eight","thirty three",
                            "twenty five","seventy seven","sixty six","eighty eight"]
SPEECH = ["the little boat drifted along the river",
          "a quiet garden lies beyond the gate",
          "blue clouds gathered over the mountains",
          "a wooden table stood near the window",
          "a visitor arrived","after a long walk","with a small suitcase",
          "lilacs","and","roses","or","daisies","we found","tulips"]


def save(p: Path, value) -> None:
    with p.open("x",encoding="utf8") as f:
        json.dump(value,f,ensure_ascii=True,indent=2)


def source(root: Path, stage: str) -> Path:
    p = root/(root/"receipts"/(stage+".ok")).read_text()
    require(p.parent==root and p.name.startswith(stage+"-"),"receipt")
    return p


def stock(root: Path) -> tuple[Path,dict]:
    folder = root/"stock"
    exe,dll = folder/"espeak-ng.exe",folder/"libespeak-ng.dll"
    record = json.loads((root/"receipts/stock.json").read_text())
    data = folder/"espeak-ng-data"
    actual = resources.synthesis_receipt(exe,dll,data)
    expected = {k.removeprefix("espeak-ng-data/"):v for k,v in record["files"].items()}
    require(actual==expected and len(actual)==443,"stock tree")
    lib = c.CDLL(str(dll))
    lib.espeak_ng_InitializePath(str(folder).encode())
    lib.espeak_Info.restype = c.c_char_p
    path = c.c_char_p()
    version = lib.espeak_Info(c.byref(path)).decode()
    require(version=="1.52.0" and Path(path.value.decode()).resolve()==data,"voice data")
    return exe,dict(version=version,path=path.value.decode(),voice="en-us",files=len(actual),sha=actual[exe.name])


def render(root: Path, out: Path) -> None:
    exe,info = stock(root)
    save(out/"stock.json",info)
    items = {}
    for i,word in enumerate(WORDS+SPEECH):
        began = time.perf_counter()
        folder = out/str(i)
        blob,raw = resources.render_stock(exe,word,folder,info["sha"])
        (folder/"ipa.txt").write_bytes(raw.encode())
        with wave.open(str(folder/"output.wav"),"rb") as w:
            props = (w.getframerate(),w.getsampwidth(),w.getnchannels(),w.getnframes())
        items[word] = dict(index=i,raw=raw,codepoints=[f"U+{ord(t):04X}" for t in raw],
                           wav=hashlib.sha256(blob).hexdigest(),format=props,seconds=time.perf_counter()-began)
    save(out/"lexicon.json",items)


def collect(root: Path, out: Path, debug: bool=False) -> tuple[dict,dict]:
    exe,_ = stock(root)
    folder = source(root,"render")
    entries = json.loads((folder/"lexicon.json").read_bytes())
    cache = {}
    summary = {}
    for text,entry in entries.items():
        wav = (folder/str(entry["index"])/"output.wav").read_bytes()
        require(hashlib.sha256(wav).hexdigest()==entry["wav"],"source change")
        raw = (folder/str(entry["index"])/"ipa.txt").read_bytes().decode()
        require(raw==entry["raw"],"trace change")
        record = summary[text] = dict(raw=raw,normalized=audio.normalize(raw))
        if debug and text in WORDS:
            cmd = resources.synthesis_args(exe,text,True)
            cmd[-2] = "-x"
            record["mnemonic"] = subprocess.run(cmd,capture_output=True,check=True,timeout=5).stdout.decode().strip()
        try:
            if text in WORDS:
                audio.check_phones({text:raw},primitives=True)
        except ValueError as e:
            record["grammar_error"] = str(e)
        try:
            pcm = audio.resample(wav)
            segment,info = audio.guard(pcm)
            if audio.guard(segment)[0]!=segment:
                raise ValueError("guard mismatch")
            record.update(stats=info,ms=len(segment)/32,rounded_ms=20*((len(segment)+639)//640))
            cache[text] = segment
        except ValueError as e:
            record["signal_error"] = str(e)
    save(out/"signals.json",summary)
    return cache,summary


def verify(root: Path,out: Path) -> None:
    from array import array
    cache,stats = collect(root,out)
    audio.check_phones({t:stats[t]["raw"] for t in WORDS},primitives=True)
    require(len(cache)==len(set(cache.values())),"duplicate PCM")
    flags = {}
    entries = json.loads((source(root,"render")/"lexicon.json").read_text())
    for text,item in stats.items():
        if "signal_error" not in item:
            continue
        require(item["signal_error"]=="truncated edge","other audio error")
        original = source(root,"render")/str(entries[text]["index"])/"output.wav"
        with wave.open(str(original),"rb") as w:
            before = w.readframes(w.getnframes())
        direct = subprocess.run([sys._base_executable,"-I","-B","-S","tools/direct_pcm.py",str(root/"stock"),text],
                                capture_output=True,timeout=8)
        require(direct.returncode==0 and direct.stdout,"callback failed "+str(direct.stderr))
        v = array("h",before)
        flags[text] = dict(first_db=audio.level(v[:111]),tail_silent=not any(v[-111:]),
                           identical=before==direct.stdout,first_equal=before[:222]==direct.stdout[:222],
                           callback_sha256=hashlib.sha256(direct.stdout).hexdigest(),
                           frames=len(before)//2,callback_frames=len(direct.stdout)//2)
    save(out/"edge-review.json",flags)
    # Non-arithmetic flower lists. Exercise the five layouts without selecting any family.
    plan = {"MA":("lilacs","one","roses","two","daisies"),
            "MB":("lilacs","one","daisies","two","roses"),
            "LA":("lilacs","then","roses","then","daisies"),
            "LB":("lilacs","then","daisies","then","roses"),"N":()}
    checks = {}
    for phase in (0,80,160,240):
        clips = {k:audio.compose(v,phase,"tulips",cache) for k,v in plan.items()}
        checks[phase] = audio.verify_group(plan,phase,"tulips",cache,clips)
    save(out/"composites.json",checks)
    slots = {}
    for t in WORDS:
        cap = (800 if t in list(audio.IPA)[:17] else 480 if t in ("plus","minus","then")
               else 900 if t=="my answer is" else 1000 if " " in t else None)
        if cap:
            slots[t] = dict(cap=cap,ms=stats[t].get("ms"),
                            fits=t in cache and len(cache[t])<=32*cap)
    save(out/"slots.json",slots)
    require(all(x["fits"] for k,x in slots.items() if k in cache),"slot overflow")
    print("IPA checks",len(WORDS),"signal eligible",len(cache),"held",len(flags),
          "callback matches",sum(v["identical"] for v in flags.values()))


def native_config(root: Path, out: Path):
    from .stream import SETTINGS
    from importlib.metadata import distribution
    import base64
    pins = json.loads(Path("configs/pins.json").read_bytes())
    counts = {}
    for name,pin in pins["packages"].items():
        require(resources.sha(root/"downloads"/pin["file"])==pin["sha256"],"wheel")
        dist = distribution(name)
        require(dist.version==pin["version"],"version")
        count = 0
        for item in dist.files:
            if item.hash:
                path = Path(item.locate()).resolve()
                require(path.is_relative_to((root/"venv").resolve()),"not isolated")
                checksum = hashlib.new(item.hash.mode,path.read_bytes()).digest()
                require(base64.urlsafe_b64encode(checksum).decode().rstrip("=")==item.hash.value,"RECORD "+item.name)
                count += 1
        counts[name] = count
    hashes = resources.check_model(root/"model",pins)
    started = time.perf_counter()
    model = resources.initialize(pins,root/"model")
    elapsed = time.perf_counter()-started
    conf = model.config
    kernel = c.WinDLL("kernel32",use_last_error=True)
    kernel.GetModuleHandleW.restype = c.c_void_p
    h = kernel.GetModuleHandleW("onnxruntime.dll")
    buf = c.create_unicode_buffer(32768)
    require(h and kernel.GetModuleFileNameW(c.c_void_p(h),buf,len(buf)),"ORT module")
    path = Path(buf.value).resolve()
    sha = resources.sha(path)
    require(path.is_relative_to((root/"venv").resolve()) and sha==
            "756c938b0f2d14c45c7ad469c6429041d7e905ee6c6ad6049aa67ce937567e97","runtime bytes")
    # Reuse the loaded handle. OrtApiBase.GetVersionString has no arguments.
    lib = c.WinDLL(str(path),handle=h)
    lib.OrtGetApiBase.restype = c.POINTER(c.c_void_p)
    version = c.WINFUNCTYPE(c.c_char_p)(lib.OrtGetApiBase()[1])().decode()
    details = dict(python=sys.version,modules=resources.package_status(pins),record_counts=counts,
                   model=hashes,ort=str(path),ort_sha256=sha,ort_version=version,init_s=elapsed,
                   config=str(conf),requested=SETTINGS,
                   pyd=[m.__file__ for m in list(sys.modules.values())
                        if getattr(m,"__file__",None) and m.__file__.lower().endswith(".pyd") and
                        "sherpa" in m.__file__.lower()])
    save(out/"runtime.json",details)
    configuration = str(conf)
    fields = ('provider="cpu",','num_threads=2,','decoding_method="greedy_search",',
              'sampling_rate=16000, feature_dim=80, low_freq=20, high_freq=-400, dither=0, normalize_samples=True, snip_edges=False',
              'enable_endpoint=False,','hotwords_file="",','blank_penalty=0,','reset_encoder=False,',
              'rule_fsts="", rule_fars="",','lm_config=OnlineLMConfig(model="",')
    require(version=="1.24.4" and all(k in configuration for k in fields)
            and all(str(root/"model"/name) in configuration for name in hashes)
            and len(details["pyd"])==1 and Path(details["pyd"][0]).is_relative_to(root/"venv"),
            "effective configuration")
    return model


def numerical(root: Path, out: Path) -> None:
    from .analysis import bootstrap,contrast
    from .slot import parse
    from .design import Family,ARMS
    import numpy as np
    import scipy
    require(np.__version__=="1.26.4" and scipy.__version__=="1.13.1","numerics")
    start = time.perf_counter()
    fixture = Family(40,6,2,41)
    rows = {}
    for i in range(32):
        pattern = ("ABWWW","BAWWW","AWWWW","WWWWW","WWWWW")[i%5]
        slots = {k:(parse("my answer is "+str(fixture.answers[s])),False) for k,s in zip(ARMS,pattern)}
        rows[i] = contrast(fixture,slots)
    summary = bootstrap(rows)
    elapsed = time.perf_counter()-start
    require(summary==bootstrap(rows),"repeatability")
    idx = np.random.Generator(np.random.PCG64(186401)).integers(0,32,size=(20000,32))
    # Independent hand-coded D vector, count each chosen row per replicate.
    means = np.bincount((idx+32*np.arange(20000)[:,None]).ravel(),minlength=640000).reshape(20000,32)
    means = (means @ np.resize([1.,-1.,.5,0.,0.],32))/32
    require(np.allclose(summary["d"]["ci"],np.quantile(means,[.025,.975]),atol=1e-14,rtol=0)
            and summary["d"]["zero"]==float((means==0).mean()),"independent summary")
    save(out/"bootstrap.json",dict(summary=summary,seconds=elapsed,replicates=len(means),
                                  indices_sha256=hashlib.sha256(idx.tobytes()).hexdigest()))
    native_config(root,out)


def smoke_material(cache: dict[str,bytes]) -> dict[str,bytes]:
    # Three streams share the first 3.2 seconds, one stops there. No answer marker.
    river,clouds,suitcase = (cache[SPEECH[i]] for i in (0,2,6))
    prefix = (bytes(32000)+river).ljust(3200*32,b"\0")
    require(len(prefix)==3200*32,"common prefix")
    def full(data: bytes) -> bytes:
        require(len(data)<=6600*32,"tail")
        return data.ljust(7880*32,b"\0")
    flowers = [cache[s] for s in ("lilacs","roses","daisies","tulips")]
    return dict(a=full(prefix+clouds),b=full(prefix+suitcase),c=prefix,
                d=full(bytes(1080*32)+bytes(3200).join(flowers)),
                e=full(bytes(1160*32)+bytes(3200).join(flowers[::-1])),
                f=full(bytes(1240*32)+clouds+bytes(6400)+river))


def smoke(root: Path,out: Path) -> None:
    from .stream import Online, replay, check_trace
    from .limits import reserve, Output
    from collections import Counter
    model = native_config(root,out)
    cache,_ = collect(root,out)
    inputs = smoke_material(cache)
    for k,b in inputs.items():
        (out/(k+".pcm")).write_bytes(b)
    stored = Output(out,16000000)
    schedules,history,states = {},{},[]
    summary = []
    for i,key in enumerate("adbfecfbeacd"):
        pcm = inputs[key]
        usage = reserve(root/"ledger",kind="engineering",samples=len(pcm)//2)
        start = time.perf_counter_ns()
        stream = Online(model)
        require(all(stream.state is not s for s in states),"reused state")
        states.append(stream.state)
        require(not stream.ready() and not model.get_result(stream.state),"unclean initial state")
        created = time.perf_counter_ns()
        raw = bytearray()
        cost = 0
        def log(cutoff: int,steps: tuple,text: str) -> None:
            nonlocal cost
            begin = time.perf_counter_ns()
            raw.extend((json.dumps([cutoff,steps,text])+"\n").encode())
            require(len(raw)<=750000,"log quota")
            cost += time.perf_counter_ns()-begin
        packets = replay(pcm,lambda:stream,log)
        after = time.perf_counter_ns()
        steps = check_trace(packets,len(pcm)//2)
        require(bool(steps),"no decode events")
        stored.write(f"stream-{i:02}.jsonl",bytes(raw))
        timings = [(p.cutoff,p.start_ns,p.end_ns,p.finish_ns) for p in packets]
        stored.write(f"clock-{i:02}.json",json.dumps(timings).encode())
        flushed = time.perf_counter_ns()
        updates = [(p.cutoff,x) for p in packets for x in p.updates]
        changed = [(a,b) for (_,a),(_,b) in zip(updates,updates[1:]) if a!=b]
        record = dict(index=i,fixture=key,seconds=len(pcm)/32000,packets=len(packets),steps=len(steps),
                      first_ms=steps[0]/16,gaps_ms=dict(Counter((b-a)//16 for a,b in zip(steps,steps[1:]))),
                      cached_polls=sum(not p.updates for p in packets),nonempty=bool(packets[-1].text),
                      changes=len(changed),character_revisions=sum(not b.startswith(a) for a,b in changed),
                      token_revisions=sum(a.split()!=b.split()[:len(a.split())] for a,b in changed),
                      pcm_sha256=hashlib.sha256(pcm).hexdigest(),log_sha256=hashlib.sha256(raw).hexdigest(),
                      stream_init_s=(created-start)/1e9,service_s=sum(p.end_ns-p.start_ns for p in packets)/1e9,
                      log_encode_s=cost/1e9,postcheck_write_s=(flushed-after)/1e9,
                      total_s=(flushed-start)/1e9,peak_backlog_s=max(p.finish_ns-p.cutoff*62500 for p in packets)/1e9)
        trace = [(p.cutoff,p.updates,p.text) for p in packets]
        require(history.setdefault(key,trace)==trace,"order-dependent replay")
        require(schedules.setdefault(len(pcm),steps)==steps,"cadence mismatch")
        summary.append(record)
        save(out/f"metrics-{i:02}.json",record)
    prefix = history["c"]
    require(history["a"][:len(prefix)]==history["b"][:len(prefix)]==prefix,"future leakage")
    require(history["a"]!=history["b"] and prefix[-1][-1],"uninformative prefix test")
    save(out/"smoke.json",dict(records=summary,common_packets=len(prefix),states=len(states),
                               engineering_samples=usage.engineering_samples,
                               charged_wall=usage.wall,charged_storage=usage.disk))


def audit(root: Path,out: Path) -> None:
    """Offline receipt checks only. Never open an ASR session or synthesize audio."""
    import numpy as np
    from scipy.signal import resample_poly
    from .limits import Usage
    from .design import require
    usage = Usage()
    for path in sorted((root/"ledger").glob("charge-*.json")):
        usage = usage.charge(**json.loads(path.read_bytes()))
    s = source(root,"smoke")
    streams = json.loads((s/"smoke.json").read_bytes())["records"]
    first,raw_size,steps,polls,clock_size = {},0,0,0,0
    for r in streams:
        i = r["index"]
        data = (s/f"stream-{i:02}.jsonl").read_bytes()
        timing = (s/f"clock-{i:02}.json").read_bytes()
        raw_size += len(data)
        clock_size += len(timing)
        pcm = (s/(r["fixture"]+".pcm")).read_bytes()
        require(hashlib.sha256(data).hexdigest()==r["log_sha256"] and
                hashlib.sha256(pcm).hexdigest()==r["pcm_sha256"],"hashes")
        rows = [json.loads(l) for l in data.splitlines()]
        clocks = json.loads(timing)
        require(len(pcm)==640*len(rows) and len(rows)==len(clocks)==r["packets"],"ledger")
        text = ""
        finish = t1 = 0
        for j,((cutoff,events,shown),(cut2,t0,t2,end)) in enumerate(zip(rows,clocks),1):
            require(cutoff==cut2==j*320 and t1<=t0<=t2,"packet clock")
            t1 = t2
            finish = max(finish,j*20000000)+t2-t0
            require(end==finish,"backlog")
            require(len(events)==int(j>=24 and (j-24)%16==0),"cadence")
            steps += len(events)
            polls += 1
            if events:
                text = events[-1]
            require(shown==text,"stale revision")
        require(first.setdefault(r["fixture"],rows)==rows,"repeat")
    require(len(streams)==usage.engineering==12 and len(first)==6 and polls*320==usage.engineering_samples,
            "engineering charges")
    require(first["c"]==first["a"][:160]==first["b"][:160],"future audio")
    # Replicate the signal arithmetic separately for measurements, keeping every
    # native boundary flag. These diagnostic arrays are never passed to replay.
    metrics = {}
    folder = source(root,"render")
    signals = json.loads((source(root,"verify")/"signals.json").read_bytes())
    seen = set()
    for name,item in json.loads((folder/"lexicon.json").read_bytes()).items():
        with wave.open(str(folder/str(item["index"])/"output.wav"),"rb") as w:
            v = np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype(np.float64)
        require(np.max(np.abs(v))<32767,"source clipping")
        edge = max(float(np.mean(x*x)) for x in (v[:111],v[-111:]))
        flagged = edge>32768**2*.001
        require(flagged==("signal_error" in signals[name]),"edge screening")
        q = np.rint(resample_poly(v/32768.,320,441,window=("kaiser",5.),padtype="constant")*32768.)
        require(np.max(np.abs(q))<32767,"resampled clipping")
        positions = np.flatnonzero(np.abs(q)>=32)
        a,b = int(positions[0]),int(positions[-1])+1
        padded = np.pad(q,320)[a:b+640].astype("<i2").tobytes()
        h = hashlib.sha256(padded).hexdigest()
        require(h not in seen,"waveform collision")
        seen.add(h)
        if not flagged:
            require(h==signals[name]["stats"]["sha256"],"guard arithmetic")
        metrics[name] = dict(flagged=flagged,ms=len(padded)/32,peak=int(np.max(np.abs(q))),
                             leading_zeros=max(0,320-a),trailing_zeros=max(0,320+b-len(q)),sha256=h)
    save(out/"audit.json",dict(usage=vars(usage),polls=polls,steps=steps,log_bytes=raw_size,
                               clock_bytes=clock_size,measurements=metrics))


def lexicon_items() -> dict[str,str]:
    """Phase 03A closed vocabulary plus control design material. No composites."""
    from .design import spelling
    from . import control
    items = {spelling(n):"operand" for n in range(1,18)}
    items |= {spelling(n):"cardinal" for n in range(21,90) if n%10}
    items |= {w:"tens" for w in "twenty thirty forty fifty sixty seventy eighty".split()}
    items |= {w:"carrier" for w in ("plus","minus","then","my answer is")}
    for words,cues in control.CANDIDATES_V2:
        items |= {w:"control_word" for w in words} | {c:"control_cue" for c in cues}
    items |= {f:"control_filler" for f in (control.NEAR_V2,*control.DISTANT_V2)}
    return items


def callback(root: Path, text: str) -> bytes:
    p = subprocess.run([sys._base_executable,"-I","-B","-S","tools/direct_pcm.py",str(root/"stock"),text],
                       capture_output=True,timeout=8)
    require(p.returncode==0 and p.stdout,"callback failed "+str(p.stderr))
    return p.stdout


def truncation_sensitivity(pcm: array) -> dict:
    """Detection rates for simulated cuts on real engine output (no synthesis).

    Onset cuts drop the first k samples and tail cuts keep samples before b-k,
    k from 5 to 50 ms, where a and b are the first and last samples with |x|>=32.
    Compares the original 5 ms RMS screen with the v2 hard checks."""
    import numpy as np
    x = np.frombuffer(pcm.tobytes(),"<i2").astype(np.int64)
    loud = np.flatnonzero(np.abs(x)>=32)
    a,b = int(loud[0]),int(loud[-1])
    e,thr = audio.EDGE,32768**2*10**(audio.EDGE_DB/10)
    rate = lambda v: float(np.mean(v)) if v else None
    on_v1,on_v2,tail_v1,tail_v2 = [],[],[],[]
    for k in range(110,1103):
        if a+k+e<=len(x):
            seg = x[a+k:]
            on_v1.append(float(np.mean(seg[:e]**2))>thr)
            on_v2.append(abs(int(seg[0]))>audio.EDGE_PEAK)
        if b-k>e:
            seg = x[:b-k]
            tail_v1.append(float(np.mean(seg[-e:]**2))>thr)
            tail_v2.append(abs(int(seg[-1]))>audio.EDGE_PEAK or bool(np.any(seg[-e:])))
    return dict(onset_v1=rate(on_v1),onset_v2=rate(on_v2),tail_v1=rate(tail_v1),tail_v2=rate(tail_v2),
                cuts=len(on_v1),tail_cuts=len(tail_v1))


def lexicon(root: Path, out: Path) -> None:
    """Render each item twice by CLI and once by library callback; validate. No ASR."""
    exe,info = stock(root)
    save(out/"stock.json",info)
    items = lexicon_items()
    records,cache = {},{}
    for i,(text,role) in enumerate(items.items()):
        began = time.perf_counter()
        runs = [resources.render_stock(exe,text,out/f"{i}-{k}",info["sha"]) for k in (0,1)]
        (out/f"{i}-0"/"ipa.txt").write_bytes(runs[0][1].encode())
        blob = runs[0][0]
        direct = callback(root,text)
        r = records[text] = dict(index=i,role=role,raw=runs[0][1],normalized=audio.normalize(runs[0][1]),
                                 wav_sha256=hashlib.sha256(blob).hexdigest(),
                                 deterministic=runs[0]==runs[1],callback_sha256=hashlib.sha256(direct).hexdigest())
        try:
            pcm = audio.read_native(blob)
            r["edges"] = audio.edges(pcm)
            r["library_identical"] = pcm.tobytes()==direct
            r["truncation"] = truncation_sensitivity(pcm)
            segment,stats = audio.guard(audio.resample(blob))
            require(audio.guard(segment)[0]==segment,"guard mismatch")
            r.update(stats=stats,ms=len(segment)/32)
            cache[text] = segment
        except ValueError as e:
            r["signal_error"] = str(e)
            with wave.open(BytesIO(blob)) as w:
                v = array("h",w.readframes(w.getnframes()))
            r["edges_raw"] = dict(first_db=audio.level(v[:audio.EDGE]),last_db=audio.level(v[-audio.EDGE:]),
                                  first_sample=v[0],last_sample=v[-1])
        if role in ("operand","cardinal","tens","carrier"):
            try:
                audio.check_phones({text:r["raw"]},primitives=True)
                r["pronunciation"] = "pass"
            except ValueError as e:
                r["pronunciation"] = str(e)
        r["seconds"] = time.perf_counter()-began
    save(out/"lexicon.json",records)
    save(out/"summary.json",lexicon_summary(records))


def summary_rates(v: list) -> dict:
    v = sorted(x for x in v if x is not None)
    return dict(n=len(v),min=v[0],median=v[len(v)//2],mean=sum(v)/len(v)) if v else {}


def lexicon_summary(records: dict) -> dict:
    """Aggregate checks, slot fit for every role and for every candidate row."""
    from collections import Counter, defaultdict
    from .design import ANCHORS, pools, spelling
    from . import control
    numeric = {t:r for t,r in records.items() if r["role"] in ("operand","cardinal","tens","carrier")}
    norm = Counter(r["normalized"] for r in numeric.values())
    wavs = Counter(r["wav_sha256"] for t,r in records.items() if r["role"]!="control_word")
    ms = {t:r.get("ms") for t,r in records.items()}
    carrier_caps = {"plus":480,"minus":480,"then":480,"my answer is":900}
    value = {spelling(n):n for n in [*range(1,18),*(n for n in range(21,90) if n%10)]}
    fit = {}
    for t,r in numeric.items():
        role = r["role"]
        role_caps = ([carrier_caps[t]] if role=="carrier" else [800] if role=="operand" else
                     [1000,1400] if role=="cardinal" and value[t] in ANCHORS else [1400])
        fit[t] = dict(ms=ms[t],cap=min(role_caps),fits=ms[t] is not None and all(ms[t]<=c for c in role_caps))
    rows = Counter()
    worst = {}
    for x in ANCHORS:
        groups,_ = pools(x)
        for key,pool in groups.items():
            for f in pool:
                a = f.answers
                need = [(spelling(x),1000),(spelling(f.u),800),(spelling(f.v),800)]+[(spelling(n),1400) for n in a.values()]
                ok = all(ms.get(w) is not None and ms[w]<=c for w,c in need)
                rows[ok] += 1
                for w,c in need:
                    if ms.get(w) is not None:
                        worst[c] = max(worst.get(c,0),ms[w])
    homophones = {}
    for (first,second),cues in control.CANDIDATES_V2:
        p,q = records[first],records[second]
        homophones[f"{first}/{second}"] = dict(same_ipa=p["normalized"]==q["normalized"] and bool(p["normalized"]),
                                               same_wav=p["wav_sha256"]==q["wav_sha256"],
                                               signal_ok="ms" in p,first_ms=p.get("ms"),
                                               cue_ms=[records[c].get("ms") for c in cues])
    by_role = defaultdict(list)
    for t,r in records.items():
        by_role[r["role"]].append(t)
    return dict(items=len(records),
                deterministic=sum(r["deterministic"] for r in records.values()),
                library_identical=sum(bool(r.get("library_identical")) for r in records.values()),
                signal_ok=sum("ms" in r for r in records.values()),
                signal_errors={t:r["signal_error"] for t,r in records.items() if "signal_error" in r},
                onset_warnings=sorted(t for t,r in records.items() if r.get("edges",{}).get("onset_warning")),
                pronunciation_failures={t:r["pronunciation"] for t,r in numeric.items() if r.get("pronunciation")!="pass"},
                phoneme_collisions=[k for k,n in norm.items() if n>1],
                waveform_collisions=[k for k,n in wavs.items() if n>1],
                slot_fit=fit,slot_failures=sorted(t for t,v in fit.items() if not v["fits"]),
                candidate_rows=dict(fit=rows[True],fail=rows[False]),max_ms_by_cap=worst,
                truncation={k:summary_rates([r["truncation"][k] for r in records.values() if "truncation" in r])
                            for k in ("onset_v1","onset_v2","tail_v1","tail_v2")},
                homophones=homophones,
                fillers={f:records[f].get("ms") for f in (control.NEAR_V2,*control.DISTANT_V2)},
                roles={k:len(v) for k,v in by_role.items()})


SPEC = Path("configs/engineering-check-03a.json")


def feasibility(root: Path, out: Path) -> None:
    """Phase 03A eight-stream engineering check, exactly as the hashed spec states."""
    from .stream import Online, replay, check_trace, diagnostics
    from .limits import reserve, Output, Usage
    recorded = json.loads((root/"receipts/feasibility-spec.json").read_bytes())
    blob = SPEC.read_bytes()
    require(hashlib.sha256(blob).hexdigest()==recorded["sha256"],"specification changed")
    spec = json.loads(blob)
    usage = Usage()
    for path in sorted((root/"ledger").glob("charge-*.json")):
        usage = usage.charge(**json.loads(path.read_bytes()))
    require(usage.engineering==12 and len(spec["streams"])==8,"engineering allowance")
    model = native_config(root,out)
    exe,info = stock(root)
    seg = spec["segments"]
    words = set(seg["answers"])|set(seg["context_words"])|{seg["carrier"]}
    cache,ledger = {},{}
    for i,text in enumerate(sorted(words)):
        wav_blob,raw = resources.render_stock(exe,text,out/f"seg-{i}",info["sha"])
        direct = callback(root,text)
        require(audio.native_pcm(wav_blob)==direct,"library PCM mismatch")
        segment,stats = audio.guard(audio.resample(wav_blob))
        ledger[text] = dict(stats,ipa=raw,edges=audio.edges(audio.read_native(wav_blob)),
                            native_sha256=hashlib.sha256(wav_blob).hexdigest())
        cache[text] = segment
    audio.check_phones({t:ledger[t]["ipa"] for t in seg["answers"]+[seg["carrier"]]},primitives=True)
    save(out/"segments.json",ledger)
    stored = Output(out,16000000)
    results = []
    for k,item in enumerate(spec["streams"]):
        context = tuple(seg["context_words"]) if item["context"]=="flower list" else ()
        clip = audio.compose(context,item["phase"],item["answer"],cache)
        spoken = {"forty":40,"fifty":50,"sixty":60,"fifty eight":58}[item["answer"]]
        reserve(root/"ledger",kind="engineering",samples=len(clip.pcm)//2)
        stream = Online(model)
        require(not stream.ready() and not model.get_result(stream.state),"unclean initial state")
        raw = bytearray()
        def log(cutoff,steps,text):
            raw.extend((json.dumps([cutoff,steps,text])+"\n").encode())
        packets = replay(clip.pcm,lambda:stream,log)
        check_trace(packets,len(clip.pcm)//2)
        stored.write(f"{item['id']}.jsonl",bytes(raw))
        d = diagnostics(packets,clip.onset,clip.end,spoken,(-1,-2))
        marker_first = next((p.cutoff for p in packets for t in p.updates if parse(t).located),None)
        hz = {ms:dict(state=s.state,value=s.value,extensible=s.extensible,located=s.located,
                      faithful=s.value==spoken) for ms,(s,_) in d["horizons"].items()}
        results.append(dict(item,spoken=spoken,onset_ms=clip.onset/16,end_ms=clip.end/16,
                            pcm_sha256=hashlib.sha256(clip.pcm).hexdigest(),horizons=hz,
                            final_text=packets[-1].text,pre_onset=d["pre_onset"],first=d["first"],
                            marker_first_ms=None if marker_first is None else marker_first/16,
                            steps=len(d["steps"]),service_s=d["service_ns"]/1e9,backlog_s=d["backlog_ns"]/1e9))
    def count(ctx,ms,key):
        return sum(r["horizons"][ms][key] for r in results if ctx in ("all",r["context"]))
    summary = {ctx:{f"{key}_{ms}":count(ctx,ms,key) for ms in (640,1280) for key in ("located","faithful")}
               for ctx in ("all","silence","flower list")}
    save(out/"feasibility.json",dict(spec_sha256=recorded["sha256"],summary=summary,streams=results))


ANSWER_SPEC = Path("configs/answerslot-03b.json")


def answerslot_plan(spec: dict) -> list[dict]:
    """Resolve matched negatives; pure, used by the stage and by tests."""
    rows = {r["id"]:dict(r) for r in spec["streams"]}
    require(len(rows)==len(spec["streams"])==32,"stream count")
    for r in rows.values():
        if r["answer"] is None:
            m = rows[r["matched"]]
            require(m["answer"] is not None and m["method"]==r["method"],"matched partner")
            r.update(context=m["context"],phase=m["phase"])
    return [rows[r["id"]] for r in spec["streams"]]


def answerslot(root: Path, out: Path) -> None:
    """Phase 03B: 32 engineering streams exactly as the hashed spec states."""
    from .stream import Online, replay, check_trace
    from .limits import reserve, Output, Usage
    from .answerslot import classify, verdict
    from .slot import _WORDS
    recorded = json.loads((root/"receipts/answerslot-spec.json").read_bytes())
    blob = ANSWER_SPEC.read_bytes()
    require(hashlib.sha256(blob).hexdigest()==recorded["sha256"],"specification changed")
    spec = json.loads(blob)
    plan = answerslot_plan(spec)
    usage = Usage()
    for path in sorted((root/"ledger").glob("charge-*.json")):
        usage = usage.charge(**json.loads(path.read_bytes()))
    require(usage.engineering==20,"engineering allowance")
    model = native_config(root,out)
    exe,info = stock(root)
    words = {w for r in plan for w in r["context"]}|{r["answer"] for r in plan if r["answer"]}|{"the answer is"}
    cache,ledger = {},{}
    for i,text in enumerate(sorted(words)):
        runs = [resources.render_stock(exe,text,out/f"seg-{i}-{k}",info["sha"]) for k in (0,1)]
        require(runs[0]==runs[1],"nondeterministic render "+text)
        wav_blob,raw = runs[0]
        require(audio.native_pcm(wav_blob)==callback(root,text),"library PCM mismatch")
        segment,stats = audio.guard(audio.resample(wav_blob))
        ledger[text] = dict(stats,ipa=raw,edges=audio.edges(audio.read_native(wav_blob)),
                            native_sha256=hashlib.sha256(wav_blob).hexdigest(),ms=len(segment)/32)
        cache[text] = segment
    numeric = {t:ledger[t]["ipa"] for t in words if all(w in {x for k in _WORDS for x in k.split()} for w in t.split())}
    audio.check_phones(numeric,primitives=True)
    require(len(set(cache.values()))==len(cache),"PCM collision")
    save(out/"segments.json",ledger)
    clips,manifest = {},{}
    for r in plan:
        partner = next((p for p in plan if p["id"]==r.get("matched")),None)
        silent = 0
        if partner is not None:
            silent = 320*((len(cache[partner["answer"]])+639)//640)
        clip = audio.compose_v2(tuple(r["context"]),r["phase"],r["answer"],cache,r["method"],silent)
        manifest[r["id"]] = audio.verify_v2(tuple(r["context"]),r["phase"],r["answer"],cache,r["method"],clip,silent)
        clips[r["id"]] = clip
    for r in plan:
        if r["answer"] is None:
            a,b = manifest[r["id"]],manifest[r["matched"]]
            require((a["onset"],a["end"],a["prefix_sha256"])==(b["onset"],b["end"],b["prefix_sha256"]),"matched negative")
    total = sum(len(c.pcm)//2 for c in clips.values())
    require(total<=4_000_000 and all(len(c.pcm)//2<=126080 for c in clips.values()),"engineering samples")
    save(out/"manifest.json",dict(spec_sha256=recorded["sha256"],total_samples=total,streams=manifest))
    stored = Output(out,16_000_000)
    results = []
    for r in plan:
        clip = clips[r["id"]]
        reserve(root/"ledger",kind="engineering",samples=len(clip.pcm)//2)
        stream = Online(model)
        require(not stream.ready() and not model.get_result(stream.state),"unclean initial state")
        raw = bytearray()
        def log(cutoff,steps,text):
            raw.extend((json.dumps([cutoff,steps,text])+"\n").encode())
        packets = replay(clip.pcm,lambda:stream,log)
        check_trace(packets,len(clip.pcm)//2)
        stored.write(f"{r['id']}.jsonl",bytes(raw))
        spoken = None if r["answer"] is None else _WORDS[r["answer"]]
        result = classify(packets,clip.onset,clip.end,spoken,tuple(r["context"]),r["method"])
        results.append(dict(r,spoken=spoken,result=result,service_s=sum(p.end_ns-p.start_ns for p in packets)/1e9,
                            pcm_sha256=manifest[r["id"]]["sha256"]))
    save(out/"answerslot.json",dict(spec_sha256=recorded["sha256"],verdict=verdict(results,spec["criteria"]),
                                     streams=results))


def controlmaterial(root: Path, out: Path) -> None:
    """Phase 03B: render and qualify the v2 homophone panel material, choose the
    distant filler by duration, build and verify all 24 clips. No decoding and
    no stream charge."""
    from . import control
    exe,info = stock(root)
    panel = control.CANDIDATES_V2[:control.PANEL_V2]
    words = ({w for pair,_ in panel for w in pair}|{c for _,cues in panel for c in cues}
             |{control.NEAR_V2,*control.DISTANT_V2})
    cache,ledger = {},{}
    for i,text in enumerate(sorted(words)):
        runs = [resources.render_stock(exe,text,out/f"seg-{i}-{k}",info["sha"]) for k in (0,1)]
        require(runs[0]==runs[1],"nondeterministic render "+text)
        wav_blob,raw = runs[0]
        require(audio.native_pcm(wav_blob)==callback(root,text),"library PCM mismatch")
        segment,stats = audio.guard(audio.resample(wav_blob))
        ledger[text] = dict(stats,ipa=raw,normalized=audio.normalize(raw),edges=audio.edges(audio.read_native(wav_blob)),
                            native_sha256=hashlib.sha256(wav_blob).hexdigest(),ms=len(segment)/32,
                            slot_ms=20*((len(segment)+639)//640))
        cache[text] = segment
    pieces = {line.split()[0] for line in (root/"model/tokens.txt").read_text(encoding="utf-8").splitlines() if line.split()}
    distant = control.choose_distant({t:ledger[t]["slot_ms"] for t in control.DISTANT_V2})
    clips = control.build_v2(cache,{t:ledger[t]["ipa"] for t in ledger},pieces,distant)
    manifest = {f"{i}-{j}-{d}":dict(onset=c.onset,end=c.end,samples=len(c.pcm)//2,sha256=hashlib.sha256(c.pcm).hexdigest(),
                                    cue_to_target_ms=c.onset//16-(160+80*(i%4)+control.CUE_SLOT),phase=80*(i%4))
                for (i,j,d),c in clips.items()}
    pairs = {"/".join(pair):dict(same_ipa=ledger[pair[0]]["normalized"]==ledger[pair[1]]["normalized"],
                                 same_pcm=cache[pair[0]]==cache[pair[1]],
                                 representable=all(control.representable(w,pieces) for w in pair),
                                 cues={c:ledger[c]["ms"] for c in cues})
             for pair,cues in panel}
    save(out/"segments.json",ledger)
    save(out/"controls.json",dict(distant=distant,candidates={t:dict(ms=ledger[t]["ms"],slot_ms=ledger[t]["slot_ms"],
                                  cue_to_target_ms=80+ledger[t]["slot_ms"]+100,suitable=control.filler_suitable(t))
                                  for t in control.DISTANT_V2},
                                  near=dict(ms=ledger[control.NEAR_V2]["ms"],cue_to_target_ms=80+ledger[control.NEAR_V2]["slot_ms"]+100),
                                  pairs=pairs,clips=manifest,decoded=False))


SPEECH_SPEC = Path("configs/speechsource-03c.json")
KOKORO_DIR = "tts-03c/kokoro-multi-lang-v1_0"


def kokoro(root: Path, spec: dict):
    """Pinned Kokoro package under the data root's parent (separate 3 GB allowance)."""
    import sherpa_onnx
    folder = (root.parent/KOKORO_DIR).resolve(strict=True)
    for name,digest in spec["sources"]["kokoro"]["files_sha256"].items():
        require(resources.sha(folder/name)==digest,"kokoro file "+name)
    cfg = sherpa_onnx.OfflineTtsKokoroModelConfig(model=str(folder/"model.onnx"),voices=str(folder/"voices.bin"),
                                                  tokens=str(folder/"tokens.txt"),lexicon=str(folder/"lexicon-us-en.txt"),
                                                  data_dir=str(folder/"espeak-ng-data"),dict_dir="",length_scale=1.0,lang="en-us")
    tts = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(kokoro=cfg,num_threads=1,provider="cpu"),max_num_sentences=1))
    require(tts.sample_rate==audio.KOKORO_RATE and tts.num_speakers==54,"kokoro model")
    lexicon = {}
    for line in (folder/"lexicon-us-en.txt").read_text(encoding="utf8").splitlines():
        word,_,phones = line.partition(" ")
        lexicon.setdefault(word,phones)
    return tts,lexicon


def speechsource(root: Path, out: Path) -> None:
    """Phase 03C: matched eSpeak/Kokoro comparison exactly as the hashed spec states."""
    from .stream import Online, replay, check_trace
    from .limits import reserve, Output, Usage
    from . import speechsource as ss
    import numpy as np
    recorded = json.loads((root/"receipts/speechsource-spec.json").read_bytes())
    blob = SPEECH_SPEC.read_bytes()
    require(hashlib.sha256(blob).hexdigest()==recorded["sha256"],"specification changed")
    spec = json.loads(blob)
    plan = spec["streams"]
    require(plan==json.loads(json.dumps(ss.streams())) and len(plan)==192,"stream plan")
    usage = Usage()
    for path in sorted((root/"ledger").glob("charge-*.json")):
        usage = usage.charge(**json.loads(path.read_bytes()))
    require(usage.engineering==52,"engineering allowance")
    model = native_config(root,out)
    texts = sorted(ss.texts())
    stored = Output(out,40_000_000)
    caches,segments = {},{}
    # eSpeak: Phase 03B rules.
    exe,info = stock(root)
    cache,ledger = {},{}
    for i,text in enumerate(texts):
        runs = [resources.render_stock(exe,text,out/f"seg-{i}-{k}",info["sha"]) for k in (0,1)]
        require(runs[0]==runs[1],"nondeterministic render "+text)
        wav_blob,raw = runs[0]
        require(audio.native_pcm(wav_blob)==callback(root,text),"library PCM mismatch")
        segment,stats = audio.guard(audio.resample(wav_blob))
        ledger[text] = dict(stats,ipa=raw,edges=audio.edges(audio.read_native(wav_blob)),
                            native_sha256=hashlib.sha256(wav_blob).hexdigest(),ms=len(segment)/32)
        cache[text] = segment
    numeric = {t:ledger[t]["ipa"] for t in texts if all(w in ss.NUMBER_TOKENS for w in t.split())}
    audio.check_phones(numeric,primitives=True)
    caches["espeak"],segments["espeak"] = cache,ledger
    # Kokoro: source-specific rules, speed by duration only.
    tts,lexicon = kokoro(root,spec)
    words = {w for t in texts for w in t.split()}
    require(words<=lexicon.keys(),"kokoro lexicon coverage")
    attempts,chosen = {},None
    for speed in ss.SPEEDS:
        cache,ledger = {},{}
        for text in texts:
            renders = [tts.generate(text,sid=3,speed=speed) for _ in (0,1)]
            a,b = (np.asarray(r.samples,dtype=np.float32) for r in renders)
            segment,stats = audio.kokoro_pcm(a,renders[0].sample_rate)
            same = a.shape==b.shape and bool((a==b).all())
            diff = float(np.max(np.abs(a-b))) if a.shape==b.shape else None
            ledger[text] = dict(stats,ms=len(segment)/32,deterministic=same,max_abs_diff=diff,
                                second_samples=len(b),lexicon={w:lexicon[w] for w in text.split()})
            cache[text] = segment
        attempts[speed] = {t:v["ms"] for t,v in ledger.items()}
        if ss.choose_speed(attempts)==speed:
            chosen = speed
            break
    save(out/"kokoro-attempts.json",{str(k):v for k,v in attempts.items()})
    require(chosen is not None,"kokoro does not fit the layout at any prespecified speed")
    for text,segment in cache.items():
        stored.write("kokoro-"+hashlib.sha256(text.encode()).hexdigest()[:16]+".pcm",segment)
    caches["kokoro"],segments["kokoro"] = cache,ledger
    for src in ss.SOURCES:
        require(len(set(caches[src].values()))==len(caches[src]),"PCM collision "+src)
    save(out/"segments.json",dict(kokoro_speed=chosen,**segments))
    rows = {r["id"]:r for r in plan}
    clips,manifest = {},{}
    for r in plan:
        cache = caches[r["source"]]
        silent = 0 if r["answer"] else 320*((len(cache[rows[r["matched"]]["answer"]])+639)//640)
        clip = audio.compose_v2(tuple(r["context"]),r["phase"],r["answer"],cache,"timing",silent)
        manifest[r["id"]] = audio.verify_v2(tuple(r["context"]),r["phase"],r["answer"],cache,"timing",clip,silent)
        clips[r["id"]] = clip
    for r in plan:
        m = manifest[r["id"]]
        if r["matched"]:
            p = manifest[r["matched"]]
            require((m["onset"],m["end"],m["prefix_sha256"])==(p["onset"],p["end"],p["prefix_sha256"]),"matched negative")
        else:
            same = [x for x in plan if x["source"]==r["source"] and x["value"]==r["value"] and x["answer"]]
            bodies = {clips[x["id"]].pcm[2*clips[x["id"]].onset:2*clips[x["id"]].end] for x in same}
            require(len(bodies)==1,"answer PCM differs across conditions")
    total = sum(len(c.pcm)//2 for c in clips.values())
    require(total<=spec["budget"]["audio_seconds_max"]*16000,"engineering audio")
    save(out/"manifest.json",dict(spec_sha256=recorded["sha256"],kokoro_speed=chosen,total_samples=total,streams=manifest))
    results = []
    def decode(block):
        for r in [x for x in plan if x["block"]==block]:
            clip = clips[r["id"]]
            reserve(root/"ledger",kind="engineering",samples=len(clip.pcm)//2)
            stream = Online(model)
            require(not stream.ready() and not model.get_result(stream.state),"unclean initial state")
            raw = bytearray()
            def log(cutoff,steps,text):
                raw.extend((json.dumps([cutoff,steps,text])+"\n").encode())
            packets = replay(clip.pcm,lambda:stream,log)
            check_trace(packets,len(clip.pcm)//2)
            stored.write(f"{r['id']}.jsonl",bytes(raw))
            spoken = r["value"]
            result = ss.extended(packets,clip.onset,clip.end,spoken,tuple(r["context"]))
            results.append(dict(r,result=result,service_s=sum(p.end_ns-p.start_ns for p in packets)/1e9,
                                pcm_sha256=manifest[r["id"]]["sha256"]))
    decode(1)
    stopped = ss.early_stop([x for x in results if x["source"]=="kokoro"],spec["criteria"])
    if not stopped:
        decode(2)
    save(out/"speechsource.json",dict(spec_sha256=recorded["sha256"],kokoro_speed=chosen,stopped=stopped,
                                       decision=ss.decide(results,spec["criteria"],stopped),
                                       tables={src:ss.table([x for x in results if x["source"]==src]) for src in ss.SOURCES},
                                       paired=ss.paired(results),streams=results))


REACH_SPEC = Path("configs/contextreach-03d.json")


def contextreach(root: Path, out: Path) -> None:
    """Phase 03D: 24 homophone control decodes with a finalized (flushed) endpoint."""
    from .stream import Online, replay, check_trace
    from .limits import reserve, Output, Usage
    from . import contextreach as cr
    import numpy as np
    recorded = json.loads((root/"receipts/contextreach-spec.json").read_bytes())
    blob = REACH_SPEC.read_bytes()
    require(hashlib.sha256(blob).hexdigest()==recorded["sha256"],"specification changed")
    spec = json.loads(blob)
    plan = spec["streams"]
    require(plan==json.loads(json.dumps(cr.streams())) and len(plan)==24,"stream plan")
    usage = Usage()
    for path in sorted((root/"ledger").glob("charge-*.json")):
        usage = usage.charge(**json.loads(path.read_bytes()))
    require(usage.controls==0 and usage.engineering==244,"control allowance")
    model = native_config(root,out)
    pieces = {line.split()[0] for line in (root/"model/tokens.txt").read_text(encoding="utf-8").splitlines() if line.split()}
    words = cr.check_words(pieces)
    tts,lexicon = kokoro(root,json.loads(SPEECH_SPEC.read_bytes()))
    texts = sorted(cr.texts())
    require({w for t in texts for w in t.split()}|{w for p,_ in cr.PAIRS for w in p}<=lexicon.keys(),"kokoro lexicon coverage")
    for (a,b),_ in cr.PAIRS:
        require(lexicon[a]==lexicon[b],"lexicon homophone "+a)
    stored = Output(out,20_000_000)
    cache,ledger = {},{}
    for text in texts:
        renders = [tts.generate(text,sid=cr.SID,speed=cr.SPEED) for _ in (0,1)]
        a,b = (np.asarray(r.samples,dtype=np.float32) for r in renders)
        segment,stats = audio.kokoro_pcm(a,renders[0].sample_rate)
        ledger[text] = dict(stats,ms=len(segment)/32,slot_ms=cr.slot_ms(segment),
                            deterministic=a.shape==b.shape and bool((a==b).all()),second_samples=len(b),
                            lexicon={w:lexicon[w] for w in text.split()})
        cache[text] = segment
        stored.write("kokoro-"+hashlib.sha256(text.encode()).hexdigest()[:16]+".pcm",segment)
    distant = cr.choose_distant({t:ledger[t]["slot_ms"] for t in cr.DISTANT_V2})
    save(out/"segments.json",dict(distant=distant,word_checks=words,segments=ledger))
    require(distant is not None,"no distant filler fits")
    clips = cr.build(cache,distant)
    manifest = cr.verify(cache,distant,clips)
    total = sum(len(c.pcm)//2 for c in clips.values())
    require(total<=24*8*16000,"control audio")
    save(out/"manifest.json",dict(spec_sha256=recorded["sha256"],distant=distant,total_samples=total,streams=manifest))
    results = []
    for r in plan:
        clip = clips[r["id"]]
        reserve(root/"ledger",kind="control",samples=len(clip.pcm)//2)
        stream = Online(model)
        require(not stream.ready() and not model.get_result(stream.state),"unclean initial state")
        raw,updates = bytearray(),[]
        def log(cutoff,steps,text):
            raw.extend((json.dumps([cutoff,steps,text])+"\n").encode())
            for t in steps:
                updates.append((cutoff,t))
        tokens = []
        original = stream.step
        def step():
            text = original()
            tokens.append(model.get_result_as_json_string(stream.state))
            return text
        stream.step = step
        packets = replay(clip.pcm,lambda:stream,log)
        check_trace(packets,len(clip.pcm)//2)
        stream.state.input_finished()
        eof = []
        while stream.ready():
            require(len(eof)<64,"decoder not draining")
            eof.append(stream.step())
        raw.extend((json.dumps(["eof",eof,eof[-1] if eof else packets[-1].text])+"\n").encode())
        stored.write(f"{r['id']}.jsonl",bytes(raw))
        stored.write(f"{r['id']}.tokens.jsonl",("\n".join(tokens)+"\n").encode())
        result = cr.score(updates,eof,clip.onset,clip.end,tuple(r["words"]),{p.cutoff:p.text for p in packets})
        results.append(dict(r,score=result,service_s=sum(p.end_ns-p.start_ns for p in packets)/1e9,
                            pcm_sha256=manifest[r["id"]]["sha256"]))
    save(out/"contextreach.json",dict(spec_sha256=recorded["sha256"],distant=distant,
                                       evaluation=cr.evaluate(results),streams=results))


def run(root: Path,stage: str,out: Path) -> None:
    if stage=="render":
        render(root,out)
    elif stage=="inspect":
        collect(root,out,True)
    elif stage=="verify":
        verify(root,out)
    elif stage=="bootstrap":
        numerical(root,out)
    elif stage=="smoke":
        smoke(root,out)
    elif stage=="audit":
        audit(root,out)
    elif stage=="lexicon":
        lexicon(root,out)
    elif stage=="feasibility":
        feasibility(root,out)
    elif stage=="answerslot":
        answerslot(root,out)
    elif stage=="controlmaterial":
        controlmaterial(root,out)
    elif stage=="speechsource":
        speechsource(root,out)
    elif stage=="contextreach":
        contextreach(root,out)
    else:
        raise ValueError(stage)
