#!/usr/bin/env python3
"""HEADROOM-2 census (dev only, NOT COUNTED, SELECTED-ON): can fable-b0's rejected design values be derived from other bytes of
the same message? Rule: edv0/phase3/HEADROOM2_RULE.md (its sha is given with --rule and pinned in the output).

For each family F, outer fold k and conjunction C of fable-b0's fold rule (rebuilt as pre1_run.outer does), relations of six
fixed generic classes are fitted on T(C) = F's training-fold positives that C accepts (tested: >= 2 rows from >= 2 units, >= 2
distinct (inputs, target) tuples). A rejected test-fold row is reachable by class X when, for some C, every atom of C that
fails on it is a value slot (b / e / bm) and every such slot has a fitted class-X relation that holds on the row.
Counts only (rows, groups, families with D04/D13/D14 pooled, '!' and other rows that the same relations accept); no bytes,
ids or relation parameters are written.

  python3 headroom2.py count --fable-dev DIR --design-traffic F --b0-result F --rule HEADROOM2_RULE.md --out NEW
  python3 headroom2.py run   ... --count NEW/headroom2_count.json --out NEW2
count is label-free (rows of any label each class would change; RT-21 H6, floor 8); run needs that file and reports the
labelled split only for classes at or above the floor.
"""
import argparse
import collections
import itertools
import json
import os
import sys
import time
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pre1_run as P  # noqa: E402  (pins, setup, outer fold rules, b0 check; unchanged)

R = P.R
CLASSES = ("a_count", "b_length", "b2_tlvlen", "c_checksum", "d_bitsplit", "e_fd", "f_copy")
FITTED = ("a_count", "b_length", "c_checksum", "d_bitsplit", "e_fd", "f_copy")   # classes fitted on value slots
RULE_SHA = "2faae54a58ace100072d4c2dad3206c5afebd2c584ea762261ab5ded104513c9"   # HEADROOM2_RULE rev 0.3
FLOOR = 8                  # label-free floor (RT-21 H6; PRE-1's 8)
VALUE = ("b", "e", "bm")
ABS = tuple(("a", i) for i in range(64))
END = tuple(("z", i) for i in range(8))
POSITIONS = ABS + END
POOLED = P.NO_FAMILY_LINE


# ---------------------------------------------------------------- helpers

def tindex(a, m):
    """Target byte index of value atom a in m, or None if m is too short (the atom then holds)."""
    if a[0] in ("b", "bm"):
        return a[1] if a[1] < len(m) else None
    j = len(m) - 1 - a[1]
    return j if j >= 0 else None


def at(m, p):
    i = p[1] if p[0] == "a" else len(m) - 1 - p[1]
    return m[i] if 0 <= i < len(m) else None


def pidx(m, p):
    i = p[1] if p[0] == "a" else len(m) - 1 - p[1]
    return i if 0 <= i < len(m) else None


def tested(rows, units, tuples):
    return len(rows) >= 2 and len(set(units)) >= 2 and len(set(tuples)) >= 2


def items(seg, s):
    return sum(1 for x in seg.split(bytes([s])) if x)


def crc_generic(data, width, poly, init, refin, refout, xorout):
    top, mask = 1 << (width - 1), (1 << width) - 1
    c = init
    for byte in data:
        if refin:
            byte = int("{:08b}".format(byte)[::-1], 2)
        c ^= byte << (width - 8)
        for _ in range(8):
            c = ((c << 1) ^ poly) & mask if c & top else (c << 1) & mask
    if refout:
        c = int(("{:0%db}" % width).format(c)[::-1], 2)
    return c ^ xorout


def inet16(data):
    if len(data) % 2:
        data = data + b"\0"
    s = sum(int.from_bytes(data[i:i + 2], "big") for i in range(0, len(data), 2))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


WIDE = {  # generic checksum algorithms (RULE 3c); value width in bytes
    "inet16": (2, inet16),
    "crc8": (1, lambda d: crc_generic(d, 8, 0x07, 0, False, False, 0)),
    "crc16arc": (2, lambda d: crc_generic(d, 16, 0x8005, 0, True, True, 0)),
    "crc16ccitt": (2, lambda d: crc_generic(d, 16, 0x1021, 0xFFFF, False, False, 0)),
    "crc16modbus": (2, lambda d: crc_generic(d, 16, 0x8005, 0xFFFF, True, True, 0)),
    "crc16kermit": (2, lambda d: crc_generic(d, 16, 0x1021, 0, True, True, 0)),
    "crc32": (4, lambda d: zlib.crc32(d) & 0xFFFFFFFF),
}


