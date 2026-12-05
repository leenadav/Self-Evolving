# Variant: survivor collection continues to the full budget (WINDOW large) instead of 2t. W_half only.
import json, relax
from collections import Counter
relax.WINDOW = 10**6
out = Counter(); rows = []
for ki, kind in enumerate('abcd'):
    for j in range(relax.NPER):
        gap = relax.make_gap(kind, 1000 * (ki + 1) + j)
        gens = relax.gens_for(gap['par'], gap['ranked'])
        for pv in (False, 'class'):
            r = relax.e2(gap, gens, relax.WEIGHTS['W_half'], pv)
            adm = r['admitted'] is not None
            corr = adm and kind != 'd' and relax.equiv(r['admitted'], gap['tgt'])
            k = 'full' + ('_probeclass' if pv else '')
            out[(k, 'correct')] += corr; out[(k, 'false')] += adm and not corr; out[(k, 'checks')] += r['checks']
            out[(k, 'queries')] += r['queries']; out[(k, 'suspect_nond')] += (kind != 'd' and r['verdict'] == 'SUSPECT_LABEL')
            rows.append(dict(kind=kind, seed=gap['seed'], variant=k, admitted=adm, correct=corr, checks=r['checks'], queries=r['queries'], verdict=r['verdict'], nsurv=r['nsurv']))
for k in sorted(out): print(k, out[k])
json.dump(rows, open('results_window_full.json', 'w'))
