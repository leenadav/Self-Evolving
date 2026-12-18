"""Categorise held-out false positives at a few operating points (inner universes)."""
import sys, importlib, collections
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok
from core import bits
from learn import Engine
from mine import mine
from dev import dev_eval, fixed_tau
from cal import calibrated
B = Bench(sys.argv[1])
miners = [mine] + [getattr(importlib.import_module(m), f) for m, f in (("m_rel", "mine_rel"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text"))]
E = Engine(B, miners, prior_kind="gt"); R = B.data.rows
def cat(label, i):
    r = R[i]
    own = (B.related(label) >> i) & 1
    if not own:
        if not r["bang"]:
            return "other-family positive"
        sibs = [R[j] for j in bits(B.unit_mask[B.unit[i]]) if not R[j]["bang"]]
        return "'!' sibling of another family" if sibs else "'!' unrelated (no labelled row in unit)"
    best = None
    for j in bits(B.unit_mask[B.unit[i]] & B.label_mask[label]):
        p, m = R[j]["msg"], r["msg"]
        if len(m) < len(p) and p.startswith(m):
            c = "own: truncation"
        elif len(m) == len(p):
            d = [k for k in range(len(p)) if p[k] != m[k]]
            c = "own: subst %d byte(s) @%s" % (len(d), "<8" if d and d[0] < 8 else "<32" if d and d[0] < 32 else "32+")
        else:
            c = "own: indel/other"
        if best is None or c < best:
            best = c
    return best or "own: other label in unit"
cache = {}
for name, lr in (("tau .05 +cover", fixed_tau(E, 0.05, True)), ("tau .15 +cover", fixed_tau(E, 0.15, True)), ("tau .30 +cover", fixed_tau(E, 0.3, True)),
                 ("cal tau .05 +cover", calibrated(E, fixed_tau(E, 0.05, True), s=2.0, cache=cache)), ("cal tau .20 +cover", calibrated(E, fixed_tau(E, 0.2, True), s=2.0, cache=cache))):
    per = dev_eval(B, E, lr, detail=True)
    c = collections.Counter(); fams = collections.defaultdict(collections.Counter)
    for l, r in per.items():
        for i in r["fp_rows"]:
            k = cat(l, i); c[k] += 1; fams[k][tok(l)[:4]] += 1
    print("%s: TP %d  FP %d" % (name, sum(r["tp"] for r in per.values()), sum(c.values())))
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]):
        print("    %3d  %-40s %s" % (v, k, " ".join("%s:%d" % fv for fv in sorted(fams[k].items(), key=lambda fv: -fv[1])[:9])))
