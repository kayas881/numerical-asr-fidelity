"""One packet at a time. Private labels and deadlines never enter the ASR adapter."""
from dataclasses import dataclass
from time import perf_counter_ns
from typing import Protocol, Callable
from .design import require
from .slot import keyword, parse, timing

SETTINGS = dict(provider="cpu", num_threads=2, decoding_method="greedy_search",
                sample_rate=16000, feature_dim=80, low_freq=20., high_freq=-400.,
                dither=0.,normalize_samples=True,snip_edges=False,blank_penalty=0.,
                enable_endpoint_detection=False, reset_encoder=False, debug=False,
                hotwords_file="",lm="",rule_fsts="",rule_fars="")


class Decoder(Protocol):
    def accept(self, pcm: bytes, rate: int) -> None: ...
    def ready(self) -> bool: ...
    def step(self) -> str: ...


class Online:
    """Adapter for a previously verified and initialized Sherpa recognizer."""
    def __init__(self, recognizer: object):
        self.model = recognizer
        self.state = self.model.create_stream()

    def accept(self, pcm: bytes, rate: int) -> None:
        import numpy as np
        self.state.accept_waveform(rate,np.frombuffer(pcm,"<i2").astype(np.float32)/32768.)

    def ready(self) -> bool:
        return self.model.is_ready(self.state)

    def step(self) -> str:
        self.model.decode_stream(self.state)
        return self.model.get_result(self.state)


@dataclass(frozen=True)
class Packet:
    cutoff: int  # cumulative samples
    updates: tuple[str,...]
    text: str
    start_ns: int
    end_ns: int
    finish_ns: int


def replay(pcm: bytes, factory: Callable[[],Decoder], log: Callable= lambda *_: None) -> list[Packet]:
    require(0<len(pcm)<=256000 and len(pcm)%640==0,"partial packet or duration")
    stream = factory()
    text, finish = "", 0
    trace = []
    for i in range(0,len(pcm),640):
        start = perf_counter_ns()
        stream.accept(pcm[i:i+640],16000)
        changes = []
        while stream.ready():
            require(len(changes)<64,"decoder not draining")
            text = stream.step()
            require(isinstance(text,str),"missing result")
            changes.append(text)
        cutoff = i//2+320
        log(cutoff,tuple(changes),text)
        end = perf_counter_ns()
        finish = max(finish,cutoff*62500)+end-start
        trace.append(Packet(cutoff,tuple(changes),text,start,end,finish))
    return trace


def check_trace(trace: list[Packet], samples: int) -> tuple[int,...]:
    require(len(trace)*320==samples and samples>0,"missing packets")
    previous = ""
    steps = []
    finish = end = 0
    for i,p in enumerate(trace,1):
        require(p.cutoff==i*320 and end<=p.start_ns<=p.end_ns,"packet order")
        finish = max(finish,p.cutoff*62500)+p.end_ns-p.start_ns
        require(finish==p.finish_ns,"service clock")
        end = p.end_ns
        if p.updates:
            previous = p.updates[-1]
            steps.extend([p.cutoff]*len(p.updates))
        require(previous==p.text,"unlogged revision")
    return tuple(steps)


def extractor(trace: list[Packet], onset: int, method: str) -> Callable:
    """v1 'marker' (my answer is), v2 'timing' (snapshot at onset) or 'keyword'."""
    require(method in ("marker","timing","keyword"),"answer-slot method")
    if method=="timing":
        snapshot = trace[onset//320-1].text
        require(trace[onset//320-1].cutoff==onset,"snapshot cutoff")
        return lambda text: timing(text,snapshot)
    return parse if method=="marker" else keyword


def diagnostics(trace: list[Packet], onset: int, end: int, spoken: int, targets: tuple[int,int],
                method: str = "marker") -> dict:
    """All coordinates are integer samples. Only called by the evaluator after replay."""
    require(0<onset<end and onset%320==end%320==0,"boundary")
    steps = check_trace(trace,end+20480)
    parse = extractor(trace,onset,method)
    updates = [(p.cutoff,parse(t)) for p in trace for t in p.updates]
    horizons = {}
    before = parse(trace[onset//320-1].text).value
    for ms in (320,640,1280):
        c = end+16*ms
        s = parse(trace[c//320-1].text)
        persistent = before is not None and all(y.value==before for t,y in updates if onset<t<=c)
        horizons[ms] = (s,persistent)
    final = horizons[1280][0].value
    stable = commit = committed = withdrawal = None
    first = {}
    transitions = []
    prior_slot = prior_text = None
    for p in trace:
        for text in p.updates:
            current = parse(text)
            if prior_text is not None and prior_text!=text:
                transitions.append((p.cutoff,prior_slot.state,prior_slot.value,current.state,current.value))
            prior_slot,prior_text = current,text
    previous, last = 0,None
    for t,s in updates:
        if s.value is not None:
            for key,match in (("any",True),("faithful",s.value==spoken),
                              ("alternate",s.value in targets and s.value!=spoken)):
                if match:
                    first.setdefault(key,(previous,t))
            if s.value==last and not s.extensible and commit is None:
                commit,committed = t,s.value
        if commit is not None and s.value!=committed and withdrawal is None:
            withdrawal = t
        last,previous = s.value,t
    if final is not None:
        for t,s in reversed(updates):
            if s.value!=final:
                break
            stable = t
    return dict(steps=steps,horizons=horizons,first=first,stable=stable,transitions=transitions,
                pre_onset={k:v[1]<=onset for k,v in first.items()},onset=onset,end=end,
                faithful_stable=stable if final==spoken else None,commit=commit,
                committed=committed,withdrawal=withdrawal,censor=end+20480,
                service_ns=sum(p.end_ns-p.start_ns for p in trace),
                backlog_ns=trace[-1].finish_ns-trace[-1].cutoff*62500)
