"""I1 engine (phase 4, dev): engine 2 plus rules read off what the parser does with the bytes.

Order of work, all inside the same 20,000 questions:
 1. trace phase: up to TRACE_SEEDS seeds are traced; i1_trace finds typed spans (input-to-state on engine 2's folds,
    confirmation by change, compare-guided repair). Each traced run is one question.
 2. engine 2, unchanged, with what is left minus a reserve for step 3. A guard keeps the whole engine inside the
    budget: once it is spent, a question not asked before is answered "refused" (as the no-question rival does) and
    counted in .unasked.
 3. I1 rules from spans found at the same place in every traced seed (counted from the start or from the end):
      const   the bytes there equal what the parser compared them with;
      number  the bytes there read as the same fold (for text numbers: they are digits);
      pointer a number there gives the position (plus a constant) of bytes the parser compared with a constant.
    Each rule is kept only if random changes of the seeds that break it are refused (engine 2's prune test).
 predict = engine 2's answer and no I1 rule broken.
"""
import random
from collections import defaultdict
from common import mutate
from engine import Rule
from engine2 import Engine2, FOLDS
from trace_oracle import Traced
import i1_trace as T
import i1_structure as ST

TRACE_SEEDS = 3
TRACE_PER_SEED = 500
RESERVE = 1200          # questions kept for testing the I1 rules
PRUNE = 1000
STRUCT_SHARE = 2000     # questions at most for the structure layer (Synthesis lane, i1_structure.py)


RELAX = False  # differential-trace relaxation of engine 2's fixed-byte rules: dev 29 Dec tzif +0.017, zip -0.016, wasm 0; OFF


class Guard:
    """The oracle as seen by engine 2: answers from the real oracle while budget is left, otherwise 'refused'."""
    def __init__(self, o, keep):
        self.o, self.keep, self.unasked = o, keep, 0
        self.name, self.budget = o.name, o.budget
    def left(self): return max(0, self.o.left() - self.keep)
    def many(self, xs):
        fs = getattr(self.o, 'fset', ())  # a fenced question already charged is not new
        new = [x for x in dict.fromkeys(xs) if x not in self.o.cache and x not in fs]
        if len(new) <= self.left(): return self.o.many(xs)
        room = self.left(); ask = new[:room]
        if ask: self.o.many(ask)
        self.unasked += len(new) - room
        return [self.o.cache.get(x, False) for x in xs]
    def __call__(self, x): return self.many([x])[0]
    @property
    def used(self): return self.o.used


def is_const(s):
    """A span the parser compared with a constant and found equal (a magic or a signature)."""
    if s.fold == -1: return bool(s.consts) and bytes(s.value).hex() in s.consts
    return s.value in s.consts


def sig_of(b, s): return bytes(b[s.start:s.end])


def common_sigs(spans_by_seed, seeds):
    """Constants (magics, signatures) confirmed in every traced seed, 2 bytes or more."""
    sets = [{sig_of(seeds[i], x) for x in sp if is_const(x) and x.end - x.start >= 2} for i, sp in spans_by_seed.items()]
    return sorted(set.intersection(*sets)) if sets else []


def anchored(spans_by_seed, seeds):
    """Spans at the same place in every traced seed, with the same fold, and for constants the same bytes. A place is
    counted from the start, from the end, or from the first or last occurrence of a common constant (a parser that
    searches for a signature): [(key, example span)], key = (anchor, offset, width, fold, constant bytes or None)."""
    keys = None; ex = {}; sigs = common_sigs(spans_by_seed, seeds)
    for i, sp in spans_by_seed.items():
        b = seeds[i]; n = len(b); ks = set()
        marks = [(('first', g), b.find(g)) for g in sigs] + [(('last', g), b.rfind(g)) for g in sigs]
        for s in sp:
            v = sig_of(seeds[i], s) if is_const(s) else None
            for anchor, off in [('start', s.start), ('end', n - s.start)] + [(m, s.start - q) for m, q in marks if q >= 0 and abs(s.start - q) < 64]:
                k = (anchor, off, s.end - s.start, s.fold, v)
                ks.add(k); ex.setdefault(k, s)
        keys = ks if keys is None else keys & ks
    out = sorted(keys or [], key=lambda k: (str(k[0]), k[1]))
    return [(k, ex[k]) for k in out]


