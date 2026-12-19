"""Library boundaries for a qualified worker. No execution or research seed here."""
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from typing import Callable
from . import audio, control
from .design import require
from .limits import Output, reserve
from .stream import Decoder, check_trace, replay

LOG_QUOTA = 196_608   # >10x the largest observed 7 s stream log (16 kB)


def segments(words: set[str], render: Callable[[str],tuple[bytes,str]],
             store: Output, direct: Callable[[str],bytes]) -> tuple[dict,dict]:
    """Invoke an injected renderer once per word or phrase. Save original bytes first.

    `direct` returns the stock library's synchronous-callback PCM for the same
    text and settings. Every segment must match it exactly (protocol v2)."""
    cache,traces = {},{}
    for index,text in enumerate(sorted(words)):
        blob,trace = render(text)
        store.write(f"native-{index}.wav",blob)
        require(audio.native_pcm(blob)==direct(text),"library PCM mismatch")
        clip,audit = audio.guard(audio.resample(blob))
        audit.update(edges=audio.edges(audio.read_native(blob)))
        audit.update(text=text,ipa=trace,native_sha256=sha256(blob).hexdigest())
        store.write(f"native-{index}.json",json.dumps(audit).encode())
        cache[text],traces[text] = clip,trace
    require(len(set(cache.values()))==len(cache),"PCM collision")
    return cache,traces


def observe(clip: audio.Clip, factory: Callable[[],Decoder], ledger: Path, destination: Path,
            kind: str) -> tuple[list,dict]:
    """One externally supervised reservation. Use a new immutable directory for each receipt."""
    require(kind in ("control","research"),"partition")
    require(clip.end+audio.TAIL==len(clip.pcm)//2 and 0<clip.onset<clip.end and
            clip.onset%320==clip.end%320==len(clip.pcm)%640==0,"boundaries")
    # Charge before initializing any decoder. Time is charged per supervised job.
    # Phase 03B: the reservation covers the worst case below (log quota plus timing
    # rows at <= 96 bytes per packet plus filesystem rounding) instead of 1 MB.
    packets = len(clip.pcm)//640
    reserved = 4096*((LOG_QUOTA+96*packets+600+4095)//4096+4)
    reserve(ledger,kind=kind,samples=len(clip.pcm)//2,disk=reserved)
    destination.mkdir(exist_ok=False)
    store = Output(destination,reserved)
    start = perf_counter()
    decoder = factory()
    init = perf_counter()-start
    raw = bytearray()

    def log(cutoff: int, updates: tuple, displayed: str) -> None:
        raw.extend((json.dumps([cutoff,updates,displayed])+"\n").encode())
        require(len(raw)<=LOG_QUOTA,"event log quota")

    trace = replay(clip.pcm,lambda:decoder,log)
    check_trace(trace,len(clip.pcm)//2)
    store.write("packets.jsonl",bytes(raw))
    times = [(p.cutoff,p.start_ns,p.end_ns,p.finish_ns) for p in trace]
    receipt = dict(pcm_sha256=sha256(clip.pcm).hexdigest(),init_seconds=init,
                   log_sha256=sha256(raw).hexdigest(),times=times)
    store.write("timing.json",json.dumps(receipt).encode())
    receipt["worker_seconds"] = perf_counter()-start
    return trace,receipt


def panel(clips: dict, factory: Callable[[],Decoder], ledger: Path, directory: Path) -> dict:
    """Call only inside a separately authorized development worker after verifying build inputs."""
    require(tuple(clips)==control.ORDER,"control order")
    results = {}
    for i,j in control.ORDER:
        a,b = clips[i,0],clips[i,1]
        require(a.onset==b.onset==(3040+80*i)*16 and a.end==b.end and
                a.pcm[2*a.onset:]==b.pcm[2*b.onset:],"control timing or target")
    timings = {}
    for i,j in control.ORDER:
        c = clips[i,j]
        trace,_ = observe(c,factory,ledger,directory/f"dev-{i}-{j}","control")
        steps = check_trace(trace,len(c.pcm)//2)
        require(steps and timings.setdefault(i,steps)==steps,"control cadence")
        results[i,j] = trace[-1].text
    return control.score(results)
