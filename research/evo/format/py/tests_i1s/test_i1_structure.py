"""Synthetic tests for i1_structure (no bench formats, no oracle binary). Spans are written the way M1's trace emits
them (opaque loop site ids, iter, confirmed); the synthetic oracles are small Python parsers."""
import os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import i1_structure as S

# --- format A: records "RC" + 2 pad + size as 7 octal digits and NUL at 4..12, 20 pad; body padded to 16; 32 zero end
def a_make(r):
    out, spans, i = b'', [], 0
    for i in range(r.randint(2, 5)):
        body = bytes(r.randrange(256) for _ in range(r.randint(0, 40)))
        p = len(out)
        hdr = b'RC\x00\x00' + b'%07o\x00' % len(body) + bytes(20)
        out += hdr + body + bytes(-len(body) % 16)
        spans += [dict(start=p, end=p + 2, kind='const', loop='sA', iter=i),
                  dict(start=p + 4, end=p + 12, kind='text_number', base=8, use='skip', loop='sB', iter=i)]
    p = len(out); out += bytes(32)
    spans.append(dict(start=p, end=p + 2, kind='const', loop='sA', iter=i + 1))
    return out, spans
def a_ok(b):
    p = 0
    while True:
        if p + 32 > len(b): return False
        if b[p:p + 32] == bytes(32): return p + 32 == len(b)
        if b[p:p + 2] != b'RC': return False
        try: n = int(b[p + 4:p + 11], 8)
        except ValueError: return False
        if b[p + 11] != 0: return False
        p += 32 + n + (-n % 16)

# --- format B: "TLVF" + u16le count, records tag u8, len u8, value
def b_make(r):
    k = r.randint(2, 6); out = b'TLVF' + k.to_bytes(2, 'little'); spans = [dict(start=0, end=4, kind='const'),
                                                                        dict(start=4, end=6, kind='uint', endian='le', use='count')]
    for i in range(k):
        v = bytes(r.randrange(256) for _ in range(r.randint(0, 9))); p = len(out)
        out += bytes([r.choice([1, 2, 3]), len(v)]) + v
        spans += [dict(start=p, end=p + 1, kind='tag', loop='sT', iter=i), dict(start=p + 1, end=p + 2, kind='uint', use='length', loop='sL', iter=i)]
    return out, spans
def b_ok(b):
    if b[:4] != b'TLVF' or len(b) < 6: return False
    k = int.from_bytes(b[4:6], 'little'); p = 6
    for _ in range(k):
        if p + 2 > len(b) or b[p] not in (1, 2, 3): return False
        p += 2 + b[p + 1]
    return p == len(b)

# --- format C: "NEST" + chunks to the end: u16le body length, "CK", body = items (u8 len + bytes) filling it
def c_make(r):
    out, spans, ci, ii = b'NEST', [dict(start=0, end=4, kind='const')], 0, 0
    for ci in range(r.randint(2, 4)):
        body, items = b'', []
        for _ in range(r.randint(1, 4)):
            v = bytes(r.randrange(256) for _ in range(r.randint(0, 6))); items.append(len(body)); body += bytes([len(v)]) + v
        p = len(out); out += len(body).to_bytes(2, 'little') + b'CK' + body
        spans += [dict(start=p, end=p + 2, kind='uint', endian='le', use='length', loop='sP', iter=ci),
                  dict(start=p + 2, end=p + 4, kind='const', loop='sQ', iter=ci)]
        for o in items: spans.append(dict(start=p + 4 + o, end=p + 5 + o, kind='uint', use='length', loop='sI', iter=ii)); ii += 1
    return out, spans
def c_ok(b):
    if b[:4] != b'NEST': return False
    p = 4
    while p < len(b):
        if p + 4 > len(b) or b[p + 2:p + 4] != b'CK': return False
        n = int.from_bytes(b[p:p + 2], 'little'); e = p + 4 + n; q = p + 4
        if e > len(b): return False
        while q < e: q += 1 + b[q]
        if q != e: return False
        p = e
    return True

# --- format D (depth 2): "DD" + outer chunks (u16le len) to the end; each holds middle chunks (u8 len) filling it;
# each middle chunk holds items (u8 len + bytes) filling it
def d_make(r):
    out, spans, it = b'DD', [], {'o': 0, 'm': 0, 'i': 0}
    for _ in range(r.randint(2, 3)):
        ob = b''; ospans = []
        for _ in range(r.randint(1, 3)):
            mb = b''; mspans = []
            for _ in range(r.randint(1, 3)):
                v = bytes(r.randrange(256) for _ in range(r.randint(0, 5))); mspans.append(len(mb)); mb += bytes([len(v)]) + v
            ospans.append((len(ob), mspans)); ob += bytes([len(mb)]) + mb
        p = len(out); out += len(ob).to_bytes(2, 'little') + ob
        spans.append(dict(start=p, end=p + 2, kind='uint', endian='le', use='length', loop='sO', iter=it['o'])); it['o'] += 1
        for mo, ms in ospans:
            spans.append(dict(start=p + 2 + mo, end=p + 3 + mo, kind='uint', use='length', loop='sM', iter=it['m'])); it['m'] += 1
            for io in ms:
                spans.append(dict(start=p + 3 + mo + io, end=p + 4 + mo + io, kind='uint', use='length', loop='sI', iter=it['i'])); it['i'] += 1
    return out, spans