# ---------------------------------------------------------------- relation classes
# Each fitter gets (rows, units, t_of) with t_of[r] the target index in rows[r] (never None) and returns a list of relations;
# each relation is a predicate rel(m, t) -> bool (holds on a message with target index t, inputs present).

def fit_count(rows, units, t_of):
    out = []
    tg = [m[t] for m, t in zip(rows, t_of)]
    for s in range(256):
        n = [items(m[t + 1:], s) for m, t in zip(rows, t_of)]
        c = {v - x for v, x in zip(tg, n)}
        if len(c) == 1 and tested(rows, units, list(zip(n, tg))):
            c0 = c.pop()
            out.append(lambda m, t, s=s, c0=c0: m[t] == c0 + items(m[t + 1:], s))
    for size in range(2, 17):
        c = {len(m) - v * size for m, v in zip(rows, tg)}
        if len(c) == 1 and tested(rows, units, [(len(m), v) for m, v in zip(rows, tg)]):
            c0 = c.pop()
            out.append(lambda m, t, size=size, c0=c0: m[t] * size == len(m) - c0)
    return out


def _field(m, start, w, order):
    if start < 0 or start + w > len(m):
        return None
    return int.from_bytes(m[start:start + w], order)


def fit_length(rows, units, t_of):
    out = []
    for dw, w, order in ((0, 1, "big"), (-1, 2, "big"), (0, 2, "big"), (-1, 2, "little"), (0, 2, "little")):
        v = [_field(m, t + dw, w, order) for m, t in zip(rows, t_of)]
        if None in v:
            continue
        c = {len(m) - x for m, x in zip(rows, v)}
        if len(c) == 1 and tested(rows, units, [(len(m), x) for m, x in zip(rows, v)]):
            c0 = c.pop()
            out.append(lambda m, t, dw=dw, w=w, order=order, c0=c0: _field(m, t + dw, w, order) == len(m) - c0)
    return out


def fit_checksum(rows, units, t_of):
    """8-bit sum/xor over a span in 0-63 with a check byte at another position (constant k), the target inside the span or
    the check byte; plus WIDE algorithms (k = 0) over [s0, s1), s0 in 0-8, the field directly after the span or at the end."""
    out = []
    n = len(rows)
    minlen = min(len(m) for m in rows)
    hi = min(64, minlen)
    A = np.array([list(m[:hi]) for m in rows], dtype=np.int64)                     # n x hi
    csum = np.concatenate([np.zeros((n, 1), np.int64), np.cumsum(A, axis=1)], axis=1)
    cx = np.zeros((n, hi + 1), np.int64)
    for i in range(hi):
        cx[:, i + 1] = cx[:, i] ^ A[:, i]
    chk_pos = [p for p in POSITIONS if all(pidx(m, p) is not None for m in rows)]
    C = np.array([[at(m, p) for p in chk_pos] for m in rows], dtype=np.int64)       # n x |chk|
    cidx = [[pidx(m, p) for p in chk_pos] for m in rows]
    tset = set(t_of)
    var = [len(set(m[i] for m in rows)) > 1 for i in range(hi)]
    colvar = np.any(C != C[0:1, :], axis=0) if len(chk_pos) else np.zeros(0, bool)
    for s0 in range(hi):
        for s1 in range(s0 + 1, hi + 1):
            for op, cum in (("sum", csum), ("xor", cx)):
                val = (cum[:, s1] - cum[:, s0]) % 256 if op == "sum" else cum[:, s1] ^ cum[:, s0]
                K = (C - val[:, None]) % 256 if op == "sum" else C ^ val[:, None]
                const = np.all(K == K[0:1, :], axis=0)
                if not any(var[s0:s1]):
                    const &= colvar
                for ci in np.nonzero(const)[0]:
                    p = chk_pos[ci]
                    idxs = {cidx[r][ci] for r in range(n)}
                    if any(s0 <= x < s1 for x in idxs):
                        continue                                    # check byte inside the span
                    covers = all(s0 <= t < s1 for t in t_of) or all(cidx[r][ci] == t_of[r] for r in range(n))
                    if not covers or not tset:
                        continue
                    tup = [tuple(rows[r][s0:s1]) + (int(C[r, ci]),) for r in range(n)]
                    if not tested(rows, units, tup):
                        continue
                    if not (any(var[s0:s1]) or len(set(int(x) for x in C[:, ci])) > 1):
                        continue
                    k = int(K[0, ci])
                    out.append(_mk8(op, s0, s1, p, k))
    for name, s0, x, mode, w, order in _wide_fits(tuple(rows), tuple(units)):
        fn = WIDE[name][1]
        if all(_wide_covers(m, t, w, s0, x, mode) for m, t in zip(rows, t_of)):
            out.append(_mkwide(fn, w, s0, x, mode, order))
    return out


