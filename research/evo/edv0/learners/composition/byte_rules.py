"""Engine 2 (FORMAT-2), moved into the unified engine as the RULE LEARNER. Composes its rules from small parts instead of picking from a list of finished kinds.

Parts supplied (the same for every format):
  fold     a run of bytes becomes a number: acc = acc * base + ((byte - shift) & mask), either order; it stops after a fixed count,
           at the first byte without the high bit, or at the first byte that is no digit of the base. Base 1 gives sums.
  relation number * m + c = something measured in the file (a size, a fold of other bytes, a count of records); m and c are solved from the files.
  jump     go on by a number, rounded or not; repeat until the end, or until only zeros are left.
  slope    change a number by one and measure how the shortest accepted length moves; products show as slopes that follow another number.
  inside   do all of it again within the body of a record, repairing the outside after every change.
Byte values, order and presence of records, and the common checksums are as in the first engine.
"""
import random
from collections import Counter, defaultdict
import numpy as np
import contextlib

from core.learners import Learner, Candidate
from core.contradict import prune as core_prune
from core.scoring import Verdict
from learners.composition.byte_atoms import Rule, show, u, RecSum, FileSum

BIG = 1 << 40
class Fold:
    """One way to read a number at a place."""
    def __init__(self, base, shift, mask, order, stop, w): self.base, self.shift, self.mask, self.order, self.stop, self.w = base, shift, mask, order, stop, w
    def __str__(self):
        d = 'byte' if self.shift == 0 and self.mask == 255 else '(byte - %d)' % self.shift if self.mask == 255 else '(byte & %d)' % self.mask
        return 'fold[acc * %d + %s, %s, %s]' % (self.base, d, 'last byte highest' if self.order == 'little' else 'first byte highest', '%d bytes' % self.w if self.stop == 'count' else 'while the high bit is set' if self.stop == 'high' else 'while a digit')
    def read(self, b, p):
        """(value, end) or None"""
        n = len(b)
        if p < 0 or p >= n: return None
        if self.stop == 'count':
            if p + self.w > n: return None
            if self.shift == 0 and self.base == 256: return int.from_bytes(b[p:p + self.w], self.order), p + self.w
            ds = [(x - self.shift) & self.mask for x in b[p:p + self.w]]; q = p + self.w
        elif self.stop == 'high':
            q = p
            while q < n and b[q] & 128 and q - p < 9: q += 1
            if q >= n or b[q] & 128: return None
            q += 1; ds = [x & self.mask for x in b[p:q]]
        else:
            q = p
            while q < n and q - p < 12 and 0 <= b[q] - self.shift < self.base: q += 1
            if q == p: return None
            ds = [x - self.shift for x in b[p:q]]
        v = 0
        for d in (ds if self.order == 'big' else reversed(ds)): v = v * self.base + d
        return v, q
    def write(self, b, p, v):
        """b with the number at p replaced, or None"""
        r = self.read(b, p)
        if r is None or v < 0: return None
        w = r[1] - p; ds = []
        while v or not ds: ds.append(v % self.base); v //= self.base
        if self.stop == 'high': ds = ds[::-1] if self.order == 'big' else ds; out = bytes(d | (128 if i < len(ds) - 1 else 0) for i, d in enumerate(ds))
        else:
            if len(ds) > w:
                if self.stop == 'count': return None
                w = len(ds)
            ds += [0] * (w - len(ds)); out = bytes((d + self.shift) & 255 for d in (ds[::-1] if self.order == 'big' else ds))
        return bytes(b[:p]) + out + bytes(b[r[1]:])
    def table(self, b):
        """value and end for every place; -1 where there is no number"""
        n = len(b); a = np.frombuffer(bytes(b), np.uint8).astype(np.int64)
        if self.stop == 'count' and self.base == 256:
            v = np.zeros(n, np.int64); w = self.w
            if n < w: return np.full(n, -1), np.zeros(n, np.int64)
            c = np.zeros(n - w + 1, np.int64)
            for i in (range(w) if self.order == 'big' else reversed(range(w))): c = c * 256 + a[i:n - w + 1 + i]
            v = np.full(n, -1, np.int64); v[:n - w + 1] = np.where((c >= 0) & (c < BIG), c, -1); return v, np.arange(n) + w
        v = np.full(n, -1, np.int64); q = np.zeros(n, np.int64)
        for p in range(n):
            r = self.read(b, p)
            if r and r[0] < BIG: v[p], q[p] = r
        return v, q
def make_folds(specs):
    """The menu's fold entries (base, shift, mask, order, stop, width) as objects. The entries are listed in the adapter's menu."""
    return [Fold(*sp) for sp in specs]