def _fill(b, p, e, inner):
    while p < e:
        n = b[p]
        if p + 1 + n > e or (inner and not inner(b, p + 1, p + 1 + n)): return False
        p += 1 + n
    return p == e
def d_ok(b):
    if b[:2] != b'DD': return False
    p = 2
    while p < len(b):
        if p + 2 > len(b): return False
        e = p + 2 + int.from_bytes(b[p:p + 2], 'little')
        if e > len(b) or not _fill(b, p + 2, e, lambda bb, a, z: _fill(bb, a, z, None)): return False
        p = e
    return True

def fitted(make, ok, seed, budget=200):
    r = random.Random(seed); seeds = {'s%d' % i: make(r) for i in range(5)}
    asked = []
    def ask(x): asked.append(x); return ok(x)
    return S.fit(seeds, ask, budget), asked, r

class T(unittest.TestCase):
    def test_a_terminator_and_skip(self):
        g, asked, r = fitted(a_make, a_ok, 1)
        conf = [x for x in g['rules'] if x['confirmed']]
        self.assertTrue(conf, g)
        self.assertTrue(any(x['driver']['type'] == 'terminator' for x in conf))
        self.assertTrue(any(x['stride']['type'] == 'field' and x['stride']['round'] == 16 for x in conf))
        for _ in range(30):
            b, _ = a_make(r); self.assertIsNot(S.check(g, b), False)
        self.assertLessEqual(len(asked), 200)
    def test_a_rejects_bad_stride(self):
        g, _, r = fitted(a_make, a_ok, 2)
        b, _ = a_make(r); n = int(b[4:11], 8); q = 32 + n + (-n % 16)
        bad = b[:q] + b'XX' + b[q + 2:]  # the second record, found only by following the first one's size
        self.assertFalse(a_ok(bad)); self.assertIs(S.check(g, bad), False)
    def test_b_count(self):
        g, _, r = fitted(b_make, b_ok, 3)
        conf = [x for x in g['rules'] if x['confirmed']]
        self.assertTrue(any(x['driver']['type'] == 'count' for x in conf), g)
        for _ in range(30):
            b, _ = b_make(r); self.assertIsNot(S.check(g, b), False)
        b, _ = b_make(r); bad = b[:4] + (int.from_bytes(b[4:6], 'little') + 1).to_bytes(2, 'little') + b[6:]
        self.assertIs(S.check(g, bad), False)
    def test_no_false_reject_on_accepted_mutants(self):
        """Every mutant the synthetic parser accepts must not get False (the layer may only reject what it confirmed)."""
        for make, ok, seed in ((a_make, a_ok, 4), (b_make, b_ok, 5), (c_make, c_ok, 8), (d_make, d_ok, 10)):
            g, _, r = fitted(make, ok, seed)
            fa = 0
            for _ in range(300):
                b, _ = make(r); b = bytearray(b)
                for _ in range(r.randint(1, 3)):
                    op = r.randrange(3); p = r.randrange(len(b))
                    if op == 0: b[p] = r.randrange(256)
                    elif op == 1: del b[p:p + r.randint(1, 8)]
                    else: b[p:p] = bytes(r.randrange(256) for _ in range(r.randint(1, 8)))
                if ok(bytes(b)) and S.check(g, bytes(b)) is False: fa += 1
            self.assertEqual(fa, 0)
    def test_c_nesting(self):
        g, _, r = fitted(c_make, c_ok, 7)
        kids = [x for x in g['rules'] if x['confirmed'] and x['parent'] is not None]
        self.assertTrue(kids, g)
        for _ in range(30):
            b, _ = c_make(r); self.assertIsNot(S.check(g, b), False)
        b, _ = c_make(r); n = b[8]; bad = b[:8] + bytes([n + 1]) + b[9:]
        self.assertFalse(c_ok(bad)); self.assertIs(S.check(g, bad), False)
    def test_d_depth2(self):
        g, _, r = fitted(d_make, d_ok, 9, budget=400)
        deep = [x for x in g['rules'] if x['confirmed'] and x['depth'] == 2]
        self.assertTrue(deep, [(x['site'], x['depth']) for x in g['rules']])
        for _ in range(30):
            b, _ = d_make(r); self.assertIsNot(S.check(g, b), False)
    def test_budget_respected(self):
        g, asked, _ = fitted(a_make, a_ok, 6, budget=3)
        self.assertLessEqual(len(asked), 3); self.assertEqual(g['questions'], len(asked))

if __name__ == '__main__': unittest.main()
