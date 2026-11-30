#!/usr/bin/env python3
"""Information available on M3 DEVELOPMENT tables: first-order key conditioning vs joint (kind x vrule) structure.

Exact, from the public development tables in research/engineering/m3_generator (condition_tables, key weights);
no task is drawn, no sealed table is read. K = key, R = (A, V) = (kind, vrule) drawn from P_K. In log-loss bits:
  flat-store gain over uniform-plantable  ~ [log-loss uniform] - [H(A) + H(V)]          (marginals, no key)
  first-order key conditioning            = I(A;K) + I(V;K)                            (what a per-slot key store gets)
  joint beyond first order                = I(A;V|K) = H(A|K) + H(V|K) - H(R|K)        (what a joint store could add)
These are idealised log-loss quantities of the generator's distribution, not the gate's rank-based check counts and
ignoring renormalisation over each key's admissible set, so they bound and order the measured gains, not equal them.
Usage: m3_structure.py [--json] [--finite 10,20,30 [--backoff 2,5,10]] | --self-test.  Standard library only, Python 3.9 syntax.
"""
import argparse
import json
import math
import sys
from pathlib import Path

GEN = Path(__file__).resolve().parents[2] / "engineering" / "m3_generator"


def _h(p):
    return -sum(x * math.log2(x) for x in p.values() if x > 0)


def _marg(joint, idx):
    out = {}
    for k, p in joint.items():
        key = tuple(k[i] for i in idx)
        out[key] = out.get(key, 0.0) + p
    return out


def decompose(tables, kw):
    z = sum(kw.values())
    joint = {}  # (K, A, V) -> p
    unif = 0.0
    for k, w in kw.items():
        pk = w / z
        row = tables[k]
        unif += pk * math.log2(len(row))  # log-loss of a uniform store over the key's plantable recipes
        for (a, v), p in row.items():
            joint[(k, a, v)] = joint.get((k, a, v), 0.0) + pk * p
    hK = _h(_marg(joint, (0,)))
    hA, hV = _h(_marg(joint, (1,))), _h(_marg(joint, (2,)))
    hKA, hKV, hKAV = _h(_marg(joint, (0, 1))), _h(_marg(joint, (0, 2))), _h(joint)
    hA_K, hV_K, hR_K = hKA - hK, hKV - hK, hKAV - hK
    hR = _h(_marg(joint, (1, 2)))
    return {
        "logloss_uniform_plantable": unif,
        "H_R_given_K": hR_K,
        "I_R_K": hR - hR_K,
        "flat_store_gain": unif - (hA + hV),
        "first_order_key_gain": (hA - hA_K) + (hV - hV_K),
        "joint_beyond_first_order": hA_K + hV_K - hR_K,
        "I_A_V_unconditional": hA + hV - hR,
    }


def finite_sample(tables, kw, n, reps=200, seed=20261130, alphas=()):
    """Expected log-loss (bits) on the true table of add-one stores built from n draws (key, recipe), averaged over reps.
    Stores, each normalised over the key's plantable recipes: uniform; flat q(a)q(v); first-order q(a|k)q(v|k);
    joint q(r|k); and for each alpha a back-off store q(r|k) ∝ c(k,r) + alpha * first(r|k), a Dirichlet prior
    centred on the first-order store. Returns the mean log-loss of each."""
    import random
    rng = random.Random(seed)
    keys = list(kw)
    kws = [kw[k] for k in keys]
    z = sum(kws)
    out = {}
    for _ in range(reps):
        ca, cv, cka, ckv, ckr = {}, {}, {}, {}, {}
        for _i in range(n):
            k = rng.choices(keys, kws)[0]
            recs = list(tables[k])
            a, v = rng.choices(recs, [tables[k][r] for r in recs])[0]
            ca[a] = ca.get(a, 0) + 1
            cv[v] = cv.get(v, 0) + 1
            cka[(k, a)] = cka.get((k, a), 0) + 1
            ckv[(k, v)] = ckv.get((k, v), 0) + 1
            ckr[(k, a, v)] = ckr.get((k, a, v), 0) + 1
        for k in keys:
            pk = kw[k] / z
            row = tables[k]
            sc = {
                "uniform": {r: 1.0 for r in row},
                "flat": {(a, v): (ca.get(a, 0) + 1) * (cv.get(v, 0) + 1) for a, v in row},
                "first": {(a, v): (cka.get((k, a), 0) + 1) * (ckv.get((k, v), 0) + 1) for a, v in row},
                "joint": {(a, v): ckr.get((k, a, v), 0) + 1 for a, v in row},
            }
            ft = sum(sc["first"].values())
            for alpha in alphas:
                # back-off: joint counts smoothed toward the normalised first-order store with weight alpha
                sc[f"backoff{alpha:g}"] = {r: ckr.get((k,) + r, 0) + alpha * sc["first"][r] / ft for r in row}
                # control: the same back-off with the joint counts replaced by their first-order expectation
                # c(k,a) c(k,v) / c(k); it keeps the sharpening and the first-order information but no joint information
                nk = sum(c for (kk, _a), c in cka.items() if kk == k)
                sc[f"bo_ind{alpha:g}"] = {(a_, v_): (cka.get((k, a_), 0) * ckv.get((k, v_), 0) / nk if nk else 0.0)
                                          + alpha * sc["first"][(a_, v_)] / ft for a_, v_ in row}
            for name, w in sc.items():
                tot = sum(w.values())
                out[name] = out.get(name, 0.0) + pk * sum(p * -math.log2(w[r] / tot) for r, p in row.items()) / reps
    return out


