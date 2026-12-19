#!/usr/bin/env python3
"""Plug-in miner (experimental, prefix xb): three generic extensions of the invariant language.

Motivation (see the anatomy numbers in the experiment report, inner universes only): of the near-miss rows that survive the
learned rules, a minority is rejected by NO true invariant of the current language. Read by kind, the reducible ones are
  * a changed value byte outside the byte windows of the base miner (offset >= mine.KS from the start, >= mine.KE from
    the end),
  * a payload that keeps the length of one message kind but carries the bytes of another kind,
  * a length field that is exact on the training positives while a held-out positive is a frame followed by more bytes
    (the miner emitted only the strongest form, which is then false; the weaker form would still reject the near-miss).
Nothing here knows a protocol: offsets, lengths, values, widths, orders and adjustments are enumerated over generic ranges
and kept only because every training positive satisfies them. Support is counted in UNITS.

Miners (task -> [(atom, meta)], same contract as mine.mine)
  mine_far      core atoms ("b", k, V) for k in KS .. FAR_K-1 and ("e", j, V) for j in KE .. FAR_E-1: the base byte atoms on
                a longer window. meta["kind"] stays "b" / "e"; the position bucket x is "f" (offsets 64-127) or "g" (128+),
                so the reliability prior keeps these atoms apart from the near ones.
  mine_lenkey   ("xlk", L, j, V): a payload of length exactly L has byte j in V (any other length is accepted). Emitted for
                a length L shared by at least LK_MIN_UNITS training units, at the offsets where those units show fewer
                values than the training positives as a whole (elsewhere the plain byte atom says the same or does not
                exist: beyond the base window every offset is examined). sub = "c" / "s" (one value / a set) + how coherent
                the length group is: the share of the offsets that vary over all positives on which the group agrees
                ("H" >= 3/4, "M" >= 3/8, "L"), a generic sign that the length identifies a message kind.
  mine_lfweak   ("lf", k, w, order, adj, "le") for every length field that is EXACT on the training positives: the weaker
                reading "the frame may be followed by more bytes". sub "lq" + b/t marks it for the prior.
  mine_xb       all three.

META: kind, sub, u (units that support the atom), nu, nv, n1 (values seen in one unit only), x; for xlk also L, j, coh
(coherence in 1/8), gu (units in the length group).

RESULT (inner numbers only, 22 targets; predicted TP / '!' FP / other FP; reference = the gt prior with the standard miners:
strict 53.0/6.5/0.6, mid 55.0/7.2/0.0, balanced 105.1/22.9/0.8). NOT ADOPTED - nothing in the pipeline imports this module.
  + mine_lenkey + mine_lfweak   strict 49.8/8.5/0.6   mid 51.0/6.2/0.0    balanced 110.0/24.4/0.8   (no change beyond noise)
  + mine_far                    strict 27.6/7.5/0.6   mid 38.0/11.3/2.9   balanced  70.0/35.2/9.3   (clearly worse)
  + all three                   strict 35.8/4.2/0.0   mid 36.0/11.3/2.9   balanced  71.7/35.0/9.3   (clearly worse)
  base miner, window 32 / 16    strict 35.8/7.0/0.0 | 40.0/7.0/0.0   balanced 104.7/21.3/0.2 | 96.5/21.4/1.5   (no gain)
The atoms do what they were built for (rows that no true invariant rejects: 27 -> 21 '!' rows with all three; the weak
length-field reading broke on 1 of 144 held-out checks and always rejected a held-out near-miss), but the learned rules
do not improve: the far windows add hundreds of byte atoms whose risk the prior underestimates, and the gap they close is
small. mine_k32 / mine_k16 are window-size controls.
"""
from core import EXTRA, bits, read_int
from mine import KE, KS, LF_ADJ, LF_BIN, LF_K, LF_TXT, unit_counts

FAR_K = 256          # byte offsets from the start examined (base window: KS)
FAR_E = 32           # byte offsets from the end examined (base window: KE)
LK_K = 256           # offsets examined by the length-keyed atoms
LK_MIN_UNITS = 2     # units that must share a length before the length is used as a key
LK_MAX = 300         # length-keyed atoms returned per call (best supported groups first)


def _xlk(a, m, tr):
    return len(m) != a[1] or m[a[2]] in a[3]


EXTRA["xlk"] = _xlk


def _posb(k):
    return "a" if k < 4 else "b" if k < 8 else "c" if k < 16 else "d" if k < 32 else "e" if k < 64 else "f" if k < 128 else "g"


def _sub(cnt, n1, u):
    return "c" if len(cnt) == 1 else "s0" if n1 == 0 else "s1" if 3 * n1 <= u else "s2" if 3 * n1 <= 2 * u else "s3"


