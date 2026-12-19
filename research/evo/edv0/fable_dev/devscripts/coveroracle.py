"""Diagnostic (uses held-out positives, inner universes): how many held-out negatives are of a kind the TRAINING negatives do
not show?  Rule = true invariants with q <= tau  +  every true invariant that rejects a training negative surviving them."""
import sys, importlib
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok, FOLDS
from learn import Engine
from mine import mine
from dev import dev_context
B = Bench(sys.argv[1]); pk = sys.argv[2]
miners = [mine] + [getattr(importlib.import_module(s.split(":")[0]), s.split(":")[1]) for s in sys.argv[3:]]
E = Engine(B, miners, prior_kind=pk)
for tau in (0.02, 0.05, 0.1):
    tot = [0, 0, 0, 0]; line = []
    for l in B.targets:
        rm, prior = dev_context(B, E, l)
        posm = B.label_mask[l]; fa = fb = 0
        for k in range(FOLDS):
            task, test = B.task(l, k, rm)
            tpos = test & posm
            if not task.pos: continue
            atoms = [(prior.q(keys), m) for a, keys, m, meta, slot in E.mined(task.pos) if not (tpos & ~m)]
            core = B.U.all
            for q, m in atoms:
                if q <= tau: core &= m
            surv = core & task.neg
            full = core
            for q, m in atoms:
                if q > tau and (surv & ~m): full &= m
            tneg = test & ~posm
            fa += (core & tneg).bit_count(); fb += (full & tneg).bit_count()
        tot[0] += fa; tot[1] += fb
        line.append("%s:%d>%d" % (tok(l)[:4], fa, fb))
    print("tau %.2f  held-out FP with true core only %d -> with true cover of training negatives %d   | %s" % (tau, tot[0], tot[1], " ".join(line)))
