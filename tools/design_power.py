"""Phase 03A design comparison: analytic bounds and hypothetical simulations. No ASR, no audio.

Run with the pinned native venv:
  python -I -B tools/design_power.py OUT.json
Every simulated outcome is hypothetical; nothing here reads research data.
The decision rule mirrors analysis.summarize for general n (n=32 is cross-checked).
Simplifications: the N arm is taken to equal W in witness checks, and validity is
computed separately from the contrast (see `validity`).
"""
import json
import sys
from math import ceil, comb, log
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import analysis  # noqa: E402

SIGNS = np.array([1,-1,-1,1])   # MA, MB, LA, LB
SEED = 3031
REPS = 4000


def lower(x: np.ndarray) -> np.ndarray:
    """Product (Markov/AM-GM) lower bound of the mean, rows = replicates."""
    n = x.shape[-1]
    with np.errstate(divide="ignore"):
        s = np.log(np.clip(2+x,0,None)).sum(-1)
    return np.where((x<=-2).any(-1),-2.,np.exp((log(.025)+s)/n)-2)


def upper(x: np.ndarray) -> np.ndarray:
    return -lower(-x)


def analytic() -> dict:
    """Closed forms for the current all-in product bound (alpha=0.025)."""
    out = {}
    for n in (32,48,64,72,96,128,160,256):
        zero = 2-2*.025**(1/n)
        # Unresolved slots at rate r, each in a different family (k=1 there, hi=1/2):
        spread = {str(r):2-2*.025**(1/n)*.75**(4*r) for r in (.005,.01,.02,.03,.05)}
        # Independent slot loss: chance that some family has all four W slots lost,
        # which sets the widened upper bound to 2.
        full = {str(r):1-(1-r**4)**n for r in (.05,.10,.20)}
        out[n] = dict(all_zero_upper=zero,upper_spread_unresolved=spread,p_fully_unresolved_family=full)
    need = {str(r):next((n for n in range(8,5001) if 2-2*.025**(1/n)*.75**(4*r)<.10),None)
            for r in (0.,.005,.01,.02,.03,.05)}
    k1 = next(k for k in range(100) if .025*1.5**k>1)
    k05 = next(k for k in range(100) if .025*1.25**k>1)
    return dict(by_n=out,min_n_to_exclude_0_10_spread=need,plus_one_families_needed=k1,
                plus_half_families_needed=k05)


def lower_bet(x: np.ndarray, lam: float) -> np.ndarray:
    """Fixed-fraction betting lower bound: inf{m: prod(1+lam(x-m)/(2+m)) < 40}.
    Valid for independent non-identical D in [-2,2] by Markov and AM-GM, as the
    product bound (lam=1). lam<1 keeps every factor >= 1-lam > 0."""
    if lam>=1:
        return lower(x)
    lo,hi = np.full(x.shape[:-1],-2.),np.full(x.shape[:-1],2.)
    for _ in range(60):
        m = (lo+hi)/2
        k = np.log1p(lam*(x-m[...,None])/(2+m[...,None])).sum(-1)
        big = k>=log(40)
        lo,hi = np.where(big,m,lo),np.where(big,hi,m)
    return lo


def upper_bet(x: np.ndarray, lam: float) -> np.ndarray:
    return -lower_bet(-x,lam)


def simulate(rng, n: int, per_anchor: int, p: float, q: float, r: float, rho: float, rf: float = 0.) -> dict:
    """p: probability that an M arm yields its context's correct value (negative: the other one).
    q: symmetric context-free substitution rate per slot. r: unresolved rate per slot.
    rho: share of anchors that respond (p/rho inside them); 1 = homogeneous.
    rf: family-level loss: all four W context slots unresolved together."""
    anchors = n//per_anchor
    resp = rng.random((REPS,anchors))<rho
    pa = np.where(resp,min(1.,abs(p)/rho),0.)
    pf = np.repeat(pa,per_anchor,axis=1)                       # REPS x n
    sign = 1 if p>=0 else -1
    s = np.zeros((REPS,n,4),dtype=np.int64)
    flip = rng.random((REPS,n,2))<pf[...,None]
    s[...,0] = np.where(flip[...,0],sign,0)                     # MA -> A
    s[...,1] = np.where(flip[...,1],-sign,0)                    # MB -> B
    noise = (rng.random((REPS,n,4))<q)&(s==0)
    s = np.where(noise,rng.choice([-1,1],size=(REPS,n,4)),s)
    wide = (rng.random((REPS,n,4))<r)|(rng.random((REPS,n,1))<rf)
    obs = np.where(wide,0,s)
    c = (obs*SIGNS).sum(-1)
    k = wide.sum(-1)
    d = c/2
    lo,hi = (c-k)/2,(c+k)/2
    mean = d.mean(-1)
    loo = (d.sum(-1,keepdims=True)-d)/(n-1)
    math = ((obs[...,0]-obs[...,1])/2).mean(-1)
    eq = lambda v: (obs==v)
    a_obs = SIGNS*eq(1)
    a_low = np.where(wide,np.minimum(0,SIGNS),a_obs).sum(-1).mean(-1)
    b_obs = -SIGNS*eq(-1)
    b_low = np.where(wide,np.minimum(0,-SIGNS),b_obs).sum(-1).mean(-1)
    base = (obs[...,2]==0)&(obs[...,3]==0)&~wide[...,2]&~wide[...,3]
    wa = (base&(obs[...,0]==1)&~wide[...,0]&(obs[...,1]<=0)).sum(-1)
    wb = (base&(obs[...,1]==-1)&~wide[...,1]&(obs[...,0]>=0)).sum(-1)
    rule = {}
    for lam in LAMBDAS:
        lw,uw = lower_bet(lo,lam),upper_bet(hi,lam)
        ok = ((mean>=.10)&(lw>0)&(loo.min(-1)>0)&(math>0)&(a_low>0)&(b_low>0)&(np.minimum(wa,wb)>=2))
        ag = ~ok&(uw<.10)
        rule[str(lam)] = dict(replication=float(ok.mean()),against=float(ag.mean()),
                              inconclusive=float((~ok&~ag).mean()),mean_wide_upper=float(uw.mean()))
    lw,uw = lower(lo),upper(hi)
    passes = ((mean>=.10)&(lw>0)&(loo.min(-1)>0)&(math>0)&(a_low>0)&(b_low>0)
              &(np.minimum(wa,wb)>=2))
    against = ~passes&(uw<.10)
    # Anchor-cluster bound: product bound on the 32 anchor means (generalization beyond pools).
    am = d.reshape(REPS,anchors,per_anchor).mean(-1)
    ahi = ((c+k)/2).reshape(REPS,anchors,per_anchor).mean(-1)
    alo = ((c-k)/2).reshape(REPS,anchors,per_anchor).mean(-1)
    return dict(true_mean=p,
                replication=float(passes.mean()),against=float(against.mean()),
                inconclusive=float((~passes&~against).mean()),
                mean_wide_upper=float(uw.mean()),mean_wide_lower=float(lw.mean()),
                anchor_level_upper_below_0_10=float((upper(ahi)<.10).mean()),
                anchor_level_lower_above_0=float((lower(alo)>0).mean()),
                estimate_sd=float(mean.std()),anchor_mean_sd=float(am.mean(-1).std()),by_lambda=rule)


