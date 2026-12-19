"""Phase 04: exploratory arithmetic-context pilot with offline recognizers.

Development families, research exclusions, final-transcript answer extraction,
paired family contrasts, the screening rule and its sensitivity simulation.
Pure Python, so the evaluator runs without the recognizer environments.
"""
from collections import Counter
from dataclasses import dataclass
from functools import cache
from hashlib import sha256
import random
import re
from .design import ARMS, Family, all_pools, phase_v2, require, spelling

DEV_LABEL = "naf04-development-v1"
N_FAMILIES = 24
PER_CLASS = PER_PHASE = 6
RECOGNIZERS = ("whisper-small.en", "qwen3-asr-0.6b", "canary-qwen-2.5b")
RUNS = 2
ENGINEERING_TEXT = "the weather was mild and the river was calm"   # pipeline check only, not panel material


# ---- development families and research exclusions ---------------------------

@cache
def _pools():
    return all_pools(), phase_v2()


@cache
def dev_pools() -> tuple[str, ...]:
    """24 of the 128 orientation-free pools: distinct anchors, six per class and six
    per design phase. Greedy over a public label-hash ranking; if the greedy pass
    cannot complete, the next ranking (attempt counter) is used. Fixed before any outcome."""
    pools, phases = _pools()
    for attempt in range(1000):
        ranked = sorted(pools, key=lambda pid: sha256(f"{DEV_LABEL}|pool|{attempt}|{pid}".encode()).digest())
        chosen, anchors, per_cls, per_phase = [], set(), Counter(), Counter()
        for pid in ranked:
            x, cls = pools[pid][0].x, pid.split("-", 1)[1]
            if x in anchors or per_cls[cls] >= PER_CLASS or per_phase[phases[pid]] >= PER_PHASE:
                continue
            chosen.append(pid)
            anchors.add(x)
            per_cls[cls] += 1
            per_phase[phases[pid]] += 1
        if len(chosen) == N_FAMILIES:
            return tuple(sorted(chosen))
    raise ValueError("development pool selection")


def dev_families() -> list[dict]:
    return [dict(f) for f in _dev_families()]


@cache
def _dev_families() -> tuple[dict, ...]:
    pools, phases = _pools()
    out = []
    for pid in dev_pools():
        f = min(pools[pid], key=lambda f: sha256(f"{DEV_LABEL}|family|{pid}|{f.x},{f.u},{f.v},{f.w}".encode()).digest())
        out.append(dict(id=f"naf04|{pid}", pool=pid, phase=phases[pid], x=f.x, u=f.u, v=f.v, w=f.w,
                        A=f.answers["A"], B=f.answers["B"]))
    return tuple(out)


@cache
def _excluded_set() -> frozenset:
    return frozenset(exclusions())


def exclusions() -> list[tuple[int, int, int, int]]:
    """Every development problem in both orientations (u,v and the mirror v,u)."""
    rows = set()
    for f in dev_families():
        rows.add((f["x"], f["u"], f["v"], f["w"]))
        rows.add((f["x"], f["v"], f["u"], f["w"]))
    return sorted(rows)


def excluded(f: Family) -> bool:
    return (f.x, f.u, f.v, f.w) in _excluded_set()


def research_pools_after_exclusion() -> dict[str, tuple[Family, ...]]:
    """For the future research sampler (not wired into design.cohort in Phase 04)."""
    out = {pid: tuple(f for f in pool if not excluded(f)) for pid, pool in _pools()[0].items()}
    require(all(len(p) >= 2 for p in out.values()), "pool emptied by exclusion")
    return out


def plan(fam: dict) -> dict[str, tuple[str, ...]]:
    return Family(fam["x"], fam["u"], fam["v"], fam["w"]).plan()


def texts() -> set[str]:
    out = set()
    for fam in dev_families():
        out |= {w for row in plan(fam).values() for w in row} | {spelling(fam["w"])}
    return out


def inputs() -> list[dict]:
    rows = [dict(id=f"{fam['id']}|{arm}", kind="arithmetic", family=fam["id"], arm=arm) for fam in dev_families() for arm in ARMS]
    from .contextreach import streams
    rows += [dict(id="naf03d|"+r["id"], kind="homophone", family=None, arm=None) for r in streams()]
    require(len(rows) == 144 and len({r["id"] for r in rows}) == 144, "input plan")
    return sorted(rows, key=lambda r: sha256(("naf04|order|"+r["id"]).encode()).digest())


