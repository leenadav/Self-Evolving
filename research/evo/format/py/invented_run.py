"""Fresh invented formats, drawn after the engine was fixed: python invented_run.py FIRST_SEED N"""
import os, random, sys, time
os.environ['OMP_NUM_THREADS'] = '1'
from multiprocessing import Pool
import invent as I
from common import *; from engine import Engine; from engine2 import Engine2
def one(a):
    k, s = a; make, ok = getattr(I, k)(s); t = random.Random('t%d' % s); files = [make(t) for _ in range(40)]; r = random.Random('s%d' % s); S = [make(r) for _ in range(5)]
    if not all(map(ok, files + S)): return k, s, None  # the maker drew an ambiguous format (a text number followed by a digit)
    T, y, g = test_set(files, I.Here(ok), t); out = []
    for E in (Engine2, Engine):
        t0 = time.time()
        try: e = E(I.Here(ok, 20000), S, random.Random(s)); out.append(bal(y, [e.predict(x) for x in T])[0])
        except Exception as x: out.append(.5); print('CRASH', k, s, E.__name__, repr(x)[:120])
    print(time.strftime('%H:%M:%S'), k, s, [round(v, 3) for v in out], 'last %.0fs' % (time.time() - t0), flush=True); return k, s, out
if __name__ == '__main__':
    a, n = map(int, sys.argv[1:]); L = [(k, s) for k in ('records', 'tables', 'blocks', 'farblocks') for s in range(a, a + n)]
    with Pool(4) as p:
        R = [x for x in p.imap(one, L, chunksize=1)]
    for k in ('records', 'tables', 'blocks', 'farblocks'):
        D = [x for x in R if x[0] == k and x[2]]; print(k, 'usable %d of %d; engine 2 at 0.90 or more: %d; engine 1: %d' % (len(D), n, sum(x[2][0] >= .9 for x in D), sum(x[2][1] >= .9 for x in D)), [round(x[2][0], 2) for x in D], [round(x[2][1], 2) for x in D], flush=True)
