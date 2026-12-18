"""Is an invariant that rejects own-unit sibling negatives of the training positives more reliable? Simulated splits, all targets."""
import sys, importlib, collections
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench
from core import bits
import learn
from learn import Engine, h32
from mine import mine
B = Bench(sys.argv[1])
miners = [mine] + [getattr(importlib.import_module(m), f) for m, f in (("m_rel", "mine_rel"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text"))]
E = Engine(B, miners, prior_kind="gt")
agg = collections.defaultdict(lambda: [0.0, 0.0, set()])
for label in B.targets:
    pos = B.label_mask[label]
    units = sorted({B.unit[i] for i in bits(pos)})
    upos = {u: B.unit_mask[u] & pos for u in units}
    for s in learn.SPLIT_SIZES:
        if s >= len(units):
            break
        for r in range(4):
            order = sorted(units, key=lambda u: h32(B.data.rows[next(bits(upos[u]))]["unit"], s, r))
            trm = 0; sib = 0
            for u in order[:s]:
                trm |= upos[u]; sib |= B.unit_mask[u] & ~pos
            test = [upos[u] for u in order[s:]]
            nsib = sib.bit_count()
            for a, keys, m, meta, slot in E.mined(trm):
                bad = sum(1 for tm in test if tm & ~m) / len(test)
                sr = (sib & ~m).bit_count()
                srb = "nosib" if nsib == 0 else ("rej0" if sr == 0 else "rej1" if sr == 1 else "rej2+")
                kind = keys[2]
                kg = kind if not kind.startswith("t.") else "text"
                kg = "tlv*" if kind.startswith("tlv") else kg
                ub = "u1" if s == 1 else "u2-3" if s <= 3 else "u4+"
                for key in ((kg, ub, srb), ("ALL", ub, srb)):
                    e = agg[key]; e[0] += bad; e[1] += 1; e[2].add(label)
kinds = sorted({k[0] for k in agg})
print("%-8s %-5s | %s" % ("kind", "u", "  ".join("%-22s" % x for x in ("nosib", "rej0", "rej1", "rej2+"))))
for kg in kinds:
    for ub in ("u1", "u2-3", "u4+"):
        cells = []
        for srb in ("nosib", "rej0", "rej1", "rej2+"):
            e = agg.get((kg, ub, srb))
            cells.append("%-22s" % ("-" if not e or e[1] < 20 else "%.3f (n=%d,f=%d)" % (e[0] / e[1], e[1], len(e[2]))))
        if any(c.strip() != "-" for c in cells):
            print("%-8s %-5s | %s" % (kg, ub, "  ".join(cells)))
