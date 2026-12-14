#!/usr/bin/env python3
"""E17 falsification (post-hoc, after prereg results): family-level bootstrap + leave-one-family-out + per-family wins."""
import json, sys, pathlib
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import e17_eval as G  # noqa: E402
E = G.E

if __name__ == "__main__":
    with Pool(3) as pool:
        per = dict(pool.map(G.run_family, [(f, sys.argv[1]) for f in E.FAMS]))
    A, B = "H-Wrej@4096", "H"
    cat = {f: {a: {k: np.concatenate(per[f][a][k]) for k in ("pos", "nm")} for a in (A, B)} for f in E.FAMS}

    def d(fams):
        return (G.r05(np.concatenate([cat[f][A]["pos"] for f in fams]), np.concatenate([cat[f][A]["nm"] for f in fams]))
                - G.r05(np.concatenate([cat[f][B]["pos"] for f in fams]), np.concatenate([cat[f][B]["nm"] for f in fams])))
    rng = np.random.default_rng(17017)
    F = list(E.FAMS)
    bs = [d([F[j] for j in rng.integers(0, len(F), len(F))]) for _ in range(1000)]
    loo = {f: round(d([g for g in F if g != f]), 4) for f in F}
    wins = {f: round(d([f]), 4) for f in F}
    out = {"fam_boot_lo": round(float(np.percentile(bs, 2.5)), 4), "fam_boot_hi": round(float(np.percentile(bs, 97.5)), 4),
           "fam_boot_p_le0": round(float(np.mean(np.asarray(bs) <= 0)), 3),
           "loo_min": min(loo.values()), "loo_argmin": min(loo, key=loo.get),
           "per_fam_pos": sum(v > 0 for v in wins.values()), "per_fam_neg": sum(v < 0 for v in wins.values()),
           "per_fam": wins}
    json.dump(out, open(E.R / "e17_falsify.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
