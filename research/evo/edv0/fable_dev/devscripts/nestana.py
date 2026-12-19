"""Emulate the nested pick from INNER scores only and predict the outer result from other splits' inner records of the same family."""
import sys, json, glob, collections
W = "./out/"
rec = collections.defaultdict(dict)   # (pk,cfg) -> {(fo,g): (tp,fpb,fpo,n)}
for pk in sys.argv[1:]:
    for f in glob.glob(W + "nest_%s.*.jsonl" % pk):
        for line in open(f):
            r = json.loads(line)
            rec[(pk, tuple(r["var"]), r["tau"], r["nd"])][(r["fo"], r["g"])] = (r["tp"], r["fpb"], r["fpo"], r["n"])
fams = sorted({k[0] for d in rec.values() for k in d})
def run(cfgs, fb, fo_budget, name):
    tot = [0.0, 0.0, 0.0]; picks = collections.Counter(); inner = [0, 0, 0]
    for fo in fams:
        best = None
        for c in cfgs:
            d = rec[c]
            tp = sum(d[(fo, g)][0] for g in fams if g != fo); b = sum(d[(fo, g)][1] for g in fams if g != fo); o = sum(d[(fo, g)][2] for g in fams if g != fo)
            ok = b <= fb and o <= fo_budget
            key = (1, tp, -b - o) if ok else (0, -b - o, tp)
            if best is None or key > best[0]:
                best = (key, c, tp, b, o)
        c = best[1]; picks[c] += 1
        for j in range(3): inner[j] += best[2 + j]
        others = [rec[c][(f2, fo)] for f2 in fams if f2 != fo]
        for j in range(3): tot[j] += sum(x[j] for x in others) / len(others)
    print("%-34s budget(!%d,o%d): inner mean TP %.0f !FP %.1f oFP %.1f | predicted outer TP %.0f !FP %.1f oFP %.1f | picks %s" % (
        name, fb, fo_budget, inner[0] / len(fams), inner[1] / len(fams), inner[2] / len(fams), tot[0], tot[1], tot[2],
        "; ".join("%s x%d" % ("/".join(map(str, (k[0],) + tuple(k[1]) + k[2:])), v) for k, v in picks.most_common(3))))
allc = list(rec)
for pk in sys.argv[1:]:
    base = [c for c in allc if c[0] == pk and c[1][0] is None]
    cal = [c for c in allc if c[0] == pk]
    for fb, ob in ((4, 1), (9, 1), (19, 2)):
        run(base, fb, ob, pk + " uncalibrated path")
        run(cal, fb, ob, pk + " + family calibration")
for fb, ob in ((4, 1), (9, 1), (19, 2)):
    run(allc, fb, ob, "all priors, all variants")
