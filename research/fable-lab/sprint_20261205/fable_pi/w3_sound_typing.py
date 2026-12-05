#!/usr/bin/env python3
"""PI follow-up to w3_far_inputs.py: replace w3_instrument's EXACT rule by the sound one and measure both suites.

w3 rule:    EXACT when the cheapest consistent edits agree on the corpus.
sound rule: EXACT only when the whole consistent set (every cost tier), after the lawful lookups, is ONE program.
            Otherwise CLASS over everything that is left; abstain when nothing is consistent.
            A repair found by a chain of two probes is never typed EXACT (the two-edit set is not enumerated).
The instrument, the decoder, the accounting, the gate and the held-out evaluation are w3_instrument's own code.

Run: python3 w3_sound_typing.py near   (the suite as generated: inputs at the target's constants)
     python3 w3_sound_typing.py far    (dev and corpus inputs 6-9 away from the constants; gate unchanged)
Writes w3_sound_typing_<mode>.json.
"""
import json
import multiprocessing as mp
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "w3_instrument"))
sys.path.insert(0, HERE)
MODE = sys.argv[1] if len(sys.argv) > 1 else "near"
if MODE == "far":
    import w3_far_inputs  # noqa: F401  (patches rsynth.gen_inputs for dev and corpus only)
import rsynth as R  # noqa: E402
import instrument as I  # noqa: E402

BUDGET = I.BUDGET
SUITE = None


def solve_sound(g, use_queries):
    T = g['target']; P = g['prog']; dev = g['dev']
    pool = R.gen_inputs(T, 9000 + g['seed'], 300)
    poolset = list(dict.fromkeys(pool))
    gate = R.gen_inputs(T, 5000 + g['seed'], 150)
    charged = 0; queries = 0; probes = 0
    labs = R.labels_of(P, dev); mm = R.Meter(); pool_conds = R.cond_pool(P, dev, mm)
    pr = I.Probe(P, dev, poolset); charged += 1; probes += 1
    dec = I.decode(pr, P, dev, pool_conds, labs)
    tier = 'single'; base_prog = P; prA = pr
    cons = dec['cons']
    if not cons:
        dec2 = I.decode(pr, P, dev, pool_conds, labs, want_partial=True)
        part = sorted(dec2['partial'], key=lambda r: (r[0], r[1], r[2]))[:8]
        tier = 'none'
        for nf, cost, idx, kind, d in part:
            if charged >= BUDGET - 2: break
            NP = I.apply_edit(P, kind, d)
            pr2 = I.Probe(NP, dev, poolset); charged += 1; probes += 1
            pc2 = R.cond_pool(NP, dev, mm); lab2 = R.labels_of(NP, dev)
            d2 = I.decode(pr2, NP, dev, pc2, lab2)
            if d2['cons']:
                cons = d2['cons']; base_prog = NP; prA = pr2; tier = 'double'; break
    base = dict(id=g['id'], cls=g['cls'], tier=tier, n_consistent=len(cons))
    if not cons:
        return dict(base, claim='ABSTAIN', verdict='abstain', charged=charged, queries=0, n_left=0)
    npool = len(poolset); nd = prA.nd
    progs = {}
    for c in cons:                                   # EVERY consistent edit, not only the cheapest tier
        Qc = I.apply_edit(base_prog, c[2], c[3])
        key = repr(Qc)
        if key in progs: continue
        f, _, _ = I.outcome_fn(prA, c[2], c[3])
        progs[key] = (c[0], Qc, tuple(f(nd + k) for k in range(npool)))
    live = sorted(progs.values(), key=lambda t: (t[0], repr(t[1])))
    while use_queries and len({pv for _, _, pv in live}) > 1 and charged < BUDGET - 2:
        best = None
        pvs = [pv for _, _, pv in live]
        for k in range(npool):
            sc = max(Counter(pv[k] for pv in pvs).values())
            if sc < len(pvs) and (best is None or sc < best[0]): best = (sc, k)
        if best is None: break
        k = best[1]; y = R.run(T, poolset[k]); charged += 1; queries += 1   # lawful: label of a corpus input
        live = [t for t in live if t[2][k] == y]
    if not live:
        return dict(base, claim='ABSTAIN', verdict='abstain_refuted_by_lookups', charged=charged, queries=queries, n_left=0)
    Q = live[0][1]
    charged += 1                                     # build of the representative
    if len(live) == 1 and tier == 'single':
        claim = 'EXACT'
        acc = all(R.run(Q, x) == R.run(T, x) for x in gate); charged += 1
        if not acc: verdict = 'gate_rejected'
        elif Q == T: verdict = 'exact'
        else:
            H = R.heldout(T, Q, 7000 + g['seed'])
            verdict = 'behavioural' if all(R.run(Q, x) == R.run(T, x) for x in H) else 'wrong_accepted'
    else:
        claim = 'CLASS'
        members = [t[1] for t in live]
        H = R.heldout(T, Q, 7000 + g['seed'])
        inclass = any(M == T for M in members) or any(all(R.run(M, x) == R.run(T, x) for x in H) for M in members[:400])
        verdict = 'class_correct' if inclass else 'class_wrong'
    return dict(base, claim=claim, verdict=verdict, charged=charged, queries=queries, n_left=len(live))


def work(i):
    g = SUITE[i]
    return solve_sound(g, False), solve_sound(g, True)


def summarise(rows):
    ex = [r for r in rows if r['claim'] == 'EXACT']
    cl = [r for r in rows if r['claim'] == 'CLASS']
    sizes = sorted(r['n_left'] for r in cl)
    return {
        "gaps": len(rows),
        "EXACT_claims": len(ex),
        "EXACT_claims_right": sum(r['verdict'] in ('exact', 'behavioural') for r in ex),
        "EXACT_claims_wrong": sum(r['verdict'] in ('gate_rejected', 'wrong_accepted') for r in ex),
        "EXACT_wrong_ids": [r['id'] for r in ex if r['verdict'] in ('gate_rejected', 'wrong_accepted')],
        "CLASS_claims": len(cl),
        "CLASS_contains_target": sum(r['verdict'] == 'class_correct' for r in cl),
        "CLASS_misses_target": sum(r['verdict'] == 'class_wrong' for r in cl),
        "CLASS_miss_ids": [r['id'] for r in cl if r['verdict'] == 'class_wrong'],
        "CLASS_from_two_probe_chain": sum(r['tier'] == 'double' for r in cl),
        "CLASS_size_median": sizes[len(sizes) // 2] if sizes else 0,
        "CLASS_size_max": sizes[-1] if sizes else 0,
        "abstain": sum(r['claim'] == 'ABSTAIN' for r in rows),
        "mean_charged": round(sum(r['charged'] for r in rows) / len(rows), 2),
        "max_charged": max(r['charged'] for r in rows),
        "lookups_total": sum(r['queries'] for r in rows),
    }


def main():
    global SUITE
    SUITE = R.build_suite()
    with mp.get_context("fork").Pool(min(4, mp.cpu_count())) as pool:
        res = pool.map(work, range(len(SUITE)), chunksize=1)
    out = {"mode": MODE, "no_lookups": summarise([r[0] for r in res]), "with_lookups": summarise([r[1] for r in res]),
           "rows_no_lookups": [r[0] for r in res], "rows_with_lookups": [r[1] for r in res]}
    with open(os.path.join(HERE, "w3_sound_typing_%s.json" % MODE), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps({k: out[k] for k in ("mode", "no_lookups", "with_lookups")}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
