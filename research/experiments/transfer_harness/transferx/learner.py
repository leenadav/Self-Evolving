"""The shared black-box learner: greedy MDL template induction over the first-message window.

Identical for every arm; arms differ only in the KB passed in (A-X-06). No model
calls at run time. Deterministic.

Search space: (i) at most one LEN field (offset, width in {1,2,4}, endianness; delta is
read off the samples, |delta| <= 16), searched over an ordered candidate list with a
fixed evaluation budget and a fixed stop rule (first KSTOP consistent candidates);
(ii) per-position CONST / SET / VAR by MDL under the KB's costs.
"""
import math
import time

from .kb import KB, gamma

WMAX = 24
BUDGET = 400          # candidate evaluations, same for every arm
KSTOP = 3             # stop after this many data-consistent LEN candidates
SET_CAP = 16
MAX_DELTA = 16
CERT_BITS = math.log2(1000 / 1e-3)   # MF Lemma 3 with k = 1000 messages per flow, eps = 1e-3


# Learner versions (AMENDMENTS.md 3, VARIANTS.md). The rule is a function of (r, n) only: it never reads the KB.
SET_RULE = "v1"
# v4 variants for the constant-versus-variable decision (VARIANTS_CONST_VAR.md, F-10); all on top of SET_RULE v2c.
VARIANT = "v2c"           # v2c | v4a | v4b | v4c
RANGE_MAX_SPREAD = 64


def set_variant(tag):
    global VARIANT
    assert tag in ("v2c", "v4a", "v4b", "v4c")
    VARIANT = tag


def _v4a():
    return VARIANT in ("v4a", "v4c")


def _v4b():
    return VARIANT in ("v4b", "v4c")


