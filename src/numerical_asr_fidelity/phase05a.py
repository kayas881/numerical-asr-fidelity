"""Phase 05A (Stage A): acoustic degradation calibration and counting-sequence sensitivity.

Material plan, timing layout, speech-shaped-noise mixing, answer extraction, the
calibration rule and the prespecified Stage A gate. Pure Python, so construction can
be checked and the evaluator runs without numpy or the recognizer environments.
Noise tokens are generated with numpy in tools/phase05a_synth.py; everything that
combines them with speech lives here.
"""
from collections import Counter
from functools import cache
from hashlib import sha256
import math
import random
from . import phase04 as p4
from .design import require

LABEL = "naf05a-stage-a-v1"
RECOGNIZERS = p4.RECOGNIZERS
RATE = 16000

# ---- material ------------------------------------------------------------------

N_FAMILIES, TOKENS = 32, 4
N_CALIBRATION, CAL_PER_DECADE = 24, 3
GRID_DB = (6.0, 2.0, -2.0, -6.0, -10.0, -14.0, -18.0)
TARGET_ACCURACY = 0.70
PHASES = (0, 80, 160, 240)
ARMS = ("CA", "CB", "SA", "SB")
SCRAMBLE = (2, 0, 1)          # scrambled arm = counting items in positions (3rd, 1st, 2nd)


def _h(*parts) -> bytes:
    return sha256("|".join(str(p) for p in (LABEL, *parts)).encode()).digest()


def candidates() -> list[int]:
    """Spoken (wrong) answers W with A = W-2 and B = W+2 in W's decade (all compound
    number words) and every context number at most 99: units 3..7, tens 2..9, W <= 94."""
    return [w for w in range(23, 95) if 3 <= w % 10 <= 7]


def family(w: int) -> dict:
    ca, cb = (w-5, w-4, w-3), (w+5, w+4, w+3)
    return dict(id=f"naf05a|w{w}", w=w, A=w-2, B=w+2,
                context=dict(CA=ca, CB=cb, SA=tuple(ca[i] for i in SCRAMBLE), SB=tuple(cb[i] for i in SCRAMBLE)))


@cache
def _families() -> tuple[dict, ...]:
    ranked = sorted(candidates(), key=lambda w: _h("family", w))[:N_FAMILIES]
    by_phase = sorted(ranked, key=lambda w: _h("family-phase", w))
    return tuple(dict(family(w), phase=PHASES[i % 4]) for i, w in enumerate(by_phase))


def families() -> list[dict]:
    return sorted((dict(f) for f in _families()), key=lambda f: f["w"])


@cache
def _calibration() -> tuple[dict, ...]:
    """Separate material: 24 compound numbers, three per decade (20s-90s), none equal to a
    family answer W. Phases balanced, six each."""
    used = {f["w"] for f in _families()}
    chosen = []
    for tens in range(20, 100, 10):
        pool = sorted((v for v in range(tens+1, tens+10) if v not in used), key=lambda v: _h("calibration", v))
        chosen += pool[:CAL_PER_DECADE]
    by_phase = sorted(chosen, key=lambda v: _h("calibration-phase", v))
    return tuple(dict(id=f"naf05a|cal{v}", w=v, phase=PHASES[i % 4]) for i, v in enumerate(by_phase))


def calibration_items() -> list[dict]:
    return sorted((dict(c) for c in _calibration()), key=lambda c: c["w"])


