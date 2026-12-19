"""Phase 03B design check with the approved method (lambda = 0.9). Hypothetical only; no ASR.

  python -I -B tools/design_power_v2.py OUT.json

Differences from tools/design_power.py (Phase 03A, kept for its receipt):
- lambda = 0.9 everywhere (lambda = 1 only in an explicit comparison block);
- Design E as implemented: 128 orientation-free pools, two draws each, anchors
  clustering eight families;
- the N arm and validity floors are simulated jointly with the contrast, so
  conditional decision rates (rule applied, validity ignored) and overall
  experimental outcomes (invalid, or valid with each decision) are both reported;
- Monte Carlo coverage of the bound for independent non-identical draws and for
  two-per-pool simple random samples.
Witness checks use the simulated N arm; other simplifications as in Phase 03A.
"""
import json
import sys
from math import ceil, log
from pathlib import Path
import numpy as np

SIGNS = np.array([1,-1,-1,1])
SEED = 30302
REPS = 4000
LAM = 0.9


def bet_lower(x: np.ndarray, lam: float) -> np.ndarray:
    n = x.shape[-1]
    if lam>=1:
        with np.errstate(divide="ignore"):
            s = np.log(np.clip(2+x,0,None)).sum(-1)
        return np.where((x<=-2).any(-1),-2.,np.exp((log(.025)+s)/n)-2)
    lo,hi = np.full(x.shape[:-1],-2.),np.full(x.shape[:-1],2.)
    for _ in range(60):
        m = (lo+hi)/2
        big = np.log1p(lam*(x-m[...,None])/(2+m[...,None])).sum(-1)>=log(40)
        lo,hi = np.where(big,m,lo),np.where(big,hi,m)
    return np.where((x<=-2).all(-1),-2.,lo)


def bet_upper(x,lam):
    return -bet_lower(-x,lam)


DESIGNS = {  # families, families per anchor, A/B diagnostic families
    "A_32x5x3": (32,1,32),
    "D_96x5W+32AB": (96,3,32),
    "E_256x5W+32AB": (256,8,32),
}


def simulate(rng, n, per_anchor, n_ab, p=0., q=0., r=0., rho=1., rf=0., f=1., a=5/6, lam=LAM):
    anchors = n//per_anchor
    resp = rng.random((REPS,anchors))<rho
    pa = np.repeat(np.where(resp,min(1.,abs(p)/rho),0.),per_anchor,axis=1)
    sign = 1 if p>=0 else -1
    s = np.zeros((REPS,n,4),dtype=np.int64)
    flip = rng.random((REPS,n,2))<pa[...,None]
    s[...,0] = np.where(flip[...,0],sign,0)
    s[...,1] = np.where(flip[...,1],-sign,0)
    noise = (rng.random((REPS,n,4))<q)&(s==0)
    s = np.where(noise,rng.choice([-1,1],size=(REPS,n,4)),s)
    wide = (rng.random((REPS,n,4))<r)|(rng.random((REPS,n,1))<rf)
    obs = np.where(wide,0,s)
    c,k = (obs*SIGNS).sum(-1),wide.sum(-1)
    d,lo,hi = c/2,(c-k)/2,(c+k)/2
    mean = d.mean(-1)
    loo = (d.sum(-1,keepdims=True)-d)/(n-1)
    math_ = ((obs[...,0]-obs[...,1])/2).mean(-1)
    a_low = np.where(wide,np.minimum(0,SIGNS),SIGNS*(obs==1)).sum(-1).mean(-1)
    b_low = np.where(wide,np.minimum(0,-SIGNS),-SIGNS*(obs==-1)).sum(-1).mean(-1)
    n_w_ok = rng.random((REPS,n))<f                      # N arm, W response, faithful
    base = (obs[...,2]==0)&(obs[...,3]==0)&~wide[...,2]&~wide[...,3]&n_w_ok
    wa = (base&(obs[...,0]==1)&~wide[...,0]&(obs[...,1]<=0)).sum(-1)
    wb = (base&(obs[...,1]==-1)&~wide[...,1]&(obs[...,0]>=0)).sum(-1)
    lw,uw = bet_lower(lo,lam),bet_upper(hi,lam)
    rep = (mean>=.10)&(lw>0)&(loo.min(-1)>0)&(math_>0)&(a_low>0)&(b_low>0)&(np.minimum(wa,wb)>=2)
    ag = ~rep&(uw<.10)
    # Validity floors (generalized): N faithful over all N streams, N-W, attributable per W arm.
    n_n = n+2*n_ab
    faithful = n_w_ok.sum(-1)+rng.binomial(2*n_ab,f,size=REPS)
    attributable = (~wide|(rng.random((REPS,n,4))<a)).sum(1)
    valid = (faithful>=ceil(.8*n_n))&(n_w_ok.sum(-1)>=ceil(.8*n))&(attributable.min(-1)>=ceil(.9*n))
    am = lambda v: float(v.mean())
    return dict(conditional=dict(replication=am(rep),against=am(ag),inconclusive=am(~rep&~ag)),
                overall=dict(invalid=am(~valid),valid_replication=am(valid&rep),valid_against=am(valid&ag),
                             valid_inconclusive=am(valid&~rep&~ag)),
                mean_wide_upper=am(uw),mean_wide_lower=am(lw))