class Chain:
    """Jumps: at p read a number at p + lo; go on to p + round(head + number); head is fixed or counted from the end of the number."""
    def __init__(self, s, lo, f, k, fixed, al): self.s, self.lo, self.f, self.k, self.fixed, self.al, self.end, self.ty, self.zeros = s, lo, f, k, fixed, al, None, 0, False
    def size(self, p, v, q):
        t = (self.k if self.fixed else q - p + self.k) + v; return t + -t % self.al
    def num(self, b, p): return self.f.read(b, p + self.lo)
    def walk(self, b):
        p, out = self.s, []
        while p < len(b):
            r = self.num(b, p)
            if r is None or len(out) > 4000: return out, self.zeros and bool(out) and not any(b[p:])
            t = self.size(p, *r)
            if t <= 0: return out, False
            out.append((p, t))
            if p + t > len(b): return out, False
            p += t
            if self.end is not None and self.type(b, out[-1][0]) == self.end: return out, True
        return out, self.end is None
    def nend(self, b, p): r = self.num(b, p); return r[1] if r else p + self.lo + 1
    def type(self, b, p):
        if self.lo > 16: return b''
        q = self.nend(b, p); return bytes(b[p:p + self.lo]) + bytes(b[q:q + self.ty])
    def body(self, b, p, t):
        q = max(p + self.k if self.fixed else 0, self.nend(b, p)); r = self.num(b, p); return q, min(p + t, q + (r[0] if r else 0) + (self.k if not self.fixed and self.k > 0 else 0))
    def __str__(self):
        return 'from byte %d repeat: read %s at +%d, go on by %s%s%s' % (self.s, self.f, self.lo, 'number + %d' % self.k if self.fixed else 'the end of the number + number%s' % (' + %d' % self.k if self.k else ''), '' if self.al == 1 else ', rounded up to %d' % self.al, ', until only zeros are left' if self.zeros else '')

def jumps(seeds, los, starts, folds, heads_for):
    """Every way of jumping that ends exactly at the end (or at zeros) in all files, best first."""
    S = sorted(seeds, key=len); T = {}
    zs = [len(b) - len(bytes(b).rstrip(b'\0')) for b in S]; out = []
    def table(i, f):
        if (i, f) not in T: T[i, f] = f.table(S[i])
        return T[i, f]
    L = {}
    def lists(i, f):
        if (i, f) not in L: L[i, f] = [x.tolist() for x in table(i, f)]
        return L[i, f]
    def keep(alive, cnt, zero, lo, f, k, fixed, al):
        for s, c, z in zip(alive, cnt, zero):
            if c < len(S) + 1: continue
            size = sum(len(b) - int(s) for b in S) / c
            if size < 4: continue
            ch = Chain(int(s), lo, f, k, fixed, al); ch.zeros = bool(z)
            ev = min(c, 40) + len(S) * min(8, np.log2(size)) - .02 * s - .3 * np.log2(al) - .05 * k - .1 * (lo if lo < 17 else 0) + (.6 * f.w if f.stop == 'count' else 0)
            out.append((ev, ch))
    for f in folds:
        for lo in los:
            heads = heads_for(lo)
            for k, fixed, al in heads:
                if len(starts) == 1:  # one start: a plain walk is faster
                    c = z = 0; ok = True
                    for i, b in enumerate(S):
                        v, q = lists(i, f); p, n, m = starts[0], len(b), 0
                        while p < n and ok:
                            x = v[p + lo] if p + lo < n else -1
                            t = (k if fixed else q[p + lo] - p + k) + x if x >= 0 else 0; t += -t % al
                            if x < 0 or t <= 0 or p + t > n:
                                if m and zs[i] >= 8 and p >= n - zs[i]: z = 1
                                else: ok = False
                                break
                            p += t; m += 1
                        if not ok: break
                        c += m
                    alive, cnt, zero = ([starts[0]], [c], [z]) if ok and c else ([], [], [])
                    keep(alive, cnt, zero, lo, f, k, fixed, al); continue
                alive = np.array([s for s in starts if s < len(S[0])], np.int64); cnt = np.zeros(len(alive), np.int64); zero = np.zeros(len(alive), bool)
                for i, b in enumerate(S):
                    n = len(b); v, q = table(i, f); pos = np.arange(n); at = pos + lo; ok = at < n; at = np.minimum(at, n - 1)
                    val, e = v[at], q[at]; ok &= val >= 0
                    t = (k if fixed else e - pos + k) + val; t = t + (-t) % al; nx = pos + t; ok &= (t > 0) & (nx <= n)
                    nx = np.where(ok, nx, n + 1); lim = n - zs[i]
                    cur = alive.copy(); c = np.zeros(len(alive), np.int64); state = np.zeros(len(alive), np.int8); full = np.append(nx, [n, n + 1])
                    for _ in range(400):
                        nxt = full[cur]; go = (cur < n) & (nxt <= n); z = (cur < n) & (nxt > n) & (cur >= lim) & (c > 0) & (zs[i] >= 8)
                        state[z] = 2; c += go; cur = np.where(go, nxt, np.where(z, n, np.where(cur < n, n + 1, cur)))
                        if (cur >= n).all(): break
                    good = cur == n; alive, cnt, zero = alive[good], (cnt + c)[good], (zero | (state == 2))[good]
                    if not len(alive): break
                keep(alive, cnt, zero, lo, f, k, fixed, al)
    out.sort(key=lambda z: -z[0]); per = Counter(); top = []
    for ev, ch in out:  # the closer look, at how often the record types repeat, only for the best of every way to read
        per[ch.f] += 1
        if per[ch.f] > 60: continue
        recs = [(b, p) for b in S for p, _ in ch.walk(b)[0]]; ty = Counter(ch.type(b, p) for b, p in recs)
        if len({ch.num(b, p)[0] for b, p in recs}) < 3: continue
        top.append((ev + 4 * (1 - len(ty) / len(recs)) * len(recs) ** .5, ch))
    out = top; out.sort(key=lambda z: -z[0]); seen = Counter(); turn = []
    for i, (_, c) in enumerate(out): seen[c.f] += 1; turn.append((seen[c.f], i, c))  # the best of every way to read first, then the second best...
    return [c for _, _, c in sorted(turn, key=lambda z: z[:2])]

