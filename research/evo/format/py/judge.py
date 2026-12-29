"""Verdict from a run's files: python judge.py OUT"""
import glob, json, random, sys
import numpy as np
D = {}
for p in sorted(glob.glob(sys.argv[1] + '/*_?.json')): x = json.load(open(p)); D.setdefault(x['format'], []).append(x)
def ba(y, p, w):
    y = y.astype(float); return ((w * y * p).sum() / max((w * y).sum(), 1e-9) + (w * (1 - y) * (1 - p)).sum() / max((w * (1 - y)).sum(), 1e-9)) / 2
def answers(x, n, y):
    s = np.array(x['scores'][n])
    if n == 'engine': return s >= .5
    return s >= max(sorted(set(s)), key=lambda t: ba(y, s >= t, np.ones(len(y))))  # best level, seen on the test: favours the rival
def ahead(o):  # clearly better: 5 points, or at most half the error; and the interval above 0
    e, r = np.mean(o['engine']), np.mean(o['rival']); return bool((e - r >= .05 or 1 - e <= .5 * (1 - r)) and o['low'] > 0)
learned, carried, measurable, rows = [], [], [], []
R = np.random.RandomState(0)
for f, X in D.items():
    y, z, g = (np.array(X[0][k]) for k in 'yzg'); one = np.ones(len(y)); names = list(X[0]['scores']); out = {}
    second = ba(y, z, one)
    for lab, L in (('first', y), ('second', z)):
        A = {n: [answers(x, n, L) for x in X] for n in names}; S = {n: [ba(L, a, one) for a in A[n]] for n in names}
        best = max((n for n in names if n != 'engine'), key=lambda n: np.mean(S[n])); d = []
        for _ in range(1000):
            w = np.bincount(R.randint(0, g.max() + 1, g.max() + 1), minlength=g.max() + 1)[g]
            d.append(np.mean([ba(L, a, w) for a in A['engine']]) - np.mean([ba(L, a, w) for a in A[best]]))
        out[lab] = dict(engine=S['engine'], best=best, rival=S[best], low=np.percentile(d, 5), high=np.percentile(d, 95), all={n: round(float(np.mean(S[n])), 3) for n in names})
    a, b = out['first'], out['second']
    ok = np.mean(a['engine']) >= .90 and min(a['engine']) >= .85 and ahead(a)
    if ok:
        learned.append(f)
        if second >= .85:
            measurable.append(f)
            if ahead(b): carried.append(f)
    print('%-7s %s engine %.3f (%s) best rival %.3f [%s] lead %.3f..%.3f | second parser: agrees %.3f, engine %.3f, best rival %.3f [%s] lead %.3f..%.3f | accepted %.2f, questions %s, rules %s' % (f, 'LEARNED' if ok else '   -   ',
        np.mean(a['engine']), ' '.join('%.3f' % v for v in a['engine']), np.mean(a['rival']), a['best'], a['low'], a['high'], second, np.mean(b['engine']), np.mean(b['rival']), b['best'], b['low'], b['high'], y.mean(), [x['questions'] for x in X], [len(x['rules']) for x in X]))
    print('        ', a['all']); rows.append((np.mean(a['engine']), np.mean(a['rival'])))
    for x in X:
        for s in x['said'] + x['rules'][:1]:
            if 'CRASH' in s: print('        ', s)
n = len(D); need = -(-n // 3); m = np.mean(rows, 0)
print('mean over formats: engine %.3f, best rival of each format %.3f' % tuple(m))
print('LEARNED %d of %d (needed %d): %s; carried over to the second parser: %d of %d measurable (more than half needed): %s' % (len(learned), n, need, learned, len(carried), len(measurable), carried))
go = len(learned) >= need and len(carried) * 2 > len(measurable) and m[0] > m[1]
print('VERDICT:', 'FEASIBLE' if go else 'NOT FEASIBLE')
