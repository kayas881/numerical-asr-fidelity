"""Phase 03D context-reach qualification (24 homophone control streams).

Construction, scoring and the prespecified interpretation. The recognizer sees
only causal audio; the evaluator reads the finalized transcript after an
explicit end-of-input flush. The cue identity is used only after scoring, to
classify a pair as correct, reversed or unchanged.
"""
from hashlib import sha256
from .audio import Clip, TAIL, answer, guard
from .control import CANDIDATES_V2, DISTANT_V2, NEAR_V2, representable
from .design import require

PAIRS = CANDIDATES_V2[:6]
DISTANCE_MS = {"near": 1360, "distant": 3800}   # cue-slot end to target onset
PREFIX_MS, CUE_SLOT_MS, GAP_MS, LEAD_MS = 160, 900, 80, 100
TARGET_MAX_MS = 1400
SPEED, SID = 1.2, 3
HORIZONS = (320, 640, 1280)


def phase(i: int) -> int:
    return 80*(i % 4)


def texts() -> set[str]:
    return {p[0] for p, _ in PAIRS} | {c for _, cues in PAIRS for c in cues} | {NEAR_V2, *DISTANT_V2}


def streams() -> list[dict]:
    rows = [dict(id=f"{pair[0]}-{pair[1]}-{j}-{dist}", pair=i, side=j, distance=dist, phase=phase(i),
                 cue=cues[j], words=list(pair), target_text=pair[0],
                 filler="distant" if dist == "distant" else NEAR_V2)
            for i, (pair, cues) in enumerate(PAIRS) for dist in DISTANCE_MS for j in (0, 1)]
    return sorted(rows, key=lambda r: sha256(("naf03d|order|"+r["id"]).encode()).digest())