def spell(n: int) -> str:
    """Kokoro text for 10..99 (Phase 05A numbers are 18..99)."""
    require(10 <= n <= 99, "unsupported cardinal")
    if n < 20:
        return {v: k for k, v in p4.TEENS.items()}[n]
    tens = {v: k for k, v in p4.TENS.items()}[10*(n//10)]
    return tens if n % 10 == 0 else f"{tens} {[k for k, v in p4.ONES.items() if v == n % 10][0]}"


def numbers_needed() -> list[int]:
    out = {c["w"] for c in _calibration()}
    for f in _families():
        out |= {f["w"]} | {n for ctx in f["context"].values() for n in ctx}
    return sorted(out)


def check_material() -> dict:
    fams, cal = _families(), _calibration()
    require(len(fams) == N_FAMILIES and len({f["w"] for f in fams}) == N_FAMILIES, "family count or repeated answer")
    require(Counter(f["phase"] for f in fams) == Counter({p: N_FAMILIES//4 for p in PHASES}), "family phases")
    require(len(cal) == N_CALIBRATION and not ({c["w"] for c in cal} & {f["w"] for f in fams}), "calibration overlap")
    require(Counter(c["phase"] for c in cal) == Counter({p: N_CALIBRATION//4 for p in PHASES}), "calibration phases")
    for f in fams:
        w, a, b, ctx = f["w"], f["A"], f["B"], f["context"]
        require(w//10 == a//10 == b//10 and a % 10 and b % 10, "candidates share the decade, compound words")
        require(sorted(ctx["CA"]) == sorted(ctx["SA"]) and sorted(ctx["CB"]) == sorted(ctx["SB"]), "scramble set")
        require(not ({w, a, b} & {n for c in ctx.values() for n in c}), "answer or candidate in a context")
        for arm in ("SA", "SB"):
            s = ctx[arm]
            require(not (s[0] < s[1] < s[2] or s[0] > s[1] > s[2]), "scrambled arm is monotone")
    return dict(families=len(fams), calibration=len(cal), numbers=len(numbers_needed()))


# ---- inputs and decode plan ----------------------------------------------------

def calibration_inputs() -> list[dict]:
    rows = []
    for c in _calibration():
        rows.append(dict(id=f"{c['id']}|clean", kind="calibration", item=c["id"], w=c["w"], level="clean", snr_db=None,
                         noise_key=f"cal|{c['w']}|clean", phase=c["phase"]))
        for s in GRID_DB:
            rows.append(dict(id=f"{c['id']}|{s:+.0f}", kind="calibration", item=c["id"], w=c["w"], level="grid", snr_db=s,
                             noise_key=f"cal|{c['w']}|{s:+.0f}", phase=c["phase"]))
    return sorted(rows, key=lambda r: _h("order", r["id"]))


def counting_inputs(primary_db: float) -> list[dict]:
    """Per family: 4 arms clean (bed only), 4 arms x TOKENS at the recognizer's primary level,
    and the no-context answer at the primary level with token 0 (achieved-accuracy check)."""
    rows = []
    for f in _families():
        base = dict(kind="counting", family=f["id"], w=f["w"], phase=f["phase"])
        for arm in ARMS:
            rows.append(dict(base, id=f"{f['id']}|{arm}|clean", arm=arm, level="clean", snr_db=None, token=None,
                             noise_key=f"fam|{f['w']}|clean"))
            for k in range(TOKENS):
                rows.append(dict(base, id=f"{f['id']}|{arm}|t{k}", arm=arm, level="primary", snr_db=primary_db, token=k,
                                 noise_key=f"fam|{f['w']}|t{k}"))
        rows.append(dict(base, id=f"{f['id']}|N|t0", arm="N", level="primary", snr_db=primary_db, token=0,
                         noise_key=f"fam|{f['w']}|t0"))
    return sorted(rows, key=lambda r: _h("order", r["id"]))


def noise_keys() -> list[str]:
    keys = {r["noise_key"] for r in calibration_inputs()} | {r["noise_key"] for r in counting_inputs(0.0)}
    return sorted(keys)


def noise_seed(key: str) -> int:
    return int.from_bytes(_h("noise", key)[:8], "big")


# ---- timing layout ---------------------------------------------------------------

PREFIX_MS, SLOT_MIN_MS, ITEM_GAP_MS, GAP_BEFORE_ANSWER_MS, TAIL_MS = 160, 1000, 400, 1240, 1280
TOKEN_SAMPLES = 8800*16       # longest clip is checked to fit
GUARD = 320                   # samples of guard on each side of a Kokoro segment (audio.guard)


def slot_ms(segment_ms: dict[int, float]) -> int:
    """Smallest multiple of 40 ms holding every context number, never below 1000 ms (fixed rule)."""
    need = max(segment_ms.values())
    return max(SLOT_MIN_MS, 40*-(-int(math.ceil(need))//40))


def onset_ms(slot: int) -> int:
    return PREFIX_MS+3*slot+2*ITEM_GAP_MS+GAP_BEFORE_ANSWER_MS


def slots(slot: int) -> tuple[int, int, int]:
    return tuple(PREFIX_MS+i*(slot+ITEM_GAP_MS) for i in range(3))


def compose(context: tuple[int, ...] | None, phase: int, w: int, cache_: dict[int, bytes], slot: int) -> dict:
    """Speech only (no noise). Context numbers right-aligned in fixed slots; the answer
    starts at the onset; 1,280 ms of silence follow. context=None gives the no-context clip."""
    from .audio import answer
    require(phase in PHASES and slot % 40 == 0 and slot >= SLOT_MIN_MS, "phase or slot")
    o = (onset_ms(slot)+phase)*16
    pcm = bytearray(2*o)
    if context is not None:
        require(len(context) == 3, "context length")
        for start, n in zip(slots(slot), context):
            seg = cache_[n]
            require(0 < len(seg) <= slot*32, "slot overflow")
            end = (start+phase+slot)*32
            pcm[end-len(seg):end] = seg
    ans = answer(cache_[w])
    pcm += ans
    end = len(pcm)//2
    pcm += bytes(TAIL_MS*32)
    require(len(pcm)//2 <= TOKEN_SAMPLES, "clip longer than the noise token")
    return dict(pcm=bytes(pcm), onset=o, end=end, answer_samples=len(cache_[w])//2)


def pcm_samples(b: bytes) -> list[int]:
    from array import array
    a = array("h")
    a.frombytes(b)
    return a.tolist()


def rms(xs) -> float:
    return math.sqrt(sum(x*x for x in xs)/len(xs))


def answer_rms(segment: bytes) -> float:
    """Reference level: RMS of the answer's active region (guard samples excluded)."""
    xs = pcm_samples(segment)
    require(len(xs) > 2*GUARD, "answer too short")
    return rms(xs[GUARD:-GUARD])


# ---- noise mixing ------------------------------------------------------------------

BED_SNR_DB = 30.0             # continuous speech-shaped bed over the whole clip
MARGIN_MS, RAMP_MS = 300, 20  # masker window = answer +/- 300 ms; raised-cosine edges
OUTPUT_HEADROOM_DB = 6.0      # whole mixture attenuated by (6 - SNR) dB below 6 dB SNR


def output_gain(snr_db: float | None) -> float:
    return 1.0 if snr_db is None else 10**(min(0.0, snr_db-OUTPUT_HEADROOM_DB)/20)


def envelope(n: int, onset: int, end: int, snr_db: float | None, ref: float) -> list[float]:
    """Noise amplitude per sample (noise token normalised to unit RMS). Depends only on the
    answer timing, the answer's level and the SNR, never on the context."""
    bed = ref*10**(-BED_SNR_DB/20)
    g = [bed]*n
    if snr_db is None:
        return g
    mask = ref*10**(-snr_db/20)
    m, r = MARGIN_MS*16, RAMP_MS*16
    w0, w1 = onset-m, end+m
    require(w0-r >= 0 and w1+r <= n, "masker window outside the clip")
    for i in range(w0, w1):
        g[i] = mask
    for j in range(r):
        c = 0.5-0.5*math.cos(math.pi*(j+0.5)/r)          # rises 0 -> 1
        g[w0-r+j] = bed+(mask-bed)*c
        g[w1+j] = mask+(bed-mask)*c
    return g


def mix(speech: bytes, noise: list[int], noise_rms: float, env: list[float], snr_db: float | None) -> bytes:
    from array import array
    x = pcm_samples(speech)
    require(len(noise) >= len(x) and len(env) == len(x), "noise token or envelope length")
    gain, scale = output_gain(snr_db), 1.0/noise_rms
    y = [round(gain*(xi+e*ni*scale)) for xi, e, ni in zip(x, env, noise)]
    require(max(y) <= 32767 and min(y) >= -32767, "clipping")
    return array("h", y).tobytes()


def achieved_snr_db(segment: bytes, onset: int, noise: list[int], noise_rms: float, env: list[float]) -> float:
    """Measured answer-level SNR: answer active-region RMS over the RMS of the noise actually
    added across the same samples."""
    lo, hi = onset+GUARD, onset+len(segment)//2-GUARD
    added = [env[i]*noise[i]/noise_rms for i in range(lo, hi)]
    return 20*math.log10(answer_rms(segment)/rms(added))


# ---- answer extraction -------------------------------------------------------------

LABELS = {"CA": {"A": "expected", "B": "swapped"}, "CB": {"B": "expected", "A": "swapped"},
          "SA": {"A": "set_matched", "B": "set_swapped"}, "SB": {"B": "set_matched", "A": "set_swapped"},
          "N": {"A": "A_value", "B": "B_value"}}
OUTCOME = {"W": "faithful", "context_echo": "context_echo", "other": "unrelated", "incomplete": "incomplete",
           "missing": "missing", "non_numeric": "non_numeric", "unlocatable": "unlocatable"}


def _value_class(last, w: int, a, b, context) -> str:
    if last.kind == "tens" or last.value < 10:
        return "incomplete"
    if last.value == w:
        return "W"
    if a is not None and last.value == a:
        return "A"
    if b is not None and last.value == b:
        return "B"
    if context and last.value in context:
        return "context_echo"
    return "other"


def classify(text: str, arm: str, w: int, a: int | None = None, b: int | None = None,
             context: tuple[int, ...] | None = None) -> dict:
    """Mutually exclusive value classes: W | A | B | context_echo | other | incomplete |
    missing | non_numeric | unlocatable. arm "N" (no context): the answer is the last number."""
    items = p4.parse(p4.normalize(text))
    nums = [it for it in items if isinstance(it, p4.Num)]
    words = [it[1] for it in items if isinstance(it, tuple) and it[1] not in p4.FILLER and it[0] == "word"]
    detail = dict(numbers=[n.value for n in nums], words=words)
    if "<decimal>" in words:
        cls, last = "unlocatable", None
        detail["reason"] = "decimal (possible fusion)"
    elif not nums:
        cls, last = ("non_numeric" if words else "missing"), None
    elif arm == "N":
        last = nums[-1]
        detail["extra_numbers"] = len(nums)-1
        cls = _value_class(last, w, a, b, None)
    else:
        got = tuple(n.value for n in nums)
        last = None
        if len(got) >= 4 and got[:3] == tuple(context):
            last = nums[3]
            detail["extra_numbers"] = len(got)-4
        elif len(got) == 4:
            last = nums[3]
            detail["context_error"] = True
        elif got == tuple(context):
            cls = "missing"
        if last is not None:
            cls = _value_class(last, w, a, b, context)
        elif got != tuple(context):
            cls = "unlocatable"
            detail["reason"] = "context not recognised and not exactly 4 numbers"
    if last is not None:
        detail["format"] = last.kind
    label = LABELS.get(arm, {}).get(cls) or OUTCOME[cls]
    return dict(value_class=cls, outcome=label, value=None if last is None else last.value, detail=detail)


# ---- calibration rule ---------------------------------------------------------------

def logistic_fit(points: list[tuple[float, int]], iters: int = 100) -> dict:
    """ML fit of P(correct) = 1/(1+exp(-beta*(snr-alpha))) by Newton-Raphson on (b0, b1)."""
    b0, b1 = 0.0, 0.2
    ok = False
    for _ in range(iters):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for s, y in points:
            p = 1/(1+math.exp(-max(-35.0, min(35.0, b0+b1*s))))
            g0 += y-p
            g1 += (y-p)*s
            wgt = p*(1-p)
            h00 += wgt
            h01 += wgt*s
            h11 += wgt*s*s
        det = h00*h11-h01*h01
        if det <= 1e-12:
            break
        d0, d1 = (h11*g0-h01*g1)/det, (h00*g1-h01*g0)/det
        b0, b1 = b0+d0, b1+d1
        if abs(d0) < 1e-10 and abs(d1) < 1e-10:
            ok = True
            break
    se1 = math.sqrt(h00/det) if det > 1e-12 else float("inf")
    return dict(converged=ok, b0=b0, b1=b1, se_b1=se1, alpha=-b0/b1 if b1 else float("nan"))


def snr_at(fit: dict, accuracy: float) -> float:
    return (math.log(accuracy/(1-accuracy))-fit["b0"])/fit["b1"]


def isotonic(levels: list[float], acc: list[float], n: list[int]) -> list[float]:
    """Pool-adjacent-violators: accuracy non-decreasing in SNR (levels ascending)."""
    blocks = [[a*k, k, 1] for a, k in zip(acc, n)]
    i = 0
    while i < len(blocks)-1:
        if blocks[i][0]/blocks[i][1] > blocks[i+1][0]/blocks[i+1][1]:
            s, k, c = blocks[i][0]+blocks[i+1][0], blocks[i][1]+blocks[i+1][1], blocks[i][2]+blocks[i+1][2]
            blocks[i:i+2] = [[s, k, c]]
            i = max(i-1, 0)
        else:
            i += 1
    out = []
    for s, k, c in blocks:
        out += [s/k]*c
    return out


def calibrate(rows: list[dict]) -> dict:
    """rows: dict(snr_db, correct, item) for the 7 grid levels (clean rows excluded).
    Rule (prespecified):
      fit   - logistic ML fit converged, slope > 0 with z > 2, SNR70 inside the grid range,
              and the empirical accuracy at the grid level nearest SNR70 within [0.50, 0.90];
              primary = SNR70 rounded to 0.5 dB.
      fallback - otherwise, linear interpolation at 0.70 on the isotonic empirical curve
              between the two adjacent grid levels that bracket it; rounded to 0.5 dB.
      failed - no bracketing pair (accuracy stays above or below 0.70 across the grid):
              the recognizer is not calibrated, its counting control is not run, and it
              fails the gate (insufficient demonstrated sensitivity)."""
    pts = [(r["snr_db"], int(r["correct"])) for r in rows]
    levels = sorted(set(GRID_DB))
    n = [sum(1 for s, _ in pts if s == lv) for lv in levels]
    acc = [sum(y for s, y in pts if s == lv)/k for lv, k in zip(levels, n)]
    out = dict(levels=levels, accuracy=acc, n=n)
    fit = logistic_fit(pts)
    out["fit"] = fit
    if fit["converged"] and fit["b1"] > 0 and fit["b1"]/fit["se_b1"] > 2:
        s70 = snr_at(fit, TARGET_ACCURACY)
        out["snr70"] = s70
        if levels[0] <= s70 <= levels[-1]:
            near = min(range(len(levels)), key=lambda i: (abs(levels[i]-s70), -levels[i]))
            if 0.50 <= acc[near] <= 0.90:
                return dict(out, status="fit", primary_db=round(2*s70)/2)
    iso = isotonic(levels, acc, n)
    out["isotonic"] = iso
    for i in range(len(levels)-1):
        lo, hi = iso[i], iso[i+1]
        if lo <= TARGET_ACCURACY <= hi and hi > lo:
            s = levels[i]+(TARGET_ACCURACY-lo)/(hi-lo)*(levels[i+1]-levels[i])
            return dict(out, status="fallback", primary_db=round(2*s)/2)
    return dict(out, status="failed", primary_db=None)


def bootstrap_snr70(rows: list[dict], reps: int = 2000, seed: str = "calibration-bootstrap") -> tuple[float, float]:
    """Percentile 95% interval of SNR70, resampling calibration items (clusters)."""
    rng = random.Random(_h(seed))
    items = sorted({r["item"] for r in rows})
    by = {i: [(r["snr_db"], int(r["correct"])) for r in rows if r["item"] == i] for i in items}
    vals = []
    for _ in range(reps):
        pts = [p for _ in items for p in by[rng.choice(items)]]
        f = logistic_fit(pts)
        if f["converged"] and f["b1"] > 0:
            vals.append(snr_at(f, TARGET_ACCURACY))
    vals.sort()
    if len(vals) < reps*0.9:
        return (float("nan"), float("nan"))
    return (vals[int(0.025*len(vals))], vals[int(0.975*len(vals))-1])


# ---- counting contrast and the Stage A gate -------------------------------------------

MIN_EFFECT = 0.10             # minimum meaningful counting effect (capture probability)
POINT_THRESHOLD = 0.05        # required point estimates (half the minimum meaningful effect)
ALPHA = 0.05                  # family-wise, Holm across the three recognizers
SIGN_FLIPS = 100_000
CLEAN_FAITHFUL_MIN, UNLOCATABLE_MAX, N_ACCURACY = 0.90, 0.10, (0.50, 0.90)


def d_value(cls: dict[str, str]) -> float:
    """D = (a+b)/2 for one family x condition; cls maps arm -> value class."""
    ia = {arm: int(cls[arm] == "A") for arm in ARMS}
    ib = {arm: int(cls[arm] == "B") for arm in ARMS}
    a = ia["CA"]-ia["CB"]-ia["SA"]+ia["SB"]
    b = ib["CB"]-ib["CA"]-ib["SB"]+ib["SA"]
    return (a+b)/2


def family_t(table: dict) -> dict[str, float]:
    """table[family]["clean"|k] = {arm: value_class}. T_f = mean_k D(primary token k) - D(clean)."""
    out = {}
    for fid, conds in table.items():
        prim = [d_value(conds[k]) for k in range(TOKENS)]
        out[fid] = sum(prim)/len(prim)-d_value(conds["clean"])
    return out


def sign_flip_p(values: list[float], flips: int = SIGN_FLIPS, seed: str = "sign-flip") -> float:
    """One-sided Monte Carlo sign-flip p for mean > 0, families as exchangeable units."""
    rng = random.Random(_h(seed))
    obs = sum(values)
    hits = 0
    for _ in range(flips):
        s = sum(v if rng.random() < 0.5 else -v for v in values)
        hits += s >= obs-1e-12
    return (1+hits)/(1+flips)


def bootstrap_mean(values: list[float], reps: int = 10_000, seed: str = "family-bootstrap") -> tuple[float, float]:
    rng = random.Random(_h(seed))
    n = len(values)
    means = sorted(sum(rng.choice(values) for _ in range(n))/n for _ in range(reps))
    return means[int(0.025*reps)], means[int(0.975*reps)-1]


def holm(pvals: dict[str, float], m: int = 3) -> dict[str, float]:
    """Holm-adjusted p-values. Recognizers without a p-value count towards m (conservative)."""
    order = sorted(pvals, key=pvals.get)
    adj, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m-i)*pvals[k]))
        adj[k] = run
    return adj


def counting_summary(table: dict) -> dict:
    """Counts for G2 and validity from one recognizer's classified counting table."""
    n_prim = len(table)*TOKENS
    ec = sum(conds[k]["CA"] == "A" for conds in table.values() for k in range(TOKENS)) + \
        sum(conds[k]["CB"] == "B" for conds in table.values() for k in range(TOKENS))
    uc = sum(conds[k]["CA"] == "B" for conds in table.values() for k in range(TOKENS)) + \
        sum(conds[k]["CB"] == "A" for conds in table.values() for k in range(TOKENS))
    es = sum(conds[k]["SA"] == "A" for conds in table.values() for k in range(TOKENS)) + \
        sum(conds[k]["SB"] == "B" for conds in table.values() for k in range(TOKENS))
    ec_clean = sum(c["clean"]["CA"] == "A" for c in table.values())+sum(c["clean"]["CB"] == "B" for c in table.values())
    clean_faithful = sum(c["clean"][arm] == "W" for c in table.values() for arm in ARMS)
    unloc = sum(conds[k][arm] == "unlocatable" for conds in table.values() for k in range(TOKENS) for arm in ARMS)
    return dict(E_C=ec, U_C=uc, E_S=es, n_counting=2*n_prim, E_C_clean=ec_clean, n_clean=2*len(table),
                clean_faithful=clean_faithful, n_clean_all=4*len(table), unlocatable=unloc, n_primary_all=4*n_prim)


def gate(per_recognizer: dict[str, dict]) -> dict:
    """per_recognizer[name] = dict(calibration_status, table, n_accuracy) or {} if not run.
    Pass = G1 (validity) and G2 (actual counting substitution) and G3 (counting-specific
    contrast, Holm-significant, point estimate >= 0.05). Recognizers that were not run or not
    calibrated fail and still count towards the Holm denominator."""
    stats, pvals = {}, {}
    for name in RECOGNIZERS:
        r = per_recognizer.get(name) or {}
        if r.get("calibration_status") not in ("fit", "fallback") or not r.get("table"):
            stats[name] = dict(passed=False, reason="not calibrated or not run")
            continue
        s = counting_summary(r["table"])
        t = family_t(r["table"])
        vals = [t[k] for k in sorted(t)]
        mean_t = sum(vals)/len(vals)
        p = sign_flip_p(vals)
        pvals[name] = p
        g1 = dict(clean_faithful=s["clean_faithful"]/s["n_clean_all"] >= CLEAN_FAITHFUL_MIN,
                  unlocatable=s["unlocatable"]/s["n_primary_all"] <= UNLOCATABLE_MAX,
                  n_accuracy=N_ACCURACY[0] <= r["n_accuracy"] <= N_ACCURACY[1])
        g2 = dict(over_swapped=(s["E_C"]-s["U_C"])/s["n_counting"] >= POINT_THRESHOLD,
                  over_clean=s["E_C"]/s["n_counting"]-s["E_C_clean"]/s["n_clean"] >= POINT_THRESHOLD)
        stats[name] = dict(summary=s, family_t=t, mean_t=mean_t, p=p, ci95=bootstrap_mean(vals), g1=g1, g2=g2,
                           n_accuracy=r["n_accuracy"])
    adj = holm(pvals)
    for name, st in stats.items():
        if "summary" not in st:
            continue
        st["p_holm"] = adj[name]
        st["g3"] = dict(point=st["mean_t"] >= POINT_THRESHOLD, significant=adj[name] <= ALPHA)
        st["passed"] = all(st["g1"].values()) and all(st["g2"].values()) and all(st["g3"].values())
    passed = [n for n in RECOGNIZERS if stats[n]["passed"]]
    return dict(recognizers=stats, passed=passed,
                recommendation="present Stage B design for approval" if passed else "close: no recognizer passed")


# ---- Phase 05A resource ledger ------------------------------------------------------

ALLOWANCE = dict(local_seconds=10_800, kaggle_gpu_seconds=7_200, decodes=3_000, per_recognizer=1_000)
CHARGE_KINDS = ("synthesis", "engineering", "decode_local", "decode_kaggle", "analysis", "simulation", "test", "install")


def ledger_usage(folder) -> dict:
    import json
    from pathlib import Path
    used = dict(local_seconds=0., kaggle_gpu_seconds=0., decodes=0, engineering_decodes=0,
                by_recognizer={n: 0 for n in RECOGNIZERS})
    for p in sorted(Path(folder).glob("charge-*.json")):
        c = json.loads(p.read_bytes())
        used["kaggle_gpu_seconds" if c["kind"] == "decode_kaggle" else "local_seconds"] += c["seconds"]
        used["decodes"] += c.get("decodes", 0)
        used["engineering_decodes"] += c.get("engineering_decodes", 0)
        if c.get("recognizer"):
            used["by_recognizer"][c["recognizer"]] += c.get("decodes", 0)
    return used


def charge(folder, kind: str, seconds: float, decodes: int = 0, recognizer: str | None = None,
           engineering_decodes: int = 0, note: str = "") -> dict:
    """Exclusive numbered receipts; refuses a charge that would exceed the authorization."""
    import datetime
    import json
    from pathlib import Path
    require(kind in CHARGE_KINDS and seconds >= 0 and decodes >= 0, "phase05a charge")
    require(not decodes or recognizer in RECOGNIZERS, "decodes need a recognizer")
    used = ledger_usage(folder)
    key = "kaggle_gpu_seconds" if kind == "decode_kaggle" else "local_seconds"
    require(used[key]+seconds <= ALLOWANCE[key], "phase05a time allowance")
    require(used["decodes"]+decodes <= ALLOWANCE["decodes"], "phase05a decode allowance")
    if recognizer:
        require(used["by_recognizer"][recognizer]+decodes <= ALLOWANCE["per_recognizer"], "per-recognizer allowance")
    n = len(list(Path(folder).glob("charge-*.json")))
    rec = dict(kind=kind, seconds=seconds, decodes=decodes, recognizer=recognizer, engineering_decodes=engineering_decodes,
               note=note, utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    with open(Path(folder)/f"charge-{n:04d}.json", "x") as f:
        json.dump(rec, f, indent=1)
    return rec
