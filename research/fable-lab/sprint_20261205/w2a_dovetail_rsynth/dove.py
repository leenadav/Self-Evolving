#!/usr/bin/env python3
"""W2-A DOVE: earliest-virtual-deadline dovetailing of G0 (generic minimal-edit stream, B2's own order)
and G1 (retained schemas' instantiations, ordered by measured past rank) inside opus2's rsynth.
Admission: collect every dev-consistent candidate until G0 is exhausted (implicit cap ~ n0/(1-eps)),
keep minimal-cost survivors (B2's own pruning rule: skip cost > best, uncharged), then the existing
CEGIS query step; claim EXACT iff one survivor remains, else CLASS (behavioural_on_channel).
Retention: schema active iff never charged (probation) or saved > wasted (measured candidates).
Settings fixed a priori (eps in 1/8, 1/4, 1/2 given by the PI); no tuning on either sequence.
Reproduce: cd this dir; python3 dove.py  -> results_dove.json
"""
import json, math, time, itertools, sys
from collections import Counter, defaultdict
import rsynth as R

ORIG = R.search

class ListLib:
    def __init__(s, scs): s.scs = scs
    def schemas(s): return s.scs

class State:  # cross-gap retention ledger
    def __init__(s):
        s.saved = defaultdict(int); s.wasted = defaultdict(int); s.charged_total = defaultdict(int)
        s.ranks = defaultdict(list); s.demoted_log = []

CTX = None
FIRST = False  # spec run uses False (collect-all); dove_first.py sets True for the first-hit ablation

def is_schema(it):
    return len(it['support']) >= 2

def active_schemas(lib, st):
    out = []
    for idx, it in enumerate(lib.items):
        if not is_schema(it): continue
        sid = it['id']
        if st.charged_total[sid] == 0 or st.saved[sid] > st.wasted[sid]:
            r = st.ranks[sid]
            out.append(((sum(r) / len(r)) if r else float('inf'), idx, it))
    out.sort(key=lambda z: (z[0], z[1]))
    return [z[2] for z in out]

def collect(it, ex, m, fails, cand_cap, tag):
    vs = []; best = None
    for tup in it:
        cost, kind, NP, e = tup[:4]
        if m.cands > cand_cap: break
        if best is not None and cost > best: continue
        if R.consistent(NP, ex, m, fails):
            if best is None or cost < best: best = cost; vs = []
            if len(vs) < R.VS_CAP: vs.append((NP, [R.edit_record(kind, e)], tag))
    return vs

def dove_search(P, ex, m, gen_mode, lib, cand_cap=400000):
    if gen_mode != 'DOVE': return ORIG(P, ex, m, gen_mode, lib, cand_cap)
    c = CTX; eps = c['eps']
    fails = [(x, y) for x, y in ex if R.run(P, x, m) != y]
    scs = active_schemas(lib, c['state'])
    c['round'] += 1
    g0 = R.generic_edits(P, ex, m)
    gens = {0: [g0, 1.0 - eps, 0]}
    if scs and eps > 0:
        gens[1] = [R.schema_edits(P, ex, m, ListLib(scs)), eps, 0]
    tested = set(); best = None; vs = []; total = 0
    found = {}; g0pos = {}; sch_ord = Counter()
    while 0 in gens:
        gid = min(gens, key=lambda g: ((gens[g][2] + 1) / gens[g][1], g))
        try: tup = next(gens[gid][0])
        except StopIteration:
            del gens[gid]; continue
        cost, kind, NP, e = tup[:4]
        if m.cands > cand_cap: break
        if gid == 0 and NP not in g0pos: g0pos[NP] = gens[0][2] + 1
        if best is not None and cost > best: continue          # B2's pruning rule, uncharged
        if NP in tested: continue                               # never re-tested / re-charged
        tested.add(NP); gens[gid][2] += 1; total += 1
        sid = tup[4] if gid == 1 else None
        if gid == 1:
            c['sch_charged'][sid] += 1; sch_ord[sid] += 1; c['g1_charged'] += 1
        else:
            c['g0_charged'] += 1
        if R.consistent(NP, ex, m, fails):
            if best is None or cost < best: best = cost; vs = []
            if len(vs) < R.VS_CAP: vs.append((NP, [R.edit_record(kind, e)], sid if sid else 'single'))
            if NP not in found: found[NP] = (gid, total, sid, sch_ord[sid] if sid else None)
            if c['first_hit'] is None: c['first_hit'] = (gid, total, sid)
            if FIRST: break   # ablation only (dove_first.py): first-survivor admission, NOT the W2-A spec
    c['found'] = found; c['g0pos'] = g0pos; c['g0_len'] = gens[0][2] if 0 in gens else c['g0_charged']
    if vs: return vs, 'single'
    # double tier: identical to B2's
    gen = lambda Q: R.generic_edits(Q, ex, m)
    passing = [(x, y) for x, y in ex if R.run(P, x) == y]
    partial = []
    for cost, kind, NP, e in itertools.islice(gen(P), 0, 200000):
        m.cands += 1
        if all(R.run(NP, x, m) == y for x, y in passing):
            nf = sum(R.run(NP, x, m) != y for x, y in fails)
            if nf < len(fails): partial.append((nf, cost, len(partial), NP, R.edit_record(kind, e)))
    partial.sort(key=lambda r: (r[0], r[1], r[2]))
    vs = []
    for nf, cost, _, NP, rec in partial[:8]:
        sub = collect(gen(NP), ex, m, fails, cand_cap, 'double')
        for Q, recs, tag in sub:
            if len(vs) < R.VS_CAP: vs.append((Q, [rec] + recs, 'double'))
        if vs: break
    return vs, 'double' if vs else 'none'