def _wide_span(m, w, x, mode):
    s1 = x if mode == "after" else len(m) - w - x
    f0 = s1 if mode == "after" else len(m) - w
    return s1, f0


def _wide_covers(m, t, w, s0, x, mode):
    s1, f0 = _wide_span(m, w, x, mode)
    return s0 <= t < s1 or f0 <= t < f0 + w


_WIDE_CACHE = {}


def _wide_fits(rows, units):
    """WIDE checksum relations that hold and are tested on rows (target-agnostic; cached per training set)."""
    key = (rows, units)
    if key in _WIDE_CACHE:
        return _WIDE_CACHE[key]
    out = []
    minlen = min(len(m) for m in rows)
    for name, (w, fn) in WIDE.items():
        for s0 in range(0, 9):
            for mode in ("after", "end"):
                for x in (range(s0 + 1, minlen - w + 1) if mode == "after" else range(0, 5)):
                    orders, tup = set(), []
                    for m in rows:
                        s1, f0 = _wide_span(m, w, x, mode)
                        if s1 <= s0 or f0 + w > len(m):
                            break
                        v, got = fn(m[s0:s1]), m[f0:f0 + w]
                        if v.to_bytes(w, "big") == got:
                            orders.add("big")
                        elif v.to_bytes(w, "little") == got:
                            orders.add("little")
                        else:
                            break
                        tup.append(bytes(m[s0:f0 + w]))
                    else:
                        if len(orders) == 1 and tested(rows, units, tup):
                            out.append((name, s0, x, mode, w, orders.pop()))
    _WIDE_CACHE[key] = out
    return out


def _mk8(op, s0, s1, p, k):
    def rel(m, t):
        if len(m) < s1:
            return False
        c = at(m, p)
        ci = pidx(m, p)
        if c is None or s0 <= ci < s1 or not (s0 <= t < s1 or ci == t):
            return False
        seg = m[s0:s1]
        if op == "sum":
            return (sum(seg) + k) % 256 == c
        v = 0
        for b in seg:
            v ^= b
        return v ^ k == c
    return rel


def _mkwide(fn, w, s0, x, mode, order):
    def rel(m, t):
        s1, f0 = _wide_span(m, w, x, mode)
        if s1 <= s0 or f0 + w > len(m) or not (s0 <= t < s1 or f0 <= t < f0 + w):
            return False
        return fn(m[s0:s1]).to_bytes(w, order) == m[f0:f0 + w]
    return rel


def fit_bitsplit(rows, units, t_of):
    out = []
    vals = [m[t] for m, t in zip(rows, t_of)]
    for b in range(2, 7):
        mask = (1 << b) - 1
        highs, lows = {v >> b for v in vals}, {v & mask for v in vals}
        if len(highs) >= 2 and len(lows) >= 2 and tested(rows, units, vals):
            out.append(lambda m, t, b=b, mask=mask, highs=frozenset(highs), lows=frozenset(lows):
                       (m[t] >> b) in highs and (m[t] & mask) in lows)
    return out


def _inputs(rows, t_of):
    """Positions present in every row and never equal to the target index."""
    return [p for p in POSITIONS if all(pidx(m, p) is not None and pidx(m, p) != t for m, t in zip(rows, t_of))]


