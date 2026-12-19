#!/usr/bin/env python3
"""Plug-in miner: induction of nested TAG-LENGTH-VALUE record structure (generic, fitted, family-agnostic).

A GRAMMAR is g = (S, tw, le, incl, pad):
  S     where the first record starts; the record sequence must end exactly at the payload end. Either a tuple of
        offsets (each enumerated in 0 .. S_MAX-1, at most MAX_STARTS of them): a payload is read at the first of them at
        which it tiles; or a tuple of (transport, offset) pairs: a payload is read at the offset of its transport (at the
        first tiling one when its transport is not listed)
  tw    tag width in bytes: 0 (tagless length-prefixed records), 1 or 2
  le    length encoding: "1" (u8), "2b"/"2l" (u16 big/little), "4b"/"4l" (u32 big/little), "v" (top-bit escape: a byte
        below 128 is the length, otherwise its low 7 bits give the number 1..4 of following big-endian length bytes)
  incl  0: the length counts the value only; 1: it counts the whole record (tag + length field + value)
  pad   1, 2 or 4: every record is followed by padding up to a multiple of pad bytes counted from the sequence start
Every one of these choices is enumerated; a grammar is used only when ALL training positives tile under it with at least
one record, and only when the positives show at least MIN_SIG distinct record structures (otherwise fixed bytes explain it).
Candidate S per codec: the smallest start shared by all positives; when none is shared, the set of each positive's
smallest start; and, when the positives arrive over several transports, the smallest shared start of each transport.

The TREE of a payload under g: the top-level records, and below a record its value parsed again as a record sequence under
the same codec whenever that value tiles exactly. Which records are CONTAINERS is learned, per KEY = (tag of the enclosing
record or None at the top level, own tag): a key is a container key when every occurrence of it that is reached through
container keys has a tiling value (and at least one is non-empty); keys are admitted greedily, best supported first, and a
key whose admission would expose a non-tiling occurrence of an admitted key is refused. No rule about which tags are
containers is written here.

Grammars that read every training positive identically cannot be told apart by the training data; they are kept together
as an ALIAS tuple gs, and atoms are evaluated version-space style (see each kind). Of the surviving alias classes the one
with the most structural evidence is reported, plus a class only when it starts before every better one (a grammar that
starts inside bytes already read by a richer grammar is a re-reading of them).

Atom kinds (all registered in core.EXTRA). A = address = tuple of steps below the top level: bytes steps select every
child with that tag (the children of the selected records are searched next); a final int step i selects child number i
(negative: from the end) of each record sequence reached so far.
  ("tlv",  gs)            the payload tiles (>= 1 record) under some g of gs
  ("tlvg", gs, C)         under some g of gs the payload tiles and every record whose key is in C, reached through
                          records whose keys are in C, has a tiling value
  ("tlvX", gs, A)         a record at A exists under some g of gs (false when the payload tiles under none)
  the following hold when, for every g of gs under which the payload tiles (vacuous when none, or address empty):
  ("tlvL", gs, A, L)      every record at A has value length in L
  ("tlvB", gs, A, j, V)   every record at A with a value longer than j has value byte j in V
  ("tlvT", gs, A, T)      every record at A has its tag in T           (A ends with an index step)
  ("tlvK", gs, P, T)      every child of every record sequence at P has its tag in T   (P: tag steps only, () = top level)
  ("tlvN", gs, P, N)      every record sequence at P has a number of records in N
  ("tlvM", gs, P, c)      every record sequence at P has at least c records

mine_tlv returns all kinds; mine_tlv_struct only the structural ones (tlv, tlvg, tlvX, tlvN, tlvM), which carry no value
sets of tags, lengths or bytes.

META of every atom: kind, sub ("n" nested / "f" flat, "m" when several starts, then ":i" / ":t" for an address ending in an
index / tag step), u, nu, and where a fitted set is involved nv, n1 (n1 also counts starts of the grammar used by a single
unit). Evidence fields: s (smallest start), ns (number of starts), trk (1: starts keyed by transport), s1 (starts used by
one unit), tw, lw (length width, 0 = escape), incl, pad, nali (aliases), nalt (alias classes that tiled), nsig (distinct
record structures), nlen (distinct payload lengths), nrec / ncont (median records / tiling regions per payload), bits
(8 * length width * ncont, the ranking score), depth, rank, negr (share of training negatives satisfying a tlv / tlvg
atom), da (address depth), ix, leaf, j.
"""
from core import EXTRA, bits

