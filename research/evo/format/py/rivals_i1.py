"""I1's two binding trace rivals (phase 4, dev only; Baselines lane). PLAN rev 1: rivals that see the same trace.

Both see the parser only through what I1 sees: trace_oracle.Traced (answer + comparison records with opaque site ids),
one question per traced run, and plain questions; all from the same 20,000. Neither reads parser source, symbols or
strings, and neither ever traces a file it is asked to judge.

TraceOnly  (a) trace-only rule extractor, no composition. The 5 seeds are traced; input-to-state (i1_trace.candidates,
           M1's) finds the places whose bytes reach comparisons. Two kinds of rule, each at one absolute place (counted
           from the start, or from the end), kept only if it holds at the same place in every seed:
             fixed : the value at the place was compared with a constant equal to it (numbers), or the bytes at the
                     place are themselves an operand of a string comparison (raw strings: the hooks carry no
                     constant flag for strings);
             length: the value at the place was compared with a computed operand y, and len(file) - y is the same
                     constant c in every seed -> value = len - c (if equal in all seeds) or value <= len - c.
           No chains, records, nesting, checksums or repair. Then engine-2-style pruning on plain changed files.
TraceForest (b) forest on trace features. The trace picks the features at training time: every place found by
           input-to-state in the seeds (from the start and from the end, under its fold). For any file the features
           are computed from its bytes only: the value at each place, that value minus the file length, and whether it
           equals a constant the place was compared with; plus the file length. Trained on all questions asked by a
           fuzzer queue (accepted changes join the queue), as FORMAT-1's "fuzzer queue + forest". Scores, not answers:
           the judge gives it its best level on the test, as every forest.
"""
import numpy as np
from collections import defaultdict
from common import mutate
from engine2 import FOLDS
from engine import Rule
from trace_oracle import Traced
from rivals import fit
import i1_trace as T

MAXPLACES = 160


def read(b, view, s, fi):
    p = s if view == 'start' else len(b) - s
    if p < 0 or p >= len(b): return None
    if isinstance(fi, tuple): return bytes(b[p:p + fi[1]])   # a raw string of fi[1] bytes
    r = FOLDS[fi].read(b, p)
    return None if r is None else r[0]


def seed_places(tr, seeds):
    """Per seed: {(view, place, fold): (value, consts, computed others)} from input-to-state on its trace."""
    out = []
    for b in seeds:
        ok, recs, _ = tr(b)
        P = {}
        for sp in T.candidates(b, recs):
            for view, s in (('start', sp.start), ('end', len(b) - sp.start)):
                k = (view, s, sp.fold if sp.fold != -1 else (-1, sp.end - sp.start)); v, c, o = P.get(k, (sp.value, set(), []))
                c |= set(sp.consts); o += [y for _, y in sp.others]; P[k] = (bytes(v) if sp.fold == -1 else v, c, o)
        out.append((b, P))
    return out


class TraceOnly:
    def __init__(self, oracle, seeds, r, say=lambda *a: None):
        self.o, self.r, self.say = oracle, r, say
        S = list(dict.fromkeys(seeds)); self.seeds = S; tr = Traced(oracle)
        per = seed_places(tr, S); keys = set.intersection(*[set(P) for _, P in per]) if per else set()
        self.rules = []; fixed = set()
        for k in sorted(keys, key=lambda k: (k[0], k[1], str(k[2]))):
            view, s, fi = k; vals = [P[k][0] for _, P in per]
            # a number: compared with a constant equal to it; a raw string (no constant flag in the hooks): itself an operand of a string comparison
            if len(set(vals)) == 1 and (isinstance(fi, tuple) or all(P[k][0] in P[k][1] for _, P in per)):
                v = vals[0]
                if (view, s) in fixed: continue
                fixed.add((view, s))
                self.rules.append(Rule('%s at byte %d%s = %r (compared with that constant)' % ('%d raw bytes' % fi[1] if isinstance(fi, tuple) else FOLDS[fi], s, '' if view == 'start' else ' from the end', v),
                                       lambda b, V, view=view, s=s, fi=fi, v=v: read(b, view, s, fi) != v, 'fixed'))
            if isinstance(fi, tuple): continue
            cs = None
            for b, P in per:
                c = {len(b) - y for y in P[k][2]}
                cs = c if cs is None else cs & c
            for c in sorted(cs or ()):
                if not -64 <= c <= 4096: continue
                eq = all(P[k][0] == len(b) - c for b, P in per); le = all(P[k][0] <= len(b) - c for b, P in per)
                if not (eq or le): continue
                rel = '=' if eq else '<='
                self.rules.append(Rule('%s at byte %d%s %s file size - %d (compared with a computed size)' % (FOLDS[fi], s, '' if view == 'start' else ' from the end', rel, c),
                                       lambda b, V, view=view, s=s, fi=fi, c=c, eq=eq: (lambda x: x is None or (x != len(b) - c if eq else x > len(b) - c))(read(b, view, s, fi)), 'length'))
                break
        self.found = len(self.rules); self.prune()

    def prune(self):
        S, r = self.seeds, self.r
        for it in range(4):
            n = min(4000, self.o.left())
            if n < 100 or not self.rules: return
            xs = list(dict.fromkeys(mutate(r.choice(S), S, r) for _ in range(n)))[:self.o.left()]; y = self.o.many(xs)
            for k in self.rules: k.n = k.bad = 0
            for x, ok in zip(xs, y):
                for k in self.rules:
                    if k.viol(x, None): k.n += 1; k.bad += ok
            base = sum(y) / len(y); out = [k for k in self.rules if k.n and k.bad / k.n > min(.4, .7 * base)]
            self.rules = [k for k in self.rules if k not in out]
            if not out: return

    def predict(self, b): return not any(k.viol(b, None) for k in self.rules)


class TraceForest:
    def __init__(self, oracle, seeds, r, say=lambda *a: None):
        self.o, self.r, self.rules = oracle, r, []
        S = list(dict.fromkeys(seeds)); tr = Traced(oracle)
        per = seed_places(tr, S); cnt = defaultdict(int); consts = defaultdict(set)
        for _, P in per:
            for k, (v, c, o) in P.items(): cnt[k] += 1; consts[k] |= c
        self.places = sorted(cnt, key=lambda k: (-cnt[k], str(k)))[:MAXPLACES]; self.consts = {k: consts[k] for k in self.places}
        q = list(S); o = oracle
        while o.left() > 0:
            xs = list(dict.fromkeys(mutate(r.choice(q), q, r) for _ in range(500))); xs = [x for x in xs if x not in o.cache and len(x) < 1 << 16][:o.left()]
            if not xs: break
            for x, k in zip(xs, o.many(xs)):
                if k: q.append(x)
        xs = list(o.cache); self.model = fit(self.feat, xs, [o.cache[x] for x in xs])

    def feat(self, b):
        n = len(b); out = [n]
        for k in self.places:
            v = read(b, *k)
            if isinstance(k[2], tuple): out += [-1 if v is None else float(v.hex() in self.consts[k])]; continue
            out += [-1 if v is None else min(v, 1 << 40), (1 << 20) if v is None else max(-(1 << 20), min(1 << 20, v - n)), float(v in self.consts[k]) if v is not None else -1]
        return out

    def predict(self, b): return self.model([b])[0]
    def scores(self, T): return self.model(T)