def fit_fd(rows, units, t_of):
    out = []
    tg = np.array([m[t] for m, t in zip(rows, t_of)], dtype=np.int64)
    ins = _inputs(rows, t_of)
    X = {p: np.array([at(m, p) for m in rows], dtype=np.int64) for p in ins}
    for p in ins:
        x = X[p]
        for op in ("add", "xor"):
            k = (tg - x) % 256 if op == "add" else tg ^ x
            if np.all(k == k[0]) and tested(rows, units, list(zip(x.tolist(), tg.tolist()))):
                out.append(_mkfd1(op, p, int(k[0])))
    for p, q in itertools.combinations(ins, 2):
        x, y = X[p], X[q]
        for op in ("and", "or", "xorxy", "addxy"):
            if op == "addxy":
                k = (tg - x - y) % 256
                ok = np.all(k == k[0])
            else:
                f = x & y if op == "and" else (x | y if op == "or" else x ^ y)
                ok = np.all(f == tg)
                k = np.zeros(1, np.int64)
            if ok and tested(rows, units, list(zip(x.tolist(), y.tolist(), tg.tolist()))):
                out.append(_mkfd2(op, p, q, int(k[0])))
    return out


def fit_lookup(rows, units, t_of):
    """Truth-table lookup on one other byte (printed only; it can only output values seen in T(C))."""
    out = []
    for p in _inputs(rows, t_of):
        table = {}
        ok = True
        for m, t in zip(rows, t_of):
            x = at(m, p)
            if table.setdefault(x, m[t]) != m[t]:
                ok = False
                break
        if ok and len(table) >= 2 and tested(rows, units, list(table.items())):
            out.append(lambda m, t, p=p, table=dict(table): at(m, p) in table and table[at(m, p)] == m[t])
    return out


def _mkfd1(op, p, k):
    def rel(m, t):
        x = at(m, p)
        if x is None or pidx(m, p) == t:
            return False
        return m[t] == ((x + k) % 256 if op == "add" else x ^ k)
    return rel


def _mkfd2(op, p, q, k):
    def rel(m, t):
        x, y = at(m, p), at(m, q)
        if x is None or y is None or t in (pidx(m, p), pidx(m, q)):
            return False
        v = {"and": x & y, "or": x | y, "xorxy": x ^ y, "addxy": (x + y + k) % 256}[op]
        return m[t] == v
    return rel


def fit_copy(rows, units, t_of):
    out = []
    tg = [m[t] for m, t in zip(rows, t_of)]
    for p in _inputs(rows, t_of):
        x = [at(m, p) for m in rows]
        if x == tg and tested(rows, units, x):
            out.append(lambda m, t, p=p: pidx(m, p) is not None and pidx(m, p) != t and at(m, p) == m[t])
    for b in range(256):
        for win in ("suffix", "all"):
            n = [(m[t + 1:] if win == "suffix" else m[:t] + m[t + 1:]).count(b) for m, t in zip(rows, t_of)]
            c = {v - x for v, x in zip(tg, n)}
            if len(c) == 1 and tested(rows, units, list(zip(n, tg))):
                c0 = c.pop()
                out.append(lambda m, t, b=b, win=win, c0=c0:
                           m[t] == c0 + (m[t + 1:] if win == "suffix" else m[:t] + m[t + 1:]).count(b))
    return out


FITTERS = {"a_count": fit_count, "b_length": fit_length, "c_checksum": fit_checksum, "d_bitsplit": fit_bitsplit,
           "e_fd": fit_fd, "f_copy": fit_copy}


# ---------------------------------------------------------------- census

VARIANTS = ("real", "strict", "control")   # CF tier-1: tier 2 (T >= 4 rows, >= 3 units) and the derangement control


def fit_slot(T, a, which=FITTED):
    """({class: [relations]}, lookup relations, strict?) for value atom a on training rows T = [(unit, msg)]."""
    rows, units, t_of = [], [], []
    for u, m in T:
        t = tindex(a, m)
        if t is not None:
            rows.append(m)
            units.append(u)
            t_of.append(t)
    if len(rows) < 2:
        return {c: [] for c in which}, [], False
    rel = {c: FITTERS[c](rows, units, t_of) for c in which}
    return rel, fit_lookup(rows, units, t_of), len(rows) >= 4 and len(set(units)) >= 3


def control_rows(T, a):
    """CF control: T with each row's target byte replaced by the same slot's byte of its deranged partner (a training
    positive of the same family and fold); rows whose partner lacks the byte are dropped."""
    out = []
    for u, m, pm in T:
        t, tp = tindex(a, m), tindex(a, pm)
        if t is None or tp is None:
            continue
        out.append((u, m[:t] + bytes([pm[tp]]) + m[t + 1:]))
    return out


def derangement(n, seed):
    import random
    order = list(range(n))
    random.Random(seed).shuffle(order)
    part = [0] * n
    for i in range(n):
        part[order[i]] = order[(i + 1) % n]
    return part


