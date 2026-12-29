"""Oracle client, fixed mutators and small helpers. No format knowledge here."""
import random, struct, subprocess, os, resource
def _lim(): resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Oracle:
    """Accept/reject only. Counts distinct questions; repeats are free (cached)."""
    def __init__(self, name, budget=None):
        self.name, self.budget, self.used, self.cache = name, budget, 0, {}
        self.log = []
        self.start()
    def start(self):
        self.p = subprocess.Popen([os.path.join(ROOT, 'oracle', 'oracle')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, preexec_fn=_lim, env=dict(os.environ, GOMAXPROCS='2'))
    def send(self, part):
        """Answers; a parser that dies on an input (out of memory) has rejected it."""
        n = self.name.encode(); r = b''
        try:
            self.p.stdin.write(b''.join(bytes([len(n)]) + n + struct.pack('<I', len(x)) + x for x in part)); self.p.stdin.flush()
            while len(r) < len(part):
                c = self.p.stdout.read1(len(part) - len(r))
                if not c: raise BrokenPipeError
                r += c
            return r
        except BrokenPipeError:
            self.p.kill(); self.p.wait(); self.start()
            if len(part) == 1: return b'0'
            return b''.join(self.send([x]) for x in part)
    def many(self, xs):
        todo = [x for x in dict.fromkeys(xs) if x not in self.cache]
        if self.budget is not None and self.used + len(todo) > self.budget:
            raise RuntimeError('budget')
        for i in range(0, len(todo), 64):
            part = todo[i:i + 64]; r = self.send(part)
            for x, c in zip(part, r):
                self.cache[x] = c == 49
                self.log.append(x)
        self.used += len(todo)
        return [self.cache[x] for x in xs]
    def __call__(self, x): return self.many([x])[0]
    def left(self): return 1 << 60 if self.budget is None else self.budget - self.used
    def close(self): self.p.stdin.close(); self.p.wait()

def _pos(r, n):
    if r.random() < .5: return r.randrange(n)
    return min(n - 1, int(2 ** (r.random() * n.bit_length())) - 1)

def mutate(b, others, r, kind=None):
    """One generic change. Fixed before any learner was written; the same for tests and rivals."""
    b = bytearray(b); n = len(b)
    k = r.randrange(12) if kind is None else kind
    if n < 4: k = 5
    if k in (0, 1): b[_pos(r, n)] = r.randrange(256)
    elif k == 2: b[_pos(r, n)] ^= 1 << r.randrange(8)
    elif k == 3: del b[r.randrange(1, n):]
    elif k == 4: del b[n - min(n - 1, 1 + r.randrange(16)):]
    elif k == 5: b += bytes(r.randrange(256) for _ in range(1 + r.randrange(64)))
    elif k == 6:
        p = _pos(r, n); del b[p:p + 1 + r.randrange(16)]
    elif k == 7:
        p = _pos(r, n); b[p:p] = bytes(r.randrange(256) for _ in range(1 + r.randrange(16)))
    elif k == 8:
        w = r.choice([1, 2, 4]); p = min(_pos(r, n), n - w); e = r.choice(['little', 'big'])
        v = (int.from_bytes(b[p:p + w], e) + r.choice([-16, -4, -2, -1, 1, 2, 4, 16])) % (1 << 8 * w)
        b[p:p + w] = v.to_bytes(w, e)
    elif k == 9:
        p = _pos(r, n); q = min(n, p + 1 + r.randrange(8)); b[p:q] = bytes([r.choice([0, 255])]) * (q - p)
    elif k == 10 and others:
        o = r.choice(others); p = _pos(r, n); b = b[:p] + bytearray(o[min(p, len(o)):])
    else:
        w = 1 + r.randrange(32); p = _pos(r, n); q = _pos(r, n); b[q:q + w] = b[p:p + w]
    if r.random() < .15: return mutate(bytes(b), others, r)
    return bytes(b)

def test_set(files, oracle, r, per=12):
    """(bytes, label, group) for every file and `per` changed copies."""
    xs, g = [], []
    for i, f in enumerate(files):
        for x in [f] + [mutate(f, files, r) for _ in range(per)]:
            xs.append(x); g.append(i)
    return xs, oracle.many(xs), g

def bal(y, p):
    P = sum(y); N = len(y) - P
    tp = sum(a and b for a, b in zip(y, p)); tn = sum((not a) and (not b) for a, b in zip(y, p))
    return (tp / max(P, 1) + tn / max(N, 1)) / 2, tp / max(P, 1), tn / max(N, 1)
