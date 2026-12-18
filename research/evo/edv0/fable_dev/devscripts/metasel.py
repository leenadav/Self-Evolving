"""Per-fold selector over the threshold path, chosen by the nested procedure from INNER records only (scratch)."""
import sys, json, glob, itertools, collections
import numpy as np
W = "./out/"
pk = sys.argv[1]
rows = [json.loads(x) for f in sorted(glob.glob(W + "feat_%s.*.jsonl" % pk)) for x in open(f)]
fams = sorted({r["fo"] for r in rows}); fi = {f: i for i, f in enumerate(fams)}
taus = sorted({r["tau"] for r in rows}); ti = {t: i for i, t in enumerate(taus)}
F, K, C = len(fams), 5, 2 * len(taus)
names = ["tau", "nd", "tpi", "fpi", "ni", "keep", "qmaxcov", "surv1", "surv0", "npu", "ncov", "rho", "tp", "fpb", "fpo", "npt", "nsib", "sibrej0"]
A = {n: np.zeros((F, F, K, C), np.float32) for n in names}
valid = np.zeros((F, F, K, C), bool)
for r in rows:
    ix = (fi[r["fo"]], fi[r["g"]], r["k"], r["nd"] * len(taus) + ti[r["tau"]])
    valid[ix] = True
    for n in names:
        A[n][ix] = r[n]
rec = np.where(A["ni"] > 0, A["tpi"] / np.maximum(A["ni"], 1), 0.0)
offd = ~np.eye(F, dtype=bool)
def apply(sel):
    mode, a, c, d, e, u0, ndm, b = sel
    ok = valid & (A["fpi"] <= a) & (rec >= c) & (A["keep"] >= d) & (A["qmaxcov"] <= e) & (A["npu"] >= u0) & (A["surv1"] <= b)
    if ndm < 2:
        ok &= A["nd"] == ndm
    if mode == "maxtau":
        sc = A["tau"] + 0.001 * A["nd"]
    elif mode == "mintau":
        sc = -A["tau"] + 0.001 * A["nd"]
    else:
        sc = A["tpi"] - 4.0 * A["fpi"] + 0.01 * A["tau"] + 0.001 * A["nd"]
    sc = np.where(ok, sc, -np.inf)
    ch = sc.argmax(-1)[..., None]
    anyok = ok.any(-1)
    out = [np.where(anyok, np.take_along_axis(A[n], ch, -1)[..., 0], 0.0).sum(-1) for n in ("tp", "fpb", "fpo")]
    return np.stack(out, -1)          # (fo, g, 3)
def nested(results, sels, fb, ob, name):
    R = np.stack(results)             # (S, fo, g, 3)
    inner = (R * offd[None, :, :, None]).sum(2)     # (S, fo, 3)
    tot = np.zeros(3); inn = np.zeros(3); picks = collections.Counter()
    for fo in range(F):
        ok = (inner[:, fo, 1] <= fb) & (inner[:, fo, 2] <= ob)
        if ok.any():
            key = np.where(ok, inner[:, fo, 0] * 1000 - inner[:, fo, 1] - inner[:, fo, 2], -1e9)
        else:
            key = -(inner[:, fo, 1] + inner[:, fo, 2]) * 1000 + inner[:, fo, 0]
        s = int(key.argmax()); picks[s] += 1; inn += inner[s, fo]
        others = [R[s, f2, fo] for f2 in range(F) if f2 != fo]
        tot += np.mean(others, 0)
    print("%-22s budget(!%d,o%d): inner mean TP %.0f !FP %.1f oFP %.1f | predicted outer TP %.0f !FP %.1f oFP %.1f | picks %s" % (
        name, fb, ob, inn[0] / F, inn[1] / F, inn[2] / F, tot[0], tot[1], tot[2], "; ".join("%s x%d" % (sels[s], v) for s, v in picks.most_common(3))))
glob_sels = [("maxtau", 1e9, 0.0, 0.0, 9.0, 1, nd, 1e9, t) for nd in (0, 1) for t in taus]
def apply_global(sel):
    c = sel[6] * len(taus) + ti[sel[8]]
    return np.stack([(A[n][..., c] * valid[..., c]).sum(-1) for n in ("tp", "fpb", "fpo")], -1)
gres = [apply_global(s) for s in glob_sels]
sels = list(itertools.product(("maxtau", "mintau", "bestint"), (0, 1, 1e9), (0.0, 0.5, 0.7, 0.8, 0.9, 1.0), (0.0, 0.3, 0.5, 0.7, 0.85), (0.1, 0.2, 0.3, 0.5, 9.0), (1, 2, 3, 4), (0, 1, 2), (0, 1e9)))
res = [apply(s) for s in sels]
print(pk, "selectors", len(sels))
for fb, ob in ((4, 1), (9, 1), (19, 2)):
    nested(gres, glob_sels, fb, ob, "one global threshold")
    nested(res, sels, fb, ob, "per-fold selector")
    nested(gres + res, glob_sels + sels, fb, ob, "both")
