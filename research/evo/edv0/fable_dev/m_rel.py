#!/usr/bin/env python3
"""Keyed (conditional) invariants and relations between fields.

A plain conjunction over all training positives loses every constraint that holds only for ONE kind of message of a family
(kind -> exact length, kind -> zero region, kind -> which field is the length). This miner proposes

  KEYED atoms   ("kif", cond, cons): payloads whose KEY has a value seen in training must satisfy the consequent `cons`;
                payloads with another key value, or too short to carry the key, are accepted (default-accept keeps the atom
                an invariant of the training positives and protects recall).
                  cond  ("ktr", t)                transport == t
                        ("kb", i, v)              byte i == v
                        ("kbit", i, mask, val)    (byte i & mask) == val, mask a single bit   (off by default)
                  cons  ("lset", {l})             exact length                                 (core atom)
                        ("b", j, {v})             byte j has one value                         (core atom)
                        ("lf", k, w, order, adj, "eq")   integer field == len - adj            (core atom)
                        ("z", a, b)               bytes a..b-1 are all zero (bytes beyond the end are ignored)
                        ("sum", k, r, adj)        sum of the r bytes at k == len - adj
  RELATIONS     ("fd", k1, w1, o1, k2, w2, o2, c)   field1 - field2 == c       (vacuous when a field cannot be read)
                ("sum", k, r, adj)                  sum of r consecutive bytes == len - adj   (false when unreadable)
                ("cnt", k, w, order, size, adj)     field * size == len - adj                 (false when unreadable)

Nothing here knows a protocol. Every offset, value, mask, width, order, record size and adjustment is enumerated over the
generic ranges below and kept only because the training positives satisfy it; support is counted in UNITS.

MULTIPLE TESTING. A key value carried by u units and a consequent that a share p of ALL training units satisfies give
ev = (u - 1) * -log2(p) bits of evidence against "these u units agree by chance" (the first unit fits the consequent, the
other u - 1 must then match it). Many key functions are tried, so the evidence is corrected by their number:
sig = ev - log2(key functions of that type examined). Only candidates with sig >= SIG_MIN are emitted by mine_rel;
mine_rel_all emits every candidate and marks the weak ones with a "-" at the end of sub, so that the reliability table
shows both tiers. For the exact length the evidence is pooled over the key when EVERY key value seen in two or more units
has one single length (a functional dependency key -> length): ev is then the sum over those values, and key values seen in
one unit are emitted too (with n1 = 1).
Per consequent, a key whose rows are contained in the rows of a better supported key with the same consequent is dropped.

META of a keyed atom: kind "kif", sub "<consequent>.<T|B|b>" (transport / byte / bit key), u = units carrying the key value
(the support of the atom), nu, p, ev, nk (key functions examined), sig, kv (distinct key values), ki (key offset), and per
consequent: zlen / zcore (zero region length, and how many of its bytes vary overall), nconst, nv (distinct lengths explained
by a length relation), adj, fd (multi-unit key values that determine the length), fdc (1 when all of them do), ev1 (the evidence of this key
value alone), n1 (1 for an exact length seen in one unit).
META of a relation: kind "fd" / "sum" / "cnt", u = nu (it holds over all units), nv = distinct values it was seen on.
"""
from math import log2

from core import EXTRA, bits, holds, read_int

KK = 48                      # key offsets examined
KJ = 48                      # dependent byte offsets examined
LF_K = 24                    # offsets of integer fields examined
LF_FIELDS = ((1, "big"), (2, "big"), (2, "little"), (4, "big"), (4, "little"))
ADJ = (-8, 64)               # range of length adjustments
SUM_K = 32                   # offsets of byte-sum windows
SUM_R = (2, 3, 4)            # window sizes
CONST_MAX = 4                # conditional constant bytes emitted per key value (the most specific ones)
SIZES = (2, 64)              # record sizes of the count relation
FD_K = 24                    # offsets of the field-difference relation
FD_NV = 3                    # distinct values a field needs before a field-difference relation is believed
CNT_NV = 3                   # distinct counts needed before a count relation is believed (two points always fit a line)
SIG_MIN = 2.0                # floor (bits) on ev - log2(key functions examined) for a keyed atom to be emitted
BIT_KEYS = False             # single-bit keys: measured to be unreliable, kept for the record (mine_rel_bits)
MAX_ATOMS = 300