S_MAX = 24                 # start offsets examined
MAX_STARTS = 3             # size of a start set
LES = ("1", "2b", "2l", "4b", "4l", "v")
CODECS = tuple((tw, le, incl, pad) for tw in (0, 1, 2) for le in LES for incl in (0, 1) for pad in (1, 2, 4))
DEPTH = 8                  # nesting levels examined
MIN_SIG = 2                # distinct record structures required among the training positives
MAX_CLASS = 2              # alias classes reported per call
MAX_ADDR = 40              # addresses per class for which atoms are mined
MAX_ATOMS = 300            # atoms returned per call
IDX = (0, 1, 2, 3, -1)     # child positions addressed by index
BYTES_J = (0, 1)           # value bytes examined
SUPPORT = (1, 2, 3, 5)     # unit-support levels of the container keys kept in a "tlvg" atom
CACHE_MAX = 60000
STRUCT_KINDS = frozenset(("tlv", "tlvg", "tlvX", "tlvN", "tlvM"))

_TILES = {}                # payload -> {codec: starts at which it tiles}
_TREE = {}                 # (start, codec, payload) -> tree or None


def parse(m, p, end, tw, le, incl, pad, base):
    """Records of m[p:end] as a tuple of (tag, value_start, value_end, record_start), or None when the region does not
    tile exactly."""
    out = []
    while p < end:
        q = p + tw
        if le == "1":
            if q >= end:
                return None
            n = m[q]
            q += 1
        elif le == "v":
            if q >= end:
                return None
            n = m[q]
            q += 1
            if n & 0x80:
                k = n & 0x7F
                if k == 0 or k > 4 or q + k > end:
                    return None
                n = int.from_bytes(m[q:q + k], "big")
                q += k
        else:
            w = 2 if le[0] == "2" else 4
            if q + w > end:
                return None
            n = int.from_bytes(m[q:q + w], "big" if le[1] == "b" else "little")
            q += w
        if incl:
            n -= q - p
            if n < 0:
                return None
        ve = q + n
        if ve > end:
            return None
        out.append((m[p:p + tw], q, ve, p))
        p = ve
        if pad > 1:
            r = (p - base) % pad
            if r:
                p += pad - r
                if p > end:
                    return None
    return tuple(out)


def _nodes(m, b, e, codec, base, depth):
    """Maximal tree of m[b:e]: tuple of nodes (tag, vb, ve, kids, record_start); kids is None when the value does not
    tile (or the depth limit is reached), () when the value is empty, else the nodes of the value."""
    recs = parse(m, b, e, codec[0], codec[1], codec[2], codec[3], base)
    if recs is None:
        return None
    out = []
    for t, vb, ve, rs in recs:
        if vb == ve:
            kids = ()
        elif depth + 1 >= DEPTH:
            kids = None
        else:
            kids = _nodes(m, vb, ve, codec, vb, depth + 1)
        out.append((t, vb, ve, kids, rs))
    return tuple(out)


def tree1(s, codec, m):
    """Maximal tree of payload m read from offset s, or None when it does not tile with at least one record."""
    key = (s, codec, m)
    try:
        return _TREE[key]
    except KeyError:
        pass
    t = _nodes(m, s, len(m), codec, s, 0) if 0 <= s < len(m) else None
    if not t:
        t = None
    if len(_TREE) > CACHE_MAX:
        _TREE.clear()
    _TREE[key] = t
    return t


def tree(g, m, tr=None):
    """Maximal tree of payload m (transport tr) under grammar g, or None when it does not tile."""
    codec = g[1:]
    S = g[0]
    if isinstance(S[0], tuple):
        for t, s in S:
            if t == tr:
                return tree1(s, codec, m)
        S = [s for _, s in S]
    for s in S:
        t = tree1(s, codec, m)
        if t is not None:
            return t
    return None


