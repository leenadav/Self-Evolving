"""v5p: v2c segments (CONST, VAR, one LEN, window 24, no SET/E) with posterior-based constant selection.

The LEN decision is the v2c MDL decision with an empty KB (same for every arm). Constants: among positions identical in
the sample, take the highest-ranked ones until BOTH certificates reach CERT_BITS (F-1 uniform null and F-11 C1
frequency null); everything else is VAR. Arms differ only in the ranking `rank(ctx, i) -> (r, tiebreak)`.
Frequency null: q = byte frequencies of the pooled source messages (leave-cluster-out, +1 smoothing); a CONST byte costs
-log2 q[b]; a LEN field costs w * -log2(max q) (worst case over its value, conservative).
"""
import math

from . import learner, kb as kbm

CERT_BITS = 19.93


def freq_table(msgs):
    c = [1.0] * 256
    for m in msgs:
        for b in m:
            c[b] += 1
    t = sum(c)
    return [x / t for x in c]


def bits_freq(model, q):
    qmax = max(q)
    b = 0.0
    for s in model["segs"]:
        if s[0] == "C":
            b += sum(-math.log2(q[x]) for x in s[1])
        elif s[0] == "L":
            b += s[1] * -math.log2(qmax)
    return b


def make_ctx(train):
    n = len(train)
    ell = min(learner.WMAX, min(len(s) for s in train))
    same = [len({s[i] for s in train}) == 1 for i in range(ell)]
    runlen = [0] * ell
    i = 0
    while i < ell:
        if same[i]:
            j = i
            while j < ell and same[j]:
                j += 1
            for q in range(i, j):
                runlen[q] = j - i
            i = j
        else:
            i += 1
    return {"train": train, "n": n, "ell": ell, "same": same, "runlen": runlen}


def _len_choice(ctx):
    """v2c MDL decision for the LEN field (empty KB)."""
    train, n, ell = ctx["train"], ctx["n"], ctx["ell"]
    saved = (learner.SET_RULE, learner.VARIANT)
    learner.SET_RULE, learner.VARIANT = "v2c", "v2c"     # the v2c cost model, whatever the caller left set
    try:
        return _len_choice_inner(train, n, ell)
    finally:
        learner.SET_RULE, learner.VARIANT = saved


def _len_choice_inner(train, n, ell):
    kb = kbm.KB()
    cols = [tuple(s[i] for s in train) for i in range(ell)]
    consistent = []
    if len({len(s) for s in train}) >= 2:
        for off, w, e in learner.order_candidates(ell, kb, "uniform"):
            if len(consistent) >= learner.KSTOP:
                break
            ds = {int.from_bytes(s[off:off + w], e) - (len(s) - off - w) for s in train}
            if len(ds) == 1:
                d = next(iter(ds))
                if -learner.MAX_DELTA <= d <= learner.MAX_DELTA:
                    consistent.append((off, w, e, d))
    best = None
    for lenf in [None] + consistent:
        skip = set(range(lenf[0], lenf[0] + lenf[1])) if lenf else set()
        kinds, kc = learner._decide(cols, n, kb, skip)
        model = learner._build_model(kinds, ell, lenf)
        c = learner.total_cost(model, kb, n, kc)
        if best is None or c < best[0] - 1e-9:
            best = (c, lenf)
    return best[1]


def learn5(train, rank, q, cert_bits=None, use_freq=True):
    cb = CERT_BITS if cert_bits is None else cert_bits
    st = {"abstain": None}
    ctx = make_ctx(train)
    ell = ctx["ell"]
    if ell < 4:
        st["abstain"] = "short"
        return None, st
    lenf = _len_choice(ctx)
    skip = set(range(lenf[0], lenf[0] + lenf[1])) if lenf else set()
    bu = 8.0 * lenf[1] if lenf else 0.0
    bf = lenf[1] * -math.log2(max(q)) if lenf else 0.0
    cand = [i for i in range(ell) if ctx["same"][i] and i not in skip]
    keyed = sorted(cand, key=lambda i: (-rank(ctx, i)[0], rank(ctx, i)[1]))
    chosen = []
    for i in keyed:
        if bu >= cb and (bf >= cb or not use_freq):
            break
        chosen.append(i)
        bu += 8.0
        bf += -math.log2(q[train[0][i]])
    if bu < cb or (use_freq and bf < cb):
        st["abstain"] = "uncertified"
        return None, st
    cs = set(chosen)
    kinds = []
    for i in range(ell):
        if i in skip:
            kinds.append(("L", None))
        elif i in cs:
            kinds.append(("C", train[0][i]))
        else:
            kinds.append(("V", None))
    model = learner._build_model(kinds, ell, lenf)
    st.update({"nconst": len(chosen), "bits_uniform": learner.uniform_bits(model), "bits_freq": bits_freq(model, q)})
    return model, st
