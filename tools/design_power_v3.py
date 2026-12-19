"""Phase 03C prospective feasibility boundary for Design E (lambda = 0.9). Hypothetical only.

  python -I -B tools/design_power_v3.py OUT.json [OBSERVED.json]

Adds correlated failure to tools/design_power_v2.py: with probability h a family's
W answer audio is "hard" for the recognizer, so its N stream is unfaithful and all
four context slots are unresolved (identical W PCM in every arm). Independently, each
context slot is unresolved with probability r and the N stream is unfaithful with
probability 1-f. Reports, per (r, h, f), the overall probability of a valid and
correct decision under D = 0 (exclude +0.10) and under mu = 0.20 (replicate).
With OBSERVED.json (rates estimated from Phase 03C engineering data) it also
simulates those rates.
"""
import importlib.util
import json
import sys
from math import ceil
from pathlib import Path
import numpy as np

spec = importlib.util.spec_from_file_location("dp2", Path(__file__).with_name("design_power_v2.py"))
dp2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dp2)
SIGNS, LAM = dp2.SIGNS, dp2.LAM
SEED, REPS = 30303, 2000
N, PER_ANCHOR, N_AB = 256, 8, 32


def simulate(rng, p=0., q=.02, r=0., h=0., f=1., a=5/6, reps=REPS) -> dict:
    n = N
    pa = np.full((reps,n),abs(p))
    sign = 1 if p>=0 else -1
    s = np.zeros((reps,n,4),dtype=np.int64)
    flip = rng.random((reps,n,2))<pa[...,None]
    s[...,0] = np.where(flip[...,0],sign,0)
    s[...,1] = np.where(flip[...,1],-sign,0)
    noise = (rng.random((reps,n,4))<q)&(s==0)
    s = np.where(noise,rng.choice([-1,1],size=(reps,n,4)),s)
    hard = rng.random((reps,n))<h
    wide = (rng.random((reps,n,4))<r)|hard[...,None]
    obs = np.where(wide,0,s)
    c,k = (obs*SIGNS).sum(-1),wide.sum(-1)
    d,lo,hi = c/2,(c-k)/2,(c+k)/2
    mean = d.mean(-1)
    loo = (d.sum(-1,keepdims=True)-d)/(n-1)
    math_ = ((obs[...,0]-obs[...,1])/2).mean(-1)
    a_low = np.where(wide,np.minimum(0,SIGNS),SIGNS*(obs==1)).sum(-1).mean(-1)
    b_low = np.where(wide,np.minimum(0,-SIGNS),-SIGNS*(obs==-1)).sum(-1).mean(-1)
    n_ok = (rng.random((reps,n))<f)&~hard
    base = (obs[...,2]==0)&(obs[...,3]==0)&~wide[...,2]&~wide[...,3]&n_ok
    wa = (base&(obs[...,0]==1)&~wide[...,0]&(obs[...,1]<=0)).sum(-1)
    wb = (base&(obs[...,1]==-1)&~wide[...,1]&(obs[...,0]>=0)).sum(-1)
    lw,uw = dp2.bet_lower(lo,LAM),dp2.bet_upper(hi,LAM)
    rep = (mean>=.10)&(lw>0)&(loo.min(-1)>0)&(math_>0)&(a_low>0)&(b_low>0)&(np.minimum(wa,wb)>=2)
    ag = ~rep&(uw<.10)
    n_n = n+2*N_AB
    faithful = n_ok.sum(-1)+rng.binomial(2*N_AB,f*(1-h),size=reps)
    attributable = (~wide|(rng.random((reps,n,4))<a)).sum(1)
    valid = (faithful>=ceil(.8*n_n))&(n_ok.sum(-1)>=ceil(.8*n))&(attributable.min(-1)>=ceil(.9*n))
    return dict(invalid=float((~valid).mean()),valid_replication=float((valid&rep).mean()),
                valid_against=float((valid&ag).mean()),mean_upper=float(uw.mean()))


def main() -> None:
    rng = np.random.Generator(np.random.PCG64(SEED))
    grid = {}
    for f in (.90,.95,.98):
        for h in (0.,.005,.01,.02,.05):
            for r in (0.,.005,.01,.02,.03,.05):
                z = simulate(rng,0.,r=r,h=h,f=f)
                e = simulate(rng,.20,r=r,h=h,f=f)
                grid[f"f={f}|h={h}|r={r}"] = dict(f=f,h=h,r=r,zero_valid_against=z["valid_against"],
                                                  zero_invalid=z["invalid"],mu20_valid_replication=e["valid_replication"],
                                                  mu20_invalid=e["invalid"],mean_upper_zero=z["mean_upper"])
    out = dict(seed=SEED,reps=REPS,lam=LAM,grid=grid)
    if len(sys.argv)>2:
        obs = json.loads(Path(sys.argv[2]).read_text())
        out["observed"] = {k:dict(rates=v,zero=simulate(rng,0.,**v),mu20=simulate(rng,.20,**v))
                           for k,v in obs.items()}
    Path(sys.argv[1]).write_text(json.dumps(out,indent=1))


if __name__=="__main__":
    main()
