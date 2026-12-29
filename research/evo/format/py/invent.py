"""Invented formats for development: drawn at random, so that nobody has seen them. Each has a maker and a strict reader."""
import random, sys, time
from common import *
from engine2 import Engine2, Fold
from collections import Counter
class Here(Oracle):
    def __init__(self, f, budget=None): self.f, self.name, self.budget, self.used, self.cache, self.log = f, 'here', budget, 0, {}, []
    def send(self, part): return bytes(49 if self.f(x) else 48 for x in part)
    def close(self): pass
def num(r): return r.choice([Fold(256, 0, 255, o, 'count', w) for w in (2, 3, 4) for o in ('little', 'big')] + [Fold(128, 0, 127, o, 'high', 0) for o in ('little', 'big')] + [Fold(b, 48, 255, 'big', 'digit', 0) for b in (8, 10)] * 2)
def put(f, v, w=0):
    if f.stop == 'digit': return f.write(b'0' * max(w, 1) + b' ', 0, v)
    return f.write(bytes(f.w or 1), 0, v)
rb = lambda r, n: bytes(r.randrange(256) for _ in range(n))
def records(seed):
    """magic, records (type, length, body); one type holds counted entries with their own lengths"""
    d = random.Random(seed); magic = rb(d, d.randint(2, 6)); f, g = num(d), num(d); types = [bytes([x]) * d.choice([1, 1]) for x in d.sample(range(1, 128), 4)]; tl = d.random() < .5; must = types[0]
    def rec(t, x): return t + put(f, len(x)) + x if not f.stop == 'digit' else t + put(f, len(x), 3) + x
    def make(r):
        out = magic
        body = lambda: bytes([r.randrange(256)]) + rb(r, r.randint(3, 60))
        def tab(): L = [rb(r, r.randint(3, 25)) for _ in range(r.randint(2, 6))]; return bytes([len(L)]) + b''.join(put(g, len(x), 2) + x for x in L)
        out += rec(must, tab())
        for _ in range(r.randint(1, 5)): t = r.choice(types[1:]); out += rec(t, body())
        return out
    def ok(b):
        if b[:len(magic)] != magic: return False
        p = len(magic); first = True
        while p < len(b):
            t = b[p:p + 1]
            if t not in types or first != (t == must): return False
            z = f.read(b, p + 1)
            if z is None or z[1] + z[0] > len(b): return False
            x = b[z[1]:z[1] + z[0]]; p = z[1] + z[0]; first = False
            if t == must:
                if not x: return False
                q = 1; n = 0
                while q < len(x):
                    y = g.read(x, q)
                    if y is None or y[1] + y[0] > len(x): return False
                    q = y[1] + y[0]; n += 1
                if n != x[0]: return False
        return not first
    return make, ok
def tables(seed):
    """magic, three counts, tables of fixed-size rows, tail"""
    d = random.Random(seed); magic = rb(d, d.randint(2, 6)); f = [Fold(256, 0, 255, d.choice(['little', 'big']), 'count', d.choice([1, 2])) for _ in range(3)]; w = [d.randint(1, 12) for _ in range(3)]; gap = d.randint(0, 5)
    head = lambda ns: magic + b''.join(put(g, n) for g, n in zip(f, ns)) + bytes(gap)
    def make(r): ns = [r.randint(1, 30) for _ in f]; return head(ns) + rb(r, sum(n * x for n, x in zip(ns, w)))
    def ok(b):
        if b[:len(magic)] != magic: return False
        p = len(magic); ns = []
        for g in f:
            z = g.read(b, p)
            if z is None: return False
            ns.append(z[0]); p = z[1]
        return b[p:p + gap] == bytes(gap) and len(b) >= p + gap + sum(n * x for n, x in zip(ns, w))
    return make, ok
def farblocks(seed): return blocks(seed, True)
def blocks(seed, far=False):
    """blocks with a head of fixed size: length as text, a sum over the head as text, body rounded up"""
    d = random.Random(seed); H = d.choice([32, 64, 128]); al = d.choice([16, 32, H]); al = min(al, H); b1 = d.choice([8, 10]); at = d.randint(2, 8); sm = at + 10 + d.randint(0, 6); f = Fold(b1, 48, 255, 'big', 'digit', 0); mark = rb(d, 2)
    if far: H, al = d.choice([256, 512]), d.choice([64, 256, 512]); al = min(al, H); at = d.randint(30, 150); sm = at + 10 + d.randint(0, 30)
    def head(r, n):
        h = bytearray(H); h[:2] = mark; h[at:at + 7] = put(f, n, 7)[:7]; h[sm + 8:sm + 12] = rb(r, 4); s = sum(h) + 7; h[sm:sm + 6] = put(f, s, 6)[:6]; return bytes(h)
    def make(r):
        o = b''
        for _ in range(r.randint(1, 4)): n = r.randint(1, 150); o += head(r, n) + rb(r, n) + bytes(-n % al)
        return o
    def ok(b):
        p = 0; n = 0
        while p < len(b):
            h = b[p:p + H]
            if len(h) < H or h[:2] != mark: return False
            z, s = f.read(h, at), f.read(h, sm)
            if not z or not s or s[0] != sum(h) - sum(h[sm:s[1]]) + 7 or z[1] - at != 7: return False
            p += H + z[0] + (-z[0] % al); n += 1
            if p > len(b): return False
        return n > 0
    return make, ok
if __name__ == '__main__':
    kind, seed = sys.argv[1], int(sys.argv[2]); make, ok = globals()[kind](seed); t = random.Random('t%d' % seed); files = [make(t) for _ in range(40)]; assert all(map(ok, files))
    T, y, g = test_set(files, Here(ok), t); r = random.Random('s%d' % seed); S = [make(r) for _ in range(5)]; o = Here(ok, 20000); t0 = time.time(); v = '-v' in sys.argv
    e = Engine2(o, S, r, print if v else lambda *a: None); p = [e.predict(x) for x in T]
    if v:
        for k in e.rules: print('   ', k.text[:900])
        print(Counter(tuple(k[:70] for k in e.why(x)[:1]) for x, a, q in zip(T, y, p) if a and not q).most_common(5))
    print(kind, seed, '%.3f (%.2f %.2f)' % bal(y, p), 'accepted %.2f' % (sum(y) / len(y)), 'questions', o.used, '%.0fs' % (time.time() - t0))