SCENARIOS = {
    "all_zero": dict(p=0.,q=0.,r=0.,rho=1.),
    "all_zero_r02": dict(p=0.,q=0.,r=.02,rho=1.),
    "all_zero_r05": dict(p=0.,q=0.,r=.05,rho=1.),
    "all_zero_r10": dict(p=0.,q=0.,r=.10,rho=1.),
    "noise_q05": dict(p=0.,q=.05,r=0.,rho=1.),
    "noise_q10_r05": dict(p=0.,q=.10,r=.05,rho=1.),
    "positive_0.05": dict(p=.05,q=.02,r=.02,rho=1.),
    "positive_0.10": dict(p=.10,q=.02,r=.02,rho=1.),
    "positive_0.20": dict(p=.20,q=.02,r=.02,rho=1.),
    "positive_0.30": dict(p=.30,q=.02,r=.02,rho=1.),
    "clustered_0.20_rho0.25": dict(p=.20,q=.02,r=.02,rho=.25),
    "reversed_0.20": dict(p=-.20,q=.02,r=.02,rho=1.),
    "all_zero_family_loss_01": dict(p=0.,q=0.,r=0.,rho=1.,rf=.01),
    "all_zero_family_loss_03": dict(p=0.,q=0.,r=0.,rho=1.,rf=.03),
    "positive_0.20_family_loss_03": dict(p=.20,q=.02,r=0.,rho=1.,rf=.03),
}
LAMBDAS = (1.,.9,.75,.5)
DESIGNS = {"A_32x5x3": (32,1),"BCD_96": (96,3),"E_256": (256,8)}


def validity(n_N: int, n_W: int, f: float, m: float) -> float:
    """P(all floors) with independent streams: N faithful (all responses), N-W faithful,
    and each of 4 W context arms locating the marker. Product of binomial tails
    (N-W is a subset of N, so this is approximate)."""
    def tail(n,p,k):
        return sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1))
    return tail(n_N,f,ceil(.8*n_N))*tail(n_W,f,ceil(.8*n_W))*tail(n_W,m,ceil(.9*n_W))**4


def main() -> None:
    out = Path(sys.argv[1])
    rng = np.random.Generator(np.random.PCG64(SEED))
    # Cross-check the vectorized bound against analysis.interval at n=32.
    x = rng.integers(-4,5,size=32)/2
    ref = analysis.interval(list(x),list(x))
    assert abs(ref[0]-float(lower(x[None])[0]))<1e-12 and abs(ref[1]-float(upper(x[None])[0]))<1e-12
    y = rng.integers(-3,5,size=32)/2          # no -2: the all-in factor would be zero
    assert abs(lower_bet(y[None],.999999)[0]-lower(y[None])[0])<1e-4
    sims = {d:{s:simulate(rng,n,k,**kw) for s,kw in SCENARIOS.items()} for d,(n,k) in DESIGNS.items()}
    streams = {"A_32x5x3":(480,96,32),"B_96x5x1":(480,96,96),"C_96x5x3":(1440,288,96),
               "D_96x5_W+32x5_AB":(800,160,96),"E_256x5_W+32x5_AB":(1600,320,256)}
    val = {d:{f"f{f}_m{m}":validity(nN,nW,f,m) for f in (.85,.90,.95) for m in (.90,.95,.98,1.)}
           for d,(_,nN,nW) in streams.items()}
    zero_by_lambda = {str(l):{n:float(upper_bet(np.zeros((1,n)),l)[0]) for n in (32,96,160,256)} for l in LAMBDAS}
    one_lost = {str(l):{n:float(upper_bet(np.r_[np.zeros(n-1),2.][None],l)[0]) for n in (96,160,256)} for l in LAMBDAS}
    result = dict(seed=SEED,reps=REPS,analytic=analytic(),all_zero_upper_by_lambda=zero_by_lambda,
                  all_zero_upper_one_lost_family=one_lost,simulation=sims,validity=val,
                  streams={d:v[0] for d,v in streams.items()},
                  marker_survival_upper_0_of_8=1-.025**(1/8))
    out.write_text(json.dumps(result,indent=1))


if __name__=="__main__":
    main()