def at(b, anchor, off):
    """The place, or -1 when the constant an anchor counts from is not in b."""
    if anchor == 'start': return off
    if anchor == 'end': return len(b) - off
    q = b.find(anchor[1]) if anchor[0] == 'first' else b.rfind(anchor[1])
    return -1 if q < 0 else q + off


def flip(b, p, j):
    """b with the byte at p + j changed, or None."""
    if p < 0 or p + j >= len(b): return None
    x = bytearray(b); x[p + j] ^= 0x41; return bytes(x)


def aname(anchor): return anchor if isinstance(anchor, str) else '%s %s +' % (anchor[0], anchor[1].hex())


class EngineI1:
    def __init__(self, oracle, seeds, r, say=lambda *a: None, structure=True):
        self.o, self.say, self.r = oracle, say, r
        seeds = self.seeds = list(dict.fromkeys(seeds))
        tr = Traced(oracle); self.spans = {}; self.all_spans = {}; self.recs0 = {}
        try:
            for i, b in enumerate(seeds[:TRACE_SEEDS]):
                if oracle.left() < TRACE_PER_SEED + RESERVE + 4000: break
                ok, recs, _ = tr(b); self.recs0[i] = recs
                sp = T.shortlist(T.candidates(b, recs))
                T.confirm(tr, b, recs, sp, TRACE_PER_SEED - 1)
                self.spans[i] = [s for s in sp if s.confirmed]; self.all_spans[i] = sp
        finally:
            tr.close()
        say('I1 trace: %d traced questions; confirmed spans per seed %s' % (tr.used, [len(v) for v in self.spans.values()]))
        self.grammar = None
        if structure and self.spans and oracle.left() > STRUCT_SHARE + RESERVE + 4000:
            sb = {'s%d' % i: (seeds[i], T.spans_json('s%d' % i, self.all_spans[i])) for i in self.spans}
            u0 = oracle.used
            try:
                self.grammar = ST.fit(sb, lambda x: oracle.many([x])[0], STRUCT_SHARE)
            except Exception as x:  # the layer's failure leaves I1 without it, and is reported
                say('I1 structure layer failed: %r' % x); self.grammar = None
            say('I1 structure: %d questions, %d confirmed rules' % (oracle.used - u0, sum(1 for k in (self.grammar or {}).get('rules', []) if k.get('confirmed'))))
        self.g = Guard(oracle, RESERVE)
        self.e = Engine2(self.g, seeds, r, say)
        if self.g.unasked: say('I1 guard: engine 2 wanted %d questions beyond its share; answered refused' % self.g.unasked)
        self.mine = self.make_rules() if len(self.spans) >= 2 else []
        self.probe(); self.prune(); self.relax()
        self.rules = list(self.e.rules) + self.mine

    def make_rules(self):
        out = []; A = anchored(self.spans, self.seeds)
        consts = [(k, s) for k, s in A if k[4] is not None]
        for (anchor, off, w, fi, v), s in consts:
            k = Rule('I1 const: bytes at %s %d (%d bytes) are %s' % (aname(anchor), off, w, v.hex()),
                     lambda b, V, anchor=anchor, off=off, v=v: (lambda p: p < 0 or b[p:p + len(v)] != v)(at(b, anchor, off)), 'i1-const')
            k.breaks = lambda b, anchor=anchor, off=off, v=v: [flip(b, at(b, anchor, off), j) for j in (0, len(v) - 1)]
            k.anchor = anchor; k.sig = v if (anchor == 'start' or off == 0) else None
            out.append(k)
        for (anchor, off, w, fi, v), s in A:
            if fi == -1 or v is not None: continue
            f = FOLDS[fi]
            if f.stop == 'digit':
                k = Rule('I1 number: bytes at %s %d read as %s (%d digits)' % (aname(anchor), off, f, w),
                         lambda b, V, anchor=anchor, off=off, f=f, w=w: (lambda p: p < 0 or (lambda r: r is None or r[1] - p != w)(f.read(b, p)))(at(b, anchor, off)), 'i1-number')
                k.anchor = anchor; out.append(k)
            # pointer: the value (plus a constant) is the place of a confirmed constant in every seed
            for i0 in self.spans:
                b0 = self.seeds[i0]; p0 = at(b0, anchor, off); v0 = f.read(b0, p0) if p0 >= 0 else None
                if v0 is None: continue
                for c in self.spans[i0]:
                    if not is_const(c): continue
                    d = c.start - v0[0]; sig = sig_of(b0, c)
                    if abs(d) > 64: continue
                    good = True
                    for i, b in enumerate(self.seeds):
                        p = at(b, anchor, off); r = f.read(b, p) if p >= 0 else None
                        if r is None or b[r[0] + d:r[0] + d + len(sig)] != sig: good = False; break
                    if good:
                        k = Rule('I1 pointer: %s at %s %d, %+d, points at bytes %s' % (f, aname(anchor), off, d, sig.hex()),
                                 lambda b, V, anchor=anchor, off=off, f=f, d=d, sig=sig: (lambda p: p < 0 or (lambda r: r is None or b[r[0] + d:r[0] + d + len(sig)] != sig)(f.read(b, p)))(at(b, anchor, off)), 'i1-pointer')
                        k.anchor = anchor; out.append(k)
                break
        out += self.size_rules(A)
        seen, uniq = set(), []
        for k in out:
            if k.text not in seen: seen.add(k.text); uniq.append(k)
        return uniq

    def size_rules(self, A):
        """Counts: a confirmed number whose comparisons at one site run 0, 1, 2, ... (a loop bound). The file size, or a
        lower bound of it, is fitted as c + sum of m x count over up to 3 counts with whole m in 1..64, exactly on every
        seed (all seeds, not only the traced ones)."""
        S = self.seeds; cnt = []
        for (anchor, off, w, fi, v), s in A:
            if fi == -1 or v is not None or FOLDS[fi].stop != 'count': continue
            by = defaultdict(set)
            for site, o in s.others: by[site].add(o)
            if s.value >= 2 and any(set(range(min(s.value, 6))) <= os for os in by.values()):
                vals = []
                for b in S:
                    p = at(b, anchor, off); r = FOLDS[fi].read(b, p) if p >= 0 else None
                    if r is None: break
                    vals.append(r[0])
                if len(vals) == len(S): cnt.append(((anchor, off, fi), vals))
        cnt = cnt[:8]; out = []; n = [len(b) for b in S]
        import itertools
        for k in (1, 2, 3):
            for combo in itertools.combinations(range(len(cnt)), k):
                for ms in itertools.product(range(1, 65), repeat=k) if k < 3 else itertools.product((1, 2, 4, 5, 6, 8, 16), repeat=k):
                    tot = [sum(m * cnt[j][1][i] for m, j in zip(ms, combo)) for i in range(len(S))]
                    cs = [a - t for a, t in zip(n, tot)]
                    if len(set(cs)) == 1: kind = 'equal'
                    elif min(cs) >= 0 and k >= 2: kind = 'at least'
                    else: continue
                    c = cs[0] if kind == 'equal' else min(cs)
                    terms = [(cnt[j][0], m) for m, j in zip(ms, combo)]
                    txt = 'I1 size: file size %s %d + %s' % ('=' if kind == 'equal' else '>=', c, ' + '.join('%d x %s at %s %d' % (m, FOLDS[fi], aname(an), of) for (an, of, fi), m in terms))
                    def viol(b, V, terms=terms, c=c, kind=kind):
                        t = c
                        for (an, of, fi), m in terms:
                            p = at(b, an, of); r = FOLDS[fi].read(b, p) if p >= 0 else None
                            if r is None: return True
                            t += m * r[0]
                        return len(b) != t if kind == 'equal' else len(b) < t
                    out.append((kind == 'equal', k, Rule(txt, viol, 'i1-size')))
            if any(e for e, _, _ in out): break
        out.sort(key=lambda z: (not z[0], z[1]))
        return [r for _, _, r in out[:12]]

    def probe(self):
        """Confirmation by change, on each I1 rule: every traced seed is changed so that it breaks the rule and nothing
        else that I1 knows (engine 2's checksum repair applied); one accepted change drops the rule."""
        keep = []
        for k in self.mine:
            xs = []
            for b in self.seeds[:TRACE_SEEDS]:
                for x in k.breaks(b) if hasattr(k, 'breaks') else []:
                    if x is not None and k.viol(x, None): xs.append(self.e.fix(x))
            xs = list(dict.fromkeys(xs))[:12]
            if xs and self.o.left() > len(xs) + 50 and any(self.o.many(xs)):
                self.say('I1 dropped (a seed changed to break it was accepted): %s' % k.text[:150]); continue
            keep.append(k)
        # a place counted from a constant is only as good as that constant: if the parser does not insist on it,
        # rules counted from it go too
        sure = {k.sig for k in keep if getattr(k, 'sig', None) is not None}
        drop = [k for k in keep if isinstance(getattr(k, 'anchor', None), tuple) and k.anchor[1] not in sure]
        for k in drop: self.say('I1 dropped (counted from a constant the parser does not insist on): %s' % k.text[:150])
        self.mine = [k for k in keep if k not in drop]

    def prune(self):
        """Engine 2's test, on the I1 rules only: random changes of the seeds; a rule broken by changes the parser
        accepts more often than min(.4, .7 x the acceptance rate) is dropped."""
        if not self.mine: return
        S, r = self.seeds, self.r; n = min(PRUNE, self.o.left())
        xs = list(dict.fromkeys(self.e.fix(mutate(r.choice(S), S, r)) for _ in range(n)))[:n]
        if not xs: self.mine = []; return
        y = self.o.many(xs)
        for k in self.mine: k.n = k.bad = 0
        for x, ok in zip(xs, y):
            for k in self.mine:
                if k.viol(x, None): k.n += 1; k.bad += ok
        base = sum(y) / len(y)
        drop = [k for k in self.mine if not k.n or k.bad / k.n > min(.4, .7 * base)]
        for k in drop: self.say('I1 dropped (%d of %d broken changes accepted): %s' % (k.bad, k.n, k.text[:150]))
        self.mine = [k for k in self.mine if k not in drop]

    def relax(self):
        """The trace overrules engine 2 on fixed bytes. For a base rule 'byte N is ...' (counted from the start), each traced
        seed is traced again with byte N moved by 1 (differential trace, one question per seed). If, in at least two
        seeds, a non-constant comparison then sees an operand that moved by exactly 1, 256, 65536 or 2^24 at the same
        site, byte N is part of a number that the parser compares with other values of the input (a count, length or
        offset). It varies with the content, so pinning it to the seeds' values is over-fitting, and the rule goes."""
        if not RELAX or len(self.recs0) < 2: return
        import re
        def ops(recs):
            S = {}
            for q in recs:
                if q.w and not q.const: S.setdefault(q.site, set()).update((q.a, q.b))
            return S
        base = {i: ops(r) for i, r in self.recs0.items()}
        tr = Traced(self.o); keep = []
        try:
            for k in self.e.rules:
                m = re.match(r'byte (\d+) is ', k.text) if getattr(k, 'kind', None) == 'byte' else None
                if not m or self.o.left() < len(self.recs0) + 50: keep.append(k); continue
                n, hits = int(m.group(1)), 0
                for i in self.recs0:
                    b = self.seeds[i]
                    if n >= len(b): continue
                    x = bytearray(b); d = 1 if x[n] < 255 else -1; x[n] += d
                    S1 = ops(tr(bytes(x))[1]); S0 = base[i]
                    if any(v - d * sc in S0.get(site, ()) for site, vs in S1.items() for v in vs - S0.get(site, set()) for sc in (1, 256, 65536, 1 << 24)): hits += 1
                if hits >= 2:
                    self.say('I1 relaxed engine 2 (differential trace: byte %d is read as a number compared with the input): %s' % (n, k.text[:150])); continue
                keep.append(k)
        finally:
            tr.close()
        self.e.rules[:] = keep

    def predict(self, b):
        if self.grammar is not None and ST.check(self.grammar, b) is False: return False
        return self.e.predict(b) and not any(k.viol(b, None) for k in self.mine)


class Engine2Guarded:
    """The idea-off arm: engine 2 unchanged, with the same budget guard as I1 (PI, 29 Dec 16:50Z)."""
    def __init__(self, oracle, seeds, r, say=lambda *a: None):
        self.g = Guard(oracle, 0); self.e = Engine2(self.g, seeds, r, say); self.rules = self.e.rules
        if self.g.unasked: say('guard: engine 2 wanted %d questions beyond the budget; answered refused' % self.g.unasked)
    def predict(self, b): return self.e.predict(b)
