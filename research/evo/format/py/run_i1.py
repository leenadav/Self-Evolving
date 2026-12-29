"""I1 scored dev run (phase 4): python run_i1.py OUT [formats...]   (I1_RULE; one run, after CF/RT and the KH hash)
Same seeds, test files, 20,000 questions and stored rivals as run2.py (FORMAT-2). Arms per build:
  engine                      I1: engine 2 + trace rules + structure layer ON (engine_i1.EngineI1)
  engine 2, same budget, guarded   idea-off: engine 2 with the same budget guard (engine_i1.Engine2Guarded)
  trace-only rules, trace forest   binding trace rivals (Baselines lane, rivals_i1.py)
  + FORMAT-1's rivals and FORMAT-1's engine, RE-RUN fenced here (RT-47: no stored unfenced score is reused), and
    engine 2 without questions (asks nothing)
Descriptive only (not rivals, under 'descriptive'): I1 with the structure layer OFF; engine 2 without the guard.
FENCE (I1_RULE rev 2.5): no judged file is ever run through the parser by an engine or a rival, traced or not. Every
engine and rival gets a Fenced oracle that answers a judged file 'refused' without running it and counts the case."""
import hashlib, json, os, random, sys, time
os.environ['OMP_NUM_THREADS'] = '1'  # speed only
from multiprocessing import Pool
A = sys.argv[1:]; OUT = A[0]
OLD = {**{f: 'dev2' for f in ('png', 'gif', 'bmp', 'gzip', 'wav', 'jpeg', 'lz4', 'bplist')}, **{f: 'final' for f in ('midi', 'qoi', 'npy', 'flac', 'tzif', 'pcap', 'tar', 'zip', 'wasm', 'xz', 'webp', 'tiff')}}


def sha(x): return hashlib.sha256(x).digest()


def fenced(Oracle):
    class Fenced(Oracle):
        """An oracle that never runs a judged file (I1_RULE rev 2.10, COMMON rev 1.10). Such a question is CHARGED like any
        other new question and answered 'refused'. To match a real refusal's latency, the parser is run on an all-zero
        input of the same length, and its answer is thrown away. The judged file itself is never run and never cached
        (no arm trains on a label the parser never gave), but it is counted. The fence holds sha256 digests only, never
        the judged bytes (I1_RULE rev 2.15)."""
        def __init__(self, name, budget, forbid):
            self.forbid, self.fenced, self.fset = forbid, 0, set()
            super().__init__(name, budget)
        def many(self, xs):
            hit = [x for x in dict.fromkeys(xs) if sha(x) in self.forbid]
            if not hit: return super().many(xs)
            new = [x for x in hit if x not in self.fset]; hs = set(hit); ok = [x for x in xs if x not in hs]
            todo = [x for x in dict.fromkeys(ok) if x not in self.cache]
            if self.budget is not None and self.used + len(todo) + len(new) > self.budget: raise RuntimeError('budget')
            if new:
                for i in range(0, len(new), 64): self.send([bytes(len(x)) for x in new[i:i + 64]])  # latency only
                self.fset.update(new); self.fenced += len(new); self.used += len(new)
            ans = dict(zip(ok, super().many(ok))) if ok else {}
            return [ans.get(x, False) for x in xs]
    return Fenced


class Scored:
    """FORMAT-1's rivals are functions of the test inputs; this gives them .scores and .rules for arm()."""
    def __init__(self, fn): self.fn, self.rules = fn, []
    def scores(self, T): return self.fn(T)


def arm(res, name, make, T, Fenced, f, budget, forbid, descriptive=False, scores=False):
    o = Fenced(f, budget, forbid); t0 = time.time(); said = []; e = None
    # I1_RULE rev 2.17: what an engine, rival or fuzzer receives holds digests only, never judged bytes
    assert all(isinstance(h, bytes) and len(h) == 32 for h in o.forbid) and not any(hasattr(v, '__len__') and len(v) > 32 for v in vars(o).values() if isinstance(v, (bytes, bytearray)))
    try:
        e = make(o, lambda *k: said.append(' '.join(map(str, k))[:600]))
        s = [float(v) for v in e.scores(T)] if scores else [float(e.predict(x)) for x in T]
        rules = [k.text for k in e.rules]
    except Exception as x:  # a crash counts as "accepts everything"
        s = [1.0] * len(T); rules = ['CRASH %r' % x]
    res['descriptive' if descriptive else 'scores'][name] = s
    g = getattr(e, 'g', None)
    res['arms'][name] = dict(questions=o.used, seconds=round(time.time() - t0), fenced=o.fenced,
                             fenced_share=round(o.fenced / max(1, getattr(o, 'fuzz_tried', 0) or o.used), 5), guard_unasked=getattr(g, 'unasked', None), share_base=getattr(o, 'fuzz_tried', 0) or o.used, rules=rules, said=said)
    o.close()
    # CF (I1_RULE rev 2.9): every training question is asked again through the PLAIN build. Nothing is fed back or
    # charged. Disagreements show answers that the traced build changed.
    asked = [x for x in dict.fromkeys(o.log) if x in o.cache]
    if asked:
        p = type(o).__mro__[1](f); plain = p.many(asked); p.close()
        res['arms'][name]['plain_recheck'] = [len(asked), sum(1 for x, v in zip(asked, plain) if v != o.cache[x])]


