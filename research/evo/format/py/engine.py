"""Learns explicit rules of an unknown format from a few accepted files and accept/reject answers.

Supplied (generic, the same for every format): the kinds of rule below, and a list of common checksums.
Acquired per format: where, which bytes, which widths, which checksum over what, which records, what the parser enforces.
"""
import itertools, random, zlib
from collections import Counter, defaultdict
from common import mutate

HEAD, TAIL, PAY = 64, 8, 32

def u(b, p, w, e):
    return int.from_bytes(b[p:p + w], e) if 0 <= p and p + w <= len(b) else None

def crc16(poly, init):
    def f(d):
        c = init
        for x in d:
            c ^= x << 8
            for _ in range(8): c = ((c << 1) ^ poly if c & 0x8000 else c << 1) & 0xffff
        return c
    return f
SUMS = {('crc32', 4): lambda d: zlib.crc32(d), ('adler32', 4): lambda d: zlib.adler32(d), ('crc32c', 4): None,
        ('sum', 1): lambda d: sum(d) & 255, ('sum', 2): lambda d: sum(d) & 65535, ('sum', 4): lambda d: sum(d) & 0xffffffff,
        ('crc32low', 2): lambda d: zlib.crc32(d) & 65535, ('crc16ccitt', 2): crc16(0x1021, 0xffff), ('crc16x', 2): crc16(0x1021, 0)}
def _xor(d):
    c = 0
    for x in d: c ^= x
    return c
SUMS[('xor', 1)] = _xor
_T = []
for i in range(256):
    c = i
    for _ in range(8): c = (c >> 1) ^ (0x82f63b78 if c & 1 else 0)
    _T.append(c)
def crc32c(d):
    c = 0xffffffff
    for x in d: c = _T[(c ^ x) & 255] ^ (c >> 8)
    return c ^ 0xffffffff
SUMS[('crc32c', 4)] = crc32c

class Chain:
    """Records from offset s to the end: header of h bytes, a length field at lo, total = align(length + k)."""
    def __init__(self, s, lo, w, e, k, al): self.s, self.lo, self.w, self.e, self.k, self.al = s, lo, w, e, k, al; self.h = min(k, max(lo + w, k)); self.end = None
    def walk(self, b, stop=True):
        """[(start, total)], ok. Stops after a record of the closing type, if one is known."""
        p, out = self.s, []
        while p < len(b):
            v = u(b, p + self.lo, self.w, self.e)
            if v is None: return out, False
            t = v + self.k; t += -t % self.al
            if t <= 0 or len(out) > 4000: return out, False
            if p + t > len(b): out.append((p, t)); return out, False
            out.append((p, t)); p += t
            if stop and self.end is not None and self.type(b, out[-1][0]) == self.end: return out, True
        return out, self.end is None or not stop
    def type(self, b, p):
        return bytes(b[p:p + self.lo]) + bytes(b[p + self.lo + self.w:p + self.tyend])
    tyend = 0
    def __str__(self):
        return 'records from byte %d: %d-byte %s length at +%d, record size = length + %d%s' % (self.s, self.w, self.e, self.lo, self.k, '' if self.al == 1 else ', rounded up to %d' % self.al)

def find_chain(seeds):
    best = None
    for s in range(0, 65):
        for w, e in ((1, 'little'), (2, 'little'), (2, 'big'), (4, 'little'), (4, 'big'), (3, 'big')):
            for lo in range(0, 9):
                for al in (1, 2, 4):
                    for k in range(0, 21):
                        if k < lo + w and k != 0: 
                            # length may cover the header itself: k smaller than the header is allowed only down to 0
                            continue
                        c = Chain(s, lo, w, e, k, al); n = []
                        for b in seeds:
                            r, ok = c.walk(b)
                            if not ok or not r: n = None; break
                            n.append(len(r))
                        if not n or max(n) < 2: continue
                        size = sum(len(b) - s for b in seeds) / sum(n)
                        if size < 6: continue
                        types = [bytes(b[p:p + lo]) + bytes(b[p + lo + w:p + max(k, lo + w)]) for b in seeds for p, _ in c.walk(b)[0]]
                        # evidence: files that end exactly, long records; prefer few different header bytes
                        ev = sum(m * 1.0 for m in n) + sum(min(8, len(bin(int(size)))) for _ in seeds)
                        ev += 4 * (1 - len(set(types)) / len(types)) * len(types) ** .5 - .01 * s - .5 * (al - 1) - .1 * k + .3 * w
                        if best is None or ev > best[0]: best = (ev, c)
    return best and best[1]