def range_of(vals, n):
    """RANGE bounds from observed values: margin m = ceil(spread / (n - 1)), clipped to [0, 255]."""
    lo, hi = min(vals), max(vals)
    spread = hi - lo
    m = -(-spread // (n - 1)) if n > 1 else 0
    return max(0, lo - m), min(255, hi + m)


def set_allowed(r, n):
    if SET_RULE == "v1":
        return True            # v1: unfixed learner (r <= SET_CAP only)
    if SET_RULE == "v2a":
        return r <= n / 2.0    # step-0 rule: some value repeats on average
    if SET_RULE == "v2b":
        return r <= n / 3.0    # stricter: each kept value repeats about 3 times
    if SET_RULE == "v2c":
        return False           # no SET: positions are CONST or VAR
    raise ValueError(SET_RULE)


def order_candidates(ell, kb, order):
    if order == "uniform":
        base = [(o, w, e) for o in range(ell) for w in (1, 2, 4) for e in ("big", "little") if o + w <= ell]
    elif order == "freq":
        # hand-set generic simplicity order, no source data: width 2, 4, 1; big endian first
        wr = {2: 0, 4: 1, 1: 2}
        base = sorted(((o, w, e) for o in range(ell) for w in (1, 2, 4) for e in ("big", "little") if o + w <= ell),
                      key=lambda c: (wr[c[1]], c[2] != "big", c[0]))
    else:
        raise ValueError(order)
    if kb.empty or not kb.len_counts:
        return base
    seen = [c for c in base if kb.len_counts[c] > 0]
    seen.sort(key=lambda c: (-kb.len_counts[c], base.index(c)))
    rest = [c for c in base if kb.len_counts[c] == 0]
    return seen + rest


def _decide(cols, n, kb, skip):
    """Per-position kind decision. Returns (list of (kind, payload), cost bits)."""
    out = []
    total = 0.0
    ell = len(cols)
    const_ok = [False] * ell
    if _v4a():
        # v4a: a constant needs run evidence at small n: n >= 4, or a maximal run of >= 2 constant positions
        i = 0
        while i < ell:
            if i not in skip and len(set(cols[i])) == 1:
                j = i
                while j < ell and j not in skip and len(set(cols[j])) == 1:
                    j += 1
                for q in range(i, j):
                    const_ok[q] = (n >= 4) or (j - i >= 2)
                i = j
            else:
                i += 1
    for i, vals in enumerate(cols):
        if i in skip:
            out.append(("L", None))
            total += kb.kind_cost("L", i)
            continue
        distinct = sorted(set(vals))
        r = len(distinct)
        opts = []
        if r == 1 and (not _v4a() or const_ok[i]):
            opts.append((kb.kind_cost("C", i) + kb.byte_cost(distinct[0]), ("C", distinct[0])))
        if 2 <= r <= SET_CAP and set_allowed(r, n):
            opts.append((kb.kind_cost("S", i) + sum(kb.byte_cost(v) for v in distinct) + n * math.log2(r),
                         ("S", tuple(distinct))))
        if _v4b() and r >= 2 and distinct[-1] - distinct[0] <= RANGE_MAX_SPREAD:
            lo, hi = range_of(distinct, n)
            opts.append((kb.kind_cost("S", i) + kb.byte_cost(lo) + kb.byte_cost(hi) + n * math.log2(hi - lo + 1),
                         ("R", (lo, hi))))
        opts.append((kb.kind_cost("V", i) + 8.0 * n, ("V", None)))
        c, k = min(opts, key=lambda x: (x[0], x[1][0]))
        out.append(k)
        total += c
    return out, total


def _assemble(kinds, ell):
    segs = []
    i = 0
    while i < ell:
        k, pay = kinds[i]
        if k == "C":
            j = i
            bs = bytearray()
            while j < ell and kinds[j][0] == "C":
                bs.append(kinds[j][1])
                j += 1
            segs.append(("C", bytes(bs)))
            i = j
        elif k == "V":
            j = i
            while j < ell and kinds[j][0] == "V":
                j += 1
            segs.append(("V", j - i))
            i = j
        elif k == "S":
            segs.append(("S", pay))
            i += 1
        else:
            i += 1   # LEN positions are added by the caller
    return segs


def _build_model(kinds, ell, lenf):
    segs = []
    i = 0
    while i < ell:
        k, pay = kinds[i]
        if k == "L":
            segs.append(("L", lenf[1], lenf[2], lenf[3]))
            i += lenf[1]
        elif k == "C":
            j = i
            bs = bytearray()
            while j < ell and kinds[j][0] == "C":
                bs.append(kinds[j][1])
                j += 1
            segs.append(("C", bytes(bs)))
            i = j
        elif k == "V":
            j = i
            while j < ell and kinds[j][0] == "V":
                j += 1
            segs.append(("V", j - i))
            i = j
        elif k == "R":
            segs.append(("R", pay[0], pay[1]))
            i += 1
        else:
            segs.append(("S", pay))
            i += 1
    return {"ell": ell, "segs": segs, "len": lenf}


def _tokens(segs):
    t = []
    for s in segs:
        if s[0] == "C":
            t.append(("C", len(s[1])))
        elif s[0] == "S":
            t.append(("S", len(s[1])))
        elif s[0] == "V":
            t.append(("V", s[1]))
        elif s[0] == "R":
            t.append(("R", 1))
        else:
            t.append(("L", s[1], s[2]))
    return t


def total_cost(model, kb, n, kinds_cost):
    toks = _tokens(model["segs"])
    c = kb.shape_cost(toks) + kinds_cost
    if model["len"]:
        o, w, e, d = model["len"]
        c += kb.len_param_cost(o, w, e, d)
    return c


def uniform_bits(model):
    """Specificity under the uniform byte null, exact for this template class (MF Lemma 2)."""
    b = 0.0
    for s in model["segs"]:
        if s[0] == "C":
            b += 8.0 * len(s[1])
        elif s[0] == "S":
            b += 8.0 - math.log2(len(s[1]))
        elif s[0] == "R":
            b += 8.0 - math.log2(s[2] - s[1] + 1)
        elif s[0] == "L":
            b += 8.0 * s[1]
    return b


def accepts(model, m):
    if len(m) < model["ell"]:
        return False
    o = 0
    for s in model["segs"]:
        k = s[0]
        if k == "C":
            if m[o:o + len(s[1])] != s[1]:
                return False
            o += len(s[1])
        elif k == "S":
            if m[o] not in s[1]:
                return False
            o += 1
        elif k == "R":
            if not (s[1] <= m[o] <= s[2]):
                return False
            o += 1
        elif k == "V":
            o += s[1]
        else:
            w, e, d = s[1], s[2], s[3]
            if int.from_bytes(m[o:o + w], e) != len(m) - o - w + d:
                return False
            o += w
    return True


def learn(samples, kb, order="uniform", budget=BUDGET, kstop=KSTOP):
    """Return (model or None, stats). model is None if no certified model exists (abstain)."""
    t0 = time.process_time()
    n = len(samples)
    ell = min(WMAX, min(len(s) for s in samples))
    stats = {"evals": 0, "abstain": None, "bits": None}
    if ell < 4:
        stats["abstain"] = "short"
        return None, stats
    cols = [tuple(s[i] for s in samples) for i in range(ell)]
    lens = {len(s) for s in samples}
    consistent = []
    if len(lens) >= 2:
        for off, w, e in order_candidates(ell, kb, order):
            if stats["evals"] >= budget or len(consistent) >= kstop:
                break
            stats["evals"] += 1
            ds = {int.from_bytes(s[off:off + w], e) - (len(s) - off - w) for s in samples}
            if len(ds) == 1:
                d = next(iter(ds))
                if -MAX_DELTA <= d <= MAX_DELTA:
                    consistent.append((off, w, e, d))
    options = [None] + consistent
    best = None
    for lenf in options:
        skip = set(range(lenf[0], lenf[0] + lenf[1])) if lenf else set()
        kinds, kc = _decide(cols, n, kb, skip)
        model = _build_model(kinds, ell, lenf)
        c = total_cost(model, kb, n, kc)
        if best is None or c < best[0] - 1e-9:
            best = (c, model)
    model = best[1]
    stats["bits"] = uniform_bits(model)
    stats["cpu"] = time.process_time() - t0
    if stats["bits"] < CERT_BITS:
        stats["abstain"] = "uncertified"
        return None, stats
    return model, stats
