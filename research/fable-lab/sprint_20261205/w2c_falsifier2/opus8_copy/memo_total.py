"""W2-C: memo-callable reuser over the WHOLE curriculum: total compute and correct count vs opus8 learn. python3 -B memo_total.py"""
import json, random, sys
sys.dont_write_bytecode = True
from engine import Lang, solve
import domains as D
from memo_control import Entry, holes, vars_of, VARS
R = json.load(open('results.json')); out = {}
for key in ('arith/shared_easyfirst', 'arith/shared_shuffle1', 'str/shared_easyfirst'):
    dname, cname = key.split('/')
    dom = D.ARITH if dname == 'arith' else D.STR
    shared = D.ARITH_SHARED if dname == 'arith' else D.STR_SHARED
    sz = lambda t: (D.tsz(t), repr(t))
    order = {'shared_easyfirst': sorted(shared, key=sz), 'shared_shuffle1': random.Random(1).sample(shared, len(shared))}[cname]
    ty = 'i' if dname == 'arith' else 's'
    tot, corr = 0, 0
    for ti in range(len(order)):
        lib, seen = {}, set()
        for j in range(ti):
            vs = sorted(set(vars_of(order[j])), key=lambda n: VARS[n]); mp = {n: i for i, n in enumerate(vs)}
            b = holes(order[j], mp)
            if b in seen or not vs: continue
            seen.add(b); lib['M%d' % j] = Entry('M%d' % j, b, tuple(ty for _ in vs), ty)
        task = D.Task(dom, order[ti], 1 * 1000 + ti)
        r = solve(Lang(dom, lib), task.train, task.probe_inputs, task.oracle, 1500, 4500, 3, 1, True)
        tot += r['spent']
        if r['status'] == 'admit':
            L = Lang(dom, lib); corr += all(L.ev(L.inline(r['prog']), i) == o for i, o in task._test)
    s = R[key]['learn']['summary']
    out[key] = dict(memo_correct=corr, n=len(order), memo_total_compute=tot, learn_total_compute=s.get('total_compute'),
                    learn_summary={k: s[k] for k in s if k in ('correct', 'n', 'total_compute', 'search_ev', 'abstraction_au')})
    print(key, out[key], flush=True)
json.dump(out, open('memo_total.json', 'w'), indent=1)
