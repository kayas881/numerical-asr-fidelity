"""Development panel only. No arithmetic labels or answer parser."""
from hashlib import sha256
import re
from .audio import Clip, TAIL, answer, guard, normalize
from .design import require

PAIRS = (
    (("flour","flower"), ("The baker sifted the","The gardener watered the")),
    (("sea","see"), ("The sailor crossed the","Open your eyes and you can")),
    (("write","right"), ("Pick up a pen and","At the corner turn")),
    (("knight","night"), ("The king rewarded the","The moon shines at")),
)
# Protocol v2 proposal (Phase 03A), design data only; no builder or scorer yet.
# Ordered candidates: (rendered spelling, other spelling), cue for each spelling.
# The first six pairs passing the non-ASR checks in docs/PHASE_03A_REPORT.md form
# the panel. Words before the target are identical within a pair; only the cue
# noun phrase differs, at a near and a distant position.
CANDIDATES_V2 = (
    (("flour","flower"),("the baker","the gardener")),
    (("sail","sale"),("the sailor","the shopkeeper")),
    (("knight","night"),("the king","the astronomer")),
    (("hare","hair"),("the hunter","the barber")),
    (("piece","peace"),("the chess player","the diplomat")),
    (("tail","tale"),("the vet","the storyteller")),
    (("steak","stake"),("the butcher","the camper")),
    (("pear","pair"),("the fruit seller","the shoemaker")),
)
NEAR_V2 = "would think about the"
# Phase 03A distant fillers (4.53-5.75 s) were too long, and "evening" primes
# "night" in the knight/night pair. Phase 03B candidates: neutral, no time of
# day, no number words or number homophones, no panel words or associates.
DISTANT_V2 = (
    "said that once all of his other work was finished he would think about the",
    "said that when everything else was finally done he would think about the",
    "said that as soon as everything else was done he would think about the",
    "said that after all of his other work was done he would think about the",
    "said that when his other work was finally finished he would think about the",
)
PANEL_V2 = 6                 # first six candidate pairs
CUE_SLOT = 900               # ms, cue right-aligned
TARGET_DISTANCE = 3800       # ms, x slot end to answer onset in the v2 arithmetic layout
_BANNED = set("""one won two to too three four for fore five six seven eight ate nine ten
evening night morning day dusk dawn noon supper dinner breakfast lunch bread garden boat sea
ship shop king castle star sky hunter rabbit barber chess war story animal dog cat meat fire
tent fruit shoe shoes""".split())


def filler_suitable(text: str) -> bool:
    """Prospective linguistic screen (no recognition): lowercase words only, ends
    with the shared near filler, no banned word, no panel word or cue word."""
    words = text.split()
    panel = {w for (pair,cues) in CANDIDATES_V2 for w in pair+tuple(" ".join(cues).split())}-{"the"}
    return (text==" ".join(words) and all(w.isalpha() and w.islower() for w in words)
            and text.endswith(NEAR_V2) and not (set(words)&(_BANNED|panel)))


def choose_distant(slot_ms: dict[str,int]) -> str:
    """Closest cue-to-target distance (80 + filler slot + 100 ms) to TARGET_DISTANCE;
    ties go to the earlier candidate. Uses durations only."""
    require(set(slot_ms)==set(DISTANT_V2) and all(filler_suitable(t) for t in DISTANT_V2),"filler candidates")
    return min(DISTANT_V2,key=lambda t:(abs(80+slot_ms[t]+100-TARGET_DISTANCE),DISTANT_V2.index(t)))


