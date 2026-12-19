"""Distribution of soft-penalty sums (and violated-slot counts) for held-out positives vs held-out negatives passing the hard atoms."""
import sys, importlib
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from fdata import tok
from core import bits
from learn import Engine
from mine import mine
from dev import dev_context
from score import Config3, prepare
B = Bench(sys.argv[1]); pk = sys.argv[2]; th = float(sys.argv[3]); qs_ = float(sys.argv[4])
miners = [mine] + [getattr(importlib.import_module(m), f) for m, f in (("m_rel", "mine_rel"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text"))]
E = Engine(B, miners, prior_kind=pk); U = E.U
cfg = Config3(tau_hard=th, q_soft=qs_, pen="surp")
for l in B.targets:
    removed, prior = dev_context(B, E, l)
    P, NO, NJ, hardlost, npos = [], [], [], 0, 0
    own_units = B.related(l)
    def spy(task):
        global hardlost, npos
        full, qs, hm, soft, pen, internal = prepare(E, task, cfg)
        tpos = B.label_mask[l] & ~removed & ~task.pos
        tneg = U.all & ~removed & ~B.label_mask[l] & ~task.train
        npos += tpos.bit_count(); hardlost += (tpos & ~hm).bit_count()
        nsl = len({s for s, p, m, a in soft})
        for i in bits(tpos & hm): P.append((round(int(pen[i]) / 1000, 1), nsl))
        for i in bits(tneg & hm):
            (NO if (own_units >> i) & 1 else NJ).append(round(int(pen[i]) / 1000, 1))
        return []
    B.cv(l, spy, removed=removed, ctx=prior)
    print("%s n=%d hardlost=%d slots~%d\n   pos: %s\n   own-unit neg (%d): %s\n   other neg (%d) lowest: %s" % (
        tok(l)[:4], npos, hardlost, P[0][1] if P else 0, " ".join(str(p) for p, _ in sorted(P)),
        len(NO), " ".join(map(str, sorted(NO))), len(NJ), " ".join(map(str, sorted(NJ)[:12]))))
