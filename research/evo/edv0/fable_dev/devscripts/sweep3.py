"""Inner-universe sweep of learner 3 (scratch; writes one JSON line per config)."""
import sys, importlib, json, time, itertools
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok
from learn import Engine
from mine import mine
from dev import dev_eval
from score import Config3, make_learner3
B = Bench(sys.argv[1]); pk = sys.argv[2]; out = open(sys.argv[3], "a"); quick = len(sys.argv) > 4 and sys.argv[4] == "quick"
miners = [mine] + [getattr(importlib.import_module(m), f) for m, f in (("m_rel", "mine_rel"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text"))]
E = Engine(B, miners, prior_kind=pk)
if quick:
    heavy = [(0.03, 0.5, "surp")]
    light = [(d, k, nd, None) for d in (1.5, 2.5, 4.0) for k in (0, 1.0) for nd in ((0, 1.0), (1, 0.3))]
else:
    heavy = list(itertools.product((0.01, 0.03, 0.06, 0.1), (0.3, 0.5, 0.8), ("surp", "lor")))
    light = [(d, k, nd, mf) for d in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 6.0) for k in (0, 1.0, 1.5)
             for nd in ((0, 1.0), (1, 0.15), (1, 0.3), (1, 1.0)) for mf in (None, 0)]
t0 = time.time()
for th, qs_, pen in heavy:
    st = {}
    for d, k, (nd, nq), mf in light:
        cfg = Config3(tau_hard=th, q_soft=qs_, pen=pen, delta0=d, kappa=k, negdrive=nd, neg_qmax=nq, max_fp=mf)
        per = dev_eval(B, E, make_learner3(E, cfg, stats=st))
        fam = {tok(l): (r["tp"], r["fpb"], r["fpo"], r["n"], r.get("fpb_own", 0)) for l, r in per.items()}
        tp = sum(v[0] for v in fam.values()); fb = sum(v[1] for v in fam.values()); fo = sum(v[2] for v in fam.values())
        out.write(json.dumps({"pk": pk, "cfg": list(cfg.key()), "tp": tp, "fpb": fb, "fpo": fo, "fam": fam}) + "\n"); out.flush()
        if quick:
            print("th %.2f qs %.1f %s d %.1f k %.1f nd %d/%.2f mf %s  TP %3d !FP %3d oFP %3d  %.0fs" % (th, qs_, pen, d, k, nd, nq, mf, tp, fb, fo, time.time() - t0), flush=True)
print("done %.0fs" % (time.time() - t0))