def find_open_chain(seeds):
    """Records that run up to a closing record; what follows it is not records."""
    best = {}
    for s in range(0, 33):
        for w, e in ((1, 'little'), (2, 'little'), (2, 'big'), (4, 'little'), (4, 'big'), (3, 'big')):
            for lo in range(1, 9):
                for k in range(0, 21):
                    if k and k < lo: continue
                    c = Chain(s, lo, w, e, k, 1); c.tyend = lo + w; common = None; L = []
                    for b in seeds:
                        rs, ok = c.walk(b)
                        if not ok: rs = rs[:-1] if rs and rs[-1][0] + rs[-1][1] > len(b) else rs
                        ty = [c.type(b, p) for p, _ in rs]
                        once = {t for i, t in enumerate(ty) if i >= 2 and ty.count(t) == 1 and any(t)}
                        common = once if common is None else common & once
                        if not common: break
                        L.append((ty, rs))
                    if not common: continue
                    t = min(common, key=lambda t: max(ty.index(t) for ty, _ in L)); n = sum(ty.index(t) + 1 for ty, _ in L)
                    size = sum(z for ty, rs in L for _, z in rs[:ty.index(t) + 1]) / n
                    if size < 6: continue
                    ev = min(n, 3 * len(seeds)) + 3 * min(8, size ** .5) + 2 * w - .01 * s - .1 * k
                    kinds = {x for ty, _ in L for x in ty[:ty.index(t) + 1]}; ev += 4 * (1 - len(kinds) / n) * n ** .5
                    c.end = t; key = (s, lo, w, e)
                    if key not in best or ev > best[key][0]: best[key] = (ev, c)
    return [c for ev, c in sorted(best.values(), key=lambda z: -z[0])[:12]]

class Rule:
    """viol(b, view) -> True broken, False kept, None does not apply."""
    def __init__(self, text, viol, kind): self.text, self.viol, self.kind, self.n, self.bad = text, viol, kind, 0, 0

