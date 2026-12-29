"""dev2.py FORMAT BUILD [-v]: engine 2 on a development format, the same files as run.py's."""
import random, sys, time
sys.argv, A = ['x', 'dev', 'none'], sys.argv[1:]
import run as R; from common import *; from engine2 import Engine2
def one(f, b, v):
    t = random.Random('test dev %s' % f); files = R.good(f, t, 80); T, y, g = test_set(files, Oracle(f), t)
    r = random.Random('seeds dev %s %d' % (f, b)); S = [s for s in R.good(f, r, 8) if s not in files][:5]; o = Oracle(f, 20000); t0 = time.time()
    e = Engine2(o, S, r, print if v else lambda *a: None); p = [e.predict(x) for x in T]
    if v:
        for k in e.rules: print('   ', k.text[:700])
        import collections; print('  wrongly refused by', collections.Counter(tuple(k[:70] for k in e.why(x)[:1]) for x, a, q in zip(T, y, p) if a and not q).most_common(5))
    print(f, b, '%.3f (%.2f %.2f)' % bal(y, p), 'questions', o.used, 'rules', len(e.rules), '%.0fs' % (time.time() - t0), flush=True)
one(A[0], int(A[1]), '-v' in A)
