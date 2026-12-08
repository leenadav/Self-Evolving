#!/usr/bin/env python3
"""E13 exploratory (NOT pre-registered), written after seeing the primary result.
1. K-norm: learned q divided by its per-offset max (removes the length-dependent baseline cost of seen values).
2. Within-draw AUC (positives vs their near-misses, same draw), removing pooled-threshold artifacts.
3. Set-prediction log-loss: for each held-out positive y, per offset, binary cross-entropy of q (clipped to
   [0.001, 0.999]) against y's own E1 acceptance set over all 256 values (bits per offset).
4. Table dump: learned q for the main K-types cells (pooled over folds).
"""
import json, random, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import e13_eval as M  # noqa: E402

ARMS = ["B0", "G", "H", "K-types", "K-full", "K-types-norm", "K-full-norm", "W-perm", "U"]


def wauc(ps, ns):
    if len(ps) == 0 or len(ns) == 0:
        return None
    ps = np.asarray(ps)[:, None]; ns = np.asarray(ns)[None, :]
    return float(((ps < ns).sum() + 0.5 * (ps == ns).sum()) / (ps.size * ns.size))


def main():
    out = {a: {"wauc": [], "ll": [], "R@nm05": None} for a in ARMS}
    pooled = {a: {"pos": [], "nm": []} for a in ARMS}
    perfam_ll = {a: {} for a in ARMS}
    cells = {}
    for f in M.FAMS:
        rng = random.Random(M.hseed("draw", f))
        train = [g for g in M.FAMS if g != f]
        Tt, ct = M.table(train, "types", None)
        Tf, _ = M.table(train, "full", lambda g: {f, g})
        Tp, _ = M.table(train, "perm", lambda g: {f, g})
        cells[f] = Tt.tolist()
        ids = sorted(M.FAM[f]); fl = {a: [] for a in ARMS}
        for rep in range(M.DRAWS):
            s_ids = rng.sample(ids, M.K)
            sp = [M.P[i] for i in s_ids]
            fts = M.draw_feats(sp); n = len(fts)
            held = [i for i in ids if i not in s_ids]
            q = {a: np.ones((M.MAXO, 256)) for a in ARMS}
            for o, ft in enumerate(fts):
                seen = ft["seen"]
                q["B0"][o] = np.where(seen, 1.0, 0.5)
                q["G"][o] = np.where(seen, 1.0, 0.01 if ft["nS"] == 1 else 0.5)
                jh = M.pick(M.supersets(ft["mask"]), M.VFAM, allowed_only={M.HAND})
                Vh = M.VBOOL[jh]; vs = 0 if jh < 0 else int(M.VSZ[jh])
                if ft["nS"] == 1:
                    h = np.where(Vh & (vs <= 16), 0.3, 0.01)
                else:
                    h = np.where(Vh & (vs <= 128), 0.6, np.where(ft["C"], 0.5, np.where(ft["cb"], 0.4, 0.1)))
                q["H"][o] = np.where(seen, 1.0, h)
                q["K-types"][o] = Tt[M.base_idx(ft)]
                j = M.pick(M.supersets(ft["mask"]), M.VFAM, allowed_excl={f})
                q["K-full"][o] = Tf[M.full_idx(ft, j, M.VBOOL, M.VSZ)]
                q["K-types-norm"][o] = q["K-types"][o] / q["K-types"][o].max()
                q["K-full-norm"][o] = q["K-full"][o] / q["K-full"][o].max()
                jp = M.pick(M.supersets(ft["mask"], True), M.VFAMP, allowed_excl={f})
                q["W-perm"][o] = Tp[M.full_idx(ft, jp, M.VBOOLP, M.VSZP)]
                u = np.zeros(256, bool)
                for i in s_ids:
                    u[list(M.acc(i, o))] = True
                q["U"][o] = np.where(u, 1.0, 0.5)
            for a in ARMS:
                lg = -np.log2(q[a]); qc = np.clip(q[a], 0.001, 0.999)
                for i in held:
                    x = M.P[i]
                    X, Ln = M.mat([x] + M.NM[i])
                    s = M.scores(lg, n, X, Ln)
                    pooled[a]["pos"].append(s[0]); pooled[a]["nm"].extend(s[1:].tolist())
                    w = wauc([s[0]], s[1:])
                    if w is not None:
                        out[a]["wauc"].append(w)
                    m = min(n, len(x))
                    lab = np.zeros((m, 256), bool)
                    for o in range(m):
                        lab[o, list(M.acc(i, o))] = True
                    p = qc[:m]
                    ll = -(lab * np.log2(p) + (~lab) * np.log2(1 - p)).sum(1).mean()
                    out[a]["ll"].append(float(ll)); fl[a].append(float(ll))
        for a in ARMS:
            perfam_ll[a][f] = round(float(np.mean(fl[a])), 2)
        print(f, flush=True)
    res = {}
    for a in ARMS:
        r05, _ = M.roc_at(pooled[a]["pos"], pooled[a]["nm"], 0.05)
        res[a] = {"R@nm05": round(r05, 4), "within_pos_auc": round(float(np.mean(out[a]["wauc"])), 4),
                  "setpred_logloss_bits_per_off": round(float(np.mean(out[a]["ll"])), 2),
                  "macro_logloss": round(float(np.mean(list(perfam_ll[a].values()))), 2)}
    # learned K-types table pooled over folds (cell -> mean q), named
    T = np.mean([cells[f] for f in M.FAMS], 0)
    names = {}
    for b in range(3):
        for nS in range(1, 4):
            for sn in range(2):
                for cb in range(2):
                    idx = ((b * 3 + nS - 1) * 2 + sn) * 2 + cb
                    names[f"b{b} nS{nS} seen{sn} cb{cb}"] = round(float(T[idx]), 3)
    o = {"arms": res, "per_family_logloss": perfam_ll, "ktypes_table_mean": names}
    json.dump(o, open(M.R / "e13_explore.json", "w"), indent=1)
    print(json.dumps(res, indent=1)); print(json.dumps(names, indent=1))


if __name__ == "__main__":
    main()
