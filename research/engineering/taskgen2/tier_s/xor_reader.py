"""Tier S joint-aware leak reader and gate (CF ruling 18:48Z). DRAFT, to be hashed before use. Reads ONLY the hex of probes_train (no label, no tag, no engine text, no holdout).
For one task: candidate fields = every byte offset from 8 to the longest probe (the body of the public layout; the header 0..6 is fixed by construction in every task and would only add constants);
candidate sets = every XOR of bit 0 over 1, 2 or 3 of those offsets. A set is scored on the probes long enough to hold all of its bytes (at least 30), z = |share(XOR = 1) - 1/2| * sqrt(n_set);
ranked by z descending, ties by sha256 of the set. Hit = the planted field set (the key holder's) ranks first.
Gate: over >= 200 public-draw tasks, FAIL if the Wilson 95% lower bound of the top-1 rate exceeds chance, chance = mean over tasks of 1/(number of ranked sets). A planted-leak control (the old agreement
conditioning: parity true on every witness) is read after the main result and must be detected the same way (lower bound above chance), else the main pass reads NOT TESTED (check was deaf)."""
import hashlib
import itertools
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import vtests as VT   # noqa: E402

MIN_N = 30
START = 8


def rank(hexes, maxk=3, start=START):
    ms = [bytes.fromhex(h) for h in hexes]
    L = max(len(m) for m in ms)
    offs = list(range(start, L))
    col = {o: 0 for o in offs}
    have = {o: 0 for o in offs}
    for i, m in enumerate(ms):
        for o in offs:
            if o < len(m):
                have[o] |= 1 << i
                if m[o] & 1:
                    col[o] |= 1 << i
    res = []
    for k in range(1, maxk + 1):
        for sub in itertools.combinations(offs, k):
            h, x = -1, 0
            for o in sub:
                h &= have[o]
                x ^= col[o]
            x &= h
            ns = bin(h).count("1")
            if ns < MIN_N:
                continue
            z = abs(bin(x).count("1") / float(ns) - 0.5) * math.sqrt(ns)
            res.append((-z, hashlib.sha256(repr(sub).encode()).hexdigest(), sub))
    res.sort()
    return [r[2] for r in res]


def task_hit(hexes, true_set):
    r = rank(hexes)
    return (bool(r) and r[0] == tuple(sorted(true_set))), len(r)


def gate(rows, z=1.96):
    """rows: [(hexes, true field set)]. Returns {n, top1, rate, wilson_lower, chance, FAIL}."""
    hits, inv = 0, 0.0
    for hexes, true in rows:
        ok, m = task_hit(hexes, true)
        hits += ok
        inv += 1.0 / m
    n = len(rows)
    lo = VT.wilson_lower(hits, n)
    chance = inv / n
    return {"n": n, "top1": hits, "rate": hits / float(n), "wilson_lower": lo, "chance": chance, "FAIL": lo > chance}