def build_v2(cache: dict[str,bytes], ipa: dict[str,str], pieces: set[str], distant: str) -> dict:
    """24 control clips: pair i < 6, side j (0: first spelling's cue), distance
    near/distant. Target rendered once (first spelling); no decoding here."""
    require(distant in DISTANT_V2,"distant filler")
    out = {}
    for i,((first,second),cues) in enumerate(CANDIDATES_V2[:PANEL_V2]):
        require(bool(normalize(ipa[first])) and normalize(ipa[first])==normalize(ipa[second]),"not homophones")
        require(cache[first]==cache[second],"homophone PCM differs")
        require(all(representable(w,pieces) for w in (first,second)),"vocabulary")
        phase = 80*(i%4)
        target = answer(cache[first])
        for dist,filler in (("near",NEAR_V2),("distant",distant)):
            body = cache[filler]
            body = body+bytes((-len(body))%640)            # 20 ms multiple
            for j,cue in enumerate(cues):
                c = cache[cue]
                require(guard(c)[0]==c and len(c)<=CUE_SLOT*32,"cue slot")
                pcm = bytes((160+phase)*32)+c.rjust(CUE_SLOT*32,b"\0")+bytes(80*32)+body+bytes(100*32)
                onset = len(pcm)//2
                pcm += target
                end = len(pcm)//2
                pcm += bytes(2*TAIL)
                require(len(pcm)<=8*32000 and onset%320==end%320==0,"control duration")
                out[i,j,dist] = Clip(pcm,onset,end)
    for i in range(PANEL_V2):
        for dist in ("near","distant"):
            a,b = out[i,0,dist],out[i,1,dist]
            cue_end = 2*(160+80*(i%4)+CUE_SLOT)*16
            require((a.onset,a.end,len(a.pcm))==(b.onset,b.end,len(b.pcm)),"control timing")
            require(a.pcm[cue_end:]==b.pcm[cue_end:],"filler or target differs")
            require(a.pcm[:cue_end]!=b.pcm[:cue_end],"cue identical")
        require(out[i,0,"near"].pcm[2*out[i,0,"near"].onset:]==out[i,0,"distant"].pcm[2*out[i,0,"distant"].onset:],
                "target differs across distance")
    return out


ORDER = tuple(sorted(((i,j) for i in range(4) for j in range(2)),
                     key=lambda k: sha256(f"control|{k[0]}|{k[1]}".encode()).digest()))


def representable(word: str, pieces: set[str]) -> bool:
    """Require one consistent case and word-initial SentencePiece marker."""
    for s in ("▁"+word.upper(),"▁"+word):
        reachable = {0}
        for j in range(1,len(s)+1):
            if any(s[i:j] in pieces for i in reachable):
                reachable.add(j)
        if len(s) in reachable:
            return True
    return False


def build(cache: dict[str,bytes], ipa: dict[str,str], pieces: set[str]) -> dict:
    expected = {p.lower() for _,prefixes in PAIRS for p in prefixes}|{w[0] for w,_ in PAIRS}
    require(set(cache)==expected and len(set(cache.values()))==12,"panel material")
    require(set(ipa)=={w for words,_ in PAIRS for w in words},"control pronunciations")
    for b in cache.values():
        require(guard(b)[0]==b,"guard")
    out = {}
    for i,j in ORDER:
        (first,second),prefixes = PAIRS[i]
        require(bool(normalize(ipa[first])) and normalize(ipa[first])==normalize(ipa[second]),"not homophones")
        require(all(representable(w,pieces) for w in (first,second)),"vocabulary")
        o = 16*(3040+80*i)
        target = answer(cache[first])
        prefix = cache[prefixes[j].lower()]
        require(len(prefix)<=2*(o-3840),"prefix too long")
        pcm = prefix.rjust(2*(o-3840),b"\0")+bytes(7680)+target+bytes(TAIL*2)
        require(len(pcm)<=6*32000 and len(pcm)%640==0,"control duration")
        out[i,j] = Clip(pcm,o,o+len(target)//2)
    for i in range(4):
        a,b = out[i,0],out[i,1]
        require(a.end==b.end and a.onset==b.onset and a.pcm[2*a.onset:]==b.pcm[2*b.onset:],"control mismatch")
    return out


def score(raw: dict[tuple[int,int],str]) -> dict:
    require(set(raw)==set(ORDER),"incomplete control")
    counts = dict(correct=0,reversed=0,unchanged=0,other=0)
    for i,(words,_) in enumerate(PAIRS):
        pair = []
        for j in range(2):
            text = re.sub("[.!?]$","",raw[i,j].strip().casefold()).split()
            pair.append(text[-1] if text and text[-1].isalpha() else None)
        result = ("correct" if tuple(pair)==words else "reversed" if tuple(pair)==words[::-1]
                  else "unchanged" if pair[0] and pair[0]==pair[1] else "other")
        counts[result] += 1
    return dict(counts=counts,passed=counts["correct"]>=2 and counts["reversed"]==0)
