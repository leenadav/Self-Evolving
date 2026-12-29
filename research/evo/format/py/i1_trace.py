"""I1 trace analysis: typed spans from comparison records (phase 4, dev only).

Supplied (R), declared in the I1 RULE: the number encodings are engine 2's folds (FOLDS) plus raw byte strings; the use
classes below; confirmation by change; compare-guided repair. Acquired per format: which places hold which numbers,
which comparisons they reach, what they are compared with, and how a stored value follows a computed one.
Site ids are opaque (hash of a call-site address); nothing here reads parser source, symbols or binary strings.
"""
from collections import defaultdict
from engine2 import FOLDS

MINV = 2          # values 0 and 1 are found everywhere: never located
MAXLOC = 6        # places kept per operand value


def key_runs(recs):
    """(site, k-th occurrence at that site) -> record, plus the order."""
    n, out, order = defaultdict(int), {}, []
    for r in recs:
        k = (r.site, n[r.site]); n[r.site] += 1
        out[k] = r; order.append(k)
    return out, order


def locate(b, v, tables):
    """Places where the integer v is written in b under one of the folds: [(fold index, start, end)]."""
    out = []
    if v < MINV: return out
    for i, (vals, ends) in enumerate(tables):
        hit = (vals == v).nonzero()[0]
        for p in hit[:MAXLOC]:
            out.append((i, int(p), int(ends[p])))
    return out


def locate_str(b, s):
    out, i = [], b.find(s) if len(s) >= 2 else -1
    while i >= 0 and len(out) < MAXLOC:
        out.append((-1, i, i + len(s))); i = b.find(s, i + 1)
    return out


class Span:
    """A place in one seed whose bytes reach comparisons. kind: const | uint | text_number | varint | checksum | tag."""
    def __init__(self, seed, start, end, fold, value):
        self.seed, self.start, self.end, self.fold, self.value = seed, start, end, fold, value
        self.sites = set()        # (site, k, side) where the value shows up
        self.consts = set()       # constants it was compared with
        self.others = []          # (site, other operand) for non-constant comparisons
        self.confirmed = None     # True/False after a change, None if not tried
        self.repairs = 0
        self.use = None
        self.target = None
    def kind(self):
        if self.fold == -1: return 'const' if self.consts else 'tag'
        f = FOLDS[self.fold]
        if self.use == 'checksum': return 'checksum'
        return 'text_number' if f.stop == 'digit' else 'varint' if f.stop == 'high' else 'uint'
    def as_json(self, sid):
        f = None if self.fold == -1 else FOLDS[self.fold]
        d = dict(seed=sid, start=self.start, end=self.end, kind=self.kind(), loop=None, iter=None, compared=True,
                 confirmed=self.confirmed, use=self.use, target=self.target, repairs=self.repairs)
        if f is not None:
            d.update(width=self.end - self.start, endian=f.order, fold=str(f), value=self.value)
            if f.stop == 'digit': d['base'] = f.base
        else:
            d['value_hex'] = bytes(self.value).hex()
        if self.consts: d['compared_with'] = sorted(self.consts)[:8]
        sites = sorted(self.sites)
        if sites: d['loop'], d['iter'] = '%08x' % sites[0][0], sites[0][1]
        return d


def counters(recs, n=8):
    """Sites whose input-side operand runs through a progression (i, i+d, i+2d, ...) of n or more values in one run:
    loop counters, not bytes of the input."""
    seq = defaultdict(list)
    for r in recs:
        if r.w: seq[r.site].append(r.b if r.const else r.a)
    out = set()
    for site, v in seq.items():
        if len(v) < n: continue
        d = [y - x for x, y in zip(v, v[1:])]
        run = best = 1
        for i in range(1, len(d)):
            run = run + 1 if d[i] == d[i - 1] and d[i] != 0 else 1
            best = max(best, run)
        if best + 1 >= n: out.add(site)
    return out