def _smin(g):
    S = g[0]
    return min(s for _, s in S) if isinstance(S[0], tuple) else S[0]


def tilings(m):
    """{codec: tuple of the starts below S_MAX at which payload m tiles with at least one record}."""
    r = _TILES.get(m)
    if r is None:
        r = {}
        n = len(m)
        for c in CODECS:
            tw, le, incl, pad = c
            st = tuple(s for s in range(min(S_MAX, n)) if parse(m, s, n, tw, le, incl, pad, s))
            if st:
                r[c] = st
        if len(_TILES) > CACHE_MAX:
            _TILES.clear()
        _TILES[m] = r
    return r


# ------------------------------------------------------------------------------------------------------------ evaluation
def _ok_tree(top, C):
    """Every record with a key in C reached through C has a tiling value."""
    stack = [(top, None)]
    while stack:
        grp, p = stack.pop()
        for n in grp:
            if (p, n[0]) in C:
                if n[3] is None:
                    return False
                if n[3]:
                    stack.append((n[3], n[0]))
    return True


def _seqs(top, P):
    """Record sequences reached from the top level through the tag steps P."""
    groups = [top]
    for t in P:
        groups = [n[3] for grp in groups for n in grp if n[0] == t and n[3]]
        if not groups:
            break
    return groups


def _at(top, A):
    """Records at address A."""
    if not A:
        return []
    last = A[-1]
    if isinstance(last, int):
        return [grp[last] for grp in _seqs(top, A[:-1]) if -len(grp) <= last < len(grp)]
    return [n for grp in _seqs(top, A[:-1]) for n in grp if n[0] == last]


def _h_tlv(a, m, tr):
    for g in a[1]:
        if tree(g, m, tr) is not None:
            return True
    return False


def _h_tlvg(a, m, tr):
    for g in a[1]:
        top = tree(g, m, tr)
        if top is not None and _ok_tree(top, a[2]):
            return True
    return False


def _h_tlvX(a, m, tr):
    for g in a[1]:
        top = tree(g, m, tr)
        if top is not None and _at(top, a[2]):
            return True
    return False


def _h_tlvL(a, m, tr):
    for g in a[1]:
        top = tree(g, m, tr)
        if top is not None:
            for n in _at(top, a[2]):
                if n[2] - n[1] not in a[3]:
                    return False
    return True


def _h_tlvB(a, m, tr):
    j = a[3]
    for g in a[1]:
        top = tree(g, m, tr)
        if top is not None:
            for n in _at(top, a[2]):
                if n[2] - n[1] > j and m[n[1] + j] not in a[4]:
                    return False
    return True


def _h_tlvT(a, m, tr):
    for g in a[1]:
        top = tree(g, m, tr)
        if top is not None:
            for n in _at(top, a[2]):
                if n[0] not in a[3]:
                    return False
    return True


def _h_tlvK(a, m, tr):
    for g in a[1]:
        top = tree(g, m, tr)
        if top is not None:
            for grp in _seqs(top, a[2]):
                for n in grp:
                    if n[0] not in a[3]:
                        return False
    return True


def _h_tlvN(a, m, tr):
    for g in a[1]:
        top = tree(g, m, tr)
        if top is not None:
            for grp in _seqs(top, a[2]):
                if len(grp) not in a[3]:
                    return False
    return True


def _h_tlvM(a, m, tr):
    for g in a[1]:
        top = tree(g, m, tr)
        if top is not None:
            for grp in _seqs(top, a[2]):
                if len(grp) < a[3]:
                    return False
    return True


EXTRA.update({"tlv": _h_tlv, "tlvg": _h_tlvg, "tlvL": _h_tlvL, "tlvB": _h_tlvB, "tlvT": _h_tlvT, "tlvK": _h_tlvK,
              "tlvN": _h_tlvN, "tlvM": _h_tlvM, "tlvX": _h_tlvX})


