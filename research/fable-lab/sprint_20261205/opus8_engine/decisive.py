"""Decisive test: for every task the learner admitted CORRECTLY that per-task plain enumeration (noabs) did not,
run plain enumeration over the supplied primitives ALONE on that single task with budget = the learner's ENTIRE
curriculum compute (search ev + abstraction au). Reproduce: python3 decisive.py (after run.py)."""
import json
from engine import Lang, solve
import domains as D
R = json.load(open('results.json')); out = {}
for key, conds in R.items():
    dname, cname = key.split('/')
    if not cname.startswith('shared'): continue
    dom = D.ARITH if dname == 'arith' else D.STR
    shared = D.ARITH_SHARED if dname == 'arith' else D.STR_SHARED
    tot = conds['learn']['summary']['total_compute']
    L, N = conds['learn']['log'], conds['noabs']['log']
    rows = []
    for l, n in zip(L, N):
        if l['correct'] and not n['correct']:
            rows.append(l['task'])
    # rebuild curriculum order exactly as run.py does
    import random
    sz = lambda t: (D.tsz(t), repr(t))
    order = {'shared_easyfirst': sorted(shared, key=sz), 'shared_hardfirst': sorted(shared, key=sz, reverse=True),
             'shared_shuffle1': random.Random(1).sample(shared, len(shared))}[cname]
    res = []
    for ti in rows:
        task = D.Task(dom, order[ti], 1 * 1000 + ti)
        r = solve(Lang(dom, {}), task.train, task.probe_inputs, task.oracle, tot, 0, 3, 1, True)
        ok = None
        if r['status'] == 'admit':
            lang = Lang(dom, {}); ok = all(lang.ev(r['prog'], i) == o for i, o in task._test)
        res.append(dict(task=ti, target=repr(order[ti]), size=D.tsz(order[ti]), plain_status=r['status'], plain_correct=ok,
                        plain_spent=r['spent'], learner_spent_on_task=L[ti]['spent'], budget_given=tot))
        print(key, res[-1], flush=True)
    out[key] = dict(learner_total_compute=tot, tasks=res)
json.dump(out, open('decisive.json', 'w'), indent=1)