def run_dove(suite, eps, lib, st, b2rows):
    global CTX
    rows = []
    for g in suite:
        T = g['target']; m = R.Meter()
        gate = R.gen_inputs(T, 5000 + g['seed'], 150)
        def query(x): return R.run(T, x)
        def submit(Q): return all(R.run(Q, x) == R.run(T, x) for x in gate)
        CTX = dict(eps=eps, state=st, round=0, sch_charged=Counter(), g0_charged=0, g1_charged=0,
                   found={}, g0pos={}, g0_len=0, first_hit=None)
        act = [it['id'] for it in active_schemas(lib, st)]
        r = R.solve_core(g['prog'], g['dev'], query, submit, 64, m, 'DOVE', lib, True)
        verdict = R.evaluate(g, r)
        solved = r['kind'] == 'ADMIT'          # learner-observable (gate bit), no hidden verdict used
        Q = r.get('program'); prod = None
        if solved and Q in CTX['found'] and CTX['found'][Q][0] == 1:
            gid, cidx, sid, sord = CTX['found'][Q]
            grank = CTX['g0pos'].get(Q, CTX['g0_len'] + 1)
            st.saved[sid] += max(0, grank - cidx); st.ranks[sid].append(sord); prod = sid
        for sid, k in CTX['sch_charged'].items():
            st.charged_total[sid] += k
            if sid != prod: st.wasted[sid] += k
        if solved:
            lib.learn(g['id'], (g['seed'], g['cls']), r['edits'])
        b2c = b2rows[g['id']]['cands']
        capb = math.ceil(b2c / (1 - eps))
        rows.append(dict(id=g['id'], cls=g['cls'], seed=g['seed'], verdict=verdict, tier=r.get('tier'),
                         via=r.get('via'), vs=r.get('vs_size'), claim=('EXACT' if r.get('vs_size') == 1 else 'CLASS') if r['kind'] == 'ADMIT' else None,
                         g0=CTX['g0_charged'], g1=CTX['g1_charged'], producer=prod, first_hit=CTX['first_hit'],
                         active=act, b2_cands=b2c, cap=capb, within_cap=m.cands <= capb, **m.d()))
    return rows

def summ(rows):
    s = R.summarize(rows)
    s['claims'] = dict(Counter('%s->%s' % (r.get('claim'), r['verdict']) for r in rows if r.get('claim')))
    return s

def main():
    t0 = time.time()
    suite = R.build_suite()
    cons = [g for g in suite if g['seed'] in (0, 1)]; later = [g for g in suite if g['seed'] in (2, 3)]
    out = {}
    out['B2_construction'] = R.run_method(cons, 'B2'); out['B2_later'] = R.run_method(later, 'B2')
    for k in ('B2_construction', 'B2_later'):
        for r in out[k]: r['claim'] = ('EXACT' if r['vs'] == 1 else 'CLASS') if r['verdict'] not in ('abstain',) and r['vs'] else None
    b2rows = {r['id']: r for k in ('B2_construction', 'B2_later') for r in out[k]}
    R.search = dove_search
    libs = {}
    for eps in (0.125, 0.25, 0.5):
        lib = R.Library(); st = State()
        out['DOVE%g_construction' % eps] = run_dove(cons, eps, lib, st, b2rows)
        out['DOVE%g_later' % eps] = run_dove(later, eps, lib, st, b2rows)
        libs[eps] = [dict(id=i['id'], kind=i['kind'], support=len(i['support']), schema=is_schema(i),
                          saved=st.saved[i['id']], wasted=st.wasted[i['id']], charged=st.charged_total[i['id']],
                          ranks=st.ranks[i['id']], active=(st.charged_total[i['id']] == 0 or st.saved[i['id']] > st.wasted[i['id']]),
                          before=repr(i['before'])[:120], after=repr(i['after'])[:120]) for i in lib.items if is_schema(i)]
        print('eps', eps, 'done', round(time.time() - t0, 1), flush=True)
    R.search = ORIG
    res = {'summary': {k: summ(v) for k, v in out.items()}, 'rows': out, 'schemas': {str(k): v for k, v in libs.items()},
           'wall_total': round(time.time() - t0, 2)}
    for k, v in res['summary'].items(): print(k, v, flush=True)
    json.dump(res, open(__file__.rsplit('/', 1)[0] + '/results_dove.json', 'w'), indent=1, default=str)

if __name__ == '__main__':
    main()
