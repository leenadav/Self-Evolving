#!/usr/bin/env python3
"""Generic string-presence rules: an OR of a few conjunctions over "contains s" / "does not contain s".

Why it exists: the frozen learner reads fixed offsets near the start and emits ONE conjunction of facts true of every positive.
File formats need three things it lacks: a string anywhere in the head, a negated string, and alternatives. This part adds only
those. It holds no format name, signature or constant: strings are the byte n-grams of the training files themselves.

A rule is a list of conjunctions of (present, s). It matches when some conjunction holds entirely; [] never matches.
Learning is greedy sequential covering counted in SITES, not files, so one site with many files cannot carry a conjunction.
Standard library only, deterministic (ties: gain, then shorter, then byte order).
"""
import math
from array import array

NS = (3, 5, 8)      # n-gram lengths, picked on the FILETYPE-0 sample (development data)
MIN_SITES = 4        # an alternative must rest on positives of at least this many sites; features() also uses it as a floor on ROWS
MAX_CONJ = 5
MAX_ATOMS = 8
SIEVE = 26           # log2 of the counting buckets; changes memory use only


def grams(m):
    return {m[i:i + n] for n in NS for i in range(len(m) - n + 1)}


def holds(rule, m):
    return any(all((s in m) == bool(p) for p, s in conj) for conj in rule)


def _bits(x):
    while x:
        low = x & -x
        yield low.bit_length() - 1
        x ^= low


class Sites:
    """Distinct sites of a row mask, cached per call site by popcounts over per-site masks."""

    def __init__(self, sites):
        by = {}
        for i, s in enumerate(sites):
            by[s] = by.get(s, 0) | (1 << i)
        self.m = list(by.values())

    def n(self, mask):
        return sum(1 for s in self.m if s & mask)


def features(msgs, pos, neg):
    """{row mask: string} over training rows; strings with the same mask are one feature, kept as its middle-length member."""
    np, nn = pos.bit_count(), neg.bit_count()
    lo = max(MIN_SITES, 0.03 * min(np, nn))
    # a sieve to save memory: a bucket counts at least as many rows as any string in it, so no string that reaches lo is skipped
    seen = array("H", bytes(2 << SIEVE))
    for i in _bits(pos | neg):
        for g in grams(msgs[i]):
            h = hash(g) & (1 << SIEVE) - 1
            if seen[h] < 65535:
                seen[h] += 1
    index = {}
    for i in _bits(pos | neg):
        b = 1 << i
        for g in grams(msgs[i]):
            if seen[hash(g) & (1 << SIEVE) - 1] >= lo:
                index[g] = index.get(g, 0) | b
    full = pos | neg
    best = {}
    for g, m in index.items():
        c = m.bit_count()
        if c < lo or m == full:
            continue
        k = (abs(len(g) - 4), g)
        if m not in best or k < best[m][0]:
            best[m] = (k, g)
    return [(m, g) for m, (_, g) in best.items()]


def candidates(msgs, pos, neg):
    fs = features(msgs, pos, neg)
    full = pos | neg
    out = [(m, 1, g) for m, g in fs] + [(full & ~m, 0, g) for m, g in fs]
    out.sort(key=lambda c: (-c[1], len(c[2]), c[2]))
    return out


def vote(rules, m):
    """Majority of the rules learned on different subsets of the training sites."""
    return 2 * sum(holds(r, m) for r in rules) > len(rules)


def learn_vote(msgs, sites, pos, neg, parts=5, **kw):
    """One rule per left-out fifth of the training SITES (sha256 order), for a majority vote."""
    import hashlib
    part = {s: int(hashlib.sha256(("part:" + s).encode()).hexdigest(), 16) % parts for s in set(sites)}
    cands = candidates(msgs, pos, neg)
    out = []
    for k in range(parts):
        keep = sum(1 << i for i in _bits(pos | neg) if part[sites[i]] != k)
        out.append(learn(msgs, sites, pos & keep, neg & keep, cands=cands, **kw))
    return out


def learn(msgs, sites, pos, neg, max_conj=MAX_CONJ, max_atoms=MAX_ATOMS, min_sites=MIN_SITES, cands=None):
    """msgs/sites: sequences indexed by row; pos/neg: training row masks."""
    S = Sites(sites)
    cands = candidates(msgs, pos, neg) if cands is None else cands
    todo, rule = pos, []
    while todo and len(rule) < max_conj:
        p, n, conj = todo, neg, []
        while n and len(conj) < max_atoms:
            base = math.log2(p.bit_count() / (p.bit_count() + n.bit_count()))
            best = None
            for m, sign, g in cands:
                a = (p & m).bit_count()
                if not a:
                    continue
                gain = a * (math.log2((a + 0.0) / (a + (n & m).bit_count())) - base)
                if best is None or gain > best[0] + 1e-9:
                    best = (gain, m, sign, g)
            if best is None or best[0] <= 0:
                break
            conj.append((best[2], best[3]))
            p &= best[1]
            n &= best[1]
        if n or S.n(p) < min_sites:       # still accepts a known negative, or rests on too few sites: stop, never force
            break
        rule.append(tuple(conj))
        todo &= ~p
    return rule
