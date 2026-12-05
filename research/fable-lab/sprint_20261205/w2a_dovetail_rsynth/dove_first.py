#!/usr/bin/env python3
"""Ablation (outside the W2-A spec): first-survivor admission under EVD. eps=0 is the control (generic stream only,
stop at first dev-consistent candidate, then CEGIS on that single survivor). Same suite, same ledgers as dove.py.
Reproduce: python3 dove_first.py -> results_dove_first.json"""
import json, time
import rsynth as R
import dove as D

def main():
    t0 = time.time()
    suite = R.build_suite()
    cons = [g for g in suite if g['seed'] in (0, 1)]; later = [g for g in suite if g['seed'] in (2, 3)]
    b2rows = {r['id']: r for r in R.run_method(cons, 'B2') + R.run_method(later, 'B2')}
    D.FIRST = True; R.search = D.dove_search
    out = {}
    for eps in (0.0, 0.125, 0.25, 0.5):
        lib = R.Library(); st = D.State()
        out['FIRST%g_construction' % eps] = D.run_dove(cons, eps, lib, st, b2rows) if eps < 1 else None
        out['FIRST%g_later' % eps] = D.run_dove(later, eps, lib, st, b2rows)
    R.search = D.ORIG
    res = {'summary': {k: D.summ(v) for k, v in out.items()}, 'rows': out, 'wall_total': round(time.time() - t0, 2)}
    for k, v in res['summary'].items(): print(k, v, flush=True)
    for k, v in out.items():
        cl = {}
        for r in v:
            if r['cls'] in ('offset', 'mask'):
                a = cl.setdefault(r['cls'], [0, 0, 0]); a[0] += r['cands']; a[1] += r['b2_cands']; a[2] += r['verdict'] == 'exact'
        print(k, 'offset/mask [cands, b2_cands, exact]:', cl)
    json.dump(res, open(__file__.rsplit('/', 1)[0] + '/results_dove_first.json', 'w'), indent=1, default=str)

if __name__ == '__main__':
    main()
