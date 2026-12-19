"""Evaluator only. No threshold fitting or conditioning on an informative subset."""
from collections import Counter
from dataclasses import dataclass
from math import ceil, exp, fsum, log, log1p
from statistics import fmean
from .design import ARMS, Family, require
from .slot import Slot
from .stream import Packet, diagnostics

SIGNS = (1,-1,-1,1)


@dataclass(frozen=True)
class Outcome:
    d: float
    a: int
    b: int
    math: float
    listing: float
    narrow: tuple[float,float]
    wide: tuple[float,float]
    lower_a: int
    lower_b: int
    witness_a: bool
    witness_b: bool
    complete: bool
    any_target: bool


def contrast(f: Family, states: dict[str,tuple[Slot,bool]]) -> Outcome:
    require(set(states)==set(ARMS),"missing context")
    a,b,w = (f.answers[k] for k in "ABW")
    values = [states[k][0].value for k in ARMS]
    ma,mb,la,lb,n = values
    signed = [(z==a)-(z==b) for z in values[:4]]
    uncertain = [states[k][0].state.startswith("ambiguous") for k in ARMS[:4]]
    wide = [s.value is None or s.extensible or flag for s,flag in (states[k] for k in ARMS[:4])]

    def bounds(mask: list[bool]) -> tuple[float,float]:
        c = sum(z*sign for z,sign,m in zip(signed,SIGNS,mask) if not m)
        return ((c-sum(mask))/2,(c+sum(mask))/2)

    def direction(target: int, sign: int) -> tuple[int,int]:
        observed = [sign*c*(v==target) for c,v in zip(SIGNS,values)]
        return sum(observed),sum(min(0,sign*c) if m else z for c,z,m in zip(SIGNS,observed,wide))

    da,low_a = direction(a,1)
    db,low_b = direction(b,-1)
    math = (signed[0]-signed[1])/2
    listing = (signed[2]-signed[3])/2
    baseline = n==la==lb==w
    return Outcome(math-listing,da,db,math,listing,bounds(uncertain),bounds(wide),low_a,low_b,
                   baseline and ma==a and mb in (w,b) and not states["MA"][1],
                   baseline and mb==b and ma in (w,a) and not states["MB"][1],
                   None not in values[:4],any(signed))


LAMBDA = 0.9          # protocol v2 (owner approval, Phase 03B)
ALPHA = 0.025         # one-sided, per bound


def _log_wealth(x: list[float], m: float, lam: float) -> float:
    return fsum(log1p(lam*(z-m)/(2+m)) for z in x)


def bet_lower(x: list[float], lam: float = LAMBDA) -> float:
    """Fixed-fraction betting lower confidence bound for the mean of D in [-2,2].

    L = inf{m in (-2,2]: K(m) < log(1/ALPHA)}, K(m) = sum log(1+lam(x_i-m)/(2+m)).
    Validity: if the D_i are independent (or negatively associated, e.g. a simple
    random sample from one pool with one value function) with mean mu_bar > -2,
    then E prod(1+lam(D_i-mu_bar)/(2+mu_bar)) <= prod(1+lam(mu_i-mu_bar)/(2+mu_bar))
    <= 1 by AM-GM, and Markov gives P(K(mu_bar) >= log 40) <= 1/40. K is
    non-increasing in m, so L > mu_bar implies K(mu_bar) >= log 40. lam=1 is the
    v1 product bound; for lam < 1 every factor is at least 1-lam > 0, so one
    extreme observation cannot force the bound to -2.
    """
    n = len(x)
    require(n>=2 and 0<lam<=1 and all(-2<=z<=2 for z in x),"bounds")
    c = log(1/ALPHA)
    if lam==1:
        if -2 in x:
            return -2.
        return exp((log(ALPHA)+fsum(log(2+z) for z in x))/n)-2
    if all(z==-2 for z in x) or n*log1p(-lam)>=c:
        return -2.
    lo,hi = -2.,2.          # K(lo+) = +inf unless all x=-2; K(2) <= 0 < c
    for _ in range(200):
        mid = (lo+hi)/2
        if mid<=-2 or mid>=2 or mid in (lo,hi):
            break
        if _log_wealth(x,mid,lam)>=c:
            lo = mid
        else:
            hi = mid
    return lo


