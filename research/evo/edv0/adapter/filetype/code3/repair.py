"""Self-correction of a learned rule: keep what still holds, narrow what made mistakes, add what was missed.

An old alternative that accepts a file now known to be wrong gets further "contains" / "does not contain" conditions until it accepts none; if that is not
possible, or too few sites are left behind it, it is dropped. Positives no alternative covers are then learned as new alternatives, as in strings.learn.
Same measure, limits and tie order as strings.learn; nothing here names a format.
"""
import hashlib
import math

import strings

MAX_CONJ, MAX_ATOMS = 8, 10     # strings.learn has 5 and 8: room for three new alternatives and two more conditions


def _narrow(conj, p, n, cands, limit):
    """Add conditions, best gain first, until no known negative is accepted. Returns (conjunction, positives, negatives left)."""
    conj = list(conj)
    while n and p and len(conj) < limit:
        base = math.log2(p.bit_count() / (p.bit_count() + n.bit_count()))
        best = None
        for m, sign, g in cands:
            a = (p & m).bit_count()
            if a:
                gain = a * (math.log2(a / (a + (n & m).bit_count())) - base)
                if best is None or gain > best[0] + 1e-9:
                    best = (gain, m, sign, g)
        if best is None or best[0] <= 0:
            break
        conj.append((best[2], best[3]))
        p &= best[1]
        n &= best[1]
    return tuple(conj), p, n


def repair(rule, msgs, sites, pos, neg, cands):
    S, out, todo = strings.Sites(sites), [], pos
    rows = list(strings._bits(pos | neg))
    for conj in rule:
        hit = sum(1 << i for i in rows if strings.holds([conj], msgs[i]))
        new, p, n = _narrow(conj, pos & hit, neg & hit, cands, MAX_ATOMS)
        if not n and S.n(p) >= strings.MIN_SITES:
            out.append(new)
            todo &= ~p
    while todo and len(out) < MAX_CONJ:
        new, p, n = _narrow((), todo, neg, cands, strings.MAX_ATOMS)
        if n or S.n(p) < strings.MIN_SITES:
            break
        out.append(new)
        todo &= ~p
    return out


def correct(rules, msgs, sites, pos, neg):
    """The corrected voters: every old one repaired, plus as many learned afresh; a strict majority of all of them decides (strings.vote).
    Each works on the training sites it is allowed to see: the same fifths as strings.learn_vote, whose rules the fresh ones equal."""
    parts = len(rules)
    part = {s: int(hashlib.sha256(("part:" + s).encode()).hexdigest(), 16) % parts for s in set(sites)}
    cands = strings.candidates(msgs, pos, neg)
    old, new = [], []
    for k, r in enumerate(rules):
        keep = sum(1 << i for i in strings._bits(pos | neg) if part[sites[i]] != k)
        old.append(repair(r, msgs, sites, pos & keep, neg & keep, cands))
        new.append(strings.learn(msgs, sites, pos & keep, neg & keep, cands=cands))
    return old + new