def task(a):
    f, b = a; os.dup2(os.open(os.devnull, os.O_WRONLY), 2); side = 'dev' if OLD[f] == 'dev2' else 'final'
    sys.argv = ['run.py', side, 'none']
    import run as R; from common import Oracle, test_set; from engine2 import Engine2; from rivals import Silent
    from engine_i1 import EngineI1, Engine2Guarded; from rivals_i1 import TraceOnly, TraceForest
    old = json.load(open('../out/%s/%s_%d.json' % (OLD[f], f, b)))
    for again in range(6):  # as run2.py: the stored answers are the reference
        t = random.Random('test %s %s' % (side, f)); files = R.good(f, t, R.FILES); o = Oracle(f); T, y, g = test_set(files, o, t); o.close()
        if y == old['y'] and g == old['g']: break
        print('TEST DIFFERED', f, b, 'try', again, flush=True)
    assert y == old['y'] and g == old['g'], 'not the same test'
    seeds = [s for s in R.good(f, random.Random('seeds %s %s %d' % (side, f, b)), R.K + 3) if s not in files][:R.K]
    Fenced = fenced(Oracle); forbid = frozenset(sha(x) for x in T); assert not any(sha(x) in forbid for x in seeds), 'a seed is a judged input'; B = R.B
    res = dict(format=f, build=b, y=y, z=old['z'], g=g, scores={}, descriptive={}, arms={})
    rnd = lambda: random.Random('engine 2 %s %d' % (f, b))
    arm(res, 'engine', lambda o, say: EngineI1(o, seeds, rnd(), say, structure=True), T, Fenced, f, B, forbid)
    arm(res, 'engine 2, same budget, guarded', lambda o, say: Engine2Guarded(o, seeds, rnd(), say), T, Fenced, f, B, forbid)
    arm(res, 'trace-only rules', lambda o, say: TraceOnly(o, seeds, random.Random('trace-only %s %d' % (f, b)), say), T, Fenced, f, B, forbid)
    arm(res, 'trace forest', lambda o, say: TraceForest(o, seeds, random.Random('trace forest %s %d' % (f, b)), say), T, Fenced, f, B, forbid, scores=True)
    arm(res, 'I1, structure layer off', lambda o, say: EngineI1(o, seeds, rnd(), say, structure=False), T, Fenced, f, B, forbid, descriptive=True)
    arm(res, 'engine 2 without the guard', lambda o, say: Engine2(o, seeds, rnd(), say), T, Fenced, f, B, forbid, descriptive=True)
    # RT-47: no stored (unfenced) score is reused; FORMAT-1's engine and rivals re-run here, fenced, exactly as run.py calls them
    from engine import Engine; from rivals import RIVALS
    def f1_engine(o, say):
        r = random.Random('seeds %s %s %d' % (side, f, b)); R.good(f, r, R.K + 3)  # run.py hands Engine this generator, past the seeds
        return Engine(o, seeds, r, say)
    arm(res, 'engine of FORMAT-1', f1_engine, T, Fenced, f, B, forbid)
    for n, m in RIVALS.items():
        arm(res, n, lambda o, say, m=m, n=n: Scored(m(o, f, seeds, random.Random('%s %s %d' % (n, f, b)), B)), T, Fenced, f, B, forbid, scores=True)
    res['stored_unfenced_reference'] = {n: v for n, v in old['scores'].items()}  # descriptive only, never judged
    try: e = Engine2(Silent(seeds), seeds, random.Random(b)); res['scores']['engine 2, no questions'] = [float(e.predict(x)) for x in T]
    except Exception as x: res['scores']['engine 2, no questions'] = [1.0] * len(T); res['arms']['engine 2, no questions'] = dict(rules=['CRASH %r' % x])
    m = res['arms']['engine']; res.update(rules=m['rules'], said=m['said'], questions=m['questions'], seconds=m['seconds'])
    json.dump(res, open('%s/%s_%d.json' % (OUT, f, b), 'w'))
    return f, b, m['questions'], m['seconds'], sum(a.get('fenced', 0) for a in res['arms'].values())


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    with Pool(4, maxtasksperchild=1) as p:
        for x in p.imap_unordered(task, [(f, b) for f in (A[1:] or OLD) for b in range(3) if not os.path.exists('%s/%s_%d.json' % (OUT, f, b))], chunksize=1): print(time.strftime('%H:%M:%S'), *x, flush=True)