def _rows(task):
    idx = list(bits(task.pos))
    return [task.U.msgs[i] for i in idx], [task.unit[i] for i in idx]


def mine_far(task, far_k=FAR_K, far_e=FAR_E):
    msgs, units = _rows(task)
    if not msgs:
        return []
    nu = len(set(units))
    lmax = max(len(m) for m in msgs)
    out = []
    for kind, lo, hi in (("b", KS, far_k), ("e", KE, far_e)):
        for k in range(lo, min(hi, lmax)):
            vu = [((m[k] if kind == "b" else m[len(m) - 1 - k]), u) for m, u in zip(msgs, units) if len(m) > k]
            if not vu:
                continue
            cnt = unit_counts(vu)
            u_here = len({u for _, u in vu})
            n1 = sum(1 for c in cnt.values() if c == 1)
            out.append(((kind, k, frozenset(cnt)), {
                "kind": kind, "k": k, "u": u_here, "nu": nu, "nv": len(cnt), "n1": n1, "cover": u_here / nu,
                "zero": int(set(cnt) == {0}), "sub": _sub(cnt, n1, u_here),
                "x": _posb(k) + ("+" if u_here == nu else "-") + ("z" if set(cnt) == {0} else "")}))
    return out


def mine_lenkey(task, lk_k=LK_K, min_units=LK_MIN_UNITS):
    msgs, units = _rows(task)
    if not msgs:
        return []
    nu = len(set(units))
    groups = {}
    for m, u in zip(msgs, units):
        groups.setdefault(len(m), []).append((m, u))
    if len(groups) < 2:
        return []                       # one length only: the plain byte atoms already say everything
    kmax = min(max(groups), lk_k)
    nall = [len({m[j] for m in msgs if len(m) > j}) for j in range(kmax)]     # distinct values per offset, all positives
    cands = []
    for L in sorted(groups):
        grp = groups[L]
        gu = len({u for _, u in grp})
        if gu < min_units or L == 0:
            continue
        K = min(L, lk_k)
        var = [j for j in range(K) if nall[j] > 1]
        if not var:
            continue
        sets = {j: unit_counts((m[j], u) for m, u in grp) for j in var}
        agree = sum(1 for j in var if len(sets[j]) == 1)
        coh = (8 * agree) // len(var)
        cb = "H" if coh >= 6 else "M" if coh >= 3 else "L"
        for j in var:
            cnt = sets[j]
            if len(cnt) >= nall[j] and j < KS:
                continue                # not more specific than the plain byte atom of the base window
            n1 = sum(1 for c in cnt.values() if c == 1)
            cands.append((-gu, L, j, ("xlk", L, j, frozenset(cnt)), {
                "kind": "xlk", "sub": ("c" if len(cnt) == 1 else "s") + cb, "u": gu, "nu": nu, "nv": len(cnt), "n1": n1,
                "x": _posb(j), "L": L, "j": j, "coh": coh, "gu": gu, "slot": ("xlk", L, j)}))
    cands.sort(key=lambda c: c[:3])
    return [(a, meta) for _, _, _, a, meta in cands[:LK_MAX]]


def mine_lfweak(task):
    msgs, units = _rows(task)
    if not msgs:
        return []
    nu = len(set(units))
    lens = [len(m) for m in msgs]
    if len(set(lens)) < 2:
        return []
    out = []
    for k in range(min(LF_K, min(lens))):
        for w, order in LF_BIN + LF_TXT:
            vals = []
            for m in msgs:
                v = read_int(m, k, w, order)
                if v is None:
                    vals = None
                    break
                vals.append(v)
            if vals is None or len(set(vals)) < 2:
                continue
            d = [l - v for l, v in zip(lens, vals)]
            dmin = min(d)
            if max(d) != dmin or not (LF_ADJ[0] <= dmin <= LF_ADJ[1]):
                continue                # only fields that are exact on the training positives get the weaker reading
            vcnt = unit_counts(zip(vals, units))
            out.append((("lf", k, w, order, dmin, "le"), {
                "kind": "lf", "k": k, "w": w, "order": order, "u": nu, "nu": nu, "nv": len(vcnt), "adj": dmin, "rel": "le",
                "sub": "lq" + ("t" if order in ("dec", "hex") else "b"), "x": "v2" if len(vcnt) == 2 else "v3+"}))
    return out


def mine_xb(task):
    return mine_far(task) + mine_lenkey(task) + mine_lfweak(task)


def mine_far_lf(task):
    return mine_far(task) + mine_lfweak(task)


def mine_k32(task):
    """The base miner on a SHORTER start window (control for mine_far: does the window size trade recall for nothing?)."""
    from mine import mine
    return mine(task, ks=32)


def mine_k16(task):
    from mine import mine
    return mine(task, ks=16)
