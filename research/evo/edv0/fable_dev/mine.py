#!/usr/bin/env python3
"""Invariant mining: every atom of the generic menu that holds on ALL training positives, with unit-level statistics.

Nothing here knows a protocol: offsets, value sets, widths, orders and adjustments are enumerated over generic ranges and kept
only when the training positives satisfy them. Each candidate comes with META statistics (how many units support it, how many
of its values were seen in one unit only, ...) that the selection step and the cross-family prior use.
"""
from core import bits, read_int

KS = 64          # byte offsets from the start that are examined
KE = 8           # byte offsets from the end that are examined
LF_K = 24        # length-field offsets examined
LF_BIN = ((1, "big"), (2, "big"), (2, "little"), (3, "big"), (3, "little"), (4, "big"), (4, "little"))
LF_TXT = tuple((w, o) for o in ("dec", "hex") for w in (1, 2, 3, 4, 5, 6, 8))
LF_ADJ = (-8, 64)


def posb(k):
    return "a" if k < 4 else "b" if k < 8 else "c" if k < 16 else "d" if k < 32 else "e"


def unit_counts(vals_units):
    """vals_units: iterable of (value, unit). Returns {value: number of distinct units}."""
    seen = {}
    for v, u in vals_units:
        seen.setdefault(v, set()).add(u)
    return {v: len(s) for v, s in seen.items()}


def mine(task, ks=KS, ke=KE):
    """All invariants of the training positives. Returns a list of (atom, meta)."""
    U = task.U
    idx = list(bits(task.pos))
    msgs = [U.msgs[i] for i in idx]
    units = [task.unit[i] for i in idx]
    nu = len(set(units))
    lens = [len(m) for m in msgs]
    out = []
    lmin, lmax = min(lens), max(lens)
    # --- integer fields coupled to the length
    lcnt = unit_counts(zip(lens, units))
    lfcov = set()
    if len(lcnt) > 1:
        for k in range(min(LF_K, lmin)):
            for w, order in LF_BIN + LF_TXT:
                vals = []
                for m in msgs:
                    v = read_int(m, k, w, order)
                    if v is None:
                        vals = None
                        break
                    vals.append(v)
                if vals is None:
                    continue
                if len(set(vals)) < 2:
                    continue
                d = [l - v for l, v in zip(lens, vals)]
                dmin = min(d)
                if not (LF_ADJ[0] <= dmin <= LF_ADJ[1]):
                    continue
                vcnt = unit_counts(zip(vals, units))
                meta = {"kind": "lf", "k": k, "w": w, "order": order, "u": nu, "nu": nu, "nv": len(vcnt), "adj": dmin,
                        "x": "v2" if len(vcnt) == 2 else "v3+"}
                txt = "t" if order in ("dec", "hex") else "b"
                if max(d) == dmin:
                    out.append((("lf", k, w, order, dmin, "eq"), dict(meta, rel="eq", sub="eq" + txt)))
                    lfcov.update(range(k, k + w))
                else:
                    eq_vals = {v for v, x in zip(vals, d) if x == dmin}
                    eq_units = {u for u, x in zip(units, d) if x == dmin}
                    if len(eq_vals) >= 2 and len(eq_units) >= 2:
                        out.append((("lf", k, w, order, dmin, "le"), dict(meta, rel="le", sub="le" + txt, eq_units=len(eq_units), eq_vals=len(eq_vals))))
                        lfcov.update(range(k, k + w))
    # --- bytes from the start / from the end
    for kind, kmax in (("b", ks), ("e", ke)):
        for k in range(min(kmax, lmax)):
            vu = []
            for m, u in zip(msgs, units):
                if len(m) > k:
                    vu.append((m[k] if kind == "b" else m[len(m) - 1 - k], u))
            if not vu:
                continue
            cnt = unit_counts(vu)
            u_here = len({u for _, u in vu})
            n1 = sum(1 for c in cnt.values() if c == 1)
            meta = {"kind": kind, "k": k, "u": u_here, "nu": nu, "nv": len(cnt), "n1": n1,
                    "cover": u_here / nu, "zero": int(set(cnt) == {0}),
                    "sub": "c" if len(cnt) == 1 else "s0" if n1 == 0 else "s1" if 3 * n1 <= u_here else "s2" if 3 * n1 <= 2 * u_here else "s3",
                    "x": posb(k) + ("+" if u_here == nu else "-") + ("L" if kind == "b" and k in lfcov else "")
                    + ("z" if set(cnt) == {0} else "")}
            out.append(((kind, k, frozenset(cnt)), meta))
            if kind == "b" and len(cnt) > 1:
                fixed1 = 0xFF
                fixed0 = 0xFF
                for v in cnt:
                    fixed1 &= v
                    fixed0 &= ~v
                mask = (fixed1 | fixed0) & 0xFF
                if mask:
                    nb = bin(mask).count("1")
                    out.append((("bm", k, mask, fixed1), dict(meta, kind="bm", nbits=nb, sub="hi" if nb >= 6 else "mid" if nb >= 3 else "lo")))
    # --- length
    lcnt = unit_counts(zip(lens, units))
    lsub = "fix" if len(lcnt) == 1 else "var"
    out.append((("lmin", lmin), {"kind": "lmin", "u": nu, "nu": nu, "nv": len(lcnt), "n1": 0, "sub": lsub, "x": "m1" if lcnt[lmin] == 1 else "m2"}))
    out.append((("lmax", lmax), {"kind": "lmax", "u": nu, "nu": nu, "nv": len(lcnt), "n1": 0, "sub": lsub, "x": "m1" if lcnt[lmax] == 1 else "m2"}))
    ln1 = sum(1 for c in lcnt.values() if c == 1)
    out.append((("lset", frozenset(lcnt)), {"kind": "lset", "u": nu, "nu": nu, "nv": len(lcnt), "n1": ln1,
                                            "sub": "c" if len(lcnt) == 1 else "s0" if ln1 == 0 else "s1" if 3 * ln1 <= nu else "s3"}))
    if len(lcnt) > 1:
        for mod in (2, 4, 8):
            rs = {l % mod for l in lens}
            if len(rs) == 1:
                out.append((("lmod", mod, rs.pop()), {"kind": "lmod", "u": nu, "nu": nu, "nv": len(lcnt), "mod": mod, "sub": "m%d" % mod}))
    # --- transport
    trs = {U.trs[i] for i in idx}
    if len(trs) == 1:
        out.append((("tr", trs.pop()), {"kind": "tr", "u": nu, "nu": nu}))
    return out