# ---------------------------------------------------------------------------------------------------------------- mining
def learn_containers(tops, units):
    """Container keys (parent tag, tag) of a list of trees (units[i]: group id of tree i). Greedy: among the keys all of
    whose reached occurrences tile (at least one non-empty), admit the one with a non-empty occurrence in most units,
    unless descending into it exposes a non-tiling occurrence of an admitted key. Returns (C, walks, cu): walks[i] is the
    tuple of (depth, tag, record_start, vb, ve, descended) of the records of tree i reached through C; cu[key] is the
    number of units with an occurrence of the container key."""
    C = set()
    refused = set()
    occ = {}
    for top, u in zip(tops, units):
        for n in top:
            occ.setdefault((None, n[0]), []).append((n, u))
    while True:
        best = None
        for k, lst in occ.items():
            if k in C or k in refused:
                continue
            us = set()
            for n, u in lst:
                if n[3] is None:
                    us = None
                    break
                if n[3]:
                    us.add(u)
            if us:
                key = (-len(us), -len(lst), repr(k))
                if best is None or key < best[0]:
                    best = (key, k)
        if best is None:
            break
        k = best[1]
        new = {}
        ok = True
        stack = [(n[3], n[0], u) for n, u in occ[k] if n[3]]
        while stack and ok:
            grp, p, u = stack.pop()
            for n in grp:
                kk = (p, n[0])
                new.setdefault(kk, []).append((n, u))
                if kk in C or kk == k:
                    if n[3] is None:
                        ok = False
                        break
                    if n[3]:
                        stack.append((n[3], n[0], u))
        if ok:
            C.add(k)
            for kk, lst in new.items():
                occ.setdefault(kk, []).extend(lst)
        else:
            refused.add(k)
    walks = []
    seen = {}
    for top, u in zip(tops, units):
        w = []
        stack = [(top, None, 0)]
        while stack:
            grp, p, d = stack.pop()
            for t, vb, ve, kids, rs in grp:
                c = (p, t) in C
                if c:
                    seen.setdefault((p, t), set()).add(u)
                w.append((d, t, rs, vb, ve, int(c and bool(kids))))
                if c and kids:
                    stack.append((kids, t, d + 1))
        walks.append(tuple(w))
    return frozenset(C), walks, {k: len(v) for k, v in seen.items()}


def _ucount(pairs):
    seen = {}
    for v, u in pairs:
        seen.setdefault(v, set()).add(u)
    return {v: len(s) for v, s in seen.items()}


def _n1(cnt):
    return sum(1 for c in cnt.values() if c == 1)


