"""Bootstrapping-barrier probe: prepend 4 stepping-stone tasks (upper(first a), lower(rest a) for a in s,t) to the str
easy-first curriculum. python3 stepping.py -> stepping.json"""
import json
from run import run_curriculum
import domains as D
A, S, T = D.A, D.S, D.T
import run, sys
stones = [A('upper', A('first', S)), A('upper', A('first', T)), A('lower', A('rest', S)), A('lower', A('rest', T))]
if '--min2' in sys.argv:   # variant: 2-node abstractions allowed, 3 instances of each stepping stone
    run.MINBODY = 2
    stones = stones[:2] + [A('upper', A('first', A('rev', S)))] + stones[2:] + [A('lower', A('rest', A('rev', S)))]
order = stones + sorted(D.STR_SHARED, key=lambda t: (D.tsz(t), repr(t)))
L, Ll = run.run_curriculum(D.STR, order, 1); N, Nl = run_curriculum(D.STR, order, 1, learn=False)
out = dict(learn=dict((k, L[k]) for k in ('correct', 'n', 'false_admit', 'total_compute', 'final_lib', 'lib', 'evicted')),
           noabs=dict((k, N[k]) for k in ('correct', 'n', 'false_admit', 'total_compute')),
           learn_solved=[l['task'] for l in Ll if l['correct']], noabs_solved=[l['task'] for l in Nl if l['correct']])
json.dump(out, open('stepping_min2.json' if '--min2' in sys.argv else 'stepping.json', 'w'), indent=1, default=str)
print(out['learn']['correct'], out['noabs']['correct'], out['learn']['total_compute'], out['noabs']['total_compute'])
for e in out['learn']['lib']: print(e['name'], e['body'], e['reuse'], e['reuse_tasks'])
print('evicted', out['learn']['evicted']); print(out['learn_solved'], out['noabs_solved'])
