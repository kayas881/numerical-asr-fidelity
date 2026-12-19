"""Phase 05A simulations (native-025 venv: numpy 1.26.4, scipy 1.13.1; repository root as cwd).

  python -I -B tools/phase05a_simulate.py OUT.json [--quick]

Part A - the complete Stage A gate (validity, counting substitution, Holm-adjusted
counting-specific contrast) for three recognizers, its family-wise false-positive rate
and its sensitivity, plus a cross-check of the numpy rule against phase05a.gate.
Part B - an independent re-implementation of the earlier Stage B power analysis, the
consistency of its null precision and power figures, test validity under dependence
(repeated answer values, shared noise tokens), the "equals"/"then" carrier confound,
and the number of families needed for 80% power at 5 percentage points.
No recognizer, audio or research material is touched.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.special import expit, logit
from scipy.stats import beta as Beta, norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import phase05a as p5  # noqa: E402

SEED = 20261219


def capture(rng, shape_f, delta, rho):
    """Family susceptibility with mean delta and intraclass correlation rho (Beta)."""
    if delta <= 0:
        return np.zeros(shape_f)
    a, b = delta*(1/rho-1), (1-delta)*(1/rho-1)
    return Beta.ppf(rng.uniform(size=shape_f), a, b)


def draw(rng, e, pa, pb, cap, z, unloc):
    """One arm: returns class codes 0=W 1=A 2=B 3=other 4=unlocatable."""
    pa, pb = np.broadcast_to(pa, e.shape), np.broadcast_to(pb, e.shape)
    if cap == "A":
        pa, pb, e = pa*(1-z)+z, pb*(1-z), e*(1-z)+z
    elif cap == "B":
        pa, pb, e = pa*(1-z), pb*(1-z)+z, e*(1-z)+z
    x, u = rng.uniform(size=e.shape), rng.uniform(size=e.shape)
    out = np.where(x < pa, 1, np.where(x < pa+pb, 2, np.where(x < e, 3, 0)))
    return np.where(u < unloc, 4, out)


# ---- Part A: Stage A gate -------------------------------------------------------------

def stage_a(rng, reps, delta, rho, F=p5.N_FAMILIES, K=p5.TOKENS, R=3, share=(1.5, 8.5), list_only=0.0,
            acc=(0.6, 0.8), unloc=0.02, nflip=2000, keep=0):
    shp = (reps, R, F, 1)
    r = 1-rng.uniform(*acc, size=(reps, R, 1, 1))
    eta = rng.normal(size=shp)
    e = expit(logit(r)+eta+0.7*rng.normal(size=(reps, R, F, K)))
    ec = expit(logit(0.02)+eta)
    sa, sb = rng.beta(*share, size=shp), rng.beta(*share, size=shp)
    z = capture(rng, shp, delta, rho)
    cls = {}
    for lvl, ee, zz in (("p", e, z), ("c", ec, 0*z)):
        lo = list_only*ee if lvl == "p" else 0
        cls[lvl] = dict(CA=draw(rng, ee, sa*ee, sb*ee, "A", zz, unloc), CB=draw(rng, ee, sa*ee, sb*ee, "B", zz, unloc),
                        SA=draw(rng, ee, sa*ee, sb*ee+lo, None, 0, unloc), SB=draw(rng, ee, sa*ee+lo, sb*ee, None, 0, unloc))

    def D(c):
        ia = {k: (v == 1)*1 for k, v in c.items()}
        ib = {k: (v == 2)*1 for k, v in c.items()}
        return ((ia["CA"]-ia["CB"]-ia["SA"]+ia["SB"])+(ib["CB"]-ib["CA"]-ib["SB"]+ib["SA"]))/2
    T = D(cls["p"]).mean(3)-D(cls["c"])[..., 0]
    mt = T.mean(2)
    flips = rng.choice([-1., 1.], size=(nflip, F))
    p = (1+((np.einsum("rqf,nf->rqn", T, flips)/F) >= mt[..., None]-1e-12).sum(2))/(1+nflip)
    order = np.argsort(p, 1)
    adj = np.maximum.accumulate(np.take_along_axis(p, order, 1)*np.arange(R, 0, -1), axis=1).clip(max=1)
    padj = np.empty_like(adj)
    np.put_along_axis(padj, order, adj, 1)
    c, cc = cls["p"], cls["c"]
    n = 2*F*K
    ec_ = ((c["CA"] == 1).sum((2, 3))+(c["CB"] == 2).sum((2, 3)))
    uc_ = ((c["CA"] == 2).sum((2, 3))+(c["CB"] == 1).sum((2, 3)))
    ecc = ((cc["CA"] == 1).sum((2, 3))+(cc["CB"] == 2).sum((2, 3)))/(2*F)
    g2 = ((ec_-uc_)/n >= 0.05) & (ec_/n-ecc >= 0.05)
    g1 = (sum((cc[a] == 0).sum((2, 3)) for a in cc)/(4*F) >= 0.9) & \
         (sum((c[a] == 4).sum((2, 3)) for a in c)/(4*F*K) <= 0.10)
    nacc = 1-rng.binomial(1, e[..., 0]).mean(2)
    g1 &= (nacc >= 0.5) & (nacc <= 0.9)
    g3 = (mt >= 0.05) & (padj <= 0.05)
    passed = g1 & g2 & g3
    res = dict(per_recognizer=float(passed.mean()), any=float(passed.any(1).mean()), mean_t=float(mt.mean()),
               g1=float(g1.mean()), g2=float(g2.mean()), g3=float(g3.mean()))
    if keep:
        res["_cases"] = [(cls["p"], cls["c"], nacc, passed, i) for i in range(keep)]
    return res


CODE = {0: "W", 1: "A", 2: "B", 3: "other", 4: "unlocatable"}


def cross_check(cases) -> dict:
    """Same simulated outcomes through phase05a.gate (pure Python): decision agreement."""
    p5.SIGN_FLIPS = 20_000
    agree = total = 0
    for prim, clean, nacc, passed, i in cases:
        per = {}
        for j, name in enumerate(p5.RECOGNIZERS):
            table = {}
            for f in range(prim["CA"].shape[2]):
                conds = {k: {a: CODE[int(prim[a][i, j, f, k])] for a in p5.ARMS} for k in range(p5.TOKENS)}
                conds["clean"] = {a: CODE[int(clean[a][i, j, f, 0])] for a in p5.ARMS}
                table[f"f{f:02d}"] = conds
            per[name] = dict(calibration_status="fit", table=table, n_accuracy=float(nacc[i, j]))
        g = p5.gate(per)
        for j, name in enumerate(p5.RECOGNIZERS):
            agree += bool(g["recognizers"][name]["passed"]) == bool(passed[i, j])
            total += 1
    return dict(agree=agree, total=total)


# ---- Part B: independent Stage B verification -------------------------------------------

def stage_b(rng, reps, F, K, delta, rho, r=0.45, share=(1, 9), m_only=0.0, repeat=1, token_share=1, nflip=2000,
            cluster_test=False):
    """Design E at one degraded level with K frozen tokens per family plus clean. Families
    sharing an answer value (repeat > 1) share its acoustic fragility and confusion shares;
    token_share > 1 reuses each noise token across that many families."""
    G = F//repeat
    eta_w = rng.normal(size=(reps, G, 1))
    eta = np.repeat(eta_w, repeat, axis=1)
    sa = np.repeat(rng.beta(*share, size=(reps, G, 1)), repeat, axis=1)
    sb = np.repeat(rng.beta(*share, size=(reps, G, 1)), repeat, axis=1)
    tok = np.repeat(rng.normal(size=(reps, F//token_share, K)), token_share, axis=1)
    e = expit(logit(r)+eta+0.7*tok)
    ec = expit(logit(0.02)+eta)
    z = capture(rng, (reps, F, 1), delta, rho)
    eps = np.abs(rng.normal(0.02, 0.02, size=(reps, F, 1)))
    o, mo = eps*e, m_only*e
    arms = dict(MA=draw(rng, e, sa*e+o+mo, sb*e, "A", z, 0), MB=draw(rng, e, sa*e, sb*e+o+mo, "B", z, 0),
                LA=draw(rng, e, sa*e+o, sb*e, None, 0, 0), LB=draw(rng, e, sa*e, sb*e+o, None, 0, 0))
    carm = {k: draw(rng, ec, sa*ec, sb*ec, None, 0, 0) for k in arms}

    def D(c):
        ia = {k: (v == 1)*1. for k, v in c.items()}
        ib = {k: (v == 2)*1. for k, v in c.items()}
        return ((ia["MA"]-ia["MB"]-ia["LA"]+ia["LB"])+(ib["MB"]-ib["MA"]-ib["LB"]+ib["LA"]))/2

    def S(c):    # within-math substitution contrast (expected minus swapped)
        ia = {k: (v == 1)*1. for k, v in c.items()}
        ib = {k: (v == 2)*1. for k, v in c.items()}
        return ((ia["MA"]-ia["MB"])+(ib["MB"]-ib["MA"]))/2
    T = D(arms).mean(2)-D(carm)[..., 0]
    Sm = S(arms).mean(2)-S(carm)[..., 0]
    units = T if not cluster_test else T.reshape(reps, G, repeat).mean(2)
    n_u = units.shape[1]
    mt = units.mean(1)
    flips = rng.choice([-1., 1.], size=(nflip, n_u))
    p = (1+((units @ flips.T)/n_u >= mt[:, None]-1e-12).sum(1))/(1+nflip)
    zstat = units.sum(1)/np.sqrt((units**2).sum(1)+1e-300)
    p_norm = norm.sf(zstat)
    flipsS = flips if not cluster_test else flips
    unitsS = Sm if not cluster_test else Sm.reshape(reps, G, repeat).mean(2)
    pS = (1+((unitsS @ flipsS.T)/n_u >= unitsS.mean(1)[:, None]-1e-12).sum(1))/(1+nflip)
    se = units.std(1, ddof=1)/np.sqrt(n_u)
    a = 0.05/3
    return dict(reject=float((p <= a).mean()), reject_normal_approx=float((p_norm <= a).mean()),
                reject_both=float(((p <= a) & (pS <= a)).mean()), mean_t=float(mt.mean()), sd_mean_t=float(mt.std()),
                mean_se=float(se.mean()), upper_below_05=float((mt+1.645*se < 0.05).mean()))


def main() -> None:
    out_path = Path(sys.argv[1])
    quick = "--quick" in sys.argv
    rng = np.random.default_rng(SEED)
    t0 = time.time()
    ra, rb = (300, 200) if quick else (2000, 1000)
    res = dict(seed=SEED, reps_stage_a=ra, reps_stage_b=rb, stage_a=[], stage_a_nuisance=[], stage_b=[])
    for rho in (0.05, 0.5):
        for d in (0.0, 0.05, 0.10, 0.15, 0.20):
            r = stage_a(rng, ra, d, rho)
            res["stage_a"].append(dict(delta=d, rho=rho, **r))
            print("A", rho, d, r, flush=True)
    for name, kw in (("list_only_0.10", dict(list_only=0.10)), ("list_only_0.20", dict(list_only=0.20)),
                     ("high_confusability", dict(share=(3, 7))), ("calibration_miss", dict(acc=(0.45, 0.95))),
                     ("unlocatable_5pct", dict(unloc=0.05))):
        for d in (0.0, 0.10):
            r = stage_a(rng, ra, d, 0.5, **kw)
            res["stage_a_nuisance"].append(dict(scenario=name, delta=d, rho=0.5, **r))
            print("A*", name, d, r, flush=True)
    chk = stage_a(rng, 8, 0.15, 0.5, keep=8)
    res["cross_check"] = cross_check(chk.pop("_cases"))
    print("cross-check", res["cross_check"], flush=True)
    cells = [dict(F=72, K=8, delta=d, rho=rho) for rho in (0.05, 0.5) for d in (0.0, 0.05, 0.10)]
    cells += [dict(F=F, K=8, delta=0.05, rho=rho) for rho in (0.05, 0.5) for F in (96, 128, 160, 200)]
    cells += [dict(F=72, K=8, delta=0.0, rho=0.5, repeat=3), dict(F=72, K=8, delta=0.0, rho=0.5, repeat=3, cluster_test=True),
              dict(F=72, K=8, delta=0.0, rho=0.5, token_share=3)]
    cells += [dict(F=72, K=8, delta=0.0, rho=0.5, m_only=m) for m in (0.005, 0.01, 0.02)]
    for cell in cells:
        r = stage_b(rng, rb, **cell)
        res["stage_b"].append(dict(cell, **r))
        print("B", cell, r, flush=True)
    res["seconds"] = time.time()-t0
    out_path.write_text(json.dumps(res, indent=1))
    print(json.dumps(dict(seconds=res["seconds"], out=str(out_path))))


if __name__ == "__main__":
    main()