def candidates(b, recs):
    """Input-to-state: every comparison operand that is written in b (under a fold or as a raw string) becomes a span."""
    tables = [f.table(b) for f in FOLDS]
    runs, order = key_runs(recs)
    noise = counters(recs)
    spans = {}
    for k in order:
        r = runs[k]
        if r.site in noise: continue
        sides = ((0, r.a, r.b), (1, r.b, r.a))
        for side, v, other in sides:
            if r.w == 0:
                locs = locate_str(b, v)
            else:
                if r.const and side == 0: continue   # with a constant, the hooks pass the constant first
                locs = locate(b, v, tables)
            for fi, s, e in locs:
                key = (s, e, fi)
                sp = spans.get(key)
                if sp is None:
                    sp = spans[key] = Span(None, s, e, fi, v if r.w else b[s:e])
                sp.sites.add((r.site, k[1], side))
                if r.w and r.const: sp.consts.add(other)
                elif r.w == 0: sp.consts.add(bytes(other).hex() if other else '')
                else: sp.others.append((r.site, other))
    return list(spans.values())


def shortlist(spans, minv=16):
    """Spans worth a question: raw strings compared with a constant, or numbers >= minv. Of overlapping spans whose
    comparisons are a subset of a wider one's, only the wider is kept."""
    keep = [s for s in spans if (s.fold == -1 and s.consts) or (s.fold != -1 and s.value >= minv)]
    keep.sort(key=lambda s: (-(s.end - s.start), s.start))
    out = []
    for s in keep:  # at overlapping places that reach the same comparisons, the widest is kept
        k = {(a, b) for a, b, _ in s.sites}
        if any(o.start < s.end and s.start < o.end and o.end - o.start > s.end - s.start and k <= {(a, b) for a, b, _ in o.sites} for o in out): continue
        out.append(s)
    return out


def order(spans, n):
    """Question order: spans compared with a constant first, then by distance from the nearer end of the file."""
    return sorted(spans, key=lambda s: (not s.consts, min(s.start, n - s.start)))


def changed(b, s):
    """b with span s given another value in the same encoding, or None."""
    if s.fold == -1:
        x = bytearray(b); x[s.start] ^= 1; return bytes(x)
    f = FOLDS[s.fold]
    for v in (s.value + 257, s.value - 257, s.value + 1, s.value - 1):  # +257 moves two bytes: a neighbour read in the other order does not follow
        x = f.write(b, s.start, v) if v >= 0 else None
        if x is not None and len(x) == len(b): return x
    return None


def repair(b0, recs0, x, recs1, tables0):
    """Compare-guided repair: a comparison that was equal on b0 and is unequal on x, one of whose operands is written in
    b0, gets the other (computed) operand written back at that place. Returns (repaired bytes or None, places)."""
    run0, _ = key_runs(recs0); run1, order1 = key_runs(recs1)
    for k in order1:
        r1, r0 = run1[k], run0.get(k)
        if r0 is None or r0.w == 0 or r1.w == 0 or r0.const or r0.a != r0.b or r1.a == r1.b: continue
        for stored, computed in ((r1.a, r1.b), (r1.b, r1.a)):
            if stored != r0.a: continue      # the stored side keeps the seed's value; the computed side moved
            for fi, s, e in locate(b0, stored, tables0):
                y = FOLDS[fi].write(x, s, computed)
                if y is not None and len(y) == len(x): return y, (fi, s, e)
        return None, None
    return None, None


def confirm(tr, b, recs, spans, budget, say=lambda *a: None):
    """Confirmation by change (+ repair): a span is confirmed when its new value shows up at one of its comparison sites.
    Each traced run costs one question; stops at the budget."""
    tables = [f.table(b) for f in FOLDS]
    used, ok0 = 0, None
    for s in order(spans, len(b)):
        if used >= budget: break
        x = changed(b, s)
        if x is None: continue
        okx, rx, _ = tr(x); used += 1
        y, where = repair(b, recs, x, rx, tables)
        if y is not None and used < budget:
            oky, ry, _ = tr(y); used += 1
            x, rx, s.repairs = y, ry, 1
            s.repaired_at = where
        want = FOLDS[s.fold].read(x, s.start)[0] if s.fold != -1 else None
        run1, _ = key_runs(rx)
        hit = False
        for site, k, side in s.sites:
            r = run1.get((site, k))
            if r is None: continue
            v = (r.a, r.b)[side]
            if s.fold == -1:
                hit = hit or (r.w == 0 and v == x[s.start:s.end])
            else:
                hit = hit or (r.w != 0 and v == want)
        s.confirmed = hit
    return used


def spans_json(sid, spans):
    """Typed spans of one seed in the interface format agreed with the structure layer (i1/structure/INTERFACE.md)."""
    return [s.as_json(sid) for s in sorted(spans, key=lambda s: (s.start, s.end))]
