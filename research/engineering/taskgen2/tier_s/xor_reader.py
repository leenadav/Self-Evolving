"""Tier S joint-aware leak reader and gate (CF ruling 18:48Z). DRAFT, to be hashed before use. Reads ONLY the hex of probes_train (no label, no tag, no engine text, no holdout).
For one task: candidate fields = every byte offset from 8 to the longest probe (the body of the public layout; the header 0..6 is fixed by construction in every task and would only add constants);
candidate sets = every XOR of bit 0 over 1, 2 or 3 of those offsets. A set is scored on the probes long enough to hold all of its bytes (at least 30), z = |share(XOR = 1) - 1/2| * sqrt(n_set);
ranked by z descending, ties by sha256 of the set. Hit = the planted field set (the key holder's) ranks first.
Gate: over >= 200 public-draw tasks, FAIL if the Wilson 95% lower bound of the top-1 rate exceeds chance, chance = mean over tasks of 1/(number of ranked sets). A planted-leak control (the old agreement
conditioning: parity true on every witness) is read after the main result and must be detected the same way (lower bound above chance), else the main pass reads NOT TESTED (check was deaf)."""
import hashlib
import itertools
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import vtests as VT   # noqa: E402

MIN_N = 30
START = 8


def rank(hexes, maxk=3, start=START):
    return [sub for z, sub in rank_z(hexes, maxk, start)]


def rank_z(hexes, maxk=3, start=START):
    """[(z, set)] best first; the set order inside equal z is the sha256 order (used only for display, ties are credited as 1/size)."""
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
            res.append((abs(bin(x).count("1") / float(ns) - 0.5) * math.sqrt(ns), sub))
    res.sort(key=lambda r: (-r[0], hashlib.sha256(repr(r[1]).encode()).hexdigest()))
    return res


def task_hit(hexes, true_set):
    """(credit, number of ranked sets). credit = 1/(tie size) if the true set is among the top-z tied sets, else 0 (CF: a tie is not a win)."""
    r = rank_z(hexes)
    if not r:
        return 0.0, 0
    top = r[0][0]
    tied = [s for z, s in r if z == top]
    return (1.0 / len(tied) if tuple(sorted(true_set)) in tied else 0.0), len(r)


ALPHA_LOOK = 0.05 / 3   # one look plus two reserve rounds (CF): Bonferroni one-sided alpha per look
Z_LOOK = statistics.NormalDist().inv_cdf(1 - ALPHA_LOOK)   # 2.1280


def rows_from_pool(out):
    """Gate rows read from the pool files exactly as the arms see them: probes_train.jsonl hex; the true set from keyholder/<id>/claims.json (key holder side)."""
    rows = []
    for tid in sorted(os.listdir(os.path.join(out, "pool"))):
        with open(os.path.join(out, "pool", tid, "probes_train.jsonl")) as f:
            hexes = [json.loads(x)["hex"] for x in f if x.strip()]
        with open(os.path.join(out, "keyholder", tid, "claims.json")) as f:
            rows.append((hexes, tuple(json.load(f)["fields"])))
    return rows


def gate(rows, z=None):
    """rows: [(hexes, true field set)]. chance = max(mean 1/(number of ranked sets), best constant guess: largest share of tasks with the same true set).
    FAIL if the Wilson 95% lower bound of the (tie-credited) top-1 rate exceeds chance. Valid only for n >= 200 (reported)."""
    hits, inv, cnt = 0.0, 0.0, {}
    for hexes, true in rows:
        c, m = task_hit(hexes, true)
        hits += c
        inv += 1.0 / m if m else 0.0
        key = tuple(sorted(true))
        cnt[key] = cnt.get(key, 0) + 1
    n = len(rows)
    z = Z_LOOK if z is None else z
    lo = VT.wilson_lower(hits, n, z)
    chance = max(inv / n, max(cnt.values()) / float(n))
    return {"n": n, "top1": hits, "rate": hits / float(n), "wilson_lower": lo, "chance": chance, "z": z, "n_ge_200": n >= 200, "FAIL": lo > chance}
