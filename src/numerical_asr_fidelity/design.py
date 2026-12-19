"""Pure design functions. No default seed and no cohort generator entry point."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from hashlib import sha256
from hmac import digest
from itertools import product

ANCHORS = tuple(x for x in range(31, 67) if x not in (40, 50, 58, 60))
STRATA = tuple(product("AB", "AB", ("far", "near")))
ARMS = ("MA", "MB", "LA", "LB", "N")
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen".split()
TENS = "x x twenty thirty forty fifty sixty seventy eighty".split()
UNITS_PH = "_|W AH N|T UW|TH R IY|F AO R|F AY V|S IH K S|S EH V AH N|EY T|N AY N".split("|")
TENS_PH = "_|_|T W EH N T IY|TH ER T IY|F AO R T IY|F IH F T IY|S IH K S T IY|S EH V AH N T IY|EY T IY".split("|")


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def spelling(n: int) -> str:
    if 1 <= n <= 17:
        return ONES[n]
    require(21 <= n <= 89 and n % 10 != 0, "unsupported cardinal")
    return f"{TENS[n//10]} {ONES[n%10]}"


def phones(n: int) -> list[str]:
    return (TENS_PH[n//10]+" "+UNITS_PH[n%10]).split()


@cache
def distance(w: int, y: int) -> Fraction:
    a, b = phones(w), phones(y)
    row = list(range(len(b)+1))
    for i, p in enumerate(a, 1):
        nxt = [i]
        for j, q in enumerate(b, 1):
            nxt.append(min(nxt[-1]+1, row[j]+1, row[j-1]+(p != q)))
        row = nxt
    return Fraction(row[-1], max(len(a), len(b)))


@dataclass(frozen=True, order=True)
class Family:
    x: int
    u: int
    v: int
    w: int

    @property
    def answers(self) -> dict[str, int]:
        return {"A": self.x+self.u-self.v, "B": self.x+self.v-self.u, "W": self.w}

    def plan(self) -> dict[str, tuple[str, ...]]:
        out = {"N": ()}
        for a, left, right in (("A", self.u, self.v), ("B", self.v, self.u)):
            for kind, first, last in (("M", "plus", "minus"), ("L", "then", "then")):
                out[kind+a] = (spelling(self.x), first, spelling(left), last, spelling(right))
        return out


def layout() -> dict[int, tuple[tuple[str, ...], int]]:
    out = {}
    for b in range(4):
        group = ANCHORS[8*b:8*b+8]
        for i, x in enumerate(sorted(group, key=lambda x: sha256(f"naf01-layout-v1|{b}|{x}".encode()).digest())):
            out[x] = (STRATA[i], 80*((i+b) % 4))
    return out


def pools(x: int) -> tuple[dict, dict]:
    """Audit one anchor. Only aggregate counts should leave preflight."""
    require(x in ANCHORS, "anchor")
    groups = defaultdict(list)
    counts = defaultdict(int)
    for u, v in product(range(1,18), repeat=2):
        if u == v:
            continue
        a, b = x+u-v, x+v-u
        for w in range(min(a,b)+1, max(a,b)):
            numbers = {a,b,w}
            if any(n < 21 or n > 89 or n % 10 == 0 for n in numbers):
                counts["range_or_unit"] += 1
            elif numbers & {x,u,v,x+u,x+v}:
                counts["collision"] += 1
            elif min(abs(w-a),abs(w-b)) < 2:
                counts["too_close"] += 1
            else:
                da, db = distance(w,a), distance(w,b)
                if da == db:
                    counts["tie"] += 1
                    continue
                key = ("A" if a>b else "B", "A" if da<db else "B")
                groups[key].append((min(da,db), abs(da-db), Family(x,u,v,w)))
    result = {}
    for key in product("AB",repeat=2):
        rows = sorted(groups[key])
        levels = sorted({r[0] for r in rows})
        m = len(levels)//3
        require(m > 0, "insufficient distance levels")
        for tail, keep in (("near",levels[:m]), ("far",levels[-m:])):
            result[key+(tail,)] = tuple(f for d, _, f in rows if d in keep)
        counts["middle"] += sum(d in levels[m:-m] for d,_,_ in rows)
    return result, dict(counts)


def draw(pool: tuple[Family,...], key: bytes) -> Family:
    require(len(key)==32 and bool(pool), "seed or pool")
    x = pool[0].x
    require(all(r.x==x for r in pool) and len(set(pool))==len(pool), "mixed or duplicate pool")
    limit = 2**256 - 2**256 % len(pool)
    counter = 0
    while True:
        n = int.from_bytes(digest(key,f"family|{x}|{counter}".encode(),"sha256"),"big")
        if n < limit:
            return pool[n % len(pool)]
        counter += 1


def order_key(key: bytes, x: int, arm: str, response: str) -> tuple[bytes,bytes]:
    require(len(key)==32 and arm in ARMS and response in ("A","B","W"), "order")
    msg = f"order|{x}|{arm}|{response}".encode()
    return digest(key,msg,"sha256"), msg


# ---- Protocol v2 (Phase 03B): Design E with orientation-free pools ----------
#
# Swapping u and v maps a family in stratum (A,A,t) to one in (B,B,t) and
# (A,B,t) to (B,A,t): the five context stimuli are identical, only the A/B
# labels swap, and D is unchanged. The 256 labelled pools therefore form 128
# mirror pairs. v2 samples each of the 128 orientation-free pools twice without
# replacement (256 distinct problems). Canonical orientation: u > v, so A is
# the larger correct answer and B the smaller. Both draws of a pool share its
# design phase, so they have the same value function (needed for negative
# association, see analysis.interval).
CLASSES = tuple(product(("larger", "smaller"), ("far", "near")))
DRAWS = 2


def pool_id(x: int, cls: tuple[str, str]) -> str:
    require(x in ANCHORS and cls in CLASSES, "pool")
    return f"x{x}-{cls[0]}-{cls[1]}"


def family_id(x: int, cls: tuple[str, str], k: int) -> str:
    require(k in range(DRAWS), "draw index")
    return f"naf02|{pool_id(x, cls)}|d{k}"


def canonical(f: Family) -> Family:
    return f if f.u > f.v else Family(f.x, f.v, f.u, f.w)


def pools_v2(x: int) -> dict[str, tuple[Family, ...]]:
    """Orientation-free pools for one anchor; checks the mirror bijection."""
    labelled, _ = pools(x)
    out = {}
    for rel, (larger, smaller) in (("larger", ("AA", "BB")), ("smaller", ("AB", "BA"))):
        for tail in ("far", "near"):
            a = labelled[(larger[0], larger[1], tail)]
            b = labelled[(smaller[0], smaller[1], tail)]
            ca, cb = {canonical(f) for f in a}, {canonical(f) for f in b}
            require(len(ca) == len(a) == len(b) == len(cb) and ca == cb, "mirror bijection")
            require(all(f.u > f.v for f in a), "orientation")
            out[pool_id(x, (rel, tail))] = tuple(sorted(ca))
    return out


def all_pools() -> dict[str, tuple[Family, ...]]:
    out = {}
    for x in ANCHORS:
        out.update(pools_v2(x))
    require(len(out) == 128, "pool count")
    return out


def phase_v2() -> dict[str, int]:
    """Latin rotation: each anchor uses all four phases once; each class gets
    each phase eight times. Fixed before any seed."""
    out = {}
    for b in range(4):
        group = ANCHORS[8*b:8*b+8]
        ranked = sorted(group, key=lambda x: sha256(f"naf02-layout|{b}|{x}".encode()).digest())
        for i, x in enumerate(ranked):
            for c, cls in enumerate(CLASSES):
                out[pool_id(x, cls)] = 80*((i+b+c) % 4)
    return out


def diagnostic_slots() -> tuple[str, ...]:
    """The 32 A/B diagnostic family ids, fixed before any seed: one per anchor,
    eight per class, eight per phase, half from each draw index."""
    out = []
    for b in range(4):
        group = ANCHORS[8*b:8*b+8]
        ranked = sorted(group, key=lambda x: sha256(f"naf02-layout|{b}|{x}".encode()).digest())
        for i, x in enumerate(ranked):
            out.append(family_id(x, CLASSES[i % 4], i // 4))
    return tuple(sorted(out))


def draw_pair(pool: tuple[Family, ...], key: bytes, pid: str) -> tuple[Family, Family]:
    """Simple random sample of two distinct problems, HMAC domain-separated by pool id."""
    require(len(key) == 32 and len(pool) >= 2 and len(set(pool)) == len(pool), "seed or pool")
    require(len({f.x for f in pool}) == 1 and all(f.u > f.v for f in pool), "mixed or oriented pool")
    remaining = list(pool)
    chosen = []
    for k in range(DRAWS):
        limit = 2**256 - 2**256 % len(remaining)
        counter = 0
        while True:
            n = int.from_bytes(digest(key, f"naf02-draw|{pid}|{k}|{counter}".encode(), "sha256"), "big")
            if n < limit:
                chosen.append(remaining.pop(n % len(remaining)))
                break
            counter += 1
    return chosen[0], chosen[1]


@dataclass(frozen=True)
class Planned:
    id: str
    pool: str
    family: Family
    phase: int
    diagnostic: bool

    @property
    def responses(self) -> tuple[str, ...]:
        return ("A", "B", "W") if self.diagnostic else ("W",)


def cohort(key: bytes) -> dict[str, Planned]:
    """Design E cohort from a 32-byte key. Never called with the research seed
    before protocol freeze; tests use fabricated keys."""
    phases, slots, out = phase_v2(), set(diagnostic_slots()), {}
    for pid, pool in all_pools().items():
        x = pool[0].x
        cls = next(c for c in CLASSES if pool_id(x, c) == pid)
        for k, f in enumerate(draw_pair(pool, key, pid)):
            fid = family_id(x, cls, k)
            out[fid] = Planned(fid, pid, f, phases[pid], fid in slots)
    require(len(out) == 256 and len({p.family for p in out.values()}) == 256, "cohort size or duplicate")
    return out


def stream_id(fid: str, arm: str, response: str) -> str:
    require(fid.startswith("naf02|") and arm in ARMS and response in ("A", "B", "W"), "stream id")
    return f"{fid}|{arm}|{response}"


def order_v2(key: bytes, planned: dict[str, Planned]) -> list[str]:
    """Execution order over all streams: sort by HMAC of the unique stream id."""
    require(len(key) == 32, "order key")
    ids = [stream_id(p.id, arm, r) for p in planned.values() for r in p.responses for arm in ARMS]
    require(len(ids) == len(set(ids)), "duplicate stream id")
    return sorted(ids, key=lambda s: digest(key, ("naf02-order|"+s).encode(), "sha256"))


def storage_key(sid: str) -> str:
    """Filename-safe, reversible directory name for a stream id ('|' is not
    allowed in Windows paths; ids never contain '_')."""
    require(sid.startswith("naf02|") and "_" not in sid and sid.count("|")==4, "stream id")
    return sid.replace("|", "_")
