"""Nested INNER scores (scratch) for the per-family internal-CV learners 1 and 2. One JSON line per (fo, G, config)."""
import sys, importlib, json, time
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok
from learn import Engine, Config, Config2, make_learner, make_learner2
from mine import mine
B = Bench(sys.argv[1]); pk = sys.argv[2]; out = open(sys.argv[3], "a"); shard, nshard = int(sys.argv[4]), int(sys.argv[5])
miners = [mine] + [getattr(importlib.import_module(m), f) for m, f in (("m_rel", "mine_rel"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text"))]
E = Engine(B, miners, prior_kind=pk)
g1 = [Config(lam=l, min_rec=mr, max_fp=mf, negdrive=nd) for l in (2.0, 8.0) for mr in (0.0, 0.5, 0.8) for mf in (0, 1, 99) for nd in (0, 1, 2)]
g2 = [Config2(tau_core=tc, lam=l, mu=mu, max_fp=mf, min_rec=mr) for tc in (0.02, 0.05, 0.1) for l in (2.0, 8.0) for mu in (1.0, 3.0) for mf in (0, 1, 99) for mr in (0.0, 0.5, 0.8)]
T = B.targets; t0 = time.time()
for a, fo in enumerate(T):
    if a % nshard != shard:
        continue
    removed = B.related(fo)
    for G in T:
        if G == fo:
            continue
        prior = E.prior(exclude=(fo, G), removed=removed | B.related(G))
        st1, st2 = {}, {}
        for cfg, mk, st in [(c, make_learner, st1) for c in g1] + [(c, make_learner2, st2) for c in g2]:
            r = B.cv(G, mk(E, cfg, stats=st), removed=removed, ctx=prior)
            out.write(json.dumps({"pk": pk, "fo": tok(fo), "g": tok(G), "var": [str(cfg.key())], "tau": 0, "nd": 0,
                                  "tp": r["tp"], "fpb": r["fpb"], "fpo": r["fpo"], "n": r["n"]}) + "\n")
    out.flush()
    print("fo %d/%d done %.0fs" % (a + 1, len(T), time.time() - t0), flush=True)
print("done %.0fs" % (time.time() - t0))
