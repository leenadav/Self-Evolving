#!/usr/bin/env python3
"""Per-class/per-arm table from results_40.json, plus derived arm D = B's self-calibrated point rule
+ site-local strict claim (claim exact iff the consistent set at the repaired site is a singleton)."""
import json
from collections import defaultdict, Counter
r = json.load(open('results_40.json')); T = defaultdict(Counter)
for g in r['per_gap']:
    c = g['cls']; T[c]['hidden'] += 1
    if g.get('status') == 'unobserved': T[c]['unobserved'] += 1; continue
    T[c]['observed'] += 1
    for a in ('A_first_pass', 'B_selfko', 'C_strict_interval', 'D'):
        d = dict(g['B_selfko']) if a == 'D' else g[a]
        if a == 'D': d['claim_exact'] = d['width'] == 0
        T[c][a + ':exact'] += d['exact']; T[c][a + ':heldout_equal'] += d['heldout_equal']
        T[c][a + ':false_exact_admission'] += d['claim_exact'] and not d['exact']
        T[c][a + ':interval_admission'] += not d['claim_exact']; T[c][a + ':checks'] += d['checks']
tot = Counter()
for c in T: tot.update(T[c])
out = {'per_class': {c: dict(T[c]) for c in T}, 'total': dict(tot), 'self_cost': r['self_cost'],
       'total_evals': r['total_evals'], 'wall_s': r['wall_s']}
json.dump(out, open('arms_summary.json', 'w'), indent=1)
for a in ('A_first_pass', 'B_selfko', 'C_strict_interval', 'D'):
    print(a, {k.split(':')[1]: v for k, v in tot.items() if k.startswith(a + ':')})
print('hidden', tot['hidden'], 'observed', tot['observed'], 'unobserved', tot['unobserved'])
