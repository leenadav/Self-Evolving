"""Per-family frontier along the tau path (inner universes): best TP at 0 FP and at <= 1 FP if tau/negdrive were chosen
per family with hindsight. An optimistic bound for any per-family choice along this path."""
import sys, importlib
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok
from learn import Engine, TAUS
from mine import mine
from dev import dev_eval, fixed_tau
B = Bench(sys.argv[1]); pk = sys.argv[2]
miners = [mine] + [getattr(importlib.import_module(s.split(":")[0]), s.split(":")[1]) for s in sys.argv[3:]]
E = Engine(B, miners, prior_kind=pk)
taus = (0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0)
res = {}
for nd in (False, True):
    for tau in taus:
        res[(nd, tau)] = dev_eval(B, E, fixed_tau(E, tau, nd))
b0 = b1 = 0
print("token     n   best@0FP (tau,nd)      best@<=1FP (tau,nd)")
for l in B.targets:
    c0 = max(((r[l]["tp"], -k[1], k) for k, r in res.items() if r[l]["fpb"] + r[l]["fpo"] == 0), default=(0, 0, None))
    c1 = max(((r[l]["tp"], -k[1], k) for k, r in res.items() if r[l]["fpb"] + r[l]["fpo"] <= 1), default=(0, 0, None))
    b0 += c0[0]; b1 += c1[0]
    print("%s %3d   %3d %-18s %3d %-18s" % (tok(l), res[(False, 0.1)][l]["n"], c0[0], c0[2], c1[0], c1[2]))
print("POOLED hindsight-tau bound: TP %d at 0 FP per family; TP %d at <=1 FP per family" % (b0, b1))
