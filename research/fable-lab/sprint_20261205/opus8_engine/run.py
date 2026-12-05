"""Reproduce: cd research/fable-lab/sprint_20261205/opus8_engine && python3 run.py  -> results.json"""
import json, sys, time, random
from engine import Op, Lang, solve, propose, score, rewrite, Counter, heads, body_nodes
import domains as D

B, E, Q, DELTA, W, LMAX = 1500, 4500, 3, 1, 8, 6
MINBODY = 3  # supplied: min body nodes of an abstraction

class Entry:
    def __init__(s, name, body, ptypes, rtype, created, sources, util):
        s.name, s.body, s.ptypes, s.rtype, s.created, s.sources, s.util = name, body, ptypes, rtype, created, sources, util
        s.reuse, s.reuse_correct, s.reuse_tasks = 0, 0, []

def run_curriculum(dom, targets, seed, learn=True, retain=True, use_queries=True, keepall=False, budget=(B, E)):
    lib = {}; corpus_base = []; log = []; tot_ev = 0; tot_au = 0; libsize = []; evicted = []; nlib = 0
    for ti, tgt in enumerate(targets):
        task = D.Task(dom, tgt, seed * 1000 + ti)
        lang = Lang(dom, lib)
        for e in lib.values():
            e.op = Op(e.name, e.ptypes, e.rtype, None, cost=body_nodes(lang.inline(e.body)), body=lang.inline(e.body))
        t0 = time.time()
        r = solve(lang, task.train, task.probe_inputs, task.oracle, budget[0], budget[1], Q if use_queries else 0, DELTA, use_queries)
        tot_ev += r['spent']
        correct = None
        used = []
        if r['status'] == 'admit':
            base = lang.inline(r['prog'])
            correct = all(lang.ev(base, i) == o for i, o in task._test)   # harness-side label use only
            used = sorted({h for h in heads(r['prog']) if h in lib})
            for u in used:
                if ti not in lib[u].sources:
                    lib[u].reuse += 1; lib[u].reuse_tasks.append(ti); lib[u].reuse_correct += int(correct)
            corpus_base.append((ti, base))
        added = []
        if learn and r['status'] == 'admit' and len(corpus_base) >= 2:
            cnt = Counter()
            corpus = [(i, t) for (i, t) in corpus_base]
            for k in sorted(lib):   # rewrite corpus with current library (creation order)
                e = lib[k]; bpat = e.body
                corpus = [(i, rewrite(t, bpat, e.ptypes, k, lang, cnt)[0]) for (i, t) in corpus]
            pats = propose(lang, corpus, ti, cnt=cnt, min_body=MINBODY)
            scored = []
            for p in sorted(pats, key=repr):
                u, nt = score(p, pats[p], lang, corpus, cnt)
                if u > 0 and nt >= 2: scored.append((-u, -nt, repr(p), p))
            scored.sort()
            for (_, _, _, p) in scored[:(3 if keepall else 1)]:
                if any(e.body == p for e in lib.values()): continue
                nlib += 1; name = 'L%d' % nlib
                srcs = sorted({i for (i, t) in corpus if rewrite(t, p, pats[p], name, lang, Counter())[1]})
                lib[name] = Entry(name, p, pats[p], lang.type_of(p), ti, set(srcs), -scored[0][0])
                added.append((name, repr(lang.inline(p)), srcs))
            tot_au += cnt.n
        if retain and not keepall:
            for k in sorted(lib):
                e = lib[k]
                if e.reuse == 0 and ti - e.created >= W:
                    evicted.append((k, ti)); del lib[k]
            while len(lib) > LMAX:
                k = min(lib, key=lambda k: (lib[k].reuse, lib[k].util, k)); evicted.append((k, ti)); del lib[k]
        libsize.append(len(lib))
        log.append(dict(task=ti, target_size=D.tsz(tgt), status=r['status'], correct=correct, spent=r['spent'],
                        queries=r['queries'], phase=r['phase'], verdicts=r['verdicts'], ncands=r['ncands'],
                        prog=repr(r['prog']), used=used, added=added, secs=round(time.time() - t0, 3)))
    summ = dict(n=len(targets), correct=sum(1 for l in log if l['correct']), false_admit=sum(1 for l in log if l['correct'] is False),
                abstain=sum(1 for l in log if l['status'] == 'abstain'), fail=sum(1 for l in log if l['status'] == 'fail'),
                search_ev=tot_ev, abstraction_au=tot_au, total_compute=tot_ev + tot_au, queries=sum(l['queries'] for l in log),
                escalated=sum(1 for l in log if l['phase'] == 2), final_lib=len(lib), max_lib=max(libsize) if libsize else 0,
                libsize=libsize, evicted=evicted,
                lib=[dict(name=e.name, body=repr(Lang(dom, lib).inline(e.body)), sources=sorted(e.sources), created=e.created,
                          reuse=e.reuse, reuse_correct=e.reuse_correct, reuse_tasks=e.reuse_tasks, util=e.util) for e in lib.values()])
    return summ, log

def main():
    out = {}; quick = '--quick' in sys.argv
    for dom, shared in ((D.ARITH, D.ARITH_SHARED), (D.STR, D.STR_SHARED)):
        sz = lambda t: (D.tsz(t), repr(t))
        cur = {'shared_easyfirst': sorted(shared, key=sz), 'shared_hardfirst': sorted(shared, key=sz, reverse=True),
               'shared_shuffle1': random.Random(1).sample(shared, len(shared)),
               'control': D.control(dom, sorted(shared, key=sz), 7)}
        ctrl = cur['control']; once = list(ctrl); once[len(once) // 2] = shared[6]
        cur['once'] = once
        for cname, targets in cur.items():
            res = {}
            res['learn'] = run_curriculum(dom, targets, 1)
            res['noabs'] = run_curriculum(dom, targets, 1, learn=False)
            if not quick:
                res['keepall'] = run_curriculum(dom, targets, 1, keepall=True)
                res['noquery'] = run_curriculum(dom, targets, 1, use_queries=False)
                tot = res['learn'][0]['total_compute']; per = tot // len(targets)
                res['base_equal_total'] = run_curriculum(dom, targets, 1, learn=False, budget=(per, 0))
            out['%s/%s' % (dom.name, cname)] = {k: dict(summary=v[0], log=v[1]) for k, v in res.items()}
            print(dom.name, cname, {k: (v[0]['correct'], v[0]['false_admit'], v[0]['abstain'], v[0]['total_compute'], v[0]['final_lib']) for k, v in res.items()}, flush=True)
            json.dump(out, open('results.json', 'w'), indent=1, default=str)
    json.dump(out, open('results.json', 'w'), indent=1, default=str)

if __name__ == '__main__':
    main()
