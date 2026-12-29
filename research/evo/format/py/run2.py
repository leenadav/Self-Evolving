"""FORMAT-2: engine 2 on the 20 formats of FORMAT-1, same seed files, same test files, same 20,000 questions. python run2.py OUT [formats...]
The rivals' answers are FORMAT-1's (../out/dev2, ../out/final); added are FORMAT-1's engine and engine 2 without questions."""
import json, os, random, sys, time
os.environ['OMP_NUM_THREADS'] = '1'  # speed only
from multiprocessing import Pool
A = sys.argv[1:]; OUT = A[0]
OLD = {**{f: 'dev2' for f in ('png', 'gif', 'bmp', 'gzip', 'wav', 'jpeg', 'lz4', 'bplist')}, **{f: 'final' for f in ('midi', 'qoi', 'npy', 'flac', 'tzif', 'pcap', 'tar', 'zip', 'wasm', 'xz', 'webp', 'tiff')}}
def task(a):
    f, b = a; os.dup2(os.open(os.devnull, os.O_WRONLY), 2); side = 'dev' if OLD[f] == 'dev2' else 'final'
    sys.argv = ['run.py', side, 'none']
    import run as R; from common import Oracle, test_set; from engine2 import Engine2; from rivals import Silent
    old = json.load(open('../out/%s/%s_%d.json' % (OLD[f], f, b)))
    for again in range(6):  # an input close to the parser's 3 GB limit may be answered differently now and then; the stored answers are the reference
        t = random.Random('test %s %s' % (side, f)); files = R.good(f, t, R.FILES); o = Oracle(f); T, y, g = test_set(files, o, t); o.close()
        if y == old['y'] and g == old['g']: break
        print('TEST DIFFERED', f, b, 'try', again, [(i, int(p), int(q), len(x)) for i, (p, q, x) in enumerate(zip(old['y'], y, T)) if p != q][:5], flush=True)
    assert y == old['y'] and g == old['g'], 'not the same test'
    assert all(len(v) == len(T) for v in old['scores'].values()) and len(old['z']) == len(T), 'stored answers of another length'
    seeds = [s for s in R.good(f, random.Random('seeds %s %s %d' % (side, f, b)), R.K + 3) if s not in files][:R.K]
    said = []; o = Oracle(f, R.B); t0 = time.time()
    try: e = Engine2(o, seeds, random.Random('engine 2 %s %d' % (f, b)), lambda *k: said.append(' '.join(map(str, k))[:600])); s = [float(e.predict(x)) for x in T]; rules = [k.text for k in e.rules]
    except Exception as x: s = [1.0] * len(T); rules = ['CRASH %r' % x]
    res = dict(format=f, build=b, y=y, z=old['z'], g=g, said=said, rules=rules, questions=o.used, seconds=time.time() - t0); o.close()
    res['scores'] = {'engine': s, **{n: v for n, v in old['scores'].items() if n != 'engine'}, 'engine of FORMAT-1': old['scores']['engine']}
    try: e = Engine2(Silent(seeds), seeds, random.Random(b)); res['scores']['engine 2, no questions'] = [float(e.predict(x)) for x in T]
    except Exception as x: res['scores']['engine 2, no questions'] = [1.0] * len(T); said.append('RIVAL CRASH engine 2, no questions %r' % x)
    json.dump(res, open('%s/%s_%d.json' % (OUT, f, b), 'w')); return f, b, res['questions'], round(res['seconds']), rules[:1]
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)  # builds already written are kept, not run again
    with Pool(4, maxtasksperchild=1) as p:
        for x in p.imap_unordered(task, [(f, b) for f in (A[1:] or OLD) for b in range(3) if not os.path.exists('%s/%s_%d.json' % (OUT, f, b))], chunksize=1): print(time.strftime('%H:%M:%S'), *x, flush=True)
