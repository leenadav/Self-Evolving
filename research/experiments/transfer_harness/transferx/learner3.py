"""Learner v3: v2c segments (CONST, VAR, window 24, no SET) plus the expressive class E (T-1 section 3).

One configuration; the same code for every arm; arms differ only in the KB (A-X-06). No model calls at run time.
Implementation limits (accepted by the Theorist in T-1b): varints only where they end the structured prefix; TLV
with fixed-width tags. Further limits stated here: E1/E3/E4/E2 candidates need >= 2 distinct message lengths in the
training samples (otherwise a length relation is not identifiable); at most 2 E1 fields plus at most one ending
segment (E2, E3 or E4); certificate range L <= 512 (ecert.L_MAX).
"""
import math
import random
import time
from itertools import combinations

from . import ecert, learner
from .kb import gamma

WMAX = 24
BUDGET = 400
KSTOP = 3
MAX_DELTA = 16
TAG = math.log2(6)
UNIFORM_SEED = 20261128


def _all_candidates():
    c = []
    for off in range(24):
        for w in (1, 2, 4):
            for e in (("big",) if w == 1 else ("big", "little")):
                for u in (1, 2, 4):
                    for a in ("end", "start"):
                        c.append(("E1", off, w, e, u, a))
    for off in range(24):
        c.append(("E3", off))
    for off in range(24):
        for cw in (1, 2, 4):
            for e in (("big",) if cw == 1 else ("big", "little")):
                for k, t in [(8, 0)] + [(k, t) for k in (1, 2, 4, 8) for t in (1, 2, 4)]:
                    c.append(("E4", off, cw, e, k, t))
    for off in range(25):
        for tw in (1, 2):
            for lw in (1, 2, 4):
                for e in (("big",) if lw == 1 else ("big", "little")):
                    for wh in (False, True):
                        c.append(("E2", off, tw, lw, e, wh))
    return c


CANON = _all_candidates()
_perm = CANON[:]
random.Random(UNIFORM_SEED).shuffle(_perm)
UNIFORM = _perm


def _freq_order():
    """Generic simplicity order, round-robin over the four types; no source data (hand-set)."""
    wr = {2: 0, 4: 1, 1: 2}
    def key(c):
        if c[0] == "E1":
            return (c[1], wr[c[2]], c[3] != "big", c[4], c[5] != "end")
        if c[0] == "E3":
            return (c[1],)
        if c[0] == "E4":
            return (c[1], wr[c[2]], c[3] != "big", c[5], c[4])
        return (c[1], c[2], wr[c[3]], c[4] != "big", c[5])
    by = {t: sorted([c for c in CANON if c[0] == t], key=key) for t in ("E1", "E4", "E2", "E3")}
    out = []
    for i in range(max(len(v) for v in by.values())):
        for t in ("E1", "E4", "E2", "E3"):
            if i < len(by[t]):
                out.append(by[t][i])
    return out


FREQ = _freq_order()


def _width(c):
    t = c[0]
    if t == "E1":
        return c[2]
    if t == "E3":
        return 1
    if t == "E4":
        return c[2] + c[5]
    return c[2] + c[3]