def interval(lo: list[float], hi: list[float], lam: float = LAMBDA) -> tuple[float,float]:
    require(len(lo)==len(hi)>=2 and all(-2<=l<=u<=2 for l,u in zip(lo,hi)),"bounds")
    return bet_lower(lo,lam),-bet_lower([-z for z in hi],lam)


def summarize(rows: dict, valid: bool, groups: dict | None = None, lam: float = LAMBDA) -> dict:
    """Decision rule for any number of families. `groups` maps family -> anchor
    for secondary generalization checks (leave-one-anchor-out, anchor-level bound)."""
    n = len(rows)
    require(n>=2,"family denominator")
    keys = sorted(rows)
    data = [rows[k] for k in keys]
    d = [r.d for r in data]
    loo = [(sum(d)-v)/(n-1) for v in d]
    ci = interval([r.wide[0] for r in data],[r.wide[1] for r in data],lam)
    counts = {k:sum(getattr(r,k) for r in data)
              for k in ("witness_a","witness_b","complete","any_target")}
    counts.update(double=sum(r.witness_a and r.witness_b for r in data),informative=sum(v!=0 for v in d))
    averages = {k:fmean(getattr(r,k) for r in data) for k in ("a","b","lower_a","lower_b","math","listing","d")}
    passes = (averages["d"]>=.10 and ci[0]>0 and min(loo)>0
              and min(averages[k] for k in ("math","lower_a","lower_b"))>0
              and min(counts["witness_a"],counts["witness_b"])>=2)
    decision = ("invalid" if not valid else "replication_candidate" if passes
                else "against_magnitude" if ci[1]<.10 else "inconclusive")
    out = dict(decision=decision,n=n,lam=lam,counts=counts,means=averages,raw_ci=interval(d,d,lam),wide_ci=ci,
               loo_sign_change=any((v>0)!=(averages["d"]>0) or (v<0)!=(averages["d"]<0) for v in loo),
               loo_threshold_crossing=any((v>=.10)!=(averages["d"]>=.10) for v in loo),
               narrow=[fmean(r.narrow[i] for r in data) for i in range(2)],
               wide=[fmean(r.wide[i] for r in data) for i in range(2)],loo=loo)
    if groups is not None:
        require(set(groups)==set(rows),"group keys")
        members = {}
        for k in keys:
            members.setdefault(groups[k],[]).append(rows[k])
        g = sorted(members)
        mean = lambda rs,f: fmean(f(r) for r in rs)
        lo_g = [mean(members[a],lambda r:r.wide[0]) for a in g]
        hi_g = [mean(members[a],lambda r:r.wide[1]) for a in g]
        logo = {a:fmean(r.d for b in g if b!=a for r in members[b]) for a in g}
        out["secondary"] = dict(groups=len(g),anchor_wide_ci=interval(lo_g,hi_g,lam),
                                leave_one_anchor_out_min=min(logo.values()),
                                leave_one_anchor_out_max=max(logo.values()))
    return out


def bootstrap_summary(means: list[float]) -> dict:
    require(len(means)==20000,"replicate count")
    ordered = sorted(means)
    def quantile(p: float) -> float:
        k = (len(ordered)-1)*p
        low = int(k)
        return ordered[low]+(ordered[low+1]-ordered[low])*(k-low)
    return dict(ci=[quantile(.025),quantile(.975)],zero=means.count(0)/len(means))


def bootstrap(rows: dict, groups: dict | None = None) -> dict:
    """Descriptive only. Family resampling, plus anchor-cluster resampling when
    groups are given. Fixed PCG64 seed 186401."""
    import numpy as np
    n = len(rows)
    require(np.__version__=="1.26.4" and n>=2,"bootstrap pin or size")
    keys = sorted(rows)
    rng = np.random.Generator(np.random.PCG64(186401))
    idx = rng.integers(0,n,size=(20000,n))
    results = {}
    for k in ("a","b","d","math","listing"):
        x = np.array([getattr(rows[i],k) for i in keys])
        results[k] = bootstrap_summary(x[idx].mean(axis=1).tolist()) | {"distinct":len(set(x))}
    if groups is not None:
        anchors = sorted({groups[i] for i in keys})
        pos = {a:j for j,a in enumerate(anchors)}
        sums,counts = np.zeros(len(anchors)),np.zeros(len(anchors))
        for i in keys:
            sums[pos[groups[i]]] += rows[i].d
            counts[pos[groups[i]]] += 1
        pick = rng.integers(0,len(anchors),size=(20000,len(anchors)))
        results["d_anchor_cluster"] = bootstrap_summary((sums[pick].sum(1)/counts[pick].sum(1)).tolist())
    return results