def slot_ms(segment: bytes) -> int:
    return 20*((len(segment)+639)//640)


def choose_distant(slots: dict[str, int]) -> str | None:
    """Longest candidate whose 20 ms slot fits distance - gap - lead; ties to the earlier
    candidate. Durations only."""
    room = DISTANCE_MS["distant"]-GAP_MS-LEAD_MS
    fits = [t for t in DISTANT_V2 if slots[t] <= room]
    return max(fits, key=lambda t: (slots[t], -DISTANT_V2.index(t))) if fits else None


def check_words(pieces: set[str]) -> dict:
    """Both spellings representable and distinguishable; no spelling inside any cue or filler."""
    context = {w for _, cues in PAIRS for c in cues for w in c.split()} | \
              {w for t in (NEAR_V2, *DISTANT_V2) for w in t.split()}
    out = {}
    for (a, b), _ in PAIRS:
        ok = dict(representable=representable(a, pieces) and representable(b, pieces),
                  distinct=a.casefold() != b.casefold(),
                  not_in_context=not ({a, b} & context))
        require(all(ok.values()), "panel words "+a+"/"+b)
        out[f"{a}/{b}"] = ok
    return out


def build(cache: dict[str, bytes], distant: str) -> dict[str, Clip]:
    """Silence fills the space after the cue so the cue-to-target distance is exact and
    'the' + target stay contiguous. One cached target waveform per pair."""
    out = {}
    for r in streams():
        cue, target = cache[r["cue"]], cache[r["target_text"]]
        filler = cache[distant if r["filler"] == "distant" else NEAR_V2]
        require(guard(cue)[0] == cue and len(cue) <= CUE_SLOT_MS*32, "cue slot")
        require(0 < len(target) <= TARGET_MAX_MS*32, "target length")
        fill = slot_ms(filler)
        space = DISTANCE_MS[r["distance"]]-fill-LEAD_MS
        require(space >= GAP_MS, "filler does not fit")
        pcm = bytes((PREFIX_MS+r["phase"])*32)+cue.rjust(CUE_SLOT_MS*32, b"\0")+bytes(space*32)
        pcm += filler.ljust(fill*32, b"\0")+bytes(LEAD_MS*32)
        onset = len(pcm)//2
        pcm += answer(target)
        end = len(pcm)//2
        pcm += bytes(2*TAIL)
        require(onset == (PREFIX_MS+r["phase"]+CUE_SLOT_MS+DISTANCE_MS[r["distance"]])*16, "onset")
        require(len(pcm) <= 8*32000 and len(pcm) % 640 == 0, "control duration")
        out[r["id"]] = Clip(pcm, onset, end)
    return out


def verify(cache: dict[str, bytes], distant: str, clips: dict[str, Clip]) -> dict:
    """Independent checks by absolute offsets and across sides and distances."""
    rows = {r["id"]: r for r in streams()}
    out = {}
    for sid, c in clips.items():
        r = rows[sid]
        cue_end = (PREFIX_MS+r["phase"]+CUE_SLOT_MS)*32
        cue = cache[r["cue"]]
        require(c.pcm[cue_end-len(cue):cue_end] == cue and not any(c.pcm[:cue_end-len(cue)]), "cue placement")
        t = cache[r["target_text"]]
        require(c.pcm[2*c.onset:2*c.onset+len(t)] == t and not any(c.pcm[2*c.onset+len(t):]), "target placement")
        require(c.onset*2-cue_end == DISTANCE_MS[r["distance"]]*32, "distance")
        out[sid] = dict(onset=c.onset, end=c.end, samples=len(c.pcm)//2, phase=r["phase"],
                        cue_to_target_ms=DISTANCE_MS[r["distance"]], sha256=sha256(c.pcm).hexdigest(),
                        target_sha256=sha256(t).hexdigest(), cue_end=cue_end//2)
    for i in range(len(PAIRS)):
        group = [r for r in rows.values() if r["pair"] == i]
        require(len({out[r["id"]]["target_sha256"] for r in group}) == 1, "target differs within pair")
        for dist in DISTANCE_MS:
            a, b = (clips[r["id"]] for r in sorted(group, key=lambda r: r["side"]) if r["distance"] == dist)
            cue_end = (PREFIX_MS+phase(i)+CUE_SLOT_MS)*32
            require((a.onset, a.end, len(a.pcm)) == (b.onset, b.end, len(b.pcm)), "side timing")
            require(a.pcm[cue_end:] == b.pcm[cue_end:] and a.pcm[:cue_end] != b.pcm[:cue_end], "sides differ outside cue")
    return out


def _last_word(text: str) -> str | None:
    words = text.strip().split()
    w = words[-1].casefold().strip(".,!?'\"") if words else ""
    return w if w.isalpha() else None


def score(updates: list[tuple[int, str]], eof: list[str], onset: int, end: int,
          words: tuple[str, str], packets_text: dict[int, str]) -> dict:
    """updates: (cutoff, text) for every genuine decoder step before EOF; eof: texts of the
    steps drained after input_finished; packets_text: displayed text at each packet cutoff.
    Causal fields use only states up to their time; retrospective fields use the final state."""
    snapshot = packets_text[onset]
    states = [(c, t) for c, t in updates]+[("eof", t) for t in eof]
    final = states[-1][1] if states else ""
    k = len(snapshot.split())
    appended = final.startswith(snapshot)
    word = _last_word(final)
    after = appended and len(final.split()) > k
    spelling = words.index(word) if (word in words and after) else None
    revisions = sum(1 for (_, a), (_, b) in zip(states, states[1:]) if not b.startswith(a))
    post = [(c, t) for c, t in states if c == "eof" or c > onset]
    first_any = next((c for c, t in post if len(t.split()) > k and t.startswith(snapshot)), None)
    first_spell = next(((c, _last_word(t)) for c, t in post if _last_word(t) in words and len(t.split()) > k), None)
    stable = None
    if word is not None:
        for c, t in reversed(post):
            if _last_word(t) != word:
                break
            stable = c
    causal = {}
    for ms in HORIZONS:
        t = packets_text[end+16*ms]
        w = _last_word(t)
        causal[ms] = dict(text=t, last_word=w if (len(t.split()) > k and t.startswith(snapshot)) else None)
    return dict(final=final, snapshot=snapshot, final_word=word, appended_after_onset=after,
                informative=spelling is not None, spelling=spelling, revisions=revisions,
                first_emission_after_onset=first_any, first_spelling_emission=first_spell,
                retrospective_stable_from=stable, causal=causal, eof_steps=len(eof))


INTERPRETATION = {
    ("pass", "pass"): "Lexical choice depended on a cue at both 1.36 s and 3.8 s. The precondition for an arithmetic-context test is met; this is not evidence of an arithmetic effect.",
    ("pass", "fail"): "Context sensitivity demonstrated only near (1.36 s). No demonstrated reach to the 3.8 s distance of x; an arithmetic test needing x risks a predetermined null.",
    ("fail", "pass"): "Inconsistent (a distant pass without a near pass). Reported; no reach claim (chance distant pass <= 3.3%).",
    ("fail", "fail"): "No demonstrated context sensitivity at either distance. Limited demonstrated sensitivity, not proof that arithmetic effects are impossible.",
}


def evaluate(results: list[dict]) -> dict:
    """Prespecified acceptance per distance: >= 10/12 informative, >= 4/6 pairs with both
    sides correct, 0 reversed. A distance with < 10/12 informative is 'uninformative'."""
    out = {}
    for dist in DISTANCE_MS:
        rows = [r for r in results if r["distance"] == dist]
        informative = sum(r["score"]["informative"] for r in rows)
        pairs = {}
        for i in range(len(PAIRS)):
            s = {r["side"]: r["score"]["spelling"] for r in rows if r["pair"] == i}
            pairs[i] = ("correct" if (s[0], s[1]) == (0, 1) else "reversed" if (s[0], s[1]) == (1, 0)
                        else "unchanged" if s[0] is not None and s[0] == s[1] else "other")
        counts = {k: sum(v == k for v in pairs.values()) for k in ("correct", "reversed", "unchanged", "other")}
        status = ("uninformative" if informative < 10 else
                  "pass" if counts["correct"] >= 4 and counts["reversed"] == 0 else "fail")
        out[dist] = dict(informative=informative, pairs={"/".join(PAIRS[i][0]): v for i, v in pairs.items()},
                         counts=counts, status=status)
    key = (out["near"]["status"], out["distant"]["status"])
    text = ("At least one distance was uninformative (< 10/12 decodes gave either spelling): that distance supports no claim."
            if "uninformative" in key else INTERPRETATION[key])
    return dict(distances=out, combination=key, interpretation=text)