def row_slots(conj, m, tr, holds):
    """(failing slot atoms: value atoms b / e / bm and tlv length sets tlvL, failing other atoms) of conj on m."""
    fv, fo = [], []
    for ai, a in enumerate(conj):
        if not holds(a, m, tr):
            (fv if a[0] in VALUE or a[0] == "tlvL" else fo).append(ai)
    return fv, fo


def slot_classes(rule, k, ci, ai, msg, tr, Tc, Tctl, cache, holds):
    """{variant: classes under which failing slot (ci, ai) is reachable on msg}, lookup?. tlvL (TLV-LEN-OPEN, RULE 3b2):
    reachable when the payload tiles under the atom's grammars (always, since tlvL is vacuous otherwise); it fits nothing,
    so it is the same in the strict tier and absent from the control."""
    a = rule[ci][ai]
    if a[0] == "tlvL":
        sc = {"b2_tlvlen"} if holds(("tlv", a[1]), msg, tr) else set()
        return {"real": sc, "strict": sc, "control": set()}, False
    key = (k, ci, ai)
    if key not in cache:
        cache[key] = (fit_slot(Tc[ci], a), fit_slot(control_rows(Tctl[ci], a), a))
    (rels, lk, strict), (crels, _, _) = cache[key]
    t = tindex(a, msg)
    if t is None:
        return {v: set() for v in VARIANTS}, False
    real = {c for c in FITTED if any(r(msg, t) for r in rels[c])}
    ctl = {c for c in FITTED if any(r(msg, t) for r in crels[c])}
    return {"real": real, "strict": real if strict else set(), "control": ctl}, any(r(msg, t) for r in lk)


def family_census(B, nested, F, pick, holds, rule_sha=None):
    """Per family: (records of rejected test-fold rows, {unit: [True | record] per test-fold positive row}, fitted-slot
    tallies {class: (F, fold, conj, slot) triples with >= 1 fitted relation})."""
    import hashlib
    from core import bits
    recs, units = [], collections.defaultdict(list)
    cache = {}
    posm = B.label_mask[F]
    for k, (rule, pos, idx, test, train) in enumerate(P.outer(B, nested, F, pick)):
        acc = B.U.rule_mask(rule, test) if rule else 0
        for i in bits(test & posm & acc):
            units[B.unit[i]].append(True)
        if not rule:
            for i in bits(test & posm):
                units[B.unit[i]].append(False)
            continue
        seed = int(hashlib.sha256(("HEADROOM-2|%s|%s|%d" % (rule_sha or RULE_SHA, R.tok(F), k)).encode()).hexdigest(), 16)
        part = derangement(len(idx), seed)
        partner = {i: idx[part[n]] for n, i in enumerate(idx)}
        idxm = sum(1 << i for i in idx)
        Tc, Tctl = [], []
        for conj in rule:
            cm = B.U.conj_mask(conj, idxm)
            sel = [i for i in idx if cm >> i & 1]
            Tc.append([(B.unit[i], B.U.msgs[i]) for i in sel])
            Tctl.append([(B.unit[i], B.U.msgs[i], B.U.msgs[partner[i]]) for i in sel])
        for i in bits(test & ~acc):
            msg, tr = B.U.msgs[i], B.U.trs[i]
            per_conj = []
            for ci, conj in enumerate(rule):
                fv, fo = row_slots(conj, msg, tr, holds)
                per_conj.append((len(fv) + len(fo), ci, fv, fo))
            closest = min(per_conj)
            reach = {v: set() for v in VARIANTS}
            pairs = {v: set() for v in VARIANTS}
            lookup, mixed_val = False, set()
            for _, ci, fv, fo in per_conj:
                if not fv:
                    continue
                sets, lks = [], []
                for ai in fv:
                    sc, lk = slot_classes(rule, k, ci, ai, msg, tr, Tc, Tctl, cache, holds)
                    sets.append(sc)
                    lks.append(lk)
                if fo:
                    if ci == closest[1]:
                        mixed_val = set.intersection(*[x["real"] for x in sets])
                    continue
                lookup = lookup or all(lks)
                for v in VARIANTS:
                    vs = [x[v] for x in sets]
                    reach[v] |= set.intersection(*vs)
                    for x, y in itertools.combinations(CLASSES, 2):
                        if all(sc & {x, y} for sc in vs):
                            pairs[v].add(x + "+" + y)
                    if all(vs):
                        pairs[v].add("any")
            kind = "pos" if posm >> i & 1 else ("bang" if B.bang >> i & 1 else "other")
            ck = "value_only" if closest[2] and not closest[3] else ("mixed" if closest[2] and closest[3] else "other")
            recs.append({"kind": kind, "unit": B.unit[i], "reach": reach["real"], "pairs": pairs["real"],
                         "reach_strict": reach["strict"], "pairs_strict": pairs["strict"],
                         "reach_control": reach["control"], "pairs_control": pairs["control"], "lookup": lookup,
                         "closest": ck, "closest_tlvL_only": bool(closest[2]) and not closest[3] and all(
                             rule[closest[1]][ai][0] == "tlvL" for ai in closest[2]),
                         "mixed_value": mixed_val if ck == "mixed" else set()})
            if kind == "pos":
                units[B.unit[i]].append(recs[-1])
    fitted = collections.Counter()
    for (rels, _, _), _c in cache.values():
        for c in FITTED:
            fitted[c] += int(bool(rels[c]))
    return recs, dict(units), dict(fitted)


