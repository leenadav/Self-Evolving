"""Nested INNER scores (scratch): for each outer family fo (never scored here) and each inner family G != fo, grouped 5-fold CV of
G in the universe without fo's related rows, prior fitted without fo and G. One JSON line per (fo, G, config). No outer numbers."""
import sys, importlib, json, time
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok
from learn import Engine
from mine import mine
from dev import fixed_tau
from cal import calibrated
B = Bench(sys.argv[1]); pk = sys.argv[2]; out = open(sys.argv[3], "a"); shard, nshard = int(sys.argv[4]), int(sys.argv[5])
smoke = len(sys.argv) > 6
miners = [mine] + [getattr(importlib.import_module(m), f) for m, f in (("m_rel", "mine_rel"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text"))]
E = Engine(B, miners, prior_kind=pk)
variants = [(None, None, None)] + [(s, bk, "rate") for s in (1.0, 2.0, 4.0) for bk in (False, True)]
taus = (0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0)
if smoke:
    variants, taus = variants[:2], taus[4:6]
cache = {}; t0 = time.time()
T = B.targets
for a, fo in enumerate(T):
    if a % nshard != shard:
        continue
    removed = B.related(fo)
    for G in T[:3] if smoke else T:
        if G == fo:
            continue
        prior = E.prior(exclude=(fo, G), removed=removed | B.related(G))
        for s, bk, fm in variants:
            for nd in (False, True):
                for tau in taus:
                    base = fixed_tau(E, tau, nd)
                    lr = base if s is None else calibrated(E, base, s=s, by_kind=bk, form=fm, cache=cache)
                    r = B.cv(G, lr, removed=removed, ctx=prior)
                    out.write(json.dumps({"pk": pk, "fo": tok(fo), "g": tok(G), "var": [s, bk, fm], "tau": tau, "nd": int(nd),
                                          "tp": r["tp"], "fpb": r["fpb"], "fpo": r["fpo"], "n": r["n"]}) + "\n")
    out.flush()
    print("fo %d/%d done %.0fs" % (a + 1, len(T), time.time() - t0), flush=True)
    if smoke:
        break
print("done %.0fs" % (time.time() - t0))