class NumSum:
    """A number in the record head equals a fold with base 1 over the rest of the head, plus a constant solved from the files."""
    def __init__(self, f, at, a, z, c): self.f, self.at, self.a, self.z, self.c, self.w = f, at, a, z, c, 0
    def val(self, b, p):
        r = self.f.read(b, p + self.at)
        return None if r is None or p + self.z > len(b) else (r[0], sum(b[p + self.a:p + self.z]) - sum(b[p + self.at:r[1]]) + self.c, r[1])
    def __str__(self): return '%s at +%d = sum of the record head bytes +%d..+%d without it, %+d' % (self.f, self.at, self.a, self.z - 1, self.c)
    def fix(self, b, E):
        for p, t in E.view(b)[0]:
            r = self.val(b, p)
            if r:
                x = self.f.write(b, p + self.at, r[1])
                if x is not None and len(x) == len(b): b[:] = x
    def viol(self, b, V): return any((lambda r: r is None or r[0] != r[1])(self.val(b, p)) for p, t in V[0])
    def where(self, b, E, r): return r.choice(E.view(b)[0])[0] + self.at + 1
    def covers_field(self, b, x, E): return any(p + self.at <= x < (self.f.read(b, p + self.at) or (0, 0))[1] for p, _ in E.view(b)[0])

class _Rules(list):
    """The learner's rule list; every rule appended is counted as emitted, whether or not it survives the learner's own check."""
    def __init__(self, seen): list.__init__(self); self.seen = seen
    def append(self, k): self.seen.add(k.text); list.append(self, k)


