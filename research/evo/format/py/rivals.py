"""Ordinary methods, given the same seeds and as many questions."""
import glob, hashlib, os, subprocess, tempfile
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from common import mutate, ROOT
from engine import Engine, find_open_chain
def raw(b):
    n = len(b); h = list(b[:96]) + [-1] * (96 - min(n, 96)); t = list(b[-16:][::-1]) + [-1] * (16 - min(n, 16))
    return h + t + [n, n % 2, n % 4]
def rel(b):
    """Generic number-against-size features: the length rules the engine may write, for a forest."""
    n = len(b); out = []
    for w, e in ((2, 'little'), (2, 'big'), (4, 'little'), (4, 'big')):
        for p in range(0, 64, 2):
            v = int.from_bytes(b[p:p + w], e) if p + w <= n else -1
            d = v - n if v >= 0 else 1 << 20
            out.append(max(-1 << 20, min(1 << 20, d)))
    return out
def fit(feat, xs, y, seed=0):
    """Returns scores, not answers: the judge gives every forest its best threshold on the test itself."""
    if len(set(y)) < 2: return lambda T: [1.0] * len(T)
    m = RandomForestClassifier(100, max_samples=.5, n_jobs=1, random_state=seed, class_weight='balanced', min_samples_leaf=2).fit(np.array([feat(x) for x in xs], np.float32), y)
    return lambda T: list(m.predict_proba(np.array([feat(x) for x in T], np.float32))[:, 1])
both = lambda b: raw(b) + rel(b)
def forest(feat, evolve):
    def f(o, name, seeds, r, budget):
        """Random changes; with evolve, accepted inputs join the files that are changed next, as a fuzzer's queue does."""
        q = list(seeds); o.many(q)
        while o.left() > 0:
            xs = list(dict.fromkeys(mutate(r.choice(q), q, r) for _ in range(500))); xs = [x for x in xs if x not in o.cache and len(x) < 1 << 16][:o.left()]
            for x, k in zip(xs, o.many(xs)):
                if k and evolve: q.append(x)
        xs = list(o.cache); return fit(feat, xs, [o.cache[x] for x in xs])
    return f
def coverage(o, name, seeds, r, budget):
    """Go's own coverage-guided fuzzer on the same parser from the same files; the forest learns from all it tried (up to 5 x the questions)."""
    with tempfile.TemporaryDirectory() as d:
        for s in ('s', 'o', 'c'): os.mkdir(d + '/' + s)
        for i, b in enumerate(seeds): open(d + '/s/%d' % i, 'wb').write(b)
        env = dict(os.environ, FMT=name, SEEDS=d + '/s', OUT=d + '/o', GOMEMLIMIT='1GiB')
        fb = getattr(o, 'forbid', None)  # the fence of run_i1.py (sha256 digests): judged inputs are never parsed (none in run.py)
        if fb:
            assert all(isinstance(h, bytes) and len(h) == 32 for h in fb), 'the fuzzer gets digests only'
            open(d + '/forbid', 'w').write(''.join(h.hex() + '\n' for h in fb)); env['FORBID'] = d + '/forbid'
        try: p = subprocess.run([ROOT + '/oracle/fuzz.test', '-test.fuzz=FuzzOne', '-test.run=^$', '-test.fuzztime=%dx' % (5 * budget), '-test.parallel=1', '-test.fuzzcachedir=' + d + '/c'], env=env, cwd=d, capture_output=True, timeout=300).returncode
        except subprocess.TimeoutExpired: p = 'stopped after 300 s'
        got = {}
        for f in glob.glob(d + '/o/*'):
            t = open(f, 'rb').read(); i = 0
            while i + 4 <= len(t):
                n = t[i + 1] | t[i + 2] << 8 | t[i + 3] << 16; x = t[i + 4:i + 4 + n]
                if len(x) == n and t[i] == 50: o.fenced += 1  # fenced: never parsed, never learned from
                elif len(x) == n: got[x] = t[i] == 49
                i += 4 + n
    if fb: o.fuzz_tried = len(got) + o.fenced  # the fuzzer's own executions: the base of its fenced share
    coverage.note = '%d tried, %d accepted%s' % (len(got), sum(got.values()), '' if p == 0 else ' (exit %s)' % p)
    xs = r.sample(sorted(got), min(len(got), budget)); xs += [x for x in got if got[x]][:5000]; xs = list(dict.fromkeys(xs))
    return fit(both, xs, [got[x] for x in xs])
def fixed_only(o, name, seeds, r, budget):
    """No questions: whatever is the same in all seeds must stay."""
    n = min(64, min(map(len, seeds))); same = [(p, seeds[0][p]) for p in range(n) if len({b[p] for b in seeds}) == 1]
    return lambda T: [float(all(len(b) > p and b[p] == v for p, v in same)) for b in T]
def tested_bytes(o, name, seeds, r, budget):
    """The engine without records, sizes and checksums: only byte rules, tested with questions."""
    class Bytes(Engine):
        def learn(self): self.probe_bytes(); self.prune()
    e = Bytes(o, seeds, r); return lambda T: [float(e.predict(x)) for x in T]
class Silent:
    """Stands in for the parser when nothing may be asked: the seed files are accepted, every change is refused."""
    used = 0
    def __init__(self, seeds): self.ok = set(seeds)
    def many(self, xs): return [x in self.ok for x in xs]
    def left(self): return 1 << 60
def no_questions(closing, known):
    def f(o, name, seeds, r, budget):
        """The engine's whole rule search on the seed files alone: every rule that all of them keep stands, none is tested."""
        class Unasked(Engine):
            def open_chain(self): return (find_open_chain(self.seeds) or [None])[0] if closing else None
        e = Unasked(Silent(seeds), seeds, r)
        if not known: e.rules = [k for k in e.rules if not k.text.startswith('only these record types')]
        return lambda T: [float(e.predict(x)) for x in T]
    return f
def nearest(o, name, seeds, r, budget):
    """Memory: the answer of the most similar tried input (same place, same byte, first 96 and last 16 bytes)."""
    q = forest(raw, True)(o, name, seeds, r, min(budget, 0) or budget); xs = r.sample(sorted(o.cache), min(6000, len(o.cache))); M = np.array([raw(x)[:112] for x in xs], np.int16); y = np.array([o.cache[x] for x in xs], float)
    return lambda T: [float(y[np.argmax((M == np.array(raw(t)[:112], np.int16)).sum(1))]) for t in T]
RIVALS = {'random changes + forest': forest(raw, False), 'random changes + forest with sizes': forest(both, False), 'fuzzer queue + forest with sizes': forest(both, True),
          'coverage fuzzer + forest with sizes': coverage, 'same in all files': fixed_only, 'tested bytes only': tested_bytes, 'nearest tried input': nearest,
          'all rules, no questions': no_questions(False, True), 'all rules, no questions, any record type': no_questions(False, False), 'all rules, no questions, closing record': no_questions(True, True)}
