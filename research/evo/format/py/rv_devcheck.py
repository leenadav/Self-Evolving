"""Dev check of I1's trace rivals (NOT the bench test): python rv_devcheck.py OUT RIVAL FORMAT [BUILD]
Held-out files from M1's separate label ('i1dev files'), as i1_devcheck.py; the bench's test files are never made or read.
The forest gets its best level on these files, as judge.py gives every forest."""
import json, os, random, sys, time
os.environ['OMP_NUM_THREADS'] = '1'
OUT, ENG, F = sys.argv[1:4]; BUILD = int(sys.argv[4]) if len(sys.argv) > 4 else 0
DEV = ('png', 'gif', 'bmp', 'gzip', 'wav', 'jpeg', 'lz4', 'bplist')
side = 'dev' if F in DEV else 'final'
sys.argv = ['run.py', side, 'none']
import run as R
from common import Oracle, test_set, bal
from rivals_i1 import TraceOnly, TraceForest
seeds = R.good(F, random.Random('seeds %s %s %d' % (side, F, BUILD)), R.K + 3)
r = random.Random('i1dev files %s' % F); files = [x for x in R.good(F, r, 30) if x not in seeds][:20]
o = Oracle(F); T, y, g = test_set(files, o, r); o.close(); seeds = seeds[:R.K]
o = Oracle(F, R.B); t0 = time.time()
E = {'traceonly': TraceOnly, 'traceforest': TraceForest}[ENG]
e = E(o, seeds, random.Random('%s %s %d' % (ENG, F, BUILD)))
if ENG == 'traceforest':
    s = e.scores(T); best = max(((bal(y, [v >= t for v in s]), t) for t in sorted(set(s))), key=lambda z: z[0][0]); res_bal = best[0]
else: res_bal = bal(y, [e.predict(x) for x in T])
res = dict(format=F, build=BUILD, rival=ENG, bal=res_bal, questions=o.used, seconds=round(time.time() - t0), rules=[k.text for k in e.rules], found=getattr(e, 'found', None), places=len(getattr(e, 'places', [])))
os.makedirs(OUT, exist_ok=True); json.dump(res, open('%s/%s_%s_%d.json' % (OUT, ENG, F, BUILD), 'w'), indent=1)
print(F, BUILD, ENG, 'bal %.3f (acc+ %.3f, rej %.3f)' % tuple(res_bal), 'q', o.used, 'rules', len(res['rules']), 'found', res['found'], 'places', res['places'], '%ds' % res['seconds'], flush=True)