# ------------------------------------------------------------------ evaluation

def _kif(a, m, tr):
    c = a[1]
    if c[0] == "ktr":
        if tr != c[1]:
            return True
    else:
        k = c[1]
        if len(m) <= k:
            return True
        if c[0] == "kb":
            if m[k] != c[2]:
                return True
        elif (m[k] & c[2]) != c[3]:
            return True
    return holds(a[2], m, tr)


def _zero(a, m, tr):
    for x in m[a[1]:a[2]]:
        if x:
            return False
    return True


def _sum(a, m, tr):
    k, r = a[1], a[2]
    if len(m) < k + r:
        return False
    return sum(m[k:k + r]) == len(m) - a[3]


def _fd(a, m, tr):
    v1 = read_int(m, a[1], a[2], a[3])
    if v1 is None:
        return True
    v2 = read_int(m, a[4], a[5], a[6])
    if v2 is None:
        return True
    return v1 - v2 == a[7]


def _cnt(a, m, tr):
    v = read_int(m, a[1], a[2], a[3])
    if v is None:
        return False
    return v * a[4] == len(m) - a[5]


EXTRA["kif"] = _kif
EXTRA["z"] = _zero
EXTRA["sum"] = _sum
EXTRA["fd"] = _fd
EXTRA["cnt"] = _cnt


# ------------------------------------------------------------------ mining

