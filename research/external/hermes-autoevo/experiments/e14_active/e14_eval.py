#!/usr/bin/env python3
"""E14: active within-family learning (k=3). See PREREG.md.
usage: e14_eval.py draws OUT.json        -> draws for the Go harness (E13 draws, identical RNG)
       e14_eval.py eval QUERIES.bin      -> results/e14_active.json
"""
import json, random, pathlib, sys, time
from multiprocessing import Pool
import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e13_fewshot"))
import e13_eval as E  # noqa: E402  (E13 data, draws, near-misses, H machinery, roc_at)

MAXO, K, DRAWS, Q = E.MAXO, E.K, E.DRAWS, 4096
GENS = ["X", "M1", "RND"]
BUD = [256, 1024, 4096]
REC = np.dtype([("len", "<u2"), ("b", "u1", 64), ("acc", "u1")])


def proto_of():
    out = {}
    for line in open(E.R / "e1_probe.jsonl"):
        r = json.loads(line)
        st, pr = r["base"].split("|")[:2]
        if st == "identified":
            out.setdefault(r["family"], pr)
    return out


def draws():
    out = []
    for f in E.FAMS:
        rng = random.Random(E.hseed("draw", f)); ids = sorted(E.FAM[f])
        for rep in range(DRAWS):
            out.append({"fam": f, "rep": rep, "ids": rng.sample(ids, K)})
    return out


def nn(Xi, Li, Qb, Ql, chunk=512):
    """min mismatches of each item vs each query row; returns (items, queries) distance matrix."""
    o = np.arange(MAXO)
    D = np.empty((len(Xi), len(Qb)), np.int16)
    for s in range(0, len(Qb), chunk):
        qb, ql = Qb[s:s + chunk], Ql[s:s + chunk]
        lim = np.minimum(np.minimum(Li[:, None], ql[None, :]), MAXO)
        mism = (Xi[:, None, :] != qb[None, :, :]) & (o[None, None, :] < lim[:, :, None])
        D[:, s:s + chunk] = mism.sum(2)
    return D


def run_family(arg):
    f, path = arg
    t0 = time.time()
    rows = np.memmap(path, dtype=REC, mode="r")
    dl = [d for d in draws()]
    fi = [i for i, d in enumerate(dl) if d["fam"] == f]
    negs_all = [E.P[i] for g in E.ALLF if g != f for i in sorted(E.FAM[g])]
    negs = random.Random(E.hseed("e14neg", f)).sample(negs_all, min(50, len(negs_all)))
    arms = ["B0", "H", "NN0"] + [f"{a}@{b}" for b in BUD for a in
                                 ["NN-X", "NN-M1", "NN-RND", "Seen-X", "Seen-M1", "NN-Xall", "NN-Xshuf"]]
    res = {a: {"pos": [], "nm": [], "fam": []} for a in arms}
    accs = {g: [] for g in GENS}
    for di in fi:
        d = dl[di]; rep = d["rep"]; s_ids = d["ids"]
        sp = [E.P[i] for i in s_ids]
        held = [i for i in sorted(E.FAM[f]) if i not in s_ids]
        sets = {"pos": [E.P[i] for i in held], "nm": [y for i in held for y in E.NM[i]], "fam": negs}
        M = {k: E.mat(v) for k, v in sets.items()}
        fts = E.draw_feats(sp); n = len(fts)
        # --- B0 / H (E13 code, unchanged)
        qb = np.ones((MAXO, 256)); qh = np.ones((MAXO, 256))
        for o, ft in enumerate(fts):
            seen = ft["seen"]; qb[o] = np.where(seen, 1.0, 0.5)
            jh = E.pick(E.supersets(ft["mask"]), E.VFAM, allowed_only={E.HAND})
            Vh = E.VBOOL[jh]; vs = 0 if jh < 0 else int(E.VSZ[jh])
            if ft["nS"] == 1:
                h = np.where(Vh & (vs <= 16), 0.3, 0.01)
            else:
                h = np.where(Vh & (vs <= 128), 0.6, np.where(ft["C"], 0.5, np.where(ft["cb"], 0.4, 0.1)))
            qh[o] = np.where(seen, 1.0, h)
        for a, qq in (("B0", qb), ("H", qh)):
            for k, (X, Ln) in M.items():
                res[a][k].append(E.scores(-np.log2(qq), n, X, Ln))
        # --- queries
        SX, SL = E.mat(sp)
        base = di * len(GENS) * Q
        G = {}
        for gi, g in enumerate(GENS):
            r = rows[base + gi * Q: base + (gi + 1) * Q]
            G[g] = (np.array(r["b"], np.int64), np.array(r["len"], np.int64), np.array(r["acc"], bool))
            accs[g].append(float(G[g][2].mean()))
        Dsamp = {k: nn(X, Ln, SX, SL) for k, (X, Ln) in M.items()}
        Dq = {g: {k: nn(X, Ln, G[g][0], G[g][1]) for k, (X, Ln) in M.items()} for g in ["X", "M1", "RND"]}

        def nnscore(k, sel_by_gen):
            X, Ln = M[k]
            s = Dsamp[k].min(1).astype(float)
            for g, sel in sel_by_gen.items():
                if sel.any():
                    s = np.minimum(s, Dq[g][k][:, sel].min(1))
            s[Ln < 4] = np.inf
            return s

        for k in M:
            res["NN0"][k].append(nnscore(k, {}))
        for b in BUD:
            pre = np.arange(Q) < b
            ax = G["X"][2] & pre
            rs = random.Random(E.hseed("shuf", f, rep, b))
            shuf = np.zeros(Q, bool); shuf[rs.sample(range(b), int(ax.sum()))] = True
            for k in M:
                res[f"NN-X@{b}"][k].append(nnscore(k, {"X": ax}))
                res[f"NN-M1@{b}"][k].append(nnscore(k, {"M1": G["M1"][2] & pre}))
                res[f"NN-RND@{b}"][k].append(nnscore(k, {"RND": G["RND"][2] & pre}))
                res[f"NN-Xall@{b}"][k].append(nnscore(k, {"X": pre}))
                res[f"NN-Xshuf@{b}"][k].append(nnscore(k, {"X": shuf}))
            for a, g in (("Seen-X", "X"), ("Seen-M1", "M1")):
                sel = G[g][2] & pre
                seen = np.zeros((MAXO, 256), bool)
                for x in sp:
                    seen[np.arange(min(len(x), MAXO)), list(x[:MAXO])] = True
                QB, QL = G[g][0][sel], G[g][1][sel]
                for row, L in zip(QB, QL):
                    m = min(int(L), MAXO); seen[np.arange(m), row[:m]] = True
                lq = -np.log2(np.where(seen, 1.0, 0.5))
                for k, (X, Ln) in M.items():
                    res[f"{a}@{b}"][k].append(E.scores(lq, n, X, Ln))
    out = {a: {k: np.concatenate(v).tolist() for k, v in dd.items()} for a, dd in res.items()}
    print(f, round(time.time() - t0, 1), "s", flush=True)
    return f, out, {g: float(np.mean(v)) for g, v in accs.items()}


