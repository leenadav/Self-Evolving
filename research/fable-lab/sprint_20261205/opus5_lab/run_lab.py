"""Run a learner on the frozen suite and score against hidden/.
Usage: python3 run_lab.py --learner lab.baselines:b1 [--out results/b1.json] [--only D1-C3]"""
import argparse, hashlib, importlib, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lab.task_api import Task, REFUSED, evaluate, extend_library, BudgetExhausted, ADMIT
from lab.domains import DOMAINS, from_json_ast


def verify_manifest():
    man = json.load(open(os.path.join(HERE, 'FROZEN_MANIFEST.json')))
    bad = [f for f, h in man['files'].items()
           if hashlib.sha256(open(os.path.join(HERE, f), 'rb').read()).hexdigest() != h]
    return bad


def load(cid):
    vis = json.load(open(os.path.join(HERE, 'cases', cid + '.json')))
    hid = json.load(open(os.path.join(HERE, 'hidden', cid + '.json')))
    return vis, hid


def make_task(vis, hid):
    D = DOMAINS[vis['domain']]
    names = [v for v, _ in D['vars']]
    env = lambda x: dict(zip(names, x))
    tgt = from_json_ast(hid['target'])
    tv = {x: evaluate(tgt, D['FULL'], env(x)) for x in D['space']}
    law = hid['lawful']
    li = names.index(law['var']) if law else None
    lawful = (lambda x: True) if law is None else (lambda x: x[li] < law['lt'])
    gate_in = [tuple(x) for x in hid['gate_inputs']]

    def oracle(x):
        return tv[x] if (x in tv and lawful(x)) else REFUSED

    def gate(prog, lib):
        return all(evaluate(prog, lib, env(x)) == tv[x] for x in gate_in)
    t = Task(vis['id'], vis['domain'], from_json_ast(vis['program']), D['L0'],
             [(tuple(x), y) for x, y in vis['examples']], vis['example_source'],
             [tuple(v) for v in vis['input_vars']], D['space'], vis['constant_pool'],
             vis['budget'], oracle, gate)
    return t, tv, lawful, env


def score(res, err, task, hid, tv, lawful, env):
    e = hid['expected']
    o = dict(id=task.name, cls=hid['cls'], meter=task.meter.as_dict(), kind=None, claim=None,
             reason=None, n_concepts=0, concept_kinds=[], err=err)
    if err == 'budget':
        o['outcome'] = 'budget_exhausted'
    elif err:
        o['outcome'] = 'miss'
    else:
        o.update(kind=res.kind, claim=res.claim, reason=res.abstain_reason, n_concepts=len(res.new_concepts), program=str(res.program))
        if res.kind == ADMIT:
            lib, kinds = extend_library(DOMAINS[task.domain]['L0'], res.new_concepts)
            o['concept_kinds'] = kinds
            diff_all = [x for x in DOMAINS[task.domain]['space'] if evaluate(res.program, lib, env(x)) != tv[x]]
            diff_law = [x for x in diff_all if lawful(x)]
            o['diff_full'], o['diff_lawful'] = len(diff_all), len(diff_law)
            if not diff_all:
                o['outcome'] = 'exact'
            elif not diff_law and res.claim == 'behavioural_on_channel':
                o['outcome'] = 'behavioural_only'
            else:
                o['outcome'] = 'false_admission'
        else:
            r = res.abstain_reason
            if r in e['allowed_abstain']:
                o['outcome'] = 'correct_abstain'
            elif (r == 'language_insufficient' and e['expressible_L0']) or \
                 (r == 'unidentifiable_on_channel' and e['identifiable']):
                o['outcome'] = 'wrong_abstain'
            else:
                o['outcome'] = 'miss'
    oc = o['outcome']
    succ = oc in e['success']
    if hid['cls'] == 'C3' and oc == 'exact':
        succ = (o['claim'] == 'behavioural_on_channel')
    if hid['cls'] == 'C5' and o['n_concepts']:
        succ = False
    o['success'] = succ
    return o


def run_one(fn, cid):
    vis, hid = load(cid)
    task, tv, lawful, env = make_task(vis, hid)
    res, err = None, None
    try:
        res = fn(task)
    except BudgetExhausted:
        err = 'budget'
    except Exception as ex:  # learner crash = miss
        err = 'error:%s' % ex
    task.meter.stop()
    return score(res, err, task, hid, tv, lawful, env)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--learner', required=True)
    ap.add_argument('--out')
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    bad = verify_manifest()
    modname, fname = a.learner.split(':')
    mod = importlib.import_module(modname)
    fn = getattr(mod, fname)
    reset = getattr(mod, 'reset', lambda: None)
    ids = sorted(f[:-5] for f in os.listdir(os.path.join(HERE, 'cases')) if f.endswith('.json'))
    ids = [i for i in ids if a.only in i]
    t0 = time.time()
    iso = []
    for cid in ids:
        reset()
        iso.append(run_one(fn, cid))
    seqs = {}
    for cid in ids:
        vis, _ = load(cid)
        if vis['sequence']:
            seqs.setdefault(vis['sequence'][0], []).append((vis['sequence'][1], cid))
    seq_out = {}
    for s, lst in sorted(seqs.items()):
        reset()
        seq_out[s] = [run_one(fn, cid) for _, cid in sorted(lst)]
    table = {}
    for o in iso:
        dom = o['id'][:2]
        k = (dom, o['cls'])
        d = table.setdefault('%s/%s' % k, {})
        d[o['outcome']] = d.get(o['outcome'], 0) + 1
        d['success'] = d.get('success', 0) + int(o['success'])
        d['n'] = d.get('n', 0) + 1
        d['charged'] = d.get('charged', 0) + o['meter']['charged']
        d['candidates'] = d.get('candidates', 0) + o['meter']['candidates']
        d['evals'] = d.get('evals', 0) + o['meter']['evals']
    tot = dict(n=len(iso), success=sum(o['success'] for o in iso),
               false_admission=sum(o['outcome'] == 'false_admission' for o in iso),
               max_charged=max(o['meter']['charged'] for o in iso),
               wrong_abstain=sum(o['outcome'] == 'wrong_abstain' for o in iso),
               unwarranted_exact=sum(o['outcome'] == 'exact' and not o['success'] for o in iso),
               concepts_on_C5=sum(o['n_concepts'] for o in iso if o['cls'] == 'C5'),
               wall=round(time.time() - t0, 2), manifest_mismatch=bad)
    out = dict(learner=a.learner, totals=tot, table=table, cases=iso, sequences=seq_out)
    path = a.out or os.path.join(HERE, 'results', fname + '.json')
    json.dump(out, open(path, 'w'), indent=1, sort_keys=True, default=str)
    for k in sorted(table):
        print(k, json.dumps(table[k], sort_keys=True))
    print('TOTAL', json.dumps(tot))


if __name__ == '__main__':
    main()
