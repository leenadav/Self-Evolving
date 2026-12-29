"""I1 development check (NOT the bench test): python i1_devcheck.py OUT ENGINE FORMAT [BUILD]
Held-out files are made with a separate random label ('i1dev'), disjoint from the bench's seeds; the bench's own test
files are never made or read here. Prints balanced accuracy of the engine on 20 files x 12 changed copies."""
import json, os, random, sys, time
os.environ['OMP_NUM_THREADS'] = '1'
OUT, ENG, F = sys.argv[1:4]; BUILD = int(sys.argv[4]) if len(sys.argv) > 4 else 0
DEV = ('png', 'gif', 'bmp', 'gzip', 'wav', 'jpeg', 'lz4', 'bplist')
side = 'dev' if F in DEV else 'final'
sys.argv = ['run.py', side, 'none']
import run as R
from common import Oracle, test_set, bal
seeds = R.good(F, random.Random('seeds %s %s %d' % (side, F, BUILD)), R.K + 3)
r = random.Random('i1dev files %s' % F); files = [x for x in R.good(F, r, 30) if x not in seeds][:20]
o = Oracle(F); T, y, g = test_set(files, o, r); o.close()
seeds = seeds[:R.K]
o = Oracle(F, R.B); said = []; t0 = time.time()
if ENG == 'engine2':
    from engine2 import Engine2 as E
else:
    from engine_i1 import EngineI1 as E
e = E(o, seeds, random.Random('engine 2 %s %d' % (F, BUILD)), lambda *k: said.append(' '.join(map(str, k))[:300]))
p = [e.predict(x) for x in T]; s = bal(y, p)
res = dict(format=F, build=BUILD, engine=ENG, bal=s, questions=o.used, seconds=time.time() - t0, rules=[k.text for k in e.rules], said=said)
os.makedirs(OUT, exist_ok=True); json.dump(res, open('%s/%s_%s_%d.json' % (OUT, ENG, F, BUILD), 'w'), indent=1)
print(F, BUILD, ENG, 'bal %.3f (acc+ %.3f, rej %.3f)' % s, 'q', o.used, '%ds' % res['seconds'], flush=True)
