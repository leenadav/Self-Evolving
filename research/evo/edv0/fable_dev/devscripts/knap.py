"""Hindsight bound for per-family choice of (tau, negdrive) or abstention along the reliability path (inner universes):
max pooled TP subject to pooled '!' FP <= 5 and other FP <= 1; also the best single (tau, nd) with hindsight family abstention."""
import sys, importlib
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok
from learn import Engine
from mine import mine
from dev import dev_eval, fixed_tau
B = Bench(sys.argv[1]); pk = sys.argv[2]
miners = [mine] + [getattr(importlib.import_module(s.split(":")[0]), s.split(":")[1]) for s in sys.argv[3:]]
E = Engine(B, miners, prior_kind=pk)
taus = (0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0)
res = {(nd, tau): dev_eval(B, E, fixed_tau(E, tau, nd)) for nd in (False, True) for tau in taus}
def knap(options_per_family, fb=5, fo=1):
    best = {(0, 0): (0, [])}
    for fam, opts in options_per_family:
        nxt = dict(best)
        for (b, o), (tp, ch) in best.items():
            for (t, x, y, name) in opts:
                nb, no = b + x, o + y
                if nb <= fb and no <= fo and (nxt.get((nb, no), (-1,))[0] < tp + t):
                    nxt[(nb, no)] = (tp + t, ch + [(fam, t, x, y, name)])
        best = nxt
    return max(best.values(), key=lambda v: v[0])
# per-family free choice
opts = [(tok(l), [(r[l]["tp"], r[l]["fpb"], r[l]["fpo"], k) for k, r in res.items()]) for l in B.targets]
tp, ch = knap(opts)
print("free per-family choice + abstention: TP %d" % tp)
print("   ", " ".join("%s:%d/%d+%d@%s%s" % (f[:4], t, x, y, k[1], "n" if k[0] else "") for f, t, x, y, k in ch))
# one global setting + hindsight abstention
for k, r in sorted(res.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    tp, ch = knap([(tok(l), [(r[l]["tp"], r[l]["fpb"], r[l]["fpo"], k)]) for l in B.targets])
    if k[1] in (0.05, 0.1, 0.15, 0.2, 0.3):
        print("global tau %.3f nd %d + hindsight family abstention: TP %d (families kept %d)" % (k[1], k[0], tp, len(ch)))