def _self_test():
    # A = V exactly within each key, two keys with flipped orientation: all joint, nothing first order in V given K
    t = {1: {("a", "x"): 0.5, ("b", "y"): 0.5}, 2: {("a", "y"): 0.5, ("b", "x"): 0.5}}
    d = decompose(t, {1: 1, 2: 1})
    assert abs(d["joint_beyond_first_order"] - 1.0) < 1e-12, d
    assert abs(d["first_order_key_gain"]) < 1e-12, d
    # independent A, V given K, and K determines A: first order only
    t = {1: {("a", "x"): 0.5, ("a", "y"): 0.5}, 2: {("b", "x"): 0.5, ("b", "y"): 0.5}}
    d = decompose(t, {1: 1, 2: 1})
    assert abs(d["joint_beyond_first_order"]) < 1e-12 and abs(d["first_order_key_gain"] - 1.0) < 1e-12, d
    print("m3_structure self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--finite", default="", help="comma-separated store sizes n, e.g. 10,20,30,100,1000")
    ap.add_argument("--backoff", default="", help="comma-separated back-off weights alpha, e.g. 2,5,10,20 (with --finite)")
    a = ap.parse_args(argv)
    if a.self_test:
        _self_test()
        return 0
    sys.path.insert(0, str(GEN))
    import generate  # public development tables only
    rows = {c: decompose(*generate.condition_tables(c)) for c in generate.CONDITIONS}
    if a.finite:
        ns = [int(x) for x in a.finite.split(",")]
        al = [float(x) for x in a.backoff.split(",")] if a.backoff else []
        print("cond     n  flat-unif  first-flat  joint-first" + "".join(f"  bo{x:g}-first" for x in al)
              + "".join(f"  bo{x:g}-ind{x:g}" for x in al)
              + "   (expected log-loss gains, bits)")
        for c in generate.CONDITIONS:
            t, kw = generate.condition_tables(c)
            for n in ns:
                f = finite_sample(t, kw, n, alphas=al)
                print(f"{c:4} {n:5d} {f['uniform'] - f['flat']:10.3f} {f['flat'] - f['first']:11.3f} {f['first'] - f['joint']:12.3f}"
                      + "".join(f"{f['first'] - f[f'backoff{x:g}']:12.3f}" for x in al)
                      + "".join(f"{f[f'bo_ind{x:g}'] - f[f'backoff{x:g}']:12.3f}" for x in al))
        return 0
    if a.json:
        print(json.dumps(rows, indent=1, sort_keys=True))
        return 0
    cols = ["logloss_uniform_plantable", "H_R_given_K", "flat_store_gain", "first_order_key_gain",
            "joint_beyond_first_order", "I_A_V_unconditional"]
    print("cond " + " ".join(f"{c[:22]:>22}" for c in cols))
    for c, d in rows.items():
        print(f"{c:4} " + " ".join(f"{d[k]:22.3f}" for k in cols))
    return 0


if __name__ == "__main__":
    sys.exit(main())
