"""Seed robustness (input seeds 2,3,4) for learn vs noabs + decisive single-task check. python3 seeds.py -> seeds.json"""
import json, random
from run import run_curriculum
from engine import Lang, solve
import domains as D
out = {}
for seed in (2, 3, 4):
    for dom, shared in ((D.ARITH, D.ARITH_SHARED), (D.STR, D.STR_SHARED)):
        sz = lambda t: (D.tsz(t), repr(t))
        for cname, order in (('easyfirst', sorted(shared, key=sz)), ('hardfirst', sorted(shared, key=sz, reverse=True)),
                             ('control', D.control(dom, sorted(shared, key=sz), 7))):
            L, Ll = run_curriculum(dom, order, seed); N, Nl = run_curriculum(dom, order, seed, learn=False)
            dec = []
            for l, n in zip(Ll, Nl):
                if l['correct'] and not n['correct']:
                    task = D.Task(dom, order[l['task']], seed * 1000 + l['task'])
                    r = solve(Lang(dom, {}), task.train, task.probe_inputs, task.oracle, L['total_compute'], 0, 3, 1, True)
                    dec.append((l['task'], D.tsz(order[l['task']]), r['status'], r['spent']))
            k = '%s/%s/seed%d' % (dom.name, cname, seed)
            out[k] = dict(learn=(L['correct'], L['false_admit'], L['total_compute'], L['final_lib']),
                          noabs=(N['correct'], N['false_admit'], N['total_compute']),
                          plain_fails_with_full_learner_total=[d for d in dec if d[2] != 'admit'], learner_only_wins=dec)
            print(k, out[k]['learn'], out[k]['noabs'], 'capability wins:', len(out[k]['plain_fails_with_full_learner_total']), 'of', len(dec), flush=True)
            json.dump(out, open('seeds.json', 'w'), indent=1)