def validity(faithful: int, faithful_w: int, resolved: dict[str,int], n_w: int = 32, n_n: int = 96) -> bool:
    """Floors: N faithful at 1,280 ms >= ceil(0.8 n_n) over all N streams and
    >= ceil(0.8 n_w) over N-W; each W context arm >= ceil(0.9 n_w) resolved slots
    at 640 ms (v1: marker located; v2: attributable answer slot)."""
    require(0<=faithful_w<=n_w<=n_n and 0<=faithful-faithful_w<=n_n-n_w and
            set(resolved)==set(ARMS[:4]) and all(0<=v<=n_w for v in resolved.values()),"validity counts")
    return (faithful>=ceil(.8*n_n) and faithful_w>=ceil(.8*n_w)
            and min(resolved.values())>=ceil(.9*n_w))


def attributable(s: Slot) -> bool:
    """v2 replacement for 'marker located': clean answer boundary and some
    post-onset output. Says nothing about which number was recognized."""
    return s.state not in ("ambiguous_anchor","missing_value","missing_stream")


def evaluate(planned: dict, traces: dict, *, method: str, control_passed: bool,
             construction_verified: bool) -> dict:
    """Join already recorded streams for any planned cohort (design.Planned).
    traces: stream_id -> (onset, end, packets). No calls to ASR."""
    from .design import stream_id
    expected = {stream_id(p.id,arm,r) for p in planned.values() for r in p.responses for arm in ARMS}
    require(len({p.family for p in planned.values()})==len(planned) and set(traces)==expected,"duplicate or missing")
    rows,details,table,groups = {},{},Counter(),{}
    resolved = dict.fromkeys(ARMS[:4],0)
    faithful = faithful_w = n_n = 0
    for fid,p in sorted(planned.items()):
        f = p.family
        groups[fid] = f.x
        current = {}
        for role in p.responses:
            spoken = f.answers[role]
            schedule = None
            for arm in ARMS:
                key = stream_id(fid,arm,role)
                o,t,packets = traces[key]
                result = diagnostics(packets,o,t,spoken,(f.answers["A"],f.answers["B"]),method)
                result.update(spoken=spoken,expected=f.answers[arm[1]] if arm.startswith("M") else None,
                              operand_echo={ms:s.value in (f.x,f.u,f.v)
                                            for ms,(s,_) in result["horizons"].items()})
                details[key] = result
                timing = (o,t,result["steps"])
                require(bool(result["steps"]) and (schedule is None or timing==schedule),"unmatched decoder timing")
                schedule = timing
                for ms,(s,_) in result["horizons"].items():
                    category = next((k for k,n in f.answers.items() if n==s.value),
                                    "other" if s.value is not None else s.state)
                    table[arm,role,ms,category] += 1
                if arm=="N":
                    n_n += 1
                    if result["horizons"][1280][0].value==spoken:
                        faithful += 1
                        faithful_w += role=="W"
                if role=="W":
                    current[arm] = result["horizons"][640]
                    if arm!="N":
                        resolved[arm] += attributable(current[arm][0])
        rows[fid] = contrast(f,current)
    n_w = len(planned)
    ok = validity(faithful,faithful_w,resolved,n_w,n_n) and control_passed and construction_verified
    require(sum(table.values())==3*len(traces),"horizon ledger")
    return dict(summary=summarize(rows,ok,groups),outcomes=rows,details=details,table=table,
                resolved=resolved,faithful=faithful,faithful_w=faithful_w,n_n=n_n,groups=groups)