def _median(xs):
    xs = sorted(xs)
    return xs[(len(xs) - 1) // 2]


def grammars(msgs, units, trs=None, les=None):
    """Alias classes of grammars for payloads msgs (units[i]: group id, trs[i]: transport of msgs[i]), best first. Each
    class is a dict with gs (alias tuple), tops, C, walks and evidence fields. trs None: no start keyed by transport.
    les: optional restriction of the length encodings that are searched."""
    if trs is None:
        trs = [None] * len(msgs)
    trset = sorted(set(trs), key=repr)
    til = [tilings(m) for m in msgs]
    if les is not None:
        til = [{c: st for c, st in t.items() if c[1] in les} for t in til]
    codecs = set(til[0])
    for t in til[1:]:
        codecs.intersection_update(t)
        if not codecs:
            return []
    classes = {}
    for c in sorted(codecs):
        common = set(til[0][c])
        for t in til[1:]:
            common.intersection_update(t[c])
        cands = []
        if common:
            cands.append((min(common),))
        else:
            S = tuple(sorted({t[c][0] for t in til}))
            if len(S) <= MAX_STARTS:
                cands.append(S)
        if len(trset) > 1:
            S = []
            for tr in trset:
                com = None
                for t, x in zip(til, trs):
                    if x == tr:
                        com = set(t[c]) if com is None else com.intersection(t[c])
                if not com:
                    break
                S.append((tr, min(com)))
            if len(S) == len(trset) and len({s for _, s in S}) > 1:
                cands.append(tuple(S))
        for S in cands:
            g = (S,) + c
            tops = [tree(g, m, tr) for m, tr in zip(msgs, trs)]
            used = [n[0][4] for n in tops]
            C, walks, cu = learn_containers(tops, units)
            key = (S, c[0], C, tuple(walks))
            k = classes.get(key)
            if k is None:
                classes[key] = {"gs": [g], "tops": tops, "C": C, "walks": walks, "used": used, "cu": cu}
            else:
                k["gs"].append(g)
    ranked = []
    for k in classes.values():
        C, walks = k["C"], k["walks"]
        k["nsig"] = len({tuple((x[0], x[4] - x[3]) for x in w) for w in walks})
        if k["nsig"] < MIN_SIG:
            continue
        lw = max(1 if g[2] in ("1", "v") else int(g[2][0]) for g in k["gs"])
        k["ncont"] = _median([1 + sum(x[5] for x in w) for w in walks])
        k["nrec"] = _median([len(w) for w in walks])
        k["depth"] = max(max(x[0] for x in w) for w in walks) if C else 0
        k["bits"] = 8 * lw * k["ncont"]
        k["gs"] = tuple(k["gs"])
        g = k["gs"][0]
        ranked.append((-k["bits"], -k["nrec"], _smin(g), int(not isinstance(g[0][0], tuple)), repr(g), k))
    ranked.sort(key=lambda r: r[:5])
    kept = []
    for _, _, smin, _, _, k in ranked:
        if not kept or smin < min(_smin(x["gs"][0]) for x in kept):
            k["nalt"] = len(ranked)
            kept.append(k)
    return kept[:MAX_CLASS]


def mine_tlv_struct(task):
    """mine_tlv restricted to the purely structural kinds (tiling, containers, existence, record counts)."""
    return mine_tlv(task, STRUCT_KINDS)


def mine_tlv(task, kinds=None, les=None, by_transport=True):
    """Invariants of nested tag-length-value structure of the training positives. Returns a list of (atom, meta).
    kinds: optional collection of atom kinds to return (default: all). les / by_transport: see grammars."""
    U = task.U
    idx = list(bits(task.pos))
    if not idx:
        return []
    msgs = [U.msgs[i] for i in idx]
    units = [task.unit[i] for i in idx]
    nu = len(set(units))
    nlen = len({len(m) for m in msgs})
    negn = task.neg.bit_count()
    out = []
    for rank, k in enumerate(grammars(msgs, units, [U.trs[i] for i in idx] if by_transport else None, les)):
        gs, tops, C, walks = k["gs"], k["tops"], k["C"], k["walks"]
        g0 = gs[0]
        scnt = _ucount(zip(k["used"], units))
        s1 = _n1(scnt) if len(scnt) > 1 else 0
        base = {"u": nu, "nu": nu, "sub": ("n" if k["depth"] else "f") + ("m" if len(g0[0]) > 1 else ""), "s": _smin(g0),
                "ns": len(g0[0]), "trk": int(isinstance(g0[0][0], tuple)), "s1": s1, "tw": g0[1], "lw": 0 if g0[2] == "v" else int(g0[2][0]), "incl": g0[3],
                "pad": g0[4], "nali": len(gs), "nalt": k["nalt"], "nsig": k["nsig"], "nlen": nlen, "nrec": k["nrec"],
                "ncont": k["ncont"], "bits": k["bits"], "depth": k["depth"], "rank": rank}
        a = ("tlv", gs)
        out.append((a, dict(base, kind="tlv", u=min(scnt.values()) if len(scnt) > 1 else nu, nv=len(scnt), n1=s1,
                            negr=(U.mask(a) & task.neg).bit_count() / negn if negn else 0.0)))
        if C:
            cu = k["cu"]
            done = set()
            for lo in SUPPORT:
                CC = frozenset(t for t in C if cu[t] >= lo)
                if not CC or CC in done:
                    continue
                done.add(CC)
                a = ("tlvg", gs, CC)
                out.append((a, dict(base, kind="tlvg", u=min(cu[t] for t in CC), nv=len(CC),
                                    n1=s1 + sum(1 for t in CC if cu[t] == 1),
                                    negr=(U.mask(a) & task.neg).bit_count() / negn if negn else 0.0)))
        out.extend(_detail(gs, tops, C, msgs, units, base, (MAX_ATOMS - len(out)) // (MAX_CLASS - rank)))
    if kinds is not None:
        out = [x for x in out if x[1]["kind"] in kinds]
    return out


def _detail(gs, tops, C, msgs, units, base, budget):
    """Per-address atoms of one alias class, best supported addresses first, at most budget atoms."""
    lens, byts, tags, kid_tags, kid_n, where, rows = {}, {}, {}, {}, {}, {}, {}
    s1 = base["s1"]

    def note(A, n, u, msg, r):
        where.setdefault(A, set()).add(u)
        rows.setdefault(A, set()).add(r)
        lens.setdefault(A, []).append((n[2] - n[1], u))
        if isinstance(A[-1], int):
            tags.setdefault(A, []).append((n[0], u))
        for j in BYTES_J:
            if n[2] - n[1] > j:
                byts.setdefault((A, j), []).append((msg[n[1] + j], u))

    for r, (top, u, msg) in enumerate(zip(tops, units, msgs)):
        stack = [((), top)]
        while stack:
            P, grp = stack.pop()
            kid_n.setdefault(P, []).append((len(grp), u))
            for i in IDX:
                if -len(grp) <= i < len(grp):
                    note(P + (i,), grp[i], u, msg, r)
            for n in grp:
                t = n[0]
                kid_tags.setdefault(P, []).append((t, u))
                if t:
                    note(P + (t,), n, u, msg, r)
                if (P[-1] if P else None, t) in C and n[3] and len(P) + 1 < DEPTH:
                    stack.append((P + (t,), n[3]))
    out = []
    for P in sorted(kid_n, key=lambda P: (-len({x for _, x in kid_n[P]}), len(P), repr(P)))[:MAX_ADDR]:
        u = len({x for _, x in kid_n[P]})
        mb = dict(base, u=u, da=len(P))
        cnt = _ucount(kid_n[P])
        lo = min(cnt)
        out.append((u, len(P), ("tlvM", gs, P, lo), dict(mb, kind="tlvM", nv=len(cnt), n1=s1 + int(cnt[lo] == 1))))
        out.append((u, len(P), ("tlvN", gs, P, frozenset(cnt)), dict(mb, kind="tlvN", nv=len(cnt), n1=s1 + _n1(cnt))))
        if base["tw"]:
            cnt = _ucount(kid_tags[P])
            out.append((u, len(P), ("tlvK", gs, P, frozenset(cnt)), dict(mb, kind="tlvK", nv=len(cnt), n1=s1 + _n1(cnt))))
    for A in sorted(where, key=lambda A: (-len(where[A]), len(A), repr(A)))[:MAX_ADDR]:
        u = len(where[A])
        ix = isinstance(A[-1], int)
        leaf = ix or (A[-2] if len(A) > 1 else None, A[-1]) not in C
        mb = dict(base, u=u, da=len(A), ix=int(ix), leaf=int(leaf), sub=base["sub"] + (":i" if ix else ":t"))
        if len(rows[A]) == len(msgs):
            out.append((u, len(A), ("tlvX", gs, A), dict(mb, kind="tlvX", n1=s1)))
        if ix:
            cnt = _ucount(tags[A])
            if base["tw"]:
                out.append((u, len(A), ("tlvT", gs, A, frozenset(cnt)), dict(mb, kind="tlvT", nv=len(cnt), n1=s1 + _n1(cnt))))
        cnt = _ucount(lens[A])
        out.append((u, len(A), ("tlvL", gs, A, frozenset(cnt)), dict(mb, kind="tlvL", nv=len(cnt), n1=s1 + _n1(cnt))))
        if leaf:
            for j in BYTES_J:
                if (A, j) in byts:
                    cnt = _ucount(byts[(A, j)])
                    uj = len({x for _, x in byts[(A, j)]})
                    out.append((uj, len(A), ("tlvB", gs, A, j, frozenset(cnt)),
                                dict(mb, kind="tlvB", u=uj, j=j, nv=len(cnt), n1=s1 + _n1(cnt))))
    order = sorted(range(len(out)), key=lambda i: (-out[i][0], out[i][1], i))[:max(0, budget)]
    return [(out[i][2], out[i][3]) for i in sorted(order)]
