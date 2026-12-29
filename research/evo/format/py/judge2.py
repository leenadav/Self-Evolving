"""Verdict from a run's files: python judge.py OUT"""
import glob, json, random, sys
import numpy as np
D = {}
for p in sorted(glob.glob(sys.argv[1] + '/*_?.json')): x = json.load(open(p)); D.setdefault(x['format'], []).append(x)
want = 20 if 'midi' in D and 'png' in D else 8
assert len(D) == want and all(sorted(x['build'] for x in X) == [0, 1, 2] for X in D.values()), 'INCOMPLETE: %s' % {f: len(X) for f, X in D.items()}
def ba(y, p, w):
    y = y.astype(float); return ((w * y * p).sum() / max((w * y).sum(), 1e-9) + (w * (1 - y) * (1 - p)).sum() / max((w * (1 - y)).sum(), 1e-9)) / 2
def answers(x, n, y):
    s = np.array(x['scores'][n])
    if n == 'engine': return s >= .5
    return s >= max(sorted(set(s)), key=lambda t: ba(y, s >= t, np.ones(len(y))))  # best level, seen on the test: favours the rival
def ahead(o):  # clearly better: 5 points, or at most half the error; and the interval above 0
    e, r = np.mean(o['engine']), np.mean(o['rival']); return bool((e - r >= .05 or 1 - e <= .5 * (1 - r)) and o['low'] > 0)
learned, carried, measurable, rows, gap = [], [], [], [], {}
for f, X in D.items():
    R = np.random.RandomState(0)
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
    gap[f] = np.mean(a['engine']) - np.mean(a['rival'])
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
            if 'CRASH' in s or 'exit' in s: print('        ', s)
PASSED = ['png', 'bmp', 'wav', 'pcap']; n = len(D); learned_all = learned; learned = [f for f in learned if f not in PASSED]; carried = [f for f in carried if f not in PASSED]; measurable = [f for f in measurable if f not in PASSED]
print('learned among the four that FORMAT-1 had learned:', [f for f in learned_all if f in PASSED]); need = 3; m = np.mean(rows, 0)
print('mean over formats: engine %.3f, best rival of each format %.3f' % tuple(m))
print('LEARNED %d of %d (needed %d): %s; carried over to the second parser: %d of %d measurable (more than half needed): %s' % (len(learned), n, need, learned, len(carried), len(measurable), carried))
strict = [f for f in learned if gap[f] >= .05]
print('development formats among them: %s; formats of FORMAT-1\'s test: %s; under the first bar (0.05 above the best rival only): %d' % ([f for f in learned if f in ('gif', 'gzip', 'jpeg', 'lz4', 'bplist')], [f for f in learned if f not in ('gif', 'gzip', 'jpeg', 'lz4', 'bplist')], len(strict)))
print('VERDICT:', 'GO ON' if len(learned) >= need else 'STOP', '(3 formats that failed in FORMAT-1 were needed)')
