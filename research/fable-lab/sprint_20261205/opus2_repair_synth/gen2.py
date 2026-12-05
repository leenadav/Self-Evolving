"""GEN2 variant: lazy schema-first search. Schemas tried ONE AT A TIME, ordered by (uses desc, #free asc);
schemas with >1 free variable skipped; stop at the first schema yielding consistent candidates.
Reproduce: python3 gen2.py  (after rsynth.py; writes results_gen2.json)"""
import json, rsynth as R
from collections import Counter

class OneLib:
    def __init__(s, sc): s.sc = sc
    def schemas(s): return [s.sc]

def search2(P, ex, m, gen_mode, lib, cand_cap=400000):
    if gen_mode == 'GEN' and lib is not None:
        fails = [(x, y) for x, y in ex if R.run(P, x, m) != y]
        scs = [sc for sc in lib.schemas()]
        def nfree(sc):
            bv = R.vars_of(sc['before']); return len([v for v in R.vars_of(sc['after']) if v not in bv])
        scs = sorted([sc for sc in scs if nfree(sc) <= 1], key=lambda sc: (-sc['uses'], nfree(sc), sc['id']))
        for sc in scs:
            vs = []
            for tup in R.schema_edits(P, ex, m, OneLib(sc)):
                cost, kind, NP, e, sid = tup
                if R.consistent(NP, ex, m, fails) and len(vs) < R.VS_CAP:
                    vs.append((NP, [R.edit_record(kind, e)], sid))
            if vs: return vs, 'schema'
    return ORIG(P, ex, m, 'B2' if gen_mode == 'GEN' else gen_mode, None, cand_cap)

ORIG = R.search
R.search = search2
suite = R.build_suite()
cons = [g for g in suite if g['seed'] in (0, 1)]; later = [g for g in suite if g['seed'] in (2, 3)]
lib = R.Library()
out = {'GEN2_construction': R.run_method(cons, 'GEN', lib), 'GEN2_later': R.run_method(later, 'GEN', lib),
       'GEN2_later_closed': None}
lib2 = R.Library(); R.run_method(cons, 'GEN', lib2)
out['GEN2_later_closed'] = R.run_method(later, 'GEN', lib2, channel='closed')
R.search = ORIG
out['B2_later_closed'] = R.run_method(later, 'B2', None, channel='closed')
res = {'summary': {k: R.summarize(v) for k, v in out.items()}, 'rows': out}
b2 = {x['id']: x for x in json.load(open('results.json'))['rows']['B2_later']}
per = {}
for x in out['GEN2_later']:
    k = x['via']; a = per.setdefault(str(k), dict(n=0, gen2_cands=0, b2_cands=0, gen2_evals=0, b2_evals=0, verdicts=[]))
    a['n'] += 1; a['gen2_cands'] += x['cands']; a['b2_cands'] += b2[x['id']]['cands']
    a['gen2_evals'] += x['evals']; a['b2_evals'] += b2[x['id']]['evals']; a['verdicts'].append((x['cls'], x['verdict'], b2[x['id']]['verdict']))
res['per_via_later_vs_B2'] = per
res['library'] = [dict(id=i['id'], kind=i['kind'], status=i['status'], uses=i['uses'], mdl_gain=i['mdl_gain'],
                       before=repr(i['before'])[:160], after=repr(i['after'])[:160]) for i in lib.items]
for k, v in res['summary'].items(): print(k, v)
for k, v in per.items(): print(k, {kk: vv for kk, vv in v.items() if kk != 'verdicts'}, Counter((a, b) for _, a, b in v['verdicts']))
json.dump(res, open('results_gen2.json', 'w'), indent=1, default=str)
