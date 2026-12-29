"""One run: python run.py dev|final OUT. 5 seed files, 20,000 questions, 3 builds, 80 new files with 12 changed copies each."""
import json, os, random, sys, time, warnings
from multiprocessing import Pool
from common import *; from engine import Engine; from rivals import RIVALS
side, OUT = sys.argv[1], sys.argv[2]
if side == 'dev': from devfmt import MAKE, SECOND
else: from finalfmt import MAKE, SECOND
B, K, FILES, BUILDS = 20000, 5, 80, 3
def good(f, r, n):
    o = Oracle(f); out = []
    while len(out) < n:
        x = MAKE[f](r)
        if x not in out and o(x) and len(x) < 6000: out.append(x)
    o.close(); return out
def task(a):
    f, b = a; os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
    t = random.Random('test %s %s' % (side, f)); files = good(f, t, FILES); o = Oracle(f); T, y, g = test_set(files, o, t); o.close(); z = [bool(SECOND[f](x)) for x in T]
    r = random.Random('seeds %s %s %d' % (side, f, b)); seeds = [s for s in good(f, r, K + 3) if s not in files][:K]
    res = dict(format=f, build=b, y=y, z=z, g=g, scores={}, seconds={}, said=[]); t0 = time.time(); o = Oracle(f, B)
    try:
        e = Engine(o, seeds, r, lambda *k: res['said'].append(' '.join(map(str, k)))); res['scores']['engine'] = [float(e.predict(x)) for x in T]; res['rules'] = [k.text for k in e.rules]
    except Exception as x:  # a crash counts as "accepts everything"
        res['scores']['engine'] = [1.0] * len(T); res['rules'] = ['CRASH %r' % x]
    res['questions'] = o.used; o.close(); res['seconds']['engine'] = time.time() - t0
    for n, m in RIVALS.items():
        t0 = time.time(); o = Oracle(f, B)
        try: res['scores'][n] = [float(v) for v in m(o, f, seeds, random.Random('%s %s %d' % (n, f, b)), B)(T)]
        except Exception as x: res['scores'][n] = [1.0] * len(T); res['said'].append('RIVAL CRASH %s %r' % (n, x))
        if m.__name__ == 'coverage': res['said'].append('coverage fuzzer: ' + getattr(m, 'note', '?'))
        o.close(); res['seconds'][n] = time.time() - t0
    json.dump(res, open('%s/%s_%d.json' % (OUT, f, b), 'w')); return f, b, res['questions'], res['rules'][:1]
if __name__ == '__main__':
    os.makedirs(OUT)  # a run never writes over another
    with Pool(4, maxtasksperchild=1) as p:
        for x in p.imap_unordered(task, [(f, b) for f in MAKE for b in range(BUILDS)], chunksize=1): print(time.strftime('%H:%M:%S'), *x, flush=True)