def mine_rel(task, bit_keys=BIT_KEYS, sig_min=SIG_MIN):
    """Keyed and relational invariants of the training positives. Returns a list of (atom, meta)."""
    U = task.U
    idx = list(bits(task.pos))
    if not idx:
        return []
    msgs = [U.msgs[i] for i in idx]
    n = len(msgs)
    uid = {}
    units = [uid.setdefault(task.unit[i], len(uid)) for i in idx]
    nu = len(uid)
    if nu < 2:
        return []
    umask = [0] * nu
    for r, u in enumerate(units):
        umask[u] |= 1 << r
    full = (1 << n) - 1
    lens = [len(m) for m in msgs]
    lmin, lmax = min(lens), max(lens)
    lmask = {}
    for r, l in enumerate(lens):
        lmask[l] = lmask.get(l, 0) | (1 << r)
    nl = len(lmask)
    ucache = {}

    def ucount(g):
        c = ucache.get(g)
        if c is None:
            c = 0
            for um in umask:
                if um & g:
                    c += 1
            ucache[g] = c
        return c

    # byte columns: value -> row mask, and the rows too short to have the byte
    J = min(max(KK, KJ), lmax)
    col, absent = [], []
    for j in range(J):
        c = {}
        ab = 0
        for r, m in enumerate(msgs):
            if len(m) > j:
                v = m[j]
                c[v] = c.get(v, 0) | (1 << r)
            else:
                ab |= 1 << r
        col.append(c)
        absent.append(ab)

    # length-relation features (feature, d = len - value per row, {d: row mask}); lenbytes = offsets inside a field that
    # is a length field for EVERY positive (a key there would only restate the baseline's length-field atom)
    feats = []
    sums = []                      # byte-sum windows that describe the length of EVERY positive
    lenbytes = set()
    if nl >= 2:
        for k in range(min(LF_K, lmin)):
            for w, order in LF_FIELDS:
                if k + w > lmin:
                    continue
                ds = [l - int.from_bytes(m[k:k + w], order) for m, l in zip(msgs, lens)]
                dm = {}
                for r, d in enumerate(ds):
                    dm[d] = dm.get(d, 0) | (1 << r)
                if len(dm) == 1:
                    lenbytes.update(range(k, k + w))
                else:
                    feats.append((("lf", k, w, order), ds, dm))
        for k in range(min(SUM_K, lmin)):
            for rr in SUM_R:
                if k + rr > lmin:
                    continue
                ds = [l - sum(m[k:k + rr]) for m, l in zip(msgs, lens)]
                dm = {}
                for r, d in enumerate(ds):
                    dm[d] = dm.get(d, 0) | (1 << r)
                if len(dm) > 1:
                    feats.append((("sum", k, rr), ds, dm))
                elif ADJ[0] <= ds[0] <= ADJ[1] and k + rr <= J and len(col[k]) > 1 and len(col[k + rr - 1]) > 1:
                    sums.append((k, rr, ds[0]))

    cands = []                     # [cons, sub, cond, keytag, g, u, p, ev, extra]
    nkeys = {"T": 1, "B": 0, "b": 0}      # key functions examined per key type (the multiple-testing correction)
    seen = set()

    def add(cons, sub, cond, keytag, g, u, p, extra):
        ev = (u - 1) * -log2(p) if p < 1.0 else 0.0
        cands.append([cons, sub, cond, keytag, g, u, p, ev, extra])

    def do_group(cond, g, keytag, kmeta):
        """Dependents (other than the exact length) of the rows g selected by one key value."""
        if g in seen or g == full:
            return
        seen.add(g)
        u = ucount(g)
        ki = cond[1] if cond[0] != "ktr" else -1
        rows = list(bits(g))
        # --- bytes that are constant under the key value but not overall; zero bytes are merged into regions
        flag = [0] * J            # 2: conditional zero, 1: zero for every positive (may bridge two conditional zeros)
        consts = []
        for j in range(J):
            pres = g & ~absent[j]
            if not pres:
                break
            if j == ki:
                continue
            cj = col[j]
            if len(cj) < 2:
                if 0 in cj:
                    flag[j] = 1
                continue
            low = pres & -pres
            v0 = msgs[low.bit_length() - 1][j]
            if pres & ~cj[v0]:
                continue
            up = ucount(pres)
            if up < 2:
                continue
            if v0 == 0:
                flag[j] = 2
            else:
                consts.append((ucount(cj[v0] | absent[j]) / nu, j, v0, up))
        j = 0
        while j < J:
            if flag[j] != 2:
                j += 1
                continue
            a = b = j
            while j < J and flag[j]:
                if flag[j] == 2:
                    b = j
                j += 1
            sat = full
            core = 0
            for x in range(a, b + 1):
                if flag[x] == 2:
                    sat &= col[x].get(0, 0) | absent[x]
                    core += 1
            add(("z", a, b + 1), "zero", cond, keytag, g, ucount(g & ~absent[a]), ucount(sat) / nu,
                dict(kmeta, zlen=b + 1 - a, zcore=core))
        consts.sort()
        for p, j, v0, up in consts[:CONST_MAX]:
            add(("b", j, frozenset((v0,))), "const", cond, keytag, g, up, p, dict(kmeta, nconst=len(consts)))
        # --- a length relation that holds within the key value only
        S = {lens[r] for r in rows}
        if len(S) >= 2:
            r0 = rows[0]
            done = set()
            for f, ds, dm in feats:
                d0 = ds[r0]
                m0 = dm[d0]
                if g & ~m0 or not (ADJ[0] <= d0 <= ADJ[1]):
                    continue
                k = f[1]
                if f[0] == "sum":
                    rr = f[2]
                    if len({msgs[r][k] for r in rows}) < 2 or len({msgs[r][k + rr - 1] for r in rows}) < 2:
                        continue
                    sig = ("s", k, rr)
                    cons = ("sum", k, rr, d0)
                else:
                    if k <= ki < k + f[2]:
                        continue
                    sig = tuple(lens[r] - d0 for r in rows)
                    cons = ("lf", k, f[2], f[3], d0, "eq")
                if sig in done:
                    continue
                done.add(sig)
                add(cons, f[0], cond, keytag, g, u, ucount(m0) / nu, dict(kmeta, nv=len(S), adj=d0))

    # --- key functions: the transport, categorical bytes, optionally single bits of structured bytes
    trs = {}
    for r, i in enumerate(idx):
        trs[U.trs[i]] = trs.get(U.trs[i], 0) | (1 << r)
    if len(trs) > 1:
        for t in sorted(trs, key=str):
            if ucount(trs[t]) >= 2:
                do_group(("ktr", t), trs[t], "T", {"kv": len(trs)})
    bitkeys = []
    for i in range(min(KK, lmax)):
        c = col[i]
        if len(c) < 2:
            continue
        present = full & ~absent[i]
        groups = sorted(c.items())
        us = [ucount(g) for _, g in groups]
        multi = sum(x for x in us if x >= 2)
        cat = 2 * multi >= ucount(present)
        if cat:
            kmeta = {"kv": len(c), "ki": i}
            nkeys["B"] += 1
            # the exact length as a function of the key. A key value seen in several units that all have one length is
            # a candidate on its own evidence; when EVERY multi-unit value of the key has a single length (a functional
            # dependency key -> length) the evidence is pooled over the values, and values seen in one unit follow.
            if nl >= 2 and i not in lenbytes:
                one = []
                fd_tot = 0
                evk = 0.0
                complete = True
                for (v, g), x in zip(groups, us):
                    l0 = lens[(g & -g).bit_length() - 1]
                    lm = lmask[l0]
                    if g & ~lm:
                        complete = False      # any key value with two lengths (even inside one unit) breaks the dependency
                        continue
                    if lm == full:
                        continue
                    p = ucount(lm) / nu
                    ev1 = (x - 1) * -log2(p)
                    one.append((v, g, x, l0, p, ev1))
                    if x >= 2:
                        fd_tot += 1
                        evk += ev1
                for v, g, x, l0, p, ev1 in one:
                    if x < 2 and not (complete and fd_tot >= 2 and nl >= 3):
                        continue
                    cands.append([("lset", frozenset((l0,))), "len1", ("kb", i, v), "B", g, x, p, evk if complete else ev1,
                                  dict(kmeta, nv=1, n1=int(x < 2), fd=fd_tot, fdc=int(complete), ev1=round(ev1, 3))])
            for (v, g), x in zip(groups, us):
                if x >= 2:
                    do_group(("kb", i, v), g, "B", kmeta)
        if bit_keys and len(c) >= 3:
            fixed1 = fixed0 = 0xFF
            for v in c:
                fixed1 &= v
                fixed0 &= ~v
            if cat or ((fixed1 | fixed0) & 0xFF):
                bitkeys.append((i, c, present, (fixed1 | fixed0) & 0xFF))
    for i, c, present, fixed in bitkeys:
        for bit in (1, 2, 4, 8, 16, 32, 64, 128):
            if bit & fixed:
                continue
            nkeys["b"] += 1
            g1 = 0
            for v, g in c.items():
                if v & bit:
                    g1 |= g
            g0 = present & ~g1
            for val, g in ((0, g0), (bit, g1)):
                if ucount(g) >= 2 and ucount(present & ~g) >= 2:
                    do_group(("kbit", i, bit, val), g, "b", {"kv": 2, "ki": i})

    # --- keep, per consequent, only the keys whose rows are not contained in the rows of a better supported key
    out = []
    bycons = {}
    for cd in cands:
        bycons.setdefault(cd[0], []).append(cd)
    for cons, lst in bycons.items():
        lst.sort(key=lambda cd: -cd[5])
        kept = []
        for cd in lst:
            g = cd[4]
            sub, ev = cd[1], cd[7]
            nk = max(1, nkeys[cd[3]])
            sig = ev - log2(nk)
            if sig < sig_min or any(not (g & ~h) for h in kept):
                continue
            kept.append(g)
            meta = {"kind": "kif", "sub": sub + "." + cd[3] + ("" if sig >= SIG_MIN else "-"), "u": cd[5], "nu": nu,
                    "p": round(cd[6], 4), "ev": round(ev, 3),
                    "nk": nk, "sig": round(sig, 3)}
            meta.update(cd[8])
            out.append((("kif", cd[2], cons), meta))

    # ------------------------------------------------------------ relations over all positives
    # --- field1 - field2 == c, both fields varying in every byte
    fields = []
    kf = min(FD_K, lmin)
    for w, order in ((2, "big"), (2, "little"), (1, "big")):
        for k in range(kf - w + 1):
            if all(len(col[x]) > 1 for x in range(k, k + w)):
                vals = [int.from_bytes(m[k:k + w], order) for m in msgs]
                if len(set(vals)) >= FD_NV:
                    fields.append((k, w, order, vals, len({l - v for l, v in zip(lens, vals)}) == 1))
    covered = set()
    for a in range(len(fields)):
        k1, w1, o1, v1, il1 = fields[a]
        for b in range(a + 1, len(fields)):
            k2, w2, o2, v2, il2 = fields[b]
            if (k1 < k2 + w2 and k2 < k1 + w1) or (il1 and il2):
                continue
            d = v1[0] - v2[0]
            ok = True
            for x, y in zip(v1, v2):
                if x - y != d:
                    ok = False
                    break
            if not ok:
                continue
            if w1 == 1 and w2 == 1 and (k1, k2) in covered:
                continue
            if w1 == 2 and w2 == 2 and o1 == o2 and d == 0:
                covered.update(((k1, k2), (k1 + 1, k2 + 1)))      # equal 2-byte fields imply the aligned byte equalities
            vu = {}
            for x, uu in zip(v1, units):
                vu.setdefault(x, set()).add(uu)
            if k1 > k2:
                atom = ("fd", k2, w2, o2, k1, w1, o1, -d)
            else:
                atom = ("fd", k1, w1, o1, k2, w2, o2, d)
            out.append((atom, {"kind": "fd", "sub": "eq" if d == 0 else "diff", "u": nu, "nu": nu, "nv": len(vu),
                               "w": max(w1, w2)}))
    if nl >= 2:
        # --- sum of r consecutive bytes + adj == len (the window starts and ends on a varying byte)
        for k, rr, d in sums:
            out.append((("sum", k, rr, d), {"kind": "sum", "sub": "r%d" % rr, "u": nu, "nu": nu, "nv": nl, "adj": d}))
        # --- count field * record size + adj == len
        done = set()
        for k in range(min(LF_K, lmin)):
            for w, order in LF_FIELDS:
                if k + w > lmin:
                    continue
                vals = [int.from_bytes(m[k:k + w], order) for m in msgs]
                vs = set(vals)
                if len(vs) < CNT_NV or tuple(vals) in done:
                    continue
                ia = min(range(n), key=vals.__getitem__)
                ib = max(range(n), key=vals.__getitem__)
                num, den = lens[ib] - lens[ia], vals[ib] - vals[ia]
                if num <= 0 or num % den or not (SIZES[0] <= num // den <= SIZES[1]):
                    continue
                size = num // den
                d = lens[ia] - vals[ia] * size
                if not (ADJ[0] <= d <= ADJ[1]):
                    continue
                ok = True
                for v, l in zip(vals, lens):
                    if l - v * size != d:
                        ok = False
                        break
                if ok:
                    done.add(tuple(vals))
                    out.append((("cnt", k, w, order, size, d),
                                {"kind": "cnt", "sub": "w%d" % w, "u": nu, "nu": nu, "nv": len(vs), "size": size, "adj": d}))
    if len(out) > MAX_ATOMS:
        out.sort(key=lambda am: (-am[1].get("ev", 99.0), -am[1]["u"], repr(am[0])))
        del out[MAX_ATOMS:]
    return out


def mine_rel_bits(task):
    """The same miner with single-bit keys switched on (measured to be unreliable on the development families)."""
    return mine_rel(task, bit_keys=True)


def mine_rel_all(task):
    """The same miner without the evidence floor: every candidate, for the reliability table."""
    return mine_rel(task, sig_min=-99.0)