def _hit(name, r, v="real"):
    sfx = "" if v == "real" else "_" + v
    if name == "lookup_only":
        return r["lookup"] if v == "real" else False
    if name == "any" or "+" in name:
        return name in r["pairs" + sfx]
    return name in r["reach" + sfx]


def names():
    return list(CLASSES) + ["any"] + ["%s+%s" % p for p in itertools.combinations(CLASSES, 2)] + ["lookup_only"]


def opened(lf, lf_ctl):
    """RULE 4 (rev 0.3): a class or pair opens when its label-free rows are >= FLOOR and >= its control's + FLOOR."""
    return [n for n in names() if lf[n] >= FLOOR and lf[n] >= lf_ctl.get(n, 0) + FLOOR]


def label_free(per_fam, v="real"):
    """RT-21 H6: rows of any label whose decision a class would change (no label is read)."""
    return {n: sum(1 for recs, _, _ in per_fam.values() for r in recs if _hit(n, r, v)) for n in names()}


def _side(per_fam, name, v):
    tp = bang = other = 0
    for recs, _, _ in per_fam.values():
        for r in recs:
            if _hit(name, r, v):
                if r["kind"] == "pos":
                    tp += 1
                elif r["kind"] == "bang":
                    bang += 1
                else:
                    other += 1
    return {"tp_rows": tp, "bang_rows": bang, "other_rows": other}