def evaluate(c, samples):
    """Return the segment tuple for candidate c if consistent with all samples, else None."""
    t, off = c[0], c[1]
    if t == "E1":
        _, _, w, e, u, a = c
        ds = set()
        for s in samples:
            L = len(s)
            rem = (L - off - w) if a == "end" else L
            if rem % u:
                return None
            ds.add(int.from_bytes(s[off:off + w], e) - rem // u)
            if len(ds) > 1:
                return None
        d = next(iter(ds))
        return ("E1", w, e, u, a, d) if -MAX_DELTA <= d <= MAX_DELTA else None
    if t == "E3":
        ds = set()
        for s in samples:
            r = ecert.read_varint(s, off)
            if r is None:
                return None
            ds.add(r[0] - (len(s) - off - r[1]))
            if len(ds) > 1:
                return None
        d = next(iter(ds))
        return ("E3", d) if -MAX_DELTA <= d <= MAX_DELTA else None
    if t == "E4":
        _, _, cw, e, k, tt = c
        trailer = samples[0][len(samples[0]) - tt:] if tt else b""
        for s in samples:
            rem = len(s) - off - cw - tt
            if rem < 0 or rem % k or int.from_bytes(s[off:off + cw], e) != rem // k:
                return None
            if tt and s[len(s) - tt:] != trailer:
                return None
        return ("E4", cw, e, k, tt, trailer)
    _, _, tw, lw, e, wh = c
    seg = ("E2", tw, lw, e, wh)
    probe = {"segs": [("V", off), seg]}
    for s in samples:
        if not ecert.accepts(probe, s):
            return None
    return seg


def _prefix_models(subset, samples, minlen):
    """subset: list of (offset, seg). Returns model dict (CONST/VAR by data in the prefix, E fields placed)."""
    ends = [x for x in subset if x[1][0] in ("E2", "E3", "E4")]
    e1 = sorted([x for x in subset if x[1][0] == "E1"], key=lambda x: x[0])
    end_off = ends[0][0] if ends else None
    pre = end_off if end_off is not None else min(WMAX, minlen)
    cols = [{s[i] for s in samples} for i in range(pre)]
    covered = set()
    for off, seg in e1:
        for i in range(off, off + seg[1]):
            covered.add(i)
    segs = []
    i = 0
    e1_at = {off: seg for off, seg in e1}
    while i < pre:
        if i in e1_at:
            segs.append(e1_at[i])
            i += e1_at[i][1]
        elif i in covered:
            i += 1
        else:
            j = i
            if len(cols[i]) == 1:
                bs = bytearray()
                while j < pre and j not in covered and len(cols[j]) == 1:
                    bs.append(next(iter(cols[j])))
                    j += 1
                segs.append(("C", bytes(bs)))
            else:
                while j < pre and j not in covered and len(cols[j]) > 1:
                    j += 1
                segs.append(("V", j - i))
            i = j
    if ends:
        segs.append(ends[0][1])
    return {"segs": segs}


def _det_bytes(model, m):
    """Bytes of m determined by the model (CONST, length and count fields, trailer)."""
    d = 0
    L = len(m)
    o = 0
    for s in model["segs"]:
        k = s[0]
        if k == "C":
            d += len(s[1])
            o += len(s[1])
        elif k == "V":
            o += s[1]
        elif k == "E1":
            d += s[1]
            o += s[1]
        elif k == "E3":
            d += ecert.read_varint(m, o)[1]
            return d
        elif k == "E4":
            return d + s[1] + s[4]
        elif k == "E2":
            _, tw, lw, e, wh = s
            pos = o
            while pos < L:
                v = int.from_bytes(m[pos + tw:pos + tw + lw], e)
                pos += (tw + lw + v) if not wh else v
                d += lw
            return d
    return d


def objective(model, samples, kb):
    """J = L(M | KB) + 8 * (bytes not determined), over all message bytes."""
    segs = model["segs"]
    cost = gamma(len(segs) + 1)
    offs = []
    o = 0
    for s in segs:
        offs.append(o)
        if s[0] == "C":
            cost += TAG + gamma(len(s[1])) + kb.const_cost(s[1])
            o += len(s[1])
        elif s[0] == "V":
            cost += TAG + gamma(s[1])
            o += s[1]
        else:
            cost += TAG
            o += s[1] if s[0] == "E1" else 0
    cost += kb.e_cost(segs, offs)
    for s in samples:
        cost += 8.0 * (len(s) - _det_bytes(model, s))
    return cost


def _compatible(sub):
    ends = [x for x in sub if x[1][0] in ("E2", "E3", "E4")]
    e1 = sorted([x for x in sub if x[1][0] == "E1"], key=lambda x: x[0])
    if len(ends) > 1 or len(e1) > 2:
        return False
    for a, b in zip(e1, e1[1:]):
        if a[0] + a[1][1] > b[0]:
            return False
    if ends and e1 and e1[-1][0] + e1[-1][1][1] > ends[0][0]:
        return False
    return True


def learn3(samples, kb, order="uniform", budget=BUDGET, kstop=KSTOP):
    t0 = time.process_time()
    n = len(samples)
    minlen = min(len(s) for s in samples)
    stats = {"evals": 0, "abstain": None, "bits": None, "n_consistent": 0}
    if min(WMAX, minlen) < 4:
        stats["abstain"] = "short"
        return None, stats
    consistent = []
    if len({len(s) for s in samples}) >= 2:
        base = UNIFORM if order == "uniform" else FREQ
        seq = kb.order(base) if not kb.empty else base
        for c in seq:
            if stats["evals"] >= budget or len(consistent) >= kstop:
                break
            if c[1] + _width(c) > minlen:
                continue
            stats["evals"] += 1
            seg = evaluate(c, samples)
            if seg is not None:
                consistent.append((c[1], seg))
    stats["n_consistent"] = len(consistent)
    singles = [()] + [(x,) for x in consistent]
    subsets = [list(s) for s in singles]
    for a, b in combinations(consistent, 2):
        if _compatible([a, b]):
            subsets.append([a, b])
    best = None
    for sub in subsets:
        model = _prefix_models(sub, samples, minlen)
        j = objective(model, samples, kb)
        if best is None or j < best[0] - 1e-9:
            best = (j, model)
    model = best[1]
    stats["cpu"] = time.process_time() - t0
    p, _ = ecert.accept_prob_max(model)
    stats["bits"] = float("inf") if p <= 0 else -math.log2(p)
    if stats["bits"] < learner.CERT_BITS:
        stats["abstain"] = "uncertified"
        return None, stats
    return model, stats


def source_model3(msgs):
    """Certified source model from ALL of a family's messages, exhaustive search (no budget, no stop rule)."""
    from .kb3 import KB3
    return learn3(msgs, KB3(), "freq", budget=10 ** 9, kstop=10 ** 9)[0]