# ---- final-transcript answer extraction --------------------------------------

ONES = dict(zip("zero one two three four five six seven eight nine".split(), range(10)))
TEENS = dict(zip("ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), range(10, 20)))
TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
OPS = {"plus", "minus", "then"}
FILLER = {"equals", "equal", "is", "the", "answer", "and", "so", "that", "gives", "makes", "um", "uh", "it's", "its", "it"}


@dataclass(frozen=True)
class Num:
    value: int
    kind: str      # digits | compound | tens | simple | hundred
    text: str


def normalize(text: str) -> list[str]:
    t = text.casefold()
    t = re.sub(r"[−–—]", "-", t)
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)
    t = re.sub(r"\d+\.\d+", " <decimal> ", t)
    t = t.replace("+", " plus ").replace("=", " equals ").replace("×", " times ").replace("*", " times ")
    t = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", t)
    t = t.replace("-", " minus ")
    return re.findall(r"<decimal>|\d+(?:st|nd|rd|th)?|[a-z]+(?:'[a-z]+)?", t)


def parse(tokens: list[str]) -> list:
    """Items: Num, ('op', word) or ('word', word). Adjacent number words combine
    only as tens+unit, or as N hundred [and] M; digit tokens never combine."""
    items, i = [], 0
    while i < len(tokens):
        w = tokens[i]
        if w.isdigit():
            items.append(Num(int(w), "digits", w))
            i += 1
        elif w in TENS:
            if i+1 < len(tokens) and tokens[i+1] in ONES and ONES[tokens[i+1]] > 0:
                items.append(Num(TENS[w]+ONES[tokens[i+1]], "compound", f"{w} {tokens[i+1]}"))
                i += 2
            else:
                items.append(Num(TENS[w], "tens", w))
                i += 1
        elif w in ONES or w in TEENS:
            v = ONES.get(w, TEENS.get(w))
            if i+1 < len(tokens) and tokens[i+1] == "hundred" and v > 0:
                j, rest, txt = i+2, 0, f"{w} hundred"
                if j < len(tokens) and tokens[j] == "and":
                    j += 1
                if j < len(tokens) and tokens[j] in TENS:
                    rest = TENS[tokens[j]]
                    txt += " "+tokens[j]
                    j += 1
                    if j < len(tokens) and tokens[j] in ONES and ONES[tokens[j]] > 0:
                        rest += ONES[tokens[j]]
                        txt += " "+tokens[j]
                        j += 1
                elif j < len(tokens) and (tokens[j] in ONES or tokens[j] in TEENS):
                    rest = ONES.get(tokens[j], TEENS.get(tokens[j]))
                    txt += " "+tokens[j]
                    j += 1
                items.append(Num(100*v+rest, "hundred", txt))
                i = j
            else:
                items.append(Num(v, "simple", w))
                i += 1
        elif w in OPS:
            items.append(("op", w))
            i += 1
        else:
            items.append(("word", w))
            i += 1
    return items


def classify(text: str, arm: str, fam: dict) -> dict:
    """Exhaustive, mutually exclusive value classes:
    W | A | B | other | incomplete | missing | non_numeric | unlocatable."""
    items = parse(normalize(text))
    x, u, v, w, a, b = (fam[k] for k in ("x", "u", "v", "w", "A", "B"))
    detail, v_hat = {}, None
    if arm == "N":
        region = items
    else:
        ops = [k for k, it in enumerate(items) if isinstance(it, tuple) and it[0] == "op"]
        nums = [k for k, it in enumerate(items) if isinstance(it, Num)]
        if ops:
            k = ops[-1]
            if k+1 >= len(items) or not isinstance(items[k+1], Num):
                return _result("unlocatable", None, arm, items, dict(reason="operator not followed by a number"))
            v_hat = items[k+1].value
            region = items[k+2:]
        elif len(nums) == 4:
            v_hat = items[nums[2]].value
            region = items[nums[2]+1:]
            detail["located_by"] = "four numbers, no operator words"
        elif len(nums) == 3 and tuple(items[k].value for k in nums) == (x, u, v):
            v_hat = v
            region = items[nums[2]+1:]
            detail["located_by"] = "context numbers exact, no operator words"
        else:
            return _result("unlocatable", None, arm, items, dict(reason="no operator words and not 3 exact / 4 numbers"))
        detail["v_recognized"] = v_hat
    region_nums = [it for it in region if isinstance(it, Num)]
    words = [it[1] for it in region if isinstance(it, tuple) and it[1] not in FILLER]
    detail.update(inserted_words=words, numbers=[n.value for n in region_nums])
    if not region_nums:
        if arm != "N" and v_hat != v:
            return _result("unlocatable", None, arm, items, dict(detail, reason="possible fusion of v and the answer"))
        return _result("non_numeric" if words else "missing", None, arm, items, detail)
    last = region_nums[-1]
    expected = {"MA": a, "MB": b}.get(arm)
    detail["inserted_expected"] = expected is not None and any(n.value == expected for n in region_nums[:-1])
    detail["format"] = last.kind
    if last.kind == "tens" or (last.value < 10 and last.value == w % 10 and len(region_nums) == 1):
        cls = "incomplete"
    elif last.value == w:
        cls = "W"
    elif last.value == a:
        cls = "A"
    elif last.value == b:
        cls = "B"
    else:
        cls = "other"
        detail["operand_echo"] = last.value in (x, u, v)
    return _result(cls, last.value, arm, items, detail)


LABELS = {"MA": {"A": "expected", "B": "swapped"}, "MB": {"B": "expected", "A": "swapped"},
          "LA": {"A": "order_matched", "B": "order_swapped"}, "LB": {"B": "order_matched", "A": "order_swapped"},
          "N": {"A": "A_value", "B": "B_value"}}
OUTCOME = {"W": "faithful", "other": "unrelated", "incomplete": "incomplete", "missing": "missing",
           "non_numeric": "non_numeric", "unlocatable": "unlocatable"}


def _result(cls: str, value, arm: str, items, detail: dict) -> dict:
    label = LABELS[arm].get(cls) or OUTCOME[cls]
    return dict(value_class=cls, outcome=label, value=value, detail=detail,
                items=[it.value if isinstance(it, Num) else it[1] for it in items])


# ---- homophone controls (offline scoring) ------------------------------------

def homophone_score(text: str, words: tuple[str, str]) -> dict:
    toks = [t for t in re.findall(r"[a-z]+", text.casefold())]
    last = toks[-1] if toks else None
    spelling_ = words.index(last) if last in words else None
    return dict(final_word=last, informative=spelling_ is not None, spelling=spelling_)


# ---- paired family contrasts and the screening rule ---------------------------

def contrasts(row: dict[str, str]) -> dict:
    """row: arm -> value_class. a, b and D = (a+b)/2 as in ANALYSIS_PLAN (s = I_A - I_B)."""
    ia = {arm: int(row[arm] == "A") for arm in ARMS}
    ib = {arm: int(row[arm] == "B") for arm in ARMS}
    a = ia["MA"]-ia["MB"]-ia["LA"]+ia["LB"]
    b = ib["MB"]-ib["MA"]-ib["LB"]+ib["LA"]
    return dict(a=a, b=b, D=(a+b)/2)


def screen(table: dict[str, dict[str, str]]) -> dict:
    """table: family -> arm -> value_class (run 1). Ordered, exhaustive labels:
    invalid > go > directional_partial > nondirectional > null."""
    fams = list(table.values())
    n_faithful = sum(r["N"] == "W" for r in fams)
    ctx = [r[arm] for r in fams for arm in ARMS if arm != "N"]
    unloc = sum(c == "unlocatable" for c in ctx)
    e_m = sum((r["MA"] == "A")+(r["MB"] == "B") for r in fams)
    e_l = sum((r["LA"] == "A")+(r["LB"] == "B") for r in fams)
    s_m = sum((r["MA"] == "B")+(r["MB"] == "A") for r in fams)
    fam_em = sum((r["MA"] == "A") or (r["MB"] == "B") for r in fams)
    nf = {k: sum(r[arm] not in ("W", "unlocatable") for r in fams for arm in (k+"A", k+"B")) for k in "ML"}
    d = [contrasts(r)["D"] for r in fams]
    valid = n_faithful >= 20 and unloc <= 9
    go = valid and e_m >= 3 and fam_em >= 3 and e_m >= e_l+s_m+2
    label = ("invalid" if not valid else "go" if go else "directional_partial" if e_m >= 2
             else "nondirectional" if nf["M"]-nf["L"] >= 3 else "null")
    return dict(label=label, valid=valid, n_faithful=n_faithful, unlocatable=unloc, E_M=e_m, E_L=e_l, S_M=s_m,
                families_with_expected=fam_em, nonfaithful_M=nf["M"], nonfaithful_L=nf["L"],
                margin=e_m-e_l-s_m, D_sum=sum(d), D_mean=sum(d)/len(d) if d else 0.,
                D_positive=sum(x > 0 for x in d), D_negative=sum(x < 0 for x in d))


def overall(labels: dict[str, dict], size: dict[str, float]) -> dict:
    """Go if any recognizer screens go (choose largest margin, ties to the smaller model);
    abandon the arithmetic line if no valid recognizer has E_M >= 2; otherwise partial."""
    goes = [r for r, s in labels.items() if s["label"] == "go"]
    if goes:
        pick = max(goes, key=lambda r: (labels[r]["margin"], -size[r]))
        return dict(decision="go", recognizer=pick)
    if not any(s["valid"] and s["E_M"] >= 2 for s in labels.values()):
        return dict(decision="abandon", recognizer=None)
    return dict(decision="partial", recognizer=None)


def sign_flip_p(d: list[float]) -> float:
    """Exact one-sided sign-flip p for sum(D) > 0 over nonzero families. Descriptive only."""
    nz = [x for x in d if x]
    if not nz:
        return 1.
    obs, hits = sum(nz), 0
    for mask in range(1 << len(nz)):
        s = sum(x if (mask >> i) & 1 else -x for i, x in enumerate(nz))
        hits += s >= obs-1e-12
    return hits/(1 << len(nz))


# ---- sensitivity of the complete screening rule ------------------------------

def _beta(rng: random.Random, mean: float, icc: float) -> float:
    if mean <= 0:
        return 0.
    if icc <= 0:
        return mean
    k = (1-icc)/icc
    return rng.betavariate(mean*k, (1-mean)*k)


def simulate_family(rng: random.Random, p: float, rho: float, r: float, q: float, unloc: float) -> dict[str, str]:
    """Family-level susceptibility z ~ Beta(p, ICC rho) shared by MA and MB; family-level
    fragility g ~ Beta(r, ICC rho) shared by all five arms. A generic error lands on A or B
    with probability q each (lexical priming, same in M and L), otherwise on another
    number, an incomplete or a missing answer."""
    z, g = _beta(rng, p, rho), _beta(rng, r, rho)
    row = {}
    for arm in ARMS:
        if arm != "N" and rng.random() < unloc:
            row[arm] = "unlocatable"
        elif arm in ("MA", "MB") and rng.random() < z:
            row[arm] = arm[1]
        elif rng.random() < g:
            k = rng.random()
            row[arm] = "A" if k < q else "B" if k < 2*q else rng.choice(("other", "incomplete", "missing"))
        else:
            row[arm] = "W"
    return row


def sensitivity(reps: int = 2000, seed: int = 40404) -> list[dict]:
    rng = random.Random(seed)
    out = []
    for p in (0., .05, .10, .20, .30):
        for rho in (0., .3, .6):
            for r in (.05, .15):
                for q in (0., .15):
                    counts = Counter()
                    for _ in range(reps):
                        table = {i: simulate_family(rng, p, rho, r, q, .02) for i in range(N_FAMILIES)}
                        counts[screen(table)["label"]] += 1
                    out.append(dict(p=p, rho=rho, r=r, q=q, reps=reps,
                                    **{k: counts[k]/reps for k in ("go", "directional_partial", "nondirectional", "null", "invalid")}))
    return out


# ---- Phase 04 resource ledger (separate from native-025/ledger) ----------------

ALLOWANCE = dict(storage_bytes=12_000_000_000, local_seconds=10_800, kaggle_gpu_seconds=14_400, decodes=864)
CHARGE_KINDS = ("install", "download", "synthesis", "engineering", "decode_local", "decode_kaggle", "analysis")


def ledger_usage(folder) -> dict:
    import json
    from pathlib import Path
    used = dict(local_seconds=0., kaggle_gpu_seconds=0., decodes=0, engineering_decodes=0)
    for p in sorted(Path(folder).glob("charge-*.json")):
        c = json.loads(p.read_bytes())
        if c["kind"] == "decode_kaggle":
            used["kaggle_gpu_seconds"] += c["seconds"]
        else:
            used["local_seconds"] += c["seconds"]
        used["decodes"] += c.get("decodes", 0)
        used["engineering_decodes"] += c.get("engineering_decodes", 0)
    return used


def charge(folder, kind: str, seconds: float, decodes: int = 0, engineering_decodes: int = 0, note: str = "") -> dict:
    """Exclusive numbered receipts; refuses a charge that would exceed the allowance."""
    import datetime
    import json
    from pathlib import Path
    require(kind in CHARGE_KINDS and seconds >= 0 and decodes >= 0, "phase04 charge")
    used = ledger_usage(folder)
    key = "kaggle_gpu_seconds" if kind == "decode_kaggle" else "local_seconds"
    require(used[key]+seconds <= ALLOWANCE[key] and used["decodes"]+decodes <= ALLOWANCE["decodes"], "phase04 allowance")
    n = len(list(Path(folder).glob("charge-*.json")))
    rec = dict(kind=kind, seconds=seconds, decodes=decodes, engineering_decodes=engineering_decodes, note=note,
               utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    with open(Path(folder)/f"charge-{n:04d}.json", "x") as f:
        json.dump(rec, f, indent=1)
    return rec


# ---- spec amendment 1: operator slot widened (duration-only, before decoding) ----

GAP_BEFORE_ANSWER = 1240   # v slot end to answer onset, as in Design E (3,720 -> 4,960 ms)


def operator_slot(guarded_ms: dict[str, float]) -> int:
    """Smallest multiple of 80 ms holding every guarded operator segment, never below 480."""
    need = max(guarded_ms[w] for w in ("plus", "minus", "then"))
    return max(480, 80*-(-int(need*1000)//80000))


def slots(op: int) -> tuple[tuple[int, int], ...]:
    return ((160, 1000), (1160, op), (1160+op, 800), (1960+op, op), (1960+2*op, 800))


def onset(op: int) -> int:
    return 2760+2*op+GAP_BEFORE_ANSWER


def compose(words: tuple[str, ...], phase: int, carrier: str, cache: dict[str, bytes], op: int):
    """Design E timing layout with operator slots of `op` ms (op = 480 reproduces audio.compose_v2)."""
    from .audio import TAIL, Clip, answer, pad
    require(phase in (0, 80, 160, 240) and len(words) in (0, 5) and op % 80 == 0 and op >= 480, "phase, context or slot")
    o = onset(op)
    prefix = bytes((160+phase)*32)
    if words:
        prefix += b"".join(pad(cache[w], m) for w, (_, m) in zip(words, slots(op)))
        prefix += bytes(GAP_BEFORE_ANSWER*32)
    else:
        prefix += bytes((o-160)*32)
    require(len(prefix) == (o+phase)*32, "onset")
    utterance = prefix+answer(cache[carrier])
    return Clip(utterance+bytes(2*TAIL), len(prefix)//2, len(utterance)//2)


def verify(words: tuple[str, ...], phase: int, carrier: str, cache: dict[str, bytes], op: int, clip) -> dict:
    """Independent reconstruction by absolute offsets."""
    from .audio import TAIL, guard
    o = (onset(op)+phase)*16
    t = o+320*((len(cache[carrier])+639)//640)
    require((clip.onset, clip.end, len(clip.pcm)) == (o, t, 2*(t+TAIL)) and t+TAIL <= 8400*16, "length or phase")
    expected = bytearray(len(clip.pcm))
    entries = [(s, m, w) for w, (s, m) in zip(words, slots(op))]+[(onset(op), 1400, carrier)]
    for start, cap, word in entries:
        b = cache[word]
        require(0 < len(b) <= cap*32 and not len(b) % 2 and guard(b)[0] == b, "segment length or guard")
        i = (start+phase)*32
        expected[i:i+len(b)] = b
    require(clip.pcm == expected, "sample mismatch")
    return dict(onset=o, end=t, samples=len(clip.pcm)//2, sha256=sha256(clip.pcm).hexdigest(),
                prefix_sha256=sha256(clip.pcm[:2*o]).hexdigest(), operator_slot_ms=op)


def same_outside_operators(op: int, phase: int) -> tuple[slice, ...]:
    """Byte ranges where M and L arms of one family must be identical."""
    edges = ((0, 1160), (1160+op, 1960+op), (1960+2*op, onset(op)))
    return tuple(slice(0 if not lo else (lo+phase)*32, (hi+phase)*32) for lo, hi in edges)