def evaluate(path):
    t0 = time.time()
    with Pool(3) as pool:
        outs = pool.map(run_family, [(f, path) for f in E.FAMS])
    per = {f: o for f, o, _ in outs}
    acc = {f: a for f, _, a in outs}
    arms = {}
    for a in per[E.FAMS[0]]:
        P_ = np.concatenate([per[f][a]["pos"] for f in E.FAMS]); NM = np.concatenate([per[f][a]["nm"] for f in E.FAMS])
        FN = np.concatenate([per[f][a]["fam"] for f in E.FAMS])
        r05, t05 = E.roc_at(P_, NM, 0.05); r10, _ = E.roc_at(P_, NM, 0.10)
        arms[a] = {"R@nm05": round(r05, 4), "R@nm10": round(r10, 4), "AUC_pos_vs_nm": round(E.auc(P_, NM), 4),
                   "tau_nm05": t05, "fpr_fam50@tau05": round(float(np.mean(FN <= t05)), 4),
                   "macro_recall@tau05": round(float(np.mean([np.mean(np.asarray(per[f][a]["pos"]) <= t05)
                                                              for f in E.FAMS])), 4)}
    pf = {a: {f: round(E.roc_at(per[f][a]["pos"], per[f][a]["nm"], 0.05)[0], 3) for f in E.FAMS}
          for a in ["B0", "H", "NN0", "NN-X@1024", "NN-X@4096"]}
    out = {"elapsed_s": round(time.time() - t0, 1), "accept_rate": acc, "arms": arms, "per_family_R@nm05_own": pf}
    json.dump(out, open(E.R / "e14_active.json", "w"), indent=1)
    print(json.dumps(arms, indent=1)); print("elapsed", out["elapsed_s"])


if __name__ == "__main__":
    if sys.argv[1] == "draws":
        pr = proto_of()
        json.dump([{"Fam": d["fam"], "Proto": pr[d["fam"]], "Rep": d["rep"],
                    "Samples": [E.P[i].hex() for i in d["ids"]]} for d in draws()], open(sys.argv[2], "w"))
        print(len(draws()), "draws")
    elif sys.argv[1] == "smoke":
        print(run_family((sys.argv[3], sys.argv[2]))[2])
    else:
        evaluate(sys.argv[2])