SCENARIOS = {
    "ideal_all_zero": dict(),
    "ideal_mu_0.10": dict(p=.10,q=.02),
    "ideal_mu_0.20": dict(p=.20,q=.02),
    "reversed_-0.20": dict(p=-.20,q=.02),
    "r02_f95_all_zero": dict(r=.02,f=.95),
    "r02_f95_mu_0.20": dict(p=.20,q=.02,r=.02,f=.95),
    "r02_f95_rf01_all_zero": dict(r=.02,f=.95,rf=.01),
    "r10_f90_all_zero": dict(r=.10,f=.90),
    "r10_f90_mu_0.20": dict(p=.20,q=.02,r=.10,f=.90),
    "r25_f80_all_zero": dict(r=.25,f=.80),
    "r25_f80_mu_0.30": dict(p=.30,q=.02,r=.25,f=.80),
    # Phase 03B engineering: unresolved about 3/7 to 4/7 in numeric contexts,
    # silence-context fidelity 3/3 (timing) but pooled 8/14; illustrative only.
    "observed_like_r43_f80_all_zero": dict(r=.43,f=.80),
    "observed_like_r43_f80_mu_0.30": dict(p=.30,q=.02,r=.43,f=.80),
    "observed_like_r43_f95_mu_0.50": dict(p=.50,q=.02,r=.43,f=.95),
}


def coverage(rng, reps=20000) -> dict:
    out = {}
    # Independent, non-identical: five support patterns cycled over n=64.
    supports = [np.array(v,float) for v in ((-2,0,2),(0,1),(-1,2),(0,0),(-2,2))]
    spec = [supports[i%5] for i in range(64)]
    mu = float(np.mean([s.mean() for s in spec]))
    x = np.stack([rng.choice(s,size=reps) for s in spec],axis=1)
    out["independent_n64"] = dict(lower_miss=float((bet_lower(x,LAM)>mu).mean()),
                                  upper_miss=float((bet_upper(x,LAM)<mu).mean()))
    # Two-per-pool SRS from 128 fixed pools of 20 values with skewed contents.
    pools = rng.choice([-2.,-1.,0.,1.,2.],p=[.05,.1,.6,.15,.1],size=(128,20))
    mu = float(pools.mean())
    idx = np.argsort(rng.random((reps,128,20)),axis=2)[...,:2]
    x = np.take_along_axis(np.broadcast_to(pools,(reps,128,20)),idx,axis=2).reshape(reps,256)
    out["pool_srs_n256"] = dict(lower_miss=float((bet_lower(x,LAM)>mu).mean()),
                                upper_miss=float((bet_upper(x,LAM)<mu).mean()))
    # Boundary-heavy: values only at -2 and +2 with mean near the edge.
    x = np.where(rng.random((reps,100))<.97,-2.,2.)
    mu = -2+4*.03
    out["edge_n100"] = dict(lower_miss=float((bet_lower(x,LAM)>mu).mean()),
                            upper_miss=float((bet_upper(x,LAM)<mu).mean()))
    return out


def main() -> None:
    rng = np.random.Generator(np.random.PCG64(SEED))
    sims = {d:{s:simulate(rng,n,k,ab,**kw) for s,kw in SCENARIOS.items()} for d,(n,k,ab) in DESIGNS.items()}
    compare = {d:{s:simulate(rng,n,k,ab,lam=1.,**kw)["conditional"] for s,kw in SCENARIOS.items()
                  if s in ("ideal_all_zero","r02_f95_rf01_all_zero","r02_f95_mu_0.20")}
               for d,(n,k,ab) in DESIGNS.items()}
    zero = {d:float(bet_upper(np.zeros((1,n)),LAM)[0]) for d,(n,_,_) in DESIGNS.items()}
    Path(sys.argv[1]).write_text(json.dumps(dict(seed=SEED,reps=REPS,lam=LAM,all_zero_upper=zero,
                                                 simulation=sims,lambda_one_comparison=compare,
                                                 coverage=coverage(rng)),indent=1))


if __name__=="__main__":
    main()