class ByteRuleLearner(Learner):
    """The rule learner for items that are byte strings. Fields, checksums and the other rule kinds come from `menu` (the adapter's
    supplied menu); changed copies come from `mutate` (the adapter). `oracle` is the budgeted Checker (or an object with many/left)."""
    name = 'composition'
    kind = 'rules'
    max_rounds = 4

    def __init__(self, oracle, seeds, r, say=lambda *a: None, depth=0, share=None, menu=None, mutate=None, emitted=None):
        self.o, self.seeds, self.r, self.say, self.depth = oracle, list(dict.fromkeys(seeds)), r, say, depth
        self.emitted_texts = set() if emitted is None else emitted   # every rule text ever created, pruned ones too (N_max counts them)
        self.menu, self.mutate = menu, mutate; self.folds = make_folds(menu.folds)
        self.floor = 0 if share is None else max(0, oracle.left() - share)
        self.rules, self.sums, self.chain, self.sub, self.bans = _Rules(self.emitted_texts), [], None, {}, set()
        if depth == 0 and not hasattr(self.o, 'many'): raise TypeError('oracle must have many() and left()')
    # the core loop (core.learner.Learner.fit) calls these: reset, guess, check, disagreement, correct
    def reset(self): self.rules, self.sums, self.sub = _Rules(self.emitted_texts), [], {}
    def _role(self, r): return self.o.as_role(r) if hasattr(self.o, 'as_role') else contextlib.nullcontext()
    def candidates(self): return [Candidate(k.text, k, self, k.kind) for k in self.rules]
    def emitted(self): return set(self.emitted_texts)
    def disagreement(self): return None if self.chain is None or any(k.kind == 'chain' for k in self.rules) else self.chain
    def correct(self, d): self.say('  ' * self.depth + 'jumps do not hold:', self.chain); self.bans.add(str(self.chain))
    def stage(self, name): self.o.phase = name
    def left(self): return self.o.left() - self.floor
    def ask(self, xs): return self.o.many(xs)
    def view(self, b): return self.chain.walk(b) if self.chain else ([], True)
    def fix(self, b):
        b = bytearray(b)
        for f in self.sums: f.fix(b, self)
        return bytes(b)
    def guess(self):
        self.stage('jumps'); self.pick_chain(); self.stage('checksums'); self.find_sums()
        if self.chain: self.stage('records'); self.records(); self.stage('inside'); self.inside()
        self.stage('bytes'); self.probe_bytes()
        if not self.chain: self.stage('sizes'); self.sizes()

    # ---- jumps
    def pick_chain(self):
        S = self.seeds; self.chain = None
        if len(S) < 3: return
        if not hasattr(self, 'cands'):
            hot = []
            if self.depth == 0:  # far places only where a changed byte is refused in most files
                for p in range(self.menu.limits.far[0], min(self.menu.limits.far[1], min(map(len, S)))):
                    a = self.ask([bytes(b[:p]) + bytes([b[p] ^ 1]) + bytes(b[p + 1:]) for b in S[:2]])
                    if not any(a): hot.append(p)
            self.cands = jumps(S, self.menu.jump_places[self.depth > 0], self.menu.jump_starts[self.depth > 0], self.folds, self.menu.jump_heads) 
            self.far = [p for p in hot if any(len({b[q] for b in S}) > 1 for q in range(p, min(p + 11, min(map(len, S)))))]  # a number differs between files
            self.say('  ' * self.depth + 'ways to jump that fit all files:', len(self.cands), '; first', [str(c) for c in self.cands[:2]])
        tried = 0; best = None
        if len(self.cands) > 6 and self.left() > 1500:  # a quick look at many, then a closer look at those that grow
            top = self.cands[:self.menu.limits.top[self.depth > 0]]; q = {id(c): self.grow(c, 5) for c in top if str(c) not in self.bans}
            self.cands = sorted(top, key=lambda c: -q.get(id(c), 0))
        for c in self.cands:
            if str(c) in self.bans: continue
            if tried >= 12 and best and best[0] or best and best[0] == 0 and tried >= 16: break
            tried += 1; bad = []
            for b in S:
                for p, t in self.r.sample(c.walk(b)[0], min(4, len(c.walk(b)[0]))):
                    v = c.num(b, p)[0]
                    for d in (1, -1, 7):
                        x = c.f.write(b, p + c.lo, v + d * c.al) if v + d * c.al >= 0 else None
                        if x: bad.append(x)
            a = self.ask(bad)
            if not bad or sum(a) > .5 * len(a): self.bans.add(str(c)); continue
            share = self.grow(c, 12)
            if share == 0 and self.depth: self.bans.add(str(c)); continue
            if best is None or share > best[0] + .1: best = (share, c)
            if share >= .95: break
        if self.depth == 0 and self.far and (not best or best[0] == 0):  # nothing near the start grows: look further
            self.cands = [c for c in jumps(S, self.far, [0], self.folds, self.menu.jump_heads) if str(c) not in self.bans]; self.far = []
            keep = best; self.pick_chain()
            if self.chain is None and keep and not keep[1].zeros: self.chain = keep[1]
            return
        if best and best[0] == 0 and best[1].zeros: best = None
        if best: self.chain = best[1]; self.say('  ' * self.depth + 'jumps chosen (%.2f of the grown records accepted):' % best[0], best[1])
    def grow(self, c, n):
        """Does a record grow when its number says so? The number gets a new value, and as many bytes come in as this way to jump asks for.
        This tells the right way to jump from one that fits by chance."""
        S, r = self.seeds, self.r; self.chain = c; self.find_sums(quiet=True); g = []
        for i in range(n):
            b = S[i % len(S)]; p, t = r.choice(c.walk(b)[0]); v, _ = c.num(b, p); x = c.f.write(b, p + c.lo, v + r.randint(1, 12 if i % 2 else 600 if c.lo > 16 or c.al > 8 else 40)); w = c.num(x, p) if x else None
            if not w: continue
            more = c.size(p, *w) - t - (len(x) - len(b)); z = c.body(b, p, t)[1] + len(x) - len(b)
            if more >= 0: g.append(self.fix(x[:z] + bytes(more) + x[z:]))
        self.sums = []; self.chain = None; good = sum(self.ask(g)); return good / len(g) if good >= max(2, .15 * len(g)) else 0
    # ---- checksums
    def find_sums(self, quiet=False):
        S = self.seeds; c = self.chain; got = None
        if c:
            recs = [(b, p, t) for b in S for p, t in c.walk(b)[0]]
            for (name, w), f in self.menu.sums.items():
                for e in ('big', 'little'):
                    if got or (w == 1 and e == 'big'): continue
                    for a in range(0, self.menu.limits.rec_sum_starts):
                        if all(t - w >= a and f(b[p + a:p + t - w]) == u(b, p + t - w, w, e) for b, p, t in recs) and len({b[p + a:p + t - w] for b, p, t in recs}) >= 3: got = RecSum(name, w, e, a, f); break
            if not got and c.fixed and c.k >= self.menu.limits.head_sum_min:  # relation: a number in the head = sum over the head without it + c
                for f in self.folds:
                    for at in range(0, c.k):
                        if at == c.lo or got: continue
                        vs = [f.read(b, p + at) for b, p, t in recs]
                        if None in vs or len({v[0] for v in vs}) < 3 or max(v[0] for v in vs) > 255 * c.k: continue
                        d = {v[0] - (sum(b[p:p + c.k]) - sum(b[p + at:v[1]])) for (b, p, t), v in zip(recs, vs)}
                        if len(d) == 1: got = NumSum(f, at, 0, c.k, d.pop())
        if not got:
            for (name, w), f in self.menu.sums.items():
                for e in ('big', 'little'):
                    for q in [None] + list(range(4, self.menu.head)):
                        for a in range(0, self.menu.limits.file_sum_starts):
                            if got or w < 4 and q is not None: continue
                            at = [len(b) - w if q is None else q for b in S]
                            if all(x > a and x + w <= len(b) and f(b[a:x]) == u(b, x, w, e) for x, b in zip(at, S)) and len({b[a:x] for x, b in zip(at, S)}) >= 3: got = FileSum(name, w, e, a, q, 0, f)
        if quiet: self.sums = [got] if got else []; return
        if not got: return
        xs = []
        for b in S:
            for _ in range(4): p = got.where(b, self, self.r); x = bytearray(b); x[p] ^= 1 << self.r.randrange(3); xs.append(bytes(x))
        a = self.ask(xs)
        if sum(a) <= .3 * len(a): self.sums = [got]; self.rules.append(Rule(str(got), got.viol, 'checksum'))
        else: self.say('checksum', got, 'is not checked')

    # ---- records
    def records(self):
        c, S, r = self.chain, self.seeds, self.r
        recs = [(b, p, t) for b in S for p, t in c.walk(b)[0]]; T = c.type
        if c.lo == 0:
            for q in range(1, self.menu.limits.type_bytes):
                ty = [bytes(b[c.nend(b, p):c.nend(b, p) + q]) for b, p, t in recs]
                if len(set(ty)) > max(2, .5 * len(ty)) or any(c.nend(b, p) + q > p + t for b, p, t in recs): break
                c.ty = q
        tail = self.sums[0].w if self.sums and isinstance(self.sums[0], RecSum) else 0
        cut = [b[:c.walk(b)[0][-1][0] + max(c.nend(b, c.walk(b)[0][-1][0]) - c.walk(b)[0][-1][0], sum(c.walk(b)[0][-1]) - c.walk(b)[0][-1][0] - n)] for b in S for n in (1, 5)]
        if c.zeros or sum(self.ask(cut)) <= .3 * len(cut): self.rules.append(Rule(str(c), lambda b, V: not V[1], 'chain'))
        else: self.rules.append(Rule(str(c) + '; the last record may be cut short', lambda b, V: not V[0], 'chain'))
        lasts = {T(b, c.walk(b)[0][-1][0]) for b in S}
        if len(lasts) == 1 and all(T(b, p) not in lasts for b in S for p, _ in c.walk(b)[0][:-1]) and any(lasts):
            xs = [b + bytes(r.randrange(256) for _ in range(n)) for b in S for n in (1, 5, 30)]
            if sum(self.ask(xs)) >= .7 * len(xs): c.end = next(iter(lasts))
        by = defaultdict(list)
        for b in S:
            rs, _ = c.walk(b)
            for i, (p, t) in enumerate(rs): by[T(b, p)].append((b, i, rs))
        self.types = by
        if len(by) > 1:
            for ty, L in by.items():
                if len({b for b, _, _ in L}) < 2: continue
                xs = [self.fix(b[:rs[i][0]] + b[sum(rs[i]):]) for b, i, rs in L[:12] if sum(T(b, q) == ty for q, _ in rs) == 1]
                if len(xs) >= 2 and not any(self.ask(xs)): self.rules.append(Rule('a record of type %r must be there' % ty, lambda b, V, ty=ty: not any(T(b, p) == ty for p, _ in V[0]), 'records'))
                xs = [self.fix(b[:sum(rs[i])] + b[rs[i][0]:]) for b, i, rs in L[:8] if sum(T(b, q) == ty for q, _ in rs) == 1]
                if len(xs) >= 3 and ty != c.end and not any(self.ask(xs)): self.rules.append(Rule('only one record of type %r' % ty, lambda b, V, ty=ty: sum(T(b, p) == ty for p, _ in V[0]) > 1, 'records'))
            order = set()  # which type may never follow which
            for x in by:
                for y in by:
                    if x == y: continue
                    seen = [(rs, b, i) for b, i, rs in by[x] if i + 1 < len(rs) and T(b, rs[i + 1][0]) == y][:4]
                    if len(seen) >= 2 and not any(T(b, rs[i + 1][0]) == x for b, i, rs in by[y] if i + 1 < len(rs)):
                        xs = [self.fix(b[:rs[i][0]] + b[rs[i + 1][0]:sum(rs[i + 1])] + b[rs[i][0]:sum(rs[i])] + b[sum(rs[i + 1]):]) for rs, b, i in seen]
                        if not any(self.ask(xs)): order.add((x, y))
            if order:
                self.rules.append(Rule('order of records: ' + ', '.join('%r before %r' % z for z in sorted(order)), lambda b, V: (lambda ts: any(y in ts and x in ts and ts.index(x) > ts.index(y) for x, y in order))([T(b, p) for p, _ in V[0]]), 'records'))
            xs = []
            for b, p, t in recs:
                hd = bytearray(b[p:p + t]); q = c.nend(b, p) - p
                for z in [z for z in list(range(c.lo)) + list(range(q, q + c.ty)) if z < len(hd)]: hd[z] = r.randrange(256)
                if c.lo + c.ty: xs.append(self.fix(b[:p] + bytes(hd) + b[p:]))
            xs = r.sample(xs, min(40, len(xs)))
            if xs and sum(self.ask(xs)) <= .1 * len(xs):
                known = set(by); self.rules.append(Rule('only these record types: %s' % sorted(known), lambda b, V: any(T(b, p) not in known for p, _ in V[0]), 'records'))
        # relation: a number before the first record = how many records there are
        if c.s:
            for f in self.folds:
                for at in range(c.s):
                    vs = [f.read(b, at) for b in S]; ns = [len(c.walk(b)[0]) for b in S]
                    if None in vs or len(set(ns)) < 2 or any(v[1] > c.s for v in vs): continue
                    if len({v[0] - n for v, n in zip(vs, ns)}) == 1:
                        d = vs[0][0] - ns[0]; xs = [f.write(b, at, v[0] + z) for b, v in zip(S, vs) for z in (1, -1) if v[0] + z >= 0]; xs = [x for x in xs if x]
                        if xs and sum(self.ask(xs)) <= .3 * len(xs):
                            self.count = (at, f); self.rules.append(Rule('%s at byte %d = number of records%s' % (f, at, ' %+d' % d if d else ''), lambda b, V, f=f, at=at, d=d: (lambda v: v is None or v[0] != len(V[0]) + d)(f.read(b, at)), 'count')); return

    # ---- the same again inside the body of a record
    def inside(self):
        if self.depth >= 2: return
        c = self.chain; tail = self.sums[0].w if self.sums and isinstance(self.sums[0], RecSum) else 0
        L = [(ty, l) for ty, l in self.types.items() if len(l) >= 3]
        for n, (ty, l) in enumerate(sorted(L, key=lambda z: -len(z[1]))):
            if self.left() < self.menu.limits.inside_min or n > self.menu.limits.inside_max: break
            home, sub = {}, []
            for b, i, rs in l:
                p, t = rs[i]; q, z = c.body(b, p, t); z = min(z, p + t - tail) if tail else z; x = bytes(b[q:z])
                if len(x) >= 2 and x not in home and len(sub) < 6: home[x] = (b, p, t, q, z); sub.append(x)
            if len(sub) < 3: continue
            me = self
            class Within:
                """Asks the parser about a body by putting it back into its file, with length and checksum made right."""
                cache = {}
                def left(s): return me.left() - 1500
                def as_role(s, r): return me._role(r)
                def put(s, x, src):
                    b, p, t, q, z = home[src]; v = c.num(b, p)[0]; nv = v + len(x) - (z - q)
                    h = c.f.write(b[:q], p + c.lo, nv) if nv >= 0 else None
                    if h is None: return None
                    rec = h[p:] + x; full = c.size(0, *c.num(rec + b'\0' * 16, 0)) if c.num(rec + b'\0' * 16, 0) else len(rec)
                    rest = b[z:p + t] if c.al == 1 else b'\0' * max(0, full - len(rec))
                    return me.fix(h[:p] + rec + rest + b[p + t:])
                def many(s, xs):
                    out = []; ask = []
                    for x in xs: src = max(home, key=lambda h: near(h, x)); ask.append(s.put(x, src))
                    got = iter(me.ask([a for a in ask if a is not None])); return [next(got) if a is not None else False for a in ask]
            w = Within()
            if not all(w.many(sub)): self.say('  ' * self.depth + 'a body of', ty, 'cannot be put back'); continue
            e = ByteRuleLearner(w, sub, self.r, self.say, self.depth + 1, share=max(800, (self.left() - 1500) // (len(L) - n)), menu=self.menu, mutate=self.mutate, emitted=self.emitted_texts).fit()
            if not e.rules: continue
            self.sub[ty] = e
            def viol(b, V, ty=ty, e=e):
                for p, t in V[0]:
                    if c.type(b, p) == ty:
                        q, z = c.body(b, p, t); z = min(z, p + t - tail) if tail else z
                        if not e.predict(bytes(b[q:z])): return True
                return False
            self.rules.append(Rule('inside records %r: { %s }' % (ty, ' ; '.join(k.text for k in e.rules)), viol, 'inside'))

    # ---- bytes at a place
    def places(self, b):
        c = self.chain; out = {}; first = min(self.menu.head if not c else c.s, len(b))
        for p in range(first): out['start', p] = [p]
        if c:
            for p, t in self.view(b)[0]:
                ty = c.type(b, p); q0 = c.nend(b, p) + c.ty
                if ty in self.sub: continue
                if c.lo > 16:
                    for q in range(0, min(c.k, self.menu.limits.far_payload), 1):
                        if q < c.lo or p + q >= c.nend(b, p): out.setdefault((ty, q - 10000), []).append(p + q)
                    continue
                for q in range(0, min(p + t - q0, self.menu.pay)):
                    if q0 + q < len(b): out.setdefault((ty, q), []).append(q0 + q)
        else:
            for q in range(1, min(self.menu.tail, len(b) - first) + 1): out['end', q] = [len(b) - q]
        return out
    def probe_bytes(self):
        S, r = self.seeds, self.r; P = [self.places(b) for b in S]; addr = Counter(a for q in P for a in q); self.bytes = {}
        sweep = 256 if len(addr) < 60 else 64
        for a, n in addr.items():
            if n < min(3, len(S)): continue
            H = [(b, q[a][0]) for b, q in zip(S, P) if a in q][:5]
            if any(f.covers_field(b, x, self) if not isinstance(f, FileSum) else f.at(b) <= x < f.at(b) + f.w for f in self.sums for b, x in H): continue
            seen = sorted({b[p] for b, p in H})
            def put(b, p, v): x = bytearray(b); x[p] = v; return self.fix(x)
            if self.left() < self.menu.limits.probe_min: self.say('  ' * self.depth + 'questions used up at', a); break
            quick = [(b, p, v) for b, p in H[:2] for v in {b[p] ^ 1, r.randrange(256), 255} - {b[p]}]
            if sum(self.ask([put(*t) for t in quick])) > .7 * len(quick): continue
            tries = quick + [(b, p, v) for b, p in H for v in {r.randrange(256), r.randrange(256), b[p] ^ 1, (b[p] + 1) % 256, 0, 255} - {b[p]}]
            ok = self.ask([put(*t) for t in tries])
            if sum(ok) > .5 * len(ok): continue
            if len(seen) > 1:
                sw = [(b, p, v) for b, p in H for v in seen if v != b[p]]
                if sum(self.ask([put(*t) for t in sw])) < .3 * len(sw): continue
            if self.left() < sweep + 700: self.say('  ' * self.depth + 'questions used up at', a); break
            b0, p0 = H[0]; vals = range(256) if sweep == 256 else sorted({r.randrange(256) for _ in range(sweep)} | set(seen))
            if sweep < 256 and sum(self.ask([put(b0, p0, v) for v in vals])) > 1 and self.left() > 900: vals = range(256)
            own = [{v for v, k in zip(vals, self.ask([put(b0, p0, v) for v in vals])) if k}]; pool = own[0] | set(seen) | {v for (b, p, v), k in zip(tries, ok) if k}
            for b, p in H[1:]: own.append({v for v, k in zip(sorted(pool), self.ask([put(b, p, v) for v in sorted(pool)])) if k})
            if len(pool) > 1 and sum(A == pool for A in own) < .6 * len(own) or len(pool) > (200 if len(vals) == 256 else 40): continue
            self.bytes[a] = frozenset(pool)
        c = self.chain
        for a, A in self.bytes.items():
            if a[0] == 'start': self.rules.append(Rule('byte %d is %s' % (a[1], show(A)), lambda b, V, a=a, A=A: len(b) <= a[1] or b[a[1]] not in A, 'byte'))
            elif a[0] == 'end': self.rules.append(Rule('byte %d from the end is %s' % (a[1], show(A)), lambda b, V, a=a, A=A: len(b) < a[1] or b[-a[1]] not in A, 'byte'))
            else:
                far = a[1] < -5000; q = a[1] + 10000 if far else a[1]
                def viol(b, V, ty=a[0], q=q, A=A, far=far):
                    for p, t in V[0]:
                        if c.type(b, p) != ty: continue
                        x = p + q if far else c.nend(b, p) + c.ty + q
                        if x < p + t and (x >= len(b) or b[x] not in A): return True
                    return False
                self.rules.append(Rule('byte +%d %sof records %r is %s' % (q, '' if far else 'after the number ', a[0], show(A)), viol, 'byte'))

    # ---- sizes by experiment
    def shortest(self, b, pad=b''):
        """Shortest accepted beginning of b + pad."""
        x = bytes(b) + pad
        if not self.ask([x])[0]: return None
        a, z = 0, len(x)
        while z - a > 1:
            m = (a + z) // 2
            if self.ask([x[:m]])[0]: z = m
            else: a = m
        return z
    def sizes(self):
        S = self.seeds
        if self.left() < 1500 or self.depth: return
        ok = self.ask([b + bytes(4096) for b in S])
        if sum(ok) < .6 * len(S): return
        base = [self.shortest(b, bytes(4096)) for b in S]; self.say('shortest accepted lengths', base)
        if None in base: return
        if len(set(base)) == 1: m = base[0]; self.rules.append(Rule('at least %d bytes' % m, lambda b, V: len(b) < m, 'size')); return
        def bump(b, z, p, d):
            """how the shortest length moves when the byte at p grows by d; None: refused at any length"""
            if b[p] + d > 255: return None
            x = bytearray(b); x[p] += d; y = self.shortest(x, bytes(1 << 17)); return None if y is None else y - z
        hot = {}
        for p in range(min(self.menu.limits.slope_window, min(map(len, S)))):
            if self.left() < self.menu.limits.slope_min: break
            m = [bump(b, z, p, self.menu.limits.slope_steps[0]) for b, z in list(zip(S, base))[:3]]
            if any(m): hot[p] = m
        # numbers: a place that moves the length, alone or joined with a neighbour that moves it 256 times as much; where both sides fit, both are tried
        opts = []
        for p in hot:
            if not any(x is not None for x in hot[p]): continue
            own = [bump(b, z, p, self.menu.limits.slope_steps[1]) for b, z in list(zip(S, base))[:3]]; ways = []
            for o, q in (('little', p + 1), ('big', p - 1)):
                if not 0 <= q < min(map(len, S)): continue
                nb = [bump(b, z, q, self.menu.limits.slope_steps[2]) for b, z in list(zip(S, base))[:3]]; both = [(x / 4, y) for x, y in zip(own, nb) if x and y]
                if both and all(abs(y - 256 * x) <= .03 * 256 * x for x, y in both): ways.append((p if o == 'little' else q, Fold(256, 0, 255, o, 'count', 2)))
            opts.append(ways or [(p, Fold(256, 0, 255, 'little', 'count', 1))])
        sets = [[]]
        for w in opts:
            if len(w[0:1]) and w[0][1].w == 2: sets = [x + [k] for x in sets for k in w][:32]
        clean = []
        for x in sets:
            taken = set(); ok = True
            for p, f in x: ok &= p not in taken and p + 1 not in taken; taken |= {p, p + 1}
            if ok: clean.append(x + [w[0] for w in opts if w[0][1].w == 1 and w[0][0] not in taken])
            else:  # leave out what overlaps
                y, t = [], set()
                for k in x:
                    if not {k[0], k[0] + 1} & t: y.append(k); t |= {k[0], k[0] + 1}
                clean.append(y + [w[0] for w in opts if w[0][1].w == 1 and w[0][0] not in t] + [(p, Fold(256, 0, 255, 'little', 'count', 1)) for p in hot if p not in t and any(p in (k[0], k[0] + 1) for k in x)])
        self.say('numbers that move the shortest length', [(p, str(f)) for p, f in clean[0]], 'and %d more ways to cut them' % (len(clean) - 1))
        val = lambda b, k: (k[1].read(b, k[0]) or (None,))[0]
        # what the formula must explain: the files, and the files with one byte changed
        data = list(zip(S, base))
        for p in hot:
            for b, z in list(zip(S, base))[:3]:
                for d in self.menu.limits.data_steps:
                    if self.left() < 1500 or b[p] + d > 255: continue
                    x = bytearray(b); x[p] += d; y = self.shortest(x, bytes(1 << 17))
                    if y: data.append((bytes(x), y))
        fits = []
        for nums in clean:
            if nums and len(nums) <= 14: fits.append(self.formula(nums, data, base, val, full=len(clean) <= 4)); 
            if fits and fits[-1][0] == 0: break
        if not fits: return
        bad, text, viol = min(fits, key=lambda z: z[0]); self.say('formula misses', bad, 'of', len(data))
        if bad <= .1 * len(data): self.rules.append(Rule(text, viol, 'size'))

    def formula(self, nums, data, base, val, full):
        S = self.seeds
        small = [(p, Fold(256, 0, 255, 'little', 'count', 1)) for p in range(min(64, min(map(len, S)))) if all(b[p] in self.menu.bits for b in S)]
        N = lambda k: np.array([val(x, k) for x, _ in data], float); L = np.array([y for _, y in data], float)
        def terms():
            yield [], np.zeros(len(L)), ''
            for i, k in enumerate(nums):
                for j in nums:
                    if j is k: continue
                    for l in [None] + small[:12]:
                        for m in self.menu.product_factors if l is None else self.menu.product_factors_bits:
                            for al in self.menu.product_rounds:
                                yield [k, j], np.ceil(N(k) * (N(l) if l else 1) * m / al) * al * N(j), (k, j, l, m, al)
        best = None
        T = list(terms()); plus = [None]
        if not full: T = T[:1 + 63 * len(nums) ** 2]
        for p in range(min(self.menu.limits.plus_window, min(map(len, S)) - 1)):  # numbers that differ between files, wherever they stand, may enter with factor 1
            for o in ('little', 'big'):
                k = (p, Fold(256, 0, 255, o, 'count', 2)); vs = [val(b, k) for b in S]
                if len(set(vs)) > 1 and all(v <= z for v, z in zip(vs, base)) and all(p != q[0] for q in nums): plus.append(k)
        for used, v, how, extra in ((*t, e) for e in plus for t in T):
            if best and best[0] == 0: break
            rest = [k for k in nums if k not in used and not (how and how[2] and how[2][0] == k[0])]; v = v + N(extra) if extra else v; A = np.stack([N(k) for k in rest] + [np.ones(len(L))], 1); y = L - v
            co = np.round(np.linalg.lstsq(A, y, rcond=None)[0]); bad = int((np.abs(A @ co - y) > .5).sum())
            if best is None or bad < best[0]: best = (bad, rest, co, how, extra)
        bad, rest, co, how, extra = best
        if extra: rest = rest + [extra]; co = np.append(np.append(co[:-1], 1), co[-1])
        nm = lambda k: '(%s at byte %d)' % (k[1], k[0]); text = 'size at least %d' % co[-1] + ''.join(' %+d * %s' % (c, nm(k)) for k, c in zip(rest, co) if c)
        if how: k, j, l, m, al = how; text += ' + %s * round(%s%s * %g%s)' % (nm(j), nm(k), ' * ' + nm(l) if l else '', m, ', up to %d' % al if al > 1 else '')
        def viol(b, V):
            t = co[-1]
            for k, c in zip(rest, co):
                v = val(b, k)
                if v is None: return True
                t += c * v
            if how:
                k, j, l, m, al = how; x, y, z = val(b, k), val(b, j), val(b, l) if l else 1
                if None in (x, y, z): return True
                t += np.ceil(x * z * m / al) * al * y
            return len(b) < t
        return bad, text, viol

    # ---- drop what the parser contradicts
    def check(self):
        """Drop what the parser contradicts (the core's contradiction check, on changed copies made by the adapter)."""
        S, r = self.seeds, self.r; self.stage('prune')
        def sample(it):
            n = min(self.menu.limits.prune_n[self.depth > 0], max(0, self.left())); xs = [self.mutate(r.choice(S), S, r) for _ in range(n // 2)]
            xs += [self.fix(x) for x in xs]; return list(dict.fromkeys(xs))
        with self._role('repair'): self.rules = core_prune(self.rules, sample, self.ask, self.view, self.menu.contradiction, self.say, '  ' * self.depth)
    def predict(self, b): V = self.view(b); return not any(k.viol(b, V) for k in self.rules)
    def why(self, b): V = self.view(b); return [k.text for k in self.rules if k.viol(b, V)]
    def verdict(self, b):
        """accept (1.0) unless a rule is violated; 'decided' says whether a rule fired."""
        w = self.why(b); return Verdict.yes_no(0.0 if w else 1.0, decided=bool(w), why=w)

def near(h, x):
    n = min(len(h), len(x)); a = 0
    while a < n and h[a] == x[a]: a += 1
    z = 0
    while z < n - a and h[-1 - z] == x[-1 - z]: z += 1
    return a + z - abs(len(h) - len(x)) * .01
