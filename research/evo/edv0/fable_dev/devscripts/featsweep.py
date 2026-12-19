"""Fold-level table for a per-family selector (scratch): for each outer family fo (never scored), inner family G, fold and
candidate (tau, cover) the training-side features of the rule and its held-out outcome. INNER records only."""
import sys, importlib, json, time, os
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
from harness import Bench, FOLDS
from fdata import tok
from core import bits
from learn import Engine, build, internal_folds
from mine import mine
from cal import family_effects
B = Bench(sys.argv[1]); pk = sys.argv[2]; out = open(sys.argv[3], "a"); shard, nshard = int(sys.argv[4]), int(sys.argv[5])
MS = [x.split(":") for x in os.environ.get("MINERS", "m_rel:mine_rel,m_tlv:mine_tlv,m_text:mine_text").split(",")]
E = Engine(B, [mine] + [getattr(importlib.import_module(m), f) for m, f in MS], prior_kind=pk); U = E.U
taus = (0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0)
T = B.targets; t0 = time.time()
for a, fo in enumerate(T):
    if a % nshard != shard:
        continue
    removed = B.related(fo)
    for G in T:
        if G == fo:
            continue
        prior = E.prior(exclude=(fo, G), removed=removed | B.related(G))
        posm = B.label_mask[G]
        for k in range(FOLDS):
            task, test = B.task(G, k, removed, prior)
            if not task.pos:
                continue
            atoms = E.mined(task.pos)
            info = {x[0]: (prior.q(x[1]), x[4]) for x in atoms}
            units = {task.unit[i] for i in bits(task.pos)}
            sib = 0
            for u in units:
                sib |= B.unit_mask[u]
            sib &= task.neg
            IF = [f for f in internal_folds(task, 5) if (task.pos & ~f) and (task.pos & f)] if len(units) >= 2 else []
            rho = family_effects(E, task, prior, 5, 2.0, False)[0] if IF else 1.0
            tpos, tb, to = test & posm, test & B.bang, test & ~B.bang & ~posm
            base = {"fo": tok(fo), "g": tok(G), "k": k, "npu": len(units), "npos": task.pos.bit_count(), "nsib": sib.bit_count(),
                    "natoms": len(atoms), "rho": round(rho, 4), "npt": tpos.bit_count()}
            for nd in (0, 1):
                for tau in taus:
                    core, _ = build(atoms, prior, tau, task.neg, U, False, 1.0)
                    cmc = U.conj_mask(core)
                    conj, cm = build(atoms, prior, tau, task.neg, U, bool(nd), 1.0) if nd else (core, cmc)
                    cov = conj[len(core):]
                    slotq = {}
                    for at in conj:
                        q, s = info[at]
                        if q > slotq.get(s, 0.0):
                            slotq[s] = q
                    keep = 1.0
                    for q in slotq.values():
                        keep *= 1.0 - min(q, 0.999)
                    tpi = fpi = ni = 0
                    for f in IF:
                        _, cmf = build(E.mined(task.pos & ~f), prior, tau, task.neg & ~f, U, bool(nd), 1.0)
                        tpi += (cmf & task.pos & f).bit_count(); fpi += (cmf & task.neg & f).bit_count(); ni += (task.pos & f).bit_count()
                    r = dict(base)
                    r.update({"tau": tau, "nd": nd, "ncore": len(core), "ncov": len(cov), "nslot": len(slotq),
                              "qmaxcov": round(max([info[x][0] for x in cov], default=0.0), 4), "qsumcov": round(sum(info[x][0] for x in cov), 4),
                              "keep": round(keep, 5), "qsum": round(sum(slotq.values()), 4),
                              "surv0": (cmc & task.neg).bit_count(), "surv1": (cm & task.neg).bit_count(), "sibrej0": (sib & ~cmc).bit_count(),
                              "tpi": tpi, "fpi": fpi, "ni": ni,
                              "tp": (cm & tpos).bit_count(), "fpb": (cm & tb).bit_count(), "fpo": (cm & to).bit_count()})
                    out.write(json.dumps(r) + "\n")
    out.flush()
    print("fo %d/%d done %.0fs" % (a + 1, len(T), time.time() - t0), flush=True)
print("done %.0fs" % (time.time() - t0))
