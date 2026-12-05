# Variant: distinguishing queries also against the parent (change-region validation). W_half, WINDOW=2.
import json, relax
from collections import Counter
relax.DELTA = True
out = Counter(); rows = []
for ki, kind in enumerate('abcd'):
    for j in range(relax.NPER):
        gap = relax.make_gap(kind, 1000 * (ki + 1) + j)
        gens = relax.gens_for(gap['par'], gap['ranked'])
        for pv in (False, 'class'):
            r = relax.e2(gap, gens, relax.WEIGHTS['W_half'], pv)
            adm = r['admitted'] is not None
            corr = adm and kind != 'd' and relax.equiv(r['admitted'], gap['tgt'])
            k = 'delta' + ('_probeclass' if pv else '')
            for nm, v in (('correct', corr), ('false', adm and not corr), ('checks', r['checks']), ('queries', r['queries']),
                          ('abstain', not adm), ('suspect_nond', kind != 'd' and r['verdict'] == 'SUSPECT_LABEL')):
                out[(k, kind, nm)] += v; out[(k, 'ALL', nm)] += v
            rows.append(dict(kind=kind, seed=gap['seed'], variant=k, admitted=adm, correct=corr, checks=r['checks'], queries=r['queries'], verdict=r['verdict']))
for k in sorted(out): print(k, out[k])
json.dump(rows, open('results_delta.json', 'w'))
