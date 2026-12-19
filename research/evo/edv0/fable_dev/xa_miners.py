#!/usr/bin/env python3
"""Plug-in miners of WEAKENED invariants (recall anatomy, see PROGRESS.md / the xa report).

Diagnosis behind this module (inner development universes): about a quarter of the held-out positives of a family are
LENGTH-NOVEL (shorter than the shortest or longer than the longest training positive), and value-set atoms break on unseen
values that often lie inside the hull of the seen ones. The base miner only offers the fragile forms (exact minimum, exact
maximum, exact value set). The miners here emit weaker forms NEXT TO the originals, as separate atom classes, so that the
cross-family reliability prior can learn that they break less often and admit them at a threshold where the fragile form
stays out of the rule.

Nothing here knows a protocol: every bound is a fixed, family-agnostic function of statistics of the training positives.

  mine_len_weak(task)   relaxed length bounds, core atoms ("lmin", n) / ("lmax", n) with meta kinds "lminw" / "lmaxw":
      sub "spread"   lmin - (lmax - lmin)  /  lmax + (lmax - lmin): the observed length span mirrored outwards
      sub "half"     ceil(lmin / 2)        /  sub "dbl": 2 * lmax
      sub "lastc"    1 + the last offset (below KS) at which every training positive is long enough and all agree:
                     a payload must be long enough to contain every byte the family keeps constant
  mine_rng(task)        value RANGES for the bytes whose value set is not already an interval:
      ("b.r", k, lo, hi)   byte k from the start in [lo, hi]   (vacuous when the payload is shorter)
      ("e.r", j, lo, hi)   byte j from the end in [lo, hi]     (vacuous when shorter)
      meta kinds "br" / "er"; n1 = number of the two interval ends whose value was seen in exactly one unit (a new unit
      can only break the atom by going beyond an end); sub: width class of the interval.

META follows the conventions of mine.py (kind, sub, u, nu, nv, n1, x).

MEASURED OUTCOME (inner development universes, Good-Turing prior, cover 2, pooled TP / '!' FP / other FP; NOT a gain):
  thresholds                   0.05        0.10        0.20        0.30
  all miners (reference)       127/34/1    110/21/1    85/13/1     52/4/0
  + mine_len_weak              123/31/2    106/18/2    83/12/1     52/4/0     same frontier
  + mine_len_weak, originals   123/32/1    106/21/1    86/14/0     55/4/0     same frontier
    dropped (drop_kinds)
  + mine_rng                   115/39/2     88/24/2    60/14/1     44/3/0     WORSE: the ranges are admitted early and break
A weaker atom next to a fragile one cannot raise recall by itself: the fragile original still enters the rule as soon as
its own q is below the threshold. Kept for the record; not part of the default engines.
"""
from core import EXTRA, bits
from mine import KE, KS, posb, unit_counts


def _h_br(a, m, tr):
    k = a[1]
    return len(m) <= k or a[2] <= m[k] <= a[3]


def _h_er(a, m, tr):
    j = a[1]
    return len(m) <= j or a[2] <= m[len(m) - 1 - j] <= a[3]


EXTRA.update({"b.r": _h_br, "e.r": _h_er})


def mine_len_weak(task, ks=KS):
    """Relaxed length bounds of the training positives. Returns a list of (atom, meta)."""
    U = task.U
    idx = list(bits(task.pos))
    if not idx:
        return []
    msgs = [U.msgs[i] for i in idx]
    units = [task.unit[i] for i in idx]
    nu = len(set(units))
    lens = [len(m) for m in msgs]
    lmin, lmax = min(lens), max(lens)
    lcnt = unit_counts(zip(lens, units))
    span = lmax - lmin
    base = {"u": nu, "nu": nu, "nv": len(lcnt), "n1": 0}
    lastc = 0
    for k in range(min(ks, lmin)):
        if len({m[k] for m in msgs}) == 1:
            lastc = k + 1
    out = []
    lo_c = (("spread", lmin - span), ("half", (lmin + 1) // 2), ("lastc", lastc))
    for sub, n in lo_c:
        if 0 < n < lmin:
            out.append((("lmin", n), dict(base, kind="lminw", sub=sub, slot=("lminw", sub))))
    hi_c = (("spread", lmax + span), ("dbl", 2 * lmax))
    for sub, n in hi_c:
        if n > lmax:
            out.append((("lmax", n), dict(base, kind="lmaxw", sub=sub, slot=("lmaxw", sub))))
    return out


def _wclass(w):
    return "n" if w <= 16 else "m" if w <= 64 else "w"


def mine_rng(task, ks=KS, ke=KE):
    """Value ranges for bytes from the start / from the end whose value set is not an interval."""
    U = task.U
    idx = list(bits(task.pos))
    if not idx:
        return []
    msgs = [U.msgs[i] for i in idx]
    units = [task.unit[i] for i in idx]
    nu = len(set(units))
    lmax = max(len(m) for m in msgs)
    out = []
    for kind, kmax in (("b", ks), ("e", ke)):
        for k in range(min(kmax, lmax)):
            vu = []
            for m, u in zip(msgs, units):
                if len(m) > k:
                    vu.append((m[k] if kind == "b" else m[len(m) - 1 - k], u))
            if not vu:
                continue
            cnt = unit_counts(vu)
            if len(cnt) < 2:
                continue
            lo, hi = min(cnt), max(cnt)
            w = hi - lo + 1
            if w == len(cnt) or w > 192:
                continue                                  # already an interval, or nearly everything
            u_here = len({u for _, u in vu})
            n1 = int(cnt[lo] == 1) + int(cnt[hi] == 1)
            meta = {"kind": kind + "r", "k": k, "u": u_here, "nu": nu, "nv": len(cnt), "n1": n1, "sub": _wclass(w),
                    "x": posb(k) + ("+" if u_here == nu else "-"), "slot": (kind + ".r", k)}
            out.append(((kind + ".r", k, lo, hi), meta))
    return out
