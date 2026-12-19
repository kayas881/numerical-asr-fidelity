"""Signal checks and assembly. All offsets are sample frames, PCM is little-endian."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import log10
from array import array
import re
import sys
import unicodedata
import wave
from .design import require, Family, spelling
from .audit import LOOKUP, check_plan

RATE = 16000
TAIL = 20480
SLOTS = ((160,1000),(1160,480),(1640,800),(2440,480),(2920,800))
IPA = dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen twenty thirty forty fifty sixty seventy eighty plus minus then my answer is".split(),
               "wʌn tu θɹi fɔɹ faɪv sɪks sɛvə?n eɪt naɪn tɛn [ɪə]lɛvə?n twɛlv θɝtin fɔɹtin fɪftin sɪkstin sɛvə?ntin twɛnt?i θɝti fɔɹti fɪfti sɪksti sɛvə?nti eɪti plʌs maɪnəs ðɛn maɪ [æɑ]nsɚ ɪz".split(),strict=True))


def normalize(trace: str) -> str:
    # 1.52.0 --ipa=3 emits a joiner inside multi-codepoint phonemes.
    # Retain unexpected format characters, so the lexical check rejects them.
    return re.sub("[ˈˌːˑ͜͡_\\s\\u200d]","",unicodedata.normalize("NFC",trace))


STOCK_FORMS = {
    # Exact normalized traces, bound to the observed lexical item.
    "eleven": "ᵻlɛvən", "thirteen": "θɜtin", "thirty": "θɜɾi",
    "my answer is": "maɪænsɚɹɪz",
}


def check_phones(traces: dict[str,str], *, primitives: bool=False) -> None:
    seen = set()
    for text,raw in traces.items():
        observed = normalize(raw)
        require(text in LOOKUP or text in ("plus","minus","then","my answer is") or
                (primitives and text in IPA and text.endswith("ty")),"spelling")
        words = []
        for w in text.split():
            p = IPA[w].replace("θɝ","θ(?:ɝ|ɜɹ)").replace("ɚ","(?:ɚ|əɹ)")
            p = p.replace("ɔ","[ɔo]").replace("ɹ","[ɹr]").replace("eɪ","[eɛ]ɪ").replace("ʌ","[ʌɐ]")
            if w.endswith("ty"):
                p = re.sub(r"t(\??)i$",r"[tɾ]\1i",p)
            words.append(f"(?:{p}|{STOCK_FORMS[w]})" if w in STOCK_FORMS else p)
        require(bool(observed) and (bool(re.fullmatch("".join(words),observed)) or observed==STOCK_FORMS.get(text)), "pronunciation "+text)
        require(observed not in seen,"phoneme collision")
        seen.add(observed)


def level(samples: array) -> float:
    ratio = sum(v*v for v in samples)/(len(samples)*32768**2)
    return 10*log10(ratio) if ratio else float("-inf")


EDGE = 111         # 5 ms at 22,050 Hz, rounded up
EDGE_DB = -30.     # original protocol edge level
EDGE_PEAK = 1036   # floor(32768*10**(-30/20)): the same level as one sample


def edges(pcm: array) -> dict:
    """Protocol v2 edge rule (Phase 03A).

    Warning, kept from the original protocol: 5 ms RMS above -30 dBFS at the
    onset or tail. The stock engine starts vowels and nasals without a leading
    pause, so the onset warning alone is not evidence of loss.
    Hard checks: (1) click screen: the file is implicitly preceded by silence,
    so the first sample is the size of the jump into the signal; above -30 dBFS
    is a discontinuity whatever its cause. (2) final pause: the CLI is run with
    the engine's default end-of-utterance pause, so the last 5 ms must be exact
    digital zero; a cut into non-silent audio removes that pause. Engine-specific:
    revisit for any other synthesizer. Neither check can detect samples missing
    from a quiet onset; only the direct library comparison covers loss between
    engine and file, and nothing here covers loss inside the engine.
    """
    head,tail = level(pcm[:EDGE]),level(pcm[-EDGE:])
    require(abs(pcm[0])<=EDGE_PEAK,"onset discontinuity")
    require(not any(pcm[-EDGE:]),"missing final pause")
    return dict(first_db=head,last_db=tail,onset_warning=head>EDGE_DB,tail_warning=tail>EDGE_DB,
                first_sample=pcm[0],last_sample=pcm[-1])


def read_native(blob: bytes) -> array:
    require(sys.byteorder=="little" and blob[:4]==b"RIFF" and int.from_bytes(blob[4:8],"little")+8==len(blob),"RIFF length")
    with wave.open(BytesIO(blob),"rb") as w:
        require((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())==(1,2,22050,"NONE"),"native format")
        count = w.getnframes()
        pcm = array("h",w.readframes(count))
    require(len(pcm)==count and count>222,"short read")
    require(min(pcm)>-32768 and max(pcm)<32767,"native clipping")
    edges(pcm)
    return pcm


def native_pcm(blob: bytes) -> bytes:
    """Sample bytes of a validated native WAV, for direct library comparison."""
    return read_native(blob).tobytes()


def resample(blob: bytes) -> bytes:
    import numpy as np
    import scipy
    from scipy.signal import resample_poly
    require(np.__version__=="1.26.4" and scipy.__version__=="1.13.1","signal pins")
    source = np.asarray(read_native(blob),dtype=np.float64)/32768.
    y = resample_poly(source,320,441,window=("kaiser",5.),padtype="constant",cval=0.)
    require(np.isfinite(y).all() and np.max(np.abs(y))<1.,"nonfinite or saturation")
    q = np.rint(y*32768)
    require(q.min()>-32768 and q.max()<32767,"clipped after rounding")
    return q.astype("<i2").tobytes()


def guard(pcm: bytes) -> tuple[bytes,dict]:
    data = array("h",pcm)
    require(bool(data) and min(data)>-32768 and max(data)<32767,"invalid peak")
    first = next((i for i,v in enumerate(data) if abs(v)>=32),len(data))
    end = next((i for i in range(len(data),0,-1) if abs(data[i-1])>=32),0)
    require(end-first>=960 and level(data[first:end])>=-45,"empty, faint or short")
    lo,hi = first-320,end+320
    final = bytes(2*max(-lo,0))+pcm[2*max(0,lo):2*hi]+bytes(2*max(0,hi-len(data)))
    return final,dict(first=first,end=end,native_resampled=len(data),guard_start=lo,guard_stop=hi,
                      peak=max(map(abs,data)),rms_db=level(data[first:end]),sha256=sha256(final).hexdigest())


def pad(segment: bytes, ms: int) -> bytes:
    require(0<len(segment)<=ms*32 and len(segment)%2==0,"slot overflow")
    return segment.ljust(ms*32,b"\0")


def answer(segment: bytes) -> bytes:
    require(0<len(segment)<=44800,"target overflow")
    return pad(segment,((len(segment)+639)//640)*20)


@dataclass(frozen=True)
class Clip:
    pcm: bytes
    onset: int
    end: int


def compose(words: tuple[str,...], phase: int, carrier: str, cache: dict[str,bytes]) -> Clip:
    require(phase in (0,80,160,240) and len(words) in (0,5),"phase or context")
    prefix = bytes((160+phase)*32)
    if words:
        prefix += b"".join(pad(cache[w],m) for w,(_,m) in zip(words,SLOTS))
    else:
        prefix += bytes(3560*32)
    prefix += bytes(240*32)+pad(cache["my answer is"],900)+bytes(100*32)
    utterance = prefix+answer(cache[carrier])
    return Clip(utterance+bytes(2*TAIL),len(prefix)//2,len(utterance)//2)


def verify_group(plan: dict, phase: int, carrier: str, cache: dict[str,bytes], clips: dict[str,Clip]) -> dict:
    """Independently reconstruct by absolute offsets, including silence and guards."""
    require(set(plan)==set(clips)=={"MA","MB","LA","LB","N"} and phase in (0,80,160,240),"contexts")
    number = cache[carrier]
    o = (4960+phase)*16
    t = o+320*((len(number)+639)//640)
    require(0<t-o<=22400 and t+TAIL<=126080,"target duration")
    require(len(set(cache.values()))==len(cache),"PCM collision")
    report = {}
    for k,c in clips.items():
        require((c.onset,c.end,len(c.pcm))==(o,t,(t+TAIL)*2),"length or phase")
        expected = bytearray(len(c.pcm))
        entries = [(3960,900,"my answer is"),(4960,1400,carrier)]
        if k!="N":
            entries += list(zip((160,1160,1640,2440,2920),(1000,480,800,480,800),plan[k],strict=True))
        metrics = []
        last = None
        for start,cap,word in sorted(entries):
            b = cache[word]
            require(0<len(b)<=cap*32 and not len(b)%2,"segment length")
            i = (start+phase)*32
            expected[i:i+len(b)] = b
            a = array("h",b)
            require(guard(b)[0]==b,"unguarded segment")
            first = i//2+320
            metrics.append(dict(onset=i//2,sha256=sha256(b).hexdigest(),samples=len(a),
                                active=sum(abs(x)>=32 for x in a),energy=sum(x*x for x in a)/32768**2,
                                gap=None if last is None else first-last))
            last = i//2+len(a)-320
        require(c.pcm==expected,"sample mismatch")
        report[k] = dict(segments=metrics,sha256=sha256(c.pcm).hexdigest(),
                         continuation=sha256(c.pcm[(3960+phase)*32:]).hexdigest())
    require(len({v["continuation"] for v in report.values()})==1,"response mismatch")
    for side in "AB":
        a,b = (clips[k+side].pcm for k in "ML")
        for lo,hi in ((0,1160),(1640,2440),(2920,4960)):
            sl = slice(0 if not lo else (lo+phase)*32,(hi+phase)*32)
            require(a[sl]==b[sl],"confounded context")
    return report


def build_family(f: Family, phase: int, cache: dict[str,bytes], traces: dict[str,str]) -> tuple[dict,dict]:
    plan = f.plan()
    check_plan(f,plan,f.answers)
    words = {w for row in plan.values() for w in row} | {"my answer is"}
    words.update(spelling(v) for v in f.answers.values())
    require(words<=cache.keys() and cache.keys()==traces.keys(),"segment ledger")
    check_phones(traces)
    clips,records = {},{}
    for role,n in f.answers.items():
        target = spelling(n)
        require(LOOKUP.get(target)==n,"reference round trip")
        group = {arm:compose(row,phase,target,cache) for arm,row in plan.items()}
        records[role] = verify_group(plan,phase,target,cache,group)
        clips.update({(f.x,k,role):v for k,v in group.items()})
    return clips,records


# ---- Protocol v2 (Phase 03B) answer-slot construction ------------------------
# Every method keeps the v1 timeline: context slots end at 3,720 ms, the answer
# starts at 4,960 ms (+ phase). Method 'timing' leaves 240+900+100 ms silent;
# 'keyword' puts "the answer is" in the 900 ms marker slot; 'marker' is v1.
MARKERS = {"marker": "my answer is", "keyword": "the answer is", "timing": None}
ONSET = 4960


def compose_v2(words: tuple[str,...], phase: int, carrier: str | None, cache: dict[str,bytes],
               method: str, silent: int = 0) -> Clip:
    """carrier=None builds a silent-answer negative control whose answer slot is
    `silent` samples of digital zero (the padded length of its matched answer)."""
    require(phase in (0,80,160,240) and len(words) in (0,5) and method in MARKERS,"phase, context or method")
    prefix = bytes((160+phase)*32)
    if words:
        prefix += b"".join(pad(cache[w],m) for w,(_,m) in zip(words,SLOTS))
    else:
        prefix += bytes(3560*32)
    mark = MARKERS[method]
    prefix += bytes(240*32)+(pad(cache[mark],900) if mark else bytes(900*32))+bytes(100*32)
    require(len(prefix)==(ONSET+phase)*32,"onset")
    if carrier is None:
        require(0<silent<=22400 and silent%320==0,"silent answer length")
        body = bytes(2*silent)
    else:
        require(silent==0,"silent length with answer")
        body = answer(cache[carrier])
    utterance = prefix+body
    return Clip(utterance+bytes(2*TAIL),len(prefix)//2,len(utterance)//2)


def verify_v2(words: tuple[str,...], phase: int, carrier: str | None, cache: dict[str,bytes],
              method: str, clip: Clip, silent: int = 0) -> dict:
    """Independent reconstruction by absolute offsets (not via compose_v2)."""
    o = (ONSET+phase)*16
    length = silent if carrier is None else 320*((len(cache[carrier])+639)//640)
    t = o+length
    require((clip.onset,clip.end,len(clip.pcm))==(o,t,2*(t+TAIL)) and t+TAIL<=126080,"length or phase")
    expected = bytearray(len(clip.pcm))
    entries = list(zip((160,1160,1640,2440,2920),(1000,480,800,480,800),words,strict=True)) if words else []
    if MARKERS[method]:
        entries.append((3960,900,MARKERS[method]))
    if carrier is not None:
        entries.append((ONSET,1400,carrier))
    segments = []
    for start,cap,word in sorted(entries):
        b = cache[word]
        require(0<len(b)<=cap*32 and not len(b)%2 and guard(b)[0]==b,"segment length or guard")
        i = (start+phase)*32
        expected[i:i+len(b)] = b
        segments.append(dict(word=word,onset=i//2,samples=len(b)//2,sha256=sha256(b).hexdigest()))
    require(clip.pcm==expected,"sample mismatch")
    require(not any(clip.pcm[2*o:]) if carrier is None else True,"silent answer not silent")
    return dict(onset=o,end=t,samples=len(clip.pcm)//2,segments=segments,sha256=sha256(clip.pcm).hexdigest(),
                prefix_sha256=sha256(clip.pcm[:2*o]).hexdigest())


def build_family_v2(p, cache: dict[str,bytes], traces: dict[str,str], method: str = "timing") -> tuple[dict,dict]:
    """All streams of one planned v2 family (design.Planned), keyed by stream id,
    each independently reconstructed; v1 arm identity checks carried over."""
    from .design import ARMS, stream_id
    f = p.family
    plan = f.plan()
    check_plan(f,plan,f.answers)
    words = {w for row in plan.values() for w in row}|({MARKERS[method]} if MARKERS[method] else set())
    words.update(spelling(f.answers[r]) for r in p.responses)
    require(words<=cache.keys() and words<=traces.keys(),"segment ledger")
    check_phones({w:traces[w] for w in words if w in IPA or w in LOOKUP})
    clips,records = {},{}
    for role in p.responses:
        target = spelling(f.answers[role])
        require(LOOKUP.get(target)==f.answers[role],"reference round trip")
        group = {arm:compose_v2(plan[arm],p.phase,target,cache,method) for arm in ARMS}
        rec = {arm:verify_v2(plan[arm],p.phase,target,cache,method,c) for arm,c in group.items()}
        require(len({(r["onset"],r["end"]) for r in rec.values()})==1,"arm timing")
        tail = (3720+p.phase)*32
        require(len({c.pcm[tail:] for c in group.values()})==1,"response mismatch")
        for side in "AB":
            a,b = group["M"+side].pcm,group["L"+side].pcm
            for lo,hi in ((0,1160),(1640,2440),(2920,ONSET)):
                sl = slice(0 if not lo else (lo+p.phase)*32,(hi+p.phase)*32)
                require(a[sl]==b[sl],"confounded context")
        for arm,c in group.items():
            sid = stream_id(p.id,arm,role)
            clips[sid],records[sid] = c,rec[arm]
    return clips,records


KOKORO_RATE = 24000
KOKORO_EDGE = 120                 # 5 ms at 24,000 Hz
KOKORO_EDGE_PEAK = 10**(-30/20)   # -30 dBFS


def kokoro_pcm(samples, rate: int) -> tuple[bytes,dict]:
    """Kokoro-specific validation (Phase 03C), then 24,000 to 16,000 Hz and the common guard."""
    import numpy as np
    import scipy
    from scipy.signal import resample_poly
    require(np.__version__=="1.26.4" and scipy.__version__=="1.13.1","signal pins")
    x = np.asarray(samples,dtype=np.float64)
    require(rate==KOKORO_RATE and x.ndim==1 and len(x)>2*KOKORO_EDGE,"kokoro format")
    require(bool(np.isfinite(x).all()) and float(np.max(np.abs(x)))<1.,"kokoro nonfinite or clipped")
    head,tail = float(np.max(np.abs(x[:KOKORO_EDGE]))),float(np.max(np.abs(x[-KOKORO_EDGE:])))
    require(head<KOKORO_EDGE_PEAK and tail<KOKORO_EDGE_PEAK,"kokoro truncated edge")
    y = resample_poly(x,2,3,window=("kaiser",5.),padtype="constant",cval=0.)
    q = np.rint(y*32768)
    require(bool(np.isfinite(y).all()) and q.min()>-32768 and q.max()<32767,"clipped after rounding")
    segment,stats = guard(q.astype("<i2").tobytes())
    return segment,dict(stats,native_samples=len(x),edge_head_db=20*np.log10(max(head,1e-12)),
                        edge_tail_db=20*np.log10(max(tail,1e-12)),
                        native_sha256=sha256(np.asarray(samples,dtype="<f4").tobytes()).hexdigest())
