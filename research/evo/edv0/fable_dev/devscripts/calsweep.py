"""Inner-universe sweep: tau path with the family-calibrated prior (scratch; one JSON line per config)."""
import sys, importlib, json, time
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok
from learn import Engine
from mine import mine
from dev import dev_eval, fixed_tau
from cal import calibrated
B = Bench(sys.argv[1]); pk = sys.argv[2]; out = open(sys.argv[3], "a"); quick = len(sys.argv) > 4 and sys.argv[4] == "quick"
miners = [mine] + [getattr(importlib.import_module(m), f) for m, f in (("m_rel", "mine_rel"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text"))]
E = Engine(B, miners, prior_kind=pk)
if quick:
    variants = [(None, None, None), (2.0, True, "rate"), (2.0, False, "rate")]
    taus = (0.05, 0.1, 0.2); nds = (False, True)
else:
    variants = [(None, None, None)] + [(s, bk, fm) for s in (0.5, 1.0, 2.0, 4.0, 8.0) for bk in (False, True) for fm in ("rate", "odds")]
    taus = (0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0); nds = (False, True)
t0 = time.time(); cache = {}
for s, bk, fm in variants:
    for nd in nds:
        for tau in taus:
            base = fixed_tau(E, tau, nd)
            lr = base if s is None else calibrated(E, base, s=s, by_kind=bk, form=fm, cache=cache)
            per = dev_eval(B, E, lr)
            fam = {tok(l): (r["tp"], r["fpb"], r["fpo"], r["n"], r.get("fpb_own", 0)) for l, r in per.items()}
            tp = sum(v[0] for v in fam.values()); fb = sum(v[1] for v in fam.values()); fo = sum(v[2] for v in fam.values())
            out.write(json.dumps({"pk": pk, "var": [s, bk, fm], "tau": tau, "nd": int(nd), "tp": tp, "fpb": fb, "fpo": fo, "fam": fam}) + "\n"); out.flush()
            if quick:
                print("var %s tau %.3f nd %d  TP %3d !FP %3d oFP %3d  %.0fs" % ((s, bk, fm), tau, nd, tp, fb, fo, time.time() - t0), flush=True)
print("done %.0fs" % (time.time() - t0))
