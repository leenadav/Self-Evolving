#!/usr/bin/env python3
"""Checks P1-P3 on results_dove.json. Reproduce: python3 analyze.py > analysis.txt"""
import json, math
from collections import Counter, defaultdict
d = json.load(open(__file__.rsplit('/', 1)[0] + '/results_dove.json'))
rows = d['rows']; S = d['summary']
for k, v in S.items(): print(k, v)
b2 = {r['id']: r for k in ('B2_construction', 'B2_later') for r in rows[k]}
for eps in ('0.125', '0.25', '0.5'):
    e = float(eps)
    for seq in ('construction', 'later'):
        R = rows['DOVE%s_%s' % (eps, seq)]
        viol_tight = [(r['id'], r['cands'], r['b2_cands'], math.ceil(r['b2_cands'] / (1 - e))) for r in R if r['cands'] > math.ceil(r['b2_cands'] / (1 - e))]
        viol_loose = [(r['id'], r['cands'], r['b2_cands']) for r in R if r['cands'] > math.ceil(1 / (1 - e)) * r['b2_cands']]
        ratio = max(r['cands'] / max(1, r['b2_cands']) for r in R)
        fewer = sum(r['cands'] < r['b2_cands'] for r in R); more = sum(r['cands'] > r['b2_cands'] for r in R)
        print('\nDOVE eps=%s %s: P1 tight-viol=%d loose-viol=%d max_ratio=%.3f fewer=%d more=%d equal=%d g1_total=%d producers=%s'
              % (eps, seq, len(viol_tight), len(viol_loose), ratio, fewer, more, len(R) - fewer - more,
                 sum(r['g1'] for r in R), Counter(r['producer'] for r in R if r['producer'])))
        if viol_tight: print('  tight violations:', viol_tight[:8])
        if viol_loose: print('  loose violations:', viol_loose[:8])
        pc = defaultdict(lambda: [0, 0, 0, 0, Counter()])
        for r in R:
            a = pc[r['cls']]; a[0] += 1; a[1] += r['cands']; a[2] += r['b2_cands']; a[3] += r['evals']
            a[4][(r['verdict'], b2[r['id']]['verdict'])] += 1
        for cls in sorted(pc):
            a = pc[cls]; print('  cls %-9s n=%2d dove_cands=%6d b2_cands=%6d dove_evals=%7d b2_evals=%7d verdict(dove,b2)=%s' % (
                cls, a[0], a[1], a[2], a[3], sum(b2[r['id']]['evals'] for r in R if r['cls'] == cls), dict(a[4])))
        diffs = [(r['id'], r['verdict'], b2[r['id']]['verdict'], r['via'], r['cands'], r['b2_cands']) for r in R if r['verdict'] != b2[r['id']]['verdict']]
        print('  verdict diffs vs B2:', diffs)
        fh = Counter((r['first_hit'][0] if r['first_hit'] else None) for r in R)
        print('  first single-tier survivor from (0=G0,1=G1):', dict(fh))
for eps, L in d['schemas'].items():
    print('\nschemas eps', eps)
    for s in L: print('  ', s['id'], s['kind'], 'sup', s['support'], 'saved', s['saved'], 'wasted', s['wasted'], 'charged', s['charged'], 'active', s['active'], s['before'][:70], '->', s['after'][:70])
