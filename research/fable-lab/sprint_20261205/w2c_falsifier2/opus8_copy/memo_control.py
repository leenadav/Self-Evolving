"""W2-C: memo-callable control for opus8's decisive capability wins. For each task that plain enumeration failed on (even with
the learner's whole curriculum compute), give a NON-abstracting reuser the same per-task budget as the learner (B=1500, E=4500)
and a library = every EARLIER curriculum task's solution with its input variables replaced by holes (no anti-unification, no
scoring, no eviction). Library calls cost their inlined body size, as in opus8. Run from this directory: python3 -B memo_control.py"""
import json, random, sys
sys.dont_write_bytecode = True
from engine import Lang, solve, Op, body_nodes
import domains as D

VARS = {'x': 0, 'y': 1, 's': 0, 't': 1}


class Entry:
    def __init__(self, name, body, argtypes, rtype):
        self.name, self.body, self.rtype = name, body, rtype
        self.op = Op(name, argtypes, rtype, None, cost=body_nodes(body), body=body)


def abstract(t, used):
    if len(t) == 1 and t[0] in VARS:
        used.add(t[0])
        return None
    return t


def holes(t, mapping):
    if len(t) == 1 and t[0] in mapping:
        return ('#%d' % mapping[t[0]],)
    return (t[0],) + tuple(holes(c, mapping) for c in t[1:])


def vars_of(t):
    if len(t) == 1:
        return [t[0]] if t[0] in VARS else []
    return [v for c in t[1:] for v in vars_of(c)]


dec = json.load(open('decisive.json'))
out = []
for key, v in dec.items():
    dname, cname = key.split('/')
    dom = D.ARITH if dname == 'arith' else D.STR
    shared = D.ARITH_SHARED if dname == 'arith' else D.STR_SHARED
    sz = lambda t: (D.tsz(t), repr(t))
    order = {'shared_easyfirst': sorted(shared, key=sz), 'shared_hardfirst': sorted(shared, key=sz, reverse=True),
             'shared_shuffle1': random.Random(1).sample(shared, len(shared))}[cname]
    ty = 'i' if dname == 'arith' else 's'
    for r in v['tasks']:
        if r['plain_correct']:
            continue
        ti = r['task']
        lib, seen = {}, set()
        for j in range(ti):
            vs = sorted(set(vars_of(order[j])), key=lambda n: VARS[n])
            mapping = {n: i for i, n in enumerate(vs)}
            body = holes(order[j], mapping)
            if body in seen or not vs:
                continue
            seen.add(body)
            name = 'M%d' % j
            lib[name] = Entry(name, body, tuple(ty for _ in vs), ty)
        task = D.Task(dom, order[ti], 1 * 1000 + ti)
        res = solve(Lang(dom, lib), task.train, task.probe_inputs, task.oracle, 1500, 4500, 3, 1, True)
        ok = None
        if res['status'] == 'admit':
            ok = all(Lang(dom, lib).ev(Lang(dom, lib).inline(res['prog']), i) == o for i, o in task._test)
        row = dict(key=key, task=ti, size=r['size'], memo_lib_size=len(lib), memo_status=res['status'], memo_correct=ok,
                   memo_spent=res['spent'], learner_spent_on_task=r['learner_spent_on_task'],
                   learner_total_compute=v['learner_total_compute'], prog=repr(res.get('prog'))[:90])
        print(row, flush=True)
        out.append(row)
json.dump(out, open('memo_control.json', 'w'), indent=1)