class Engine:
    def __init__(self, oracle, seeds, r, say=lambda *a: None):
        self.o, self.seeds, self.r, self.say = oracle, list(seeds), r, say
        self.rules, self.sums, self.chain, self.lens = [], [], None, []
        self.nochain = False; self.learn()
        if self.chain and not any(k.text.startswith('records from') for k in self.rules):
            self.say('the records do not hold; starting again without them')
            self.nochain, self.rules, self.sums, self.chain, self.lens = True, [], [], None, []; self.learn()

    # ---- views and repair
    def view(self, b): return self.chain.walk(b) if self.chain else ([], True)
    def fix(self, b, lens=True):
        """Recompute known lengths and checksums, so one change is asked about at a time."""
        b = bytearray(b)
        if lens:
            for p, w, e, m, c in self.lens:
                if len(b) >= p + w and len(b) >= c and (len(b) - c) % m == 0 and (len(b) - c) // m < 1 << 8 * w: b[p:p + w] = ((len(b) - c) // m).to_bytes(w, e)
        for f in self.sums: f.fix(b, self)
        return bytes(b)
    def ask(self, xs): return self.o.many(xs)

    def learn(self):
        S = self.seeds; self.find_lens(); self.chain = None if self.nochain else find_chain(S) or self.open_chain(); self.find_sums()
        if self.chain: self.learn_records()
        self.test_sums(); self.test_lens(); self.probe_bytes(); self.test_ends(); self.prune()

    def open_chain(self):
        """A guess stands if wrong lengths are refused and, in some record, added bytes with a corrected length are accepted."""
        found = []
        for c in find_open_chain(self.seeds):
            bad, grown, kind = [], [], []
            for b in self.seeds:
                for p, t in c.walk(b)[0]:
                    v = u(b, p + c.lo, c.w, c.e)
                    for d in (-1, 1, 5):
                        if 0 <= v + d < 1 << 8 * c.w:
                            x = bytearray(b); x[p + c.lo:p + c.lo + c.w] = (v + d).to_bytes(c.w, c.e); bad.append(bytes(x))
                            if d > 1: kind.append(c.type(b, p)); grown.append(bytes(x[:p + t]) + bytes(d) + bytes(x[p + t:]))
            if len(bad) > 150: bad = self.r.sample(bad, 150)
            if len(grown) > 80: grown, kind = zip(*self.r.sample(list(zip(grown, kind)), 80))
            a, g = self.ask(bad), self.ask(grown)
            if sum(a) <= .3 * len(a) and any(kind.count(t) >= 3 and sum(k for k, y in zip(g, kind) if y == t) >= .8 * kind.count(t) for t in set(kind)): found.append((sum(g) / len(g) - sum(a) / len(a), -len(found), c)); continue
            self.say('records up to a closing one: not confirmed', c, c.end, sum(a), len(a), sum(g), len(g))
        return max(found)[2] if found else None

    # ---- whole-file length fields
    def find_lens(self):
        S = self.seeds; got = []
        if len({len(b) for b in S}) < 2: return
        for p in range(0, HEAD):
            for w, e in ((4, 'little'), (4, 'big'), (2, 'little'), (2, 'big'), (8, 'little'), (8, 'big'), (3, 'little'), (3, 'big')):
                for m in (1, 2, 4):
                    vs = [u(b, p, w, e) for b in S]
                    if None in vs or len(set(vs)) < 2: continue
                    cs = {len(b) - m * v for b, v in zip(S, vs)}
                    if len(cs) == 1 and -16 <= min(cs) <= 256 and not any(a[0] <= p + w - 1 and p <= a[0] + a[1] - 1 for a in got): got.append((p, w, e, m, cs.pop()))
        self.lens = got
    def test_lens(self):
        keep = []
        for p, w, e, m, c in self.lens:
            xs = []
            for b in self.seeds:
                v = u(b, p, w, e)
                for d in (-7, -1, 1, 3, 40):
                    if 0 <= v + d < 1 << 8 * w: x = bytearray(b); x[p:p + w] = (v + d).to_bytes(w, e); xs.append(self.fix(x, lens=False))
            a = self.ask(xs); share = sum(a) / len(a)
            if share <= .3:
                keep.append((p, w, e, m, c))
                self.rules.append(Rule('%d-byte %s number at byte %d = (file size - %d)%s' % (w, e, p, c, '' if m == 1 else ' / %d' % m),
                    lambda b, V, p=p, w=w, e=e, m=m, c=c: (u(b, p, w, e) is None) or u(b, p, w, e) * m != len(b) - c, 'length'))
            elif share < .9:  # only one direction is enforced?
                up = [i for i, x in enumerate(xs) if u(x, p, w, e) * m > len(x) - c]
                if up and sum(a[i] for i in up) / len(up) <= .3:
                    self.rules.append(Rule('%d-byte %s number at byte %d <= (file size - %d)%s' % (w, e, p, c, '' if m == 1 else ' / %d' % m),
                        lambda b, V, p=p, w=w, e=e, m=m, c=c: (u(b, p, w, e) is None) or u(b, p, w, e) * m > len(b) - c, 'length'))
                    keep.append((p, w, e, m, c))
            else: self.say('length field at', p, 'is not checked')
        self.lens = keep

    # ---- checksums
    def find_sums(self):
        S = self.seeds; self.sums = []
        if self.chain:
            c = self.chain
            recs = [(b, p, t) for b in S for p, t in c.walk(b)[0]]
            for (name, w), f in SUMS.items():
                for e in ('big', 'little'):
                    if w == 1 and e == 'big': continue
                    for a in range(0, 13):
                        if all(t - w >= a and f(b[p + a:p + t - w]) == u(b, p + t - w, w, e) for b, p, t in recs) and len({b[p + a:p + t - w] for b, p, t in recs}) >= 3:
                            self.sums.append(RecSum(name, w, e, a, f)); return
        for (name, w), f in SUMS.items():
            for e in ('big', 'little'):
                for a in range(0, 33):
                    for tail in (0, 4, 8):
                        if all(len(b) - w - tail > a and f(b[a:len(b) - w - tail]) == u(b, len(b) - w - tail, w, e) for b in S) and len({b[a:len(b) - w - tail] for b in S}) >= 3:
                            self.sums.append(FileSum(name, w, e, a, None, tail, f)); return
                # over a fixed header
                for q in range(1, HEAD):
                    for a in range(0, min(q, 17)):
                        vs = [u(b, q, w, e) for b in S]
                        if w >= 2 and None not in vs and len(set(vs)) >= 3 and all(f(b[a:q]) == v for b, v in zip(S, vs)):
                            self.sums.append(FileSum(name, w, e, a, q, 0, f)); return
    def test_sums(self):
        keep = []
        for f in self.sums:
            xs = []
            for b in self.seeds:
                for _ in range(4):
                    x = bytearray(b); p = f.where(b, self, self.r)
                    if p is None: continue
                    x[p] ^= 1 << self.r.randrange(8); xs.append(bytes(x))
            a = self.ask(xs)
            if xs and sum(a) / len(a) <= .3: keep.append(f); self.rules.append(Rule(str(f), f.viol, 'checksum'))
            else: self.say('checksum', f, 'is not checked')
        self.sums = keep

    # ---- records
    def learn_records(self):
        c, S, r = self.chain, self.seeds, self.r
        # which header bytes are the type: those besides the length that repeat between records
        recs = [(b, p, t) for b in S for p, t in c.walk(b)[0]]
        width = 0
        for q in range(c.lo + c.w, c.k + 1):
            ty = [bytes(b[p:p + c.lo]) + bytes(b[p + c.lo + c.w:p + q]) for b, p, t in recs]
            if q > c.lo + c.w and len(set(ty)) > max(2, .6 * len(ty)): break
            width = q
        c.tyend = width or c.lo + c.w
        if self.sums and isinstance(self.sums[0], RecSum): c.tyend = min(c.tyend, max(c.lo + c.w, c.k - self.sums[0].w))
        T = lambda b, p: c.type(b, p)
        lasts = {T(b, c.walk(b)[0][-1][0]) for b in S}
        # does the chain have to be whole?
        cut = []
        for b in S:
            rs, _ = c.walk(b); p, t = rs[-1]
            for n in (1, max(1, t // 2)): cut.append(b[:p + t - n])
        if sum(self.ask(cut)) <= .3 * len(cut):
            self.rules.append(Rule(str(c) + '; the last record must be whole', lambda b, V: not V[1], 'records'))
        else:
            self.say('the end of the last record is not checked'); self.loose = True
            self.rules.append(Rule(str(c) + '; lengths may not lead past the end by a whole record', lambda b, V: not V[0], 'records'))
        if len(lasts) == 1 and c.end is None:
            e = next(iter(lasts))
            xs = [b + bytes(r.randrange(256) for _ in range(n)) for b in S for n in (1, 5, 30)]
            inner = all(T(b, p) != e for b in S for p, _ in c.walk(b)[0][:-1])
            if inner and sum(self.ask(xs)) >= .7 * len(xs): c.end = e; self.say('closing record', e, 'whatever follows is ignored')
        # leave out, change type, move
        by = defaultdict(list)
        for b in S:
            rs, _ = c.walk(b)
            for i, (p, t) in enumerate(rs): by[T(b, p)].append((b, i, rs))
        self.types = by
        for ty, L in by.items():
            if len({id(b) for b, _, _ in L}) < 2: continue
            xs = []
            for b, i, rs in L[:12]:
                p, t = rs[i]
                if sum(T(b, q) == ty for q, _ in rs) == 1: xs.append(self.fix(b[:p] + b[p + t:]))
            if len(xs) >= 2 and not any(self.ask(xs)):
                self.rules.append(Rule('a record of type %r must be there' % ty, lambda b, V, ty=ty: not any(T(b, p) == ty for p, _ in V[0]), 'records'))
        firsts = {T(b, c.walk(b)[0][0][0]) for b in S}
        if len(firsts) == 1 and any(len(c.walk(b)[0]) > 1 for b in S):
            f = next(iter(firsts)); xs = []
            for b in S:
                rs, _ = c.walk(b)
                if len(rs) > 1: (p, t), (q, z) = rs[0], rs[1]; xs.append(self.fix(b[:p] + b[q:q + z] + b[p:p + t] + b[q + z:]))
            if xs and not any(self.ask(xs)):
                self.rules.append(Rule('the first record must be of type %r' % f, lambda b, V, f=f: bool(V[0]) and T(b, V[0][0][0]) != f, 'records'))
        # unknown types
        if any(by):
            xs = []
            for b in S:
                rs, _ = c.walk(b)
                for i in range(len(rs)):
                    p, t = rs[i]; hd = bytearray(b[p:p + t])
                    for q in list(range(0, c.lo)) + list(range(c.lo + c.w, c.tyend)): hd[q] = r.randrange(256)
                    xs.append(self.fix(b[:p] + bytes(hd) + b[p:]))
            xs = r.sample(xs, min(len(xs), 40))
            if xs and sum(self.ask(xs)) <= .1 * len(xs):
                known = set(by)
                self.rules.append(Rule('only these record types: %s' % sorted(known), lambda b, V: any(T(b, p) not in known for p, _ in V[0]), 'records'))
            else: self.say('unknown record types are let through')
        # a second copy of a record
        for ty, L in by.items():
            xs = []
            for b, i, rs in L[:8]:
                if sum(T(b, q) == ty for q, _ in rs) == 1: p, t = rs[i]; xs.append(self.fix(b[:p + t] + b[p:]))
            if len(xs) >= 3 and ty != c.end and not any(self.ask(xs)):
                self.rules.append(Rule('only one record of type %r' % ty, lambda b, V, ty=ty: sum(T(b, p) == ty for p, _ in V[0]) > 1, 'records'))
        # payload sizes
        for ty, L in by.items():
            sizes = {rs[i][1] for b, i, rs in L}
            if len(sizes) == 1 and len(L) >= 3:
                xs = []
                for b, i, rs in L[:6]:
                    p, t = rs[i]; v = u(b, p + c.lo, c.w, c.e)
                    for d in (4, -4, 12):
                        at = p + t - (self.sums[0].w if self.sums and isinstance(self.sums[0], RecSum) else 0)
                        if v + d < 0: continue
                        x = bytearray(b[:at] + bytes(d) + b[at:]) if d > 0 else bytearray(b[:at + d] + b[at:])
                        x[p + c.lo:p + c.lo + c.w] = (v + d).to_bytes(c.w, c.e); xs.append(self.fix(x))
                if xs and not any(self.ask(xs)):
                    z = next(iter(sizes))
                    self.rules.append(Rule('records of type %r are always %d bytes' % (ty, z), lambda b, V, ty=ty, z=z: any(T(b, p) == ty and t != z for p, t in V[0]), 'records'))

    # ---- bytes at an address
    def places(self, b):
        """address -> positions, for a file"""
        out = {}
        first = min(HEAD, len(b)) if not self.chain else min(self.chain.s, len(b))
        for p in range(first): out[('start', p)] = [p]
        if self.chain:
            c = self.chain
            for p, t in self.view(b)[0]:
                ty = c.type(b, p)
                for q in range(c.tyend, min(t, c.tyend + PAY)):
                    if p + q < len(b): out.setdefault((ty, q), []).append(p + q)
        else:
            for q in range(1, min(TAIL, len(b) - first) + 1): out[('end', q)] = [len(b) - q]
        return out
    def probe_bytes(self):
        S, r = self.seeds, self.r
        skip = set()
        for p, w, e, m, c in self.lens: skip |= {('start', q) for q in range(p, p + w)}
        for f in self.sums:
            if isinstance(f, FileSum) and f.q is not None: skip |= {('start', q) for q in range(f.q, f.q + f.w)}
            elif isinstance(f, FileSum): skip |= {('end', q) for q in range(f.tail + 1, f.tail + f.w + 1)}
        P = [self.places(b) for b in S]; addr = Counter(a for q in P for a in q)
        self.bytes = {}
        for a, n in addr.items():
            if a in skip or n < min(3, len(S)): continue
            H = [(b, q[a][0]) for b, q in zip(S, P) if a in q]
            if self.chain and isinstance(a[0], bytes) and self.sums and isinstance(self.sums[0], RecSum) and any(self.sums[0].covers_field(b, x, self) for b, x in H): continue
            seen = sorted({b[p] for b, p in H})
            def put(b, p, v): x = bytearray(b); x[p] = v; return self.fix(x)
            tries = [(b, p, v) for b, p in H for v in {r.randrange(256), r.randrange(256), b[p] ^ 1, (b[p] + 1) % 256, 0, 255} - {b[p]}]
            ok = self.ask([put(*t) for t in tries]); share = sum(ok) / len(ok)
            if share > .5: continue
            # what does each file allow here? The first file is asked about every value, the others about what the first or their own tries allow
            b0, p0 = H[0]; own = {}
            if self.o.left() < 256 + 3500: self.say('questions used up at', a); break
            own[0] = {v for v, k in zip(range(256), self.ask([put(b0, p0, v) for v in range(256)])) if k}
            pool = own[0] | set(seen) | {v for (b, p, v), k in zip(tries, ok) if k}
            for i, (b, p) in enumerate(H[1:], 1): own[i] = {v for v, k in zip(sorted(pool), self.ask([put(b, p, v) for v in sorted(pool)])) if k}
            allowed = pool; same = sum(A == pool for A in own.values()) / len(own)
            if len(pool) > 1 and same < .6: self.say(a, 'depends on something else in the file'); continue
            if len(allowed) > 200: continue
            self.bytes[a] = frozenset(allowed)
        # put neighbouring addresses in one rule
        for a, A in self.bytes.items():
            where = 'byte %d' % a[1] if a[0] == 'start' else 'byte %d from the end' % a[1] if a[0] == 'end' else 'byte +%d of records %r' % (a[1], a[0])
            self.rules.append(Rule('%s is %s' % (where, show(A)), self.byte_rule(a, A), 'byte'))
    def byte_rule(self, a, A):
        if a[0] == 'start': return lambda b, V: len(b) <= a[1] or b[a[1]] not in A
        if a[0] == 'end': return lambda b, V: len(b) < a[1] or b[-a[1]] not in A
        c = self.chain
        return lambda b, V: any(c.type(b, p) == a[0] and (p + a[1] >= len(b) or b[p + a[1]] not in A) for p, t in V[0] if a[1] < t)

    # ---- is anything after or before the end allowed
    def test_ends(self):
        if self.chain: return
        S, r = self.seeds, self.r
        if not any(k.kind == 'length' and ' = ' in k.text for k in self.rules):
            lo = []
            for b in S:
                a, z = 0, len(b)
                while z - a > 1:
                    m = (a + z) // 2
                    if self.ask([self.fix(b[:m])])[0]: z = m
                    else: a = m
                lo.append(z)
            if len(set(lo)) == 1:
                m = lo[0]; self.rules.append(Rule('at least %d bytes' % m, lambda b, V: len(b) < m, 'length'))
            elif all(z >= len(b) - 0 for z, b in zip(lo, S)): self.say('no byte can be cut from the end')
            else: self.say('shortest accepted lengths', lo)
            if len(set(lo)) > 1: self.size_formula(lo)

    def size_formula(self, lo):
        """shortest length = c + number, or c + rows * (row rounded up); numbers are read from the header"""
        S = self.seeds; F = {}
        for p in range(0, HEAD - 1):
            for e in ('little', 'big'):
                v = tuple(u(b, p, 2, e) for b in S)
                if None not in v and max(v) > 0: F.setdefault(v, (p, 2, e))
            v = tuple(u(b, p, 1, 'big') for b in S)
            if None not in v and max(v) > 0: F.setdefault(v, (p, 1, 'big'))
        def put(text, need): self.rules.append(Rule('file size is at least ' + text, need, 'length'))
        name = lambda f: 'the %d-byte %s number at byte %d' % (f[1], f[2], f[0])
        for v, f in F.items():
            for m in (1, 2, 4, 8, 16, 512):
                cs = {l - m * x for l, x in zip(lo, v)}
                if len(cs) == 1 and len(set(v)) > 1 and 0 <= min(cs) <= 1024:
                    c = cs.pop(); return put('%d + %d * %s' % (c, m, name(f)), lambda b, V: (u(b, *f) is None) or len(b) < c + m * u(b, *f))
        const = [(None, tuple([k] * len(S))) for k in (8, 16, 24, 32, 64)]
        for v3, bits in const + [(f, v) for v, f in F.items() if set(v) <= {1, 2, 4, 8, 16, 24, 32, 48, 64}]:
            v3, bits = (bits, v3) if v3 is None else (bits, v3)
            for al in (1, 2, 4):
                for v1, f1 in F.items():
                    if len(set(v1)) < 2: continue
                    row = [-(-(x * k + 7) // 8 // al) * al if False else ((x * k + 7) // 8 + al - 1) // al * al for x, k in zip(v1, v3)]
                    if any(r == 0 for r in row): continue
                    for v2, f2 in F.items():
                        if len(set(v2)) < 2: continue
                        d = {l - r * y for l, r, y in zip(lo, row, v2)}
                        if len(d) == 1 and 0 <= min(d) <= 2048: base = (None, d.pop())
                        elif len(d) <= 4 and min(d) > 0:
                            t = tuple(l - r * y for l, r, y in zip(lo, row, v2)); base = (F.get(t), 0)
                            if base[0] is None: continue
                        else: continue
                        fb, c = base; f3 = bits
                        def viol(b, V, f1=f1, f2=f2, f3=f3, fb=fb, c=c, al=al, k0=v3[0]):
                            x, y = u(b, *f1), u(b, *f2); k = u(b, *f3) if f3 else k0; o = u(b, *fb) if fb else c
                            return None in (x, y, k, o) or len(b) < o + ((x * k + 7) // 8 + al - 1) // al * al * y
                        return put('%s + %s rows of %s items of %s bits, rows rounded up to %d bytes' % (name(fb) if fb else c, name(f2), name(f1), name(f3) if f3 else v3[0], al), viol)

    # ---- drop rules that the parser contradicts
    def prune(self):
        S, r = self.seeds, self.r
        for it in range(2):
            n = min(3000, self.o.left()); xs = [mutate(r.choice(S), S, r) for _ in range(n // 2)]
            xs += [self.fix(x) for x in xs]; xs = list(dict.fromkeys(xs)); y = self.ask(xs)
            for k in self.rules: k.n = k.bad = 0
            for x, ok in zip(xs, y):
                V = self.view(x)
                for k in self.rules:
                    if k.viol(x, V): k.n += 1; k.bad += ok
            base = sum(y) / len(y)  # a rule must be broken clearly less often in accepted files than in files at large
            out = [k for k in self.rules if k.n and k.bad / k.n > min(.4, .7 * base)]
            for k in out: self.say('dropped, contradicted %d of %d times: %s' % (k.bad, k.n, k.text))
            self.rules = [k for k in self.rules if k not in out]
            if not out: break
    def predict(self, b):
        V = self.view(b)
        return not any(k.viol(b, V) for k in self.rules)
    def why(self, b):
        V = self.view(b); return [k.text for k in self.rules if k.viol(b, V)]

def show(A):
    A = sorted(A)
    if len(A) == 1: return '0x%02x' % A[0] + (' (%r)' % chr(A[0]) if 32 < A[0] < 127 else '')
    out = []; i = 0
    while i < len(A):
        j = i
        while j + 1 < len(A) and A[j + 1] == A[j] + 1: j += 1
        out.append('%d' % A[i] if i == j else '%d-%d' % (A[i], A[j])); i = j + 1
    return 'one of ' + ','.join(out)

class RecSum:
    def __init__(self, name, w, e, a, f): self.name, self.w, self.e, self.a, self.f = name, w, e, a, f
    def __str__(self): return 'each record ends with its %s (%d bytes, %s) over the record from +%d' % (self.name, self.w, self.e, self.a)
    def fix(self, b, E):
        rs, ok = E.view(b)
        for p, t in rs:
            if p + t <= len(b) and t - self.w >= self.a: b[p + t - self.w:p + t] = self.f(bytes(b[p + self.a:p + t - self.w])).to_bytes(self.w, self.e)
    def viol(self, b, V): return any(p + t > len(b) or t - self.w < self.a or self.f(b[p + self.a:p + t - self.w]) != u(b, p + t - self.w, self.w, self.e) for p, t in V[0])
    def where(self, b, E, r):
        p, t = r.choice(E.view(b)[0]); return r.randrange(p + t - self.w, p + t)
    def covers_field(self, b, x, E): return any(p + t - self.w <= x < p + t for p, t in E.view(b)[0])
class FileSum:
    def __init__(self, name, w, e, a, q, tail, f): self.name, self.w, self.e, self.a, self.q, self.tail, self.f = name, w, e, a, q, tail, f
    def at(self, b): return self.q if self.q is not None else len(b) - self.w - self.tail
    def __str__(self): return '%s (%d bytes, %s) of the bytes from %d stands %s' % (self.name, self.w, self.e, self.a, 'at byte %d' % self.q if self.q is not None else '%d bytes before the end' % (self.w + self.tail))
    def fix(self, b, E):
        q = self.at(b)
        if q > self.a and q + self.w <= len(b): b[q:q + self.w] = self.f(bytes(b[self.a:q])).to_bytes(self.w, self.e)
    def viol(self, b, V):
        q = self.at(b); return q < self.a or q + self.w > len(b) or self.f(b[self.a:q]) != u(b, q, self.w, self.e)
    def where(self, b, E, r): return r.randrange(self.at(b), self.at(b) + self.w)