def summarise(per_fam, did, open_names):
    """Labelled counts for the classes that passed the label-free floor; families pooled for D04/D13/D14."""
    def fam_key(ft):
        return "D04+D13+D14" if did[ft] in POOLED else did[ft]
    out = {}
    for name in open_names:
        tp, fams, bang, other, sole, mixed, groups = 0, collections.Counter(), 0, 0, 0, 0, 0
        for ft, (recs, units, _) in per_fam.items():
            for r in recs:
                if r["kind"] == "pos" and r["closest"] == "mixed":
                    mv = r["mixed_value"]
                    mixed += int(name in mv if name in CLASSES else (bool(mv) if name == "any" else False))
                if not _hit(name, r):
                    continue
                if r["kind"] == "pos":
                    tp += 1
                    fams[fam_key(ft)] += 1
                    sole += int(r["closest"] == "value_only")
                elif r["kind"] == "bang":
                    bang += 1
                else:
                    other += 1
            for u, sts in units.items():              # E4: a group counts when all its positive rows are accepted or hit
                if any(s is not True for s in sts) and all(s is True or (s is not False and _hit(name, s)) for s in sts):
                    groups += 1
        top = max(fams.values()) if fams else 0
        ctl = _side(per_fam, name, "control")
        out[name] = {"tp_rows": tp, "tp_groups_e4": groups, "families": dict(sorted(fams.items())),
                     "n_families": len(fams), "tp_rows_without_top_family": tp - top, "bang_rows": bang,
                     "other_rows": other, "tp_closest_value_only": sole, "mixed_value_part_derivable": mixed,
                     "strict_tier": _side(per_fam, name, "strict"), "control": ctl,
                     "top_family_flag": bool(tp) and top * 2 > tp,
                     "dropped": tp < FLOOR or bang > tp or tp <= ctl["tp_rows"]}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("count", "run"))
    ap.add_argument("--count")
    for k in ("--fable-dev", "--design-traffic", "--b0-result", "--rule", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit("out exists: refused (one run)")
    fable_dev = os.path.abspath(a.fable_dev)
    if R.sha(a.design_traffic) != R.DESIGN_SHA or R.sha(a.b0_result) != R.B0_DESIGN_SHA:
        raise SystemExit("design traffic or b0 result is not the pinned file: refused")
    if R.tree_sha(fable_dev) != R.FABLE_DEV_TREE_SHA:
        raise SystemExit("fable_dev is not the pinned learner: refused")
    if R.sha(a.rule) != RULE_SHA:
        raise SystemExit("RULE is not HEADROOM2_RULE rev 0.3: refused")
    pins = {"headroom2_sha256": R.sha(os.path.abspath(__file__)), "pre1_run_sha256": R.sha(P.__file__),
            "rule_sha256": R.sha(a.rule), "lsk_run_sha256": R.sha(R.__file__), "design_traffic_sha256": R.DESIGN_SHA,
            "b0_result_sha256": R.B0_DESIGN_SHA, "fable_dev_tree_sha256": R.FABLE_DEV_TREE_SHA}
    with open(a.b0_result) as f:
        b0 = json.load(f)["conservative"]["result"]
    picks = b0["picks"][R.POINT]
    t0 = time.time()
    B, nested = R.setup(fable_dev, a.design_traffic)
    P._W.update(B=B, nested=nested)
    from core import holds
    toks = sorted((R.tok(F) for F in B.targets), key=lambda t: P.DIDS[t])
    a1 = {}
    for F in B.targets:
        ft = R.tok(F)
        ms, ts = [], []
        for rule, pos, idx, test, train in P.outer(B, nested, F, picks[ft]):
            ts.append(test)
            ms.append(B.U.rule_mask(rule, test) if rule else 0)
        a1[ft] = P.score(B, ft, ms, ts)
    void = P.b0_void(toks, a1, b0)
    os.makedirs(a.out)
    if void:
        P._write(a.out, "headroom2.json", {"pins": pins, "outcome": "VOID", "a1_differs_from_b0": void})
        return 0
    c = {}
    if a.mode == "run":
        if not a.count:
            raise SystemExit("run needs --count (the label-free count): refused")
        with open(a.count) as f:
            c = json.load(f)
        if c.get("mode") != "count" or c.get("pins") != pins:
            raise SystemExit("--count is not the label-free count of this code, RULE and inputs: refused")
    per = {}
    for F in B.targets:
        per[R.tok(F)] = family_census(B, nested, F, picks[R.tok(F)], holds, RULE_SHA)
    lf = label_free(per)
    lf_ctl = label_free(per, "control")
    lf_strict = label_free(per, "strict")
    open_names = opened(lf, lf_ctl)
    fitted = {c: sum(f[2].get(c, 0) for f in per.values()) for c in FITTED}
    if a.mode == "count":
        out = {"mode": "count", "pins": pins, "outcome": None, "a1_equals_b0": True, "label_free_rows": lf,
               "label_free_rows_control": lf_ctl, "label_free_rows_strict": lf_strict, "fitted_slots": fitted,
               "open_after_floor": open_names, "floor": FLOOR, "seconds": round(time.time() - t0),
               "status": "DEV ONLY, NOT COUNTED, SELECTED-ON; label-free; STOP for the CF before the labelled run"}
        P._write(a.out, "headroom2_count.json", out)
        return 0
    if c.get("label_free_rows") != lf:
        raise SystemExit("label-free counts differ from the count file: VOID")
    pos_recs = [r for recs, _, _ in per.values() for r in recs if r["kind"] == "pos"]
    out = {"mode": "run", "pins": pins, "outcome": None, "a1_equals_b0": True, "missed_positives": len(pos_recs),
           "missed_by_closest_conjunction": dict(collections.Counter(r["closest"] for r in pos_recs)),
           "missed_closest_tlvL_only": sum(1 for r in pos_recs if r["closest_tlvL_only"]),
           "label_free_rows": lf, "open_after_floor": open_names,
           "classes": summarise(per, P.DIDS, open_names), "seconds": round(time.time() - t0),
           "status": "DEV ONLY, NOT COUNTED, SELECTED-ON oracle ceiling (RT-21 H1): can only close a direction"}
    P._write(a.out, "headroom2.json", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
