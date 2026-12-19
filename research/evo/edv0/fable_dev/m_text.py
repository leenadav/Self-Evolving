#!/usr/bin/env python3
"""Text / delimiter / bracket structure under a fitted byte VIEW (a generic reversible byte transform).

Fixed-offset byte atoms cannot say "the brackets are balanced", "the payload is one group", "the first token is one of
these words" or "after undoing a byte chain the payload is text". This miner induces such structure from the training
positives alone. Nothing here knows a protocol or a format grammar: which transform (and its parameter), which bytes are
delimiters, brackets, quote, escape, separator or terminator, and every vocabulary / count / depth, are enumerated over
generic ranges and kept only because EVERY training positive satisfies them. Support is counted in UNITS.

VIEW  v = (name, param); every atom is evaluated on view(payload):
  ("id", 0)    the payload itself
  ("xc", c)    every byte XOR the constant c                      (c = 255 is bit inversion)
  ("xp", k)    byte i XOR the previous payload byte; byte 0 XOR k  (k = -1: byte 0 is dropped from the view)
  ("df", k)    byte i minus the previous payload byte mod 256; byte 0 minus k (k = -1: byte 0 is dropped)
A transform is accepted when, after it, every training positive is entirely printable (VIEW_MIN), the mean printable
share rose by at least VIEW_GAIN, and at least VIEW_UNITS units support it; a constant XOR additionally needs payloads
that are not dominated by one byte value (TOP_SHARE), because XOR with a constant turns the padding of sparse binary data
into "printable" bytes. Otherwise the identity view is used when every training positive is mostly printable (TXT_MIN).
The first key of a chained view is fitted only when the data determine it: the first payload byte is constant and one
opening byte makes a discovered bracket pair balanced in every positive; otherwise the first byte is left out of the view.
When no view is supported, only the HEAD atoms t.plen / t.bc are emitted, and only if every training positive starts with
at least HEAD_MIN printable bytes; otherwise nothing is emitted (binary families are not touched).

ATOMS (they hold vacuously where the addressed element is absent, except t.end, t.plen, t.cmin and t.top, which state
that something is present and are therefore false on a view that is too short to contain it)
  ("t.pmin", v, q)            printable share >= q/16
  ("t.cls", v, C)             every byte belongs to a character class in C (classes: see _CLS)
  ("t.alpha", v, V)           every byte value is in V (the alphabet seen)
  ("t.end", v, s)             the view ends with the byte string s (longest common non-alphanumeric suffix)
  ("t.tcnt", v, s, N)         number of occurrences of that terminator s is in N
  ("t.cmin", v, d, c)         delimiter byte d occurs at least c times          (d: non-alphanumeric, in every positive)
  ("t.cset", v, d, N)         the count of d is in N
  ("t.tok1", v, d, fold, V)   the token before the first d is in V (fold 1: compared in lower case)
  ("t.shp1", v, d, V)         class-run shape (letters / digits / other) of that token is in V
  ("t.b", v, k, V) ("t.e", v, j, V)   byte k from the start / j from the end of the view in V   (chained views only)
  ("t.bc", v, k, C) ("t.ec", v, j, C) the character CLASS of byte k from the start / j from the end is in C
  ("t.plen", v, n)            the view starts with at least n printable bytes
 bracket configuration cfg = (pairs, q, e): pairs = bytes o1 c1 o2 c2 ..; q quote byte or -1 (text between two q is
 opaque); e escape byte or -1 (e and the byte after it are removed before anything else)
  ("t.bal", v, cfg)           quotes are closed and the brackets are balanced and properly nested
  ("t.top", v, cfg)           the whole view is ONE top-level group: nothing lies outside it
  ("t.ngrp", v, cfg, N)       number of top-level groups in N
  ("t.out", v, cfg, W)        every byte outside all groups is in W (256 stands for a quoted token)
  ("t.dmax", v, cfg, n) ("t.dmin", v, cfg, n)   nesting depth bounds
  ("t.keys", v, cfg, sep, depth, V)   every quoted token directly followed by the separator byte sep at nesting depth 1 or
                              2 is in V
 skeleton = the view with escapes removed and each quoted token replaced by one marker (cfg may be the empty one)
  ("t.upunct", v, cfg, V)     every non-alphanumeric byte of the skeleton is in V
  ("t.ushape", v, cfg, V)     the letter/digit run shape of every alphanumeric token of the skeleton is in V
  ("t.uword", v, cfg, V)      every all-letters token of the skeleton is in V
  ("t.bigram", v, cfg, V)     every adjacent symbol pair of the skeleton is in V (symbols: letter run, digit run, quoted
                              token, start, end, any other byte as itself): a strictly 2-local grammar read off the data

META: kind, u (units that exhibit the atom; for a set-valued atom the units that show a value, or all units when the set
is empty and the atom states an absence), nu, sub (view name or "hd" for head atoms, plus a variant: constant / s0 no
single-unit value / s1 / s3 / e empty set, i.e. an absence claim; depth class, quote), nv / n1 for set-valued atoms (distinct values / values seen in exactly
one unit), core (1: closed-class structural tier returned by mine_text; mine_text_all returns both tiers), and evidence:
psh (min printable share under the view, in 1/16), gain (mean printable share gained by the transform, in 1/16), depth
(max nesting seen), occ (max bracket openers in one positive), npairs, quote / esc (1 when the configuration uses one),
um (units reaching a bound), cmin, slen, k, q, plen, ci.

Deterministic; the module-level dictionaries are pure caches of view / skeleton / structure per payload.
"""
import re

from core import EXTRA, bits

TXT_MIN = 0.75      # identity view: min printable share over the training positives
VIEW_MIN = 1.0      # transformed view: every training positive must be entirely printable
VIEW_GAIN = 0.125   # ... and the mean share must rise by this much over the identity
VIEW_UNITS = 3      # ... with at least this many units
TOP_SHARE = 0.30    # constant XOR: median share of the most frequent byte value of a payload must not exceed this
PMIN_Q = 8          # t.pmin is emitted when the minimum printable share is at least PMIN_Q/16
SAMPLE = 256        # bytes per payload looked at when the constant of a constant-XOR view is searched
XC_TRY = 16         # printable constant-XOR views compared by their bracket structure
MAX_DELIMS = 6      # delimiter bytes for which token atoms are emitted
TOK_MAX = 40        # longest first token kept in a vocabulary
KEY_MAX = 48        # quoted tokens are compared on their first KEY_MAX characters
VOC_MAX = 64        # largest vocabulary emitted
ALPHA_MAX = 48      # largest byte alphabet emitted
SHAPE_RUNS = 12     # class-run shapes are cut after this many runs
END_MAX = 4         # longest terminator
POS_K = 8           # decoded offsets from the start (chained views)
POS_E = 4           # decoded offsets from the end (chained views)
POS_C = 16          # offsets from the start whose character class is examined
POS_CE = 4          # offsets from the end whose character class is examined
HEAD_MIN = 4        # printable bytes every positive must start with before head atoms are emitted without a text view
DEPTH_CAP = 64      # nesting deeper than this is treated as unbalanced
MAX_ATOMS = 300

_LET = frozenset(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
_DIG = frozenset(range(0x30, 0x3A))
_ALNUM = _LET | _DIG
_ALNUM_B = bytes(sorted(_ALNUM))
_PRINT_B = bytes(range(32, 127)) + b"\t\n\r"
_PRINT = frozenset(_PRINT_B)
_TEXTY_B = _ALNUM_B + b" "


def _class_of(b):
    if 65 <= b <= 90:
        return "A"          # upper-case letter
    if 97 <= b <= 122:
        return "a"          # lower-case letter
    if 48 <= b <= 57:
        return "0"          # digit
    if b == 32:
        return " "          # space
    if 33 <= b <= 126:
        return "p"          # punctuation
    if b in (9, 10, 13):
        return "w"          # tab / line feed / carriage return
    if b == 0:
        return "z"          # zero byte
    if b < 128:
        return "c"          # other control
    return "h"              # high half


_CLS = bytes(ord(_class_of(b)) for b in range(256))
_NCLS = len(set(_CLS))
_SHP = bytes(ord("a") if b in _LET else ord("0") if b in _DIG else ord("x") for b in range(256))
_RUN_B = re.compile(rb"(.)\1+", re.S)
_NONPRINT_RE = re.compile(rb"[^\x20-\x7e\t\n\r]")
_LET_S = re.compile("[A-Za-z]+")
_DIG_S = re.compile("[0-9]+")
_TOK_S = re.compile("[a0]+")
_ALNUM_S = frozenset(chr(b) for b in _ALNUM)
_QM = chr(256)      # a quoted token, in a skeleton
_PH = chr(257)      # a closed bracket group, while a skeleton is reduced
_BEG = chr(258)
_FIN = chr(259)
_NOCFG = (b"", -1, -1)

_XTAB = {}
_ESC_B = {}
_ESC_S = {}
_INNER = {}
_ONLY = {}
_DEC = {}
_STRUCT = {}
_SKEL = {}
_KEYS = {}


def _cap(cache, n=60000):
    if len(cache) > n:
        cache.clear()


# ----------------------------------------------------------------------------------------------------------- views
def view(v, m):
    """The payload under view v (bytes)."""
    name, p = v
    if name == "id":
        return m
    if name == "xc":
        t = _XTAB.get(p)
        if t is None:
            t = _XTAB[p] = bytes(b ^ p for b in range(256))
        return m.translate(t)
    n = len(m)
    if n == 0:
        return m
    x = int.from_bytes(m, "big")
    if name == "xp":
        y = (x ^ (x >> 8)).to_bytes(n, "big")
        if p < 0:
            return y[1:]
        return bytes(((y[0] ^ p),)) + y[1:]
    if name == "df":
        full = (1 << (8 * n)) - 1
        hi = full // 255 * 128
        prev = x >> 8
        y = (((x | hi) - (prev & (full ^ hi))) ^ ((x ^ prev ^ full) & hi)).to_bytes(n, "big")
        if p < 0:
            return y[1:]
        return bytes((((y[0] - p) & 255),)) + y[1:]
    raise ValueError(name)


def _dec(v, m):
    if v[0] == "id":
        return m
    key = (v, m)
    d = _DEC.get(key)
    if d is None:
        _cap(_DEC)
        d = _DEC[key] = view(v, m)
    return d


def _nonprint(d):
    return len(d.translate(None, _PRINT_B))


def _pq(d):
    """Printable share in sixteenths, rounded down (an empty view counts as fully printable)."""
    n = len(d)
    return 16 if n == 0 else (n - _nonprint(d)) * 16 // n


def _plen(d):
    """Length of the longest printable prefix."""
    m = _NONPRINT_RE.search(d)
    return len(d) if m is None else m.start()


def _share(d):
    n = len(d)
    return 1.0 if n == 0 else 1.0 - _nonprint(d) / n


def _stats(D):
    s = [_share(d) for d in D]
    return min(s), sum(s) / len(s)


def choose_view(msgs, units, transforms=True):
    """(view, info) fitted on the training positives, or None when no text view is supported. transforms False: only the
    identity view is considered."""
    if not msgs or min(len(m) for m in msgs) < 2:
        return None
    lo, mean = _stats(msgs)
    if transforms and len(set(units)) >= VIEW_UNITS and mean <= 1.0 - VIEW_GAIN:
        got = _transform(msgs, units, mean)
        if got is not None:
            return got
    if lo >= TXT_MIN:
        return ("id", 0), {"psh": int(lo * 16), "gain": 0}
    return None


def _transform(msgs, units, mean):
    """A transformed view under which every positive is entirely printable, or None. Chained views are tried first (the
    one with the higher mean share wins), then constant XORs. Several constants usually give printable views (they differ
    by a relabelling of bytes); the one kept shows the most bracket structure (pairs, then a quote), then the fewest
    distinct non-alphanumeric byte values, then the most letters, digits and spaces, then the smallest constant."""
    best = None
    for name in ("xp", "df"):
        v = (name, -1)
        vlo, vmean = _stats([view(v, m) for m in msgs])
        if vlo >= VIEW_MIN and vmean - mean >= VIEW_GAIN and (best is None or vmean > best[0]):
            best = (vmean, v, vlo)
    if best is not None:
        vmean, v, vlo = best
        first = {m[0] for m in msgs}
        if len(first) == 1:
            o = _deficit_opener([view(v, m) for m in msgs], units)
            if o is not None:
                c0 = first.pop()
                v = (v[0], (c0 ^ o) if v[0] == "xp" else ((c0 - o) & 255))
        return v, {"psh": int(vlo * 16), "gain": int((vmean - mean) * 16)}
    tops = sorted(max(h.count(bytes((b,))) for b in set(h)) / len(h) for h in (m[:SAMPLE] for m in msgs))
    if tops[len(tops) // 2] > TOP_SHARE:
        return None
    pool = b"".join(m[:SAMPLE] for m in msgs)
    need = len(pool) - int(len(pool) * VIEW_MIN)
    hist = [(b, pool.count(bytes((b,)))) for b in sorted(set(pool))]
    cands = []
    for c in range(1, 256):
        bad = 0
        for b, n in hist:                   # non-printable bytes of the pool under this constant, from the histogram
            if (b ^ c) not in _PRINT:
                bad += n
                if bad > need:
                    break
        if bad > need:
            continue
        d = view(("xc", c), pool)
        cands.append((len(set(d) - _ALNUM), -(len(d) - len(d.translate(None, _TEXTY_B))), c))
    good = []
    for _, _, c in sorted(cands):
        v = ("xc", c)
        D = [view(v, m) for m in msgs]
        vlo, vmean = _stats(D)
        if vlo >= VIEW_MIN and vmean - mean >= VIEW_GAIN:
            cfg = discover(D, units)
            rank = (0, 0) if cfg is None else (-(len(cfg[0]) // 2), -int(cfg[1] >= 0))
            good.append((rank, len(good), v, vlo, vmean))
            if len(good) >= XC_TRY:
                break
    if not good:
        return None
    rank, _, v, vlo, vmean = min(good)
    return v, {"psh": int(vlo * 16), "gain": int((vmean - mean) * 16)}


# ------------------------------------------------------------------------------------- quotes, escapes and brackets
def _esc_b(e):
    r = _ESC_B.get(e)
    if r is None:
        r = _ESC_B[e] = re.compile(re.escape(bytes((e,))) + b".", re.S)
    return r


def _skel_b(d, q, e):
    """Bytes outside quotes (escape pairs removed), or None when a quote is left open."""
    if e >= 0:
        d = _esc_b(e).sub(b"", d)
    if q >= 0:
        parts = d.split(bytes((q,)))
        if not len(parts) & 1:
            return None
        d = b"".join(parts[0::2])
    return d


def _skels_b(D, q, e):
    """_skel_b of every view, or None as soon as one of them leaves a quote open."""
    sk = []
    for d in D:
        s = _skel_b(d, q, e)
        if s is None:
            return None
        sk.append(s)
    return sk


def _only(keep):
    t = _ONLY.get(keep)
    if t is None:
        t = _ONLY[keep] = bytes(b for b in range(256) if b not in keep)
    return t


def _reduce(s, pairs):
    """Cancel adjacent open/close pairs until nothing changes. s holds bracket bytes only. Returns (rest, rounds)."""
    k = 0
    while s:
        n = len(s)
        for j in range(0, len(pairs), 2):
            s = s.replace(pairs[j:j + 2], b"")
        if len(s) == n:
            break
        k += 1
    return s, k


def _pair_candidates(sk, units, deficit):
    """Individually valid pairs over the skeletons sk: [(total occurrences, o, c)]. deficit: the closer has exactly one
    occurrence more than the opener and one unmatched closer remains (an opener in front would balance it)."""
    sets = [set(s) for s in sk]
    common = set.intersection(*sets) - _ALNUM
    if deficit:
        by = {}
        for st, u in zip(sets, units):
            for b in st:
                if b not in _ALNUM:
                    by.setdefault(b, set()).add(u)
        openers = sorted(b for b, us in by.items() if len(us) >= 2)
    else:
        openers = sorted(common)
    cnt = {b: tuple(s.count(bytes((b,))) for s in sk) for b in set(openers) | common}
    res = []
    for c in sorted(common):
        cc = cnt[c]
        want = tuple(x - 1 for x in cc) if deficit else cc
        for o in openers:
            if o == c or cnt[o] != want:
                continue
            oc = bytes((o, c))
            rest = oc[1:] if deficit else b""
            dele = _only(oc)
            for s in sk:
                if _reduce(s.translate(None, dele), oc)[0] != rest:
                    break
            else:
                res.append((sum(cc), o, c))
    return res


def _quote_configs(D):
    """Candidate (quote, escape) pairs: a quote is a non-alphanumeric byte present in every positive; an escape is a
    non-alphanumeric byte that is not in every positive and directly precedes the quote somewhere."""
    sets = [set(d) for d in D]
    common = set.intersection(*sets) - _ALNUM
    union = set.union(*sets) - _ALNUM
    cfgs = [(-1, -1)]
    for q in sorted(common):
        cfgs.append((q, -1))
        for e in sorted(union - common):
            pat = bytes((e, q))
            if any(pat in d for d in D):
                cfgs.append((q, e))
    return cfgs


def _deficit_opener(T, units):
    """T: chained views without their first byte. The opening byte that, put in front, balances a bracket pair in every
    positive (the best supported one), or None."""
    best = None
    for q, e in _quote_configs(T):
        sk = _skels_b(T, q, e)
        if sk is None:
            continue
        for tot, o, c in _pair_candidates(sk, units, True):
            key = (tot, q < 0, e < 0, -o, -c)
            if best is None or key > best[0]:
                best = (key, o)
    return None if best is None else best[1]


def discover(D, units):
    """Bracket configuration (pairs, q, e) fitted on the views D, or None. Preference: more pairs, then the smaller
    punctuation alphabet left outside quotes, then no quote, then no escape."""
    best = None
    nun = len(set(units))
    for q, e in _quote_configs(D):
        if q >= 0 and nun < VIEW_UNITS:
            continue
        sk = _skels_b(D, q, e)
        if sk is None:
            continue
        chosen = b""
        for tot, o, c in sorted(_pair_candidates(sk, units, False), key=lambda t: (-t[0], t[1], t[2])):
            if o in chosen or c in chosen:
                continue
            trial = chosen + bytes((o, c))
            dele = _only(trial)
            if all(not _reduce(s.translate(None, dele), trial)[0] for s in sk):
                chosen = trial
        if not chosen:
            continue
        punct = set()
        for s in sk:
            punct |= set(s)
        key = (len(chosen), -len(punct - _ALNUM), q < 0, e < 0)
        if best is None or key > best[0]:
            best = (key, (chosen, q, e))
    return None if best is None else best[1]


def _esc_s(e):
    r = _ESC_S.get(e)
    if r is None:
        r = _ESC_S[e] = re.compile(re.escape(chr(e)) + ".", re.S)
    return r


def _skel(d, cfg):
    """Skeleton string of view d: escapes removed, every quoted token replaced by one marker. None: a quote is open."""
    key = (cfg[1], cfg[2], d)
    s = _SKEL.get(key, 0)
    if s == 0:
        _cap(_SKEL)
        s = d.decode("latin-1")
        q, e = cfg[1], cfg[2]
        if e >= 0:
            s = _esc_s(e).sub("", s)
        if q >= 0:
            parts = s.split(chr(q))
            s = _QM.join(parts[0::2]) if len(parts) & 1 else None
        _SKEL[key] = s
    return s


def struct(d, cfg):
    """(max depth, number of top-level groups, frozenset of byte values outside all groups) or None when a quote is open,
    the brackets are not balanced and properly nested, or the nesting exceeds DEPTH_CAP."""
    key = (cfg, d)
    r = _STRUCT.get(key, 0)
    if r == 0:
        _cap(_STRUCT)
        r = None
        s = _skel(d, cfg)
        pairs = cfg[0]
        if s is not None:
            if pairs:
                pat = _INNER.get(pairs)
                if pat is None:
                    cls = "[^" + "".join(re.escape(chr(b)) for b in pairs) + "]*"
                    pat = _INNER[pairs] = (re.compile("|".join(re.escape(chr(pairs[j])) + cls + re.escape(chr(pairs[j + 1]))
                                                                for j in range(0, len(pairs), 2)), re.S),
                                           frozenset(chr(b) for b in pairs))
                rx, br = pat
                depth = 0
                while depth <= DEPTH_CAP:
                    s2 = rx.sub(_PH, s)
                    if len(s2) == len(s) and s2 == s:
                        break
                    s = s2
                    depth += 1
                left = set(s)
                if not (left & br) and depth <= DEPTH_CAP:
                    left.discard(_PH)
                    r = (depth, s.count(_PH), frozenset(ord(ch) for ch in left))
            else:
                r = (0, 0, frozenset(ord(ch) for ch in set(s)))
        _STRUCT[key] = r
    return r


def keysets(d, cfg, sep):
    """(tokens at depth 1, tokens at depth 2): quoted tokens directly followed by the byte sep. None: a quote is open."""
    key = (cfg, sep, d)
    r = _KEYS.get(key, 0)
    if r == 0:
        _cap(_KEYS)
        r = None
        s = d.decode("latin-1")
        pairs, q, e = cfg
        if e >= 0:
            s = _esc_s(e).sub("", s)
        parts = s.split(chr(q))
        if len(parts) & 1:
            opens = [chr(pairs[j]) for j in range(0, len(pairs), 2)]
            closes = [chr(pairs[j]) for j in range(1, len(pairs), 2)]
            sc = chr(sep)
            depth = 0
            k1, k2 = set(), set()
            for j in range(0, len(parts) - 1, 2):
                seg = parts[j]
                if seg:
                    for o in opens:
                        depth += seg.count(o)
                    for c in closes:
                        depth -= seg.count(c)
                if parts[j + 2][:1] == sc:
                    if depth == 1:
                        k1.add(parts[j + 1][:KEY_MAX])
                    elif depth == 2:
                        k2.add(parts[j + 1][:KEY_MAX])
            r = (frozenset(k1), frozenset(k2))
        _KEYS[key] = r
    return r


def _followers(d, cfg):
    """Non-alphanumeric byte values that directly follow a closing quote."""
    s = _skel(d, cfg)
    out = set()
    if s:
        i = s.find(_QM)
        while i >= 0:
            ch = s[i + 1:i + 2]
            if ch and ch not in _ALNUM_S and ord(ch) < 256:
                out.add(ord(ch))
            i = s.find(_QM, i + 1)
    return out


# ------------------------------------------------------------------------------------------------ skeleton features
def _upunct(d, cfg):
    s = _skel(d, cfg)
    if s is None:
        return None
    return frozenset(ord(ch) for ch in set(s) - _ALNUM_S if ord(ch) < 256)


def _symbols(s):
    return _DIG_S.sub("0", _LET_S.sub("a", s))


def _ushape(d, cfg):
    s = _skel(d, cfg)
    if s is None:
        return None
    return frozenset(t[:SHAPE_RUNS] for t in _TOK_S.findall(_symbols(s)))


def _uword(d, cfg):
    s = _skel(d, cfg)
    if s is None:
        return None
    return frozenset(t[:KEY_MAX] for t in re.findall("(?<![A-Za-z0-9])[A-Za-z]+(?![A-Za-z0-9])", s))


def _bigram(d, cfg):
    s = _skel(d, cfg)
    if s is None:
        return None
    t = _symbols(s)
    return frozenset(map(str.__add__, _BEG + t, t + _FIN))


def _tok1(d, db):
    i = d.find(db)
    return None if i < 0 else d[:i]


def _shape(tok):
    return _RUN_B.sub(rb"\1", tok.translate(_SHP))[:SHAPE_RUNS]


# ------------------------------------------------------------------------------------------------------ evaluation
def _subset(val, allowed):
    return val is None or val <= allowed


def _ev(a, m, tr):
    k = a[0]
    d = _dec(a[1], m)
    if k == "t.pmin":
        return _pq(d) >= a[2]
    if k == "t.cls":
        return frozenset(d.translate(_CLS)) <= a[2]
    if k == "t.alpha":
        return frozenset(d) <= a[2]
    if k == "t.end":
        return d.endswith(a[2])
    if k == "t.tcnt":
        return d.count(a[2]) in a[3]
    if k == "t.cmin":
        return d.count(a[2]) >= a[3]
    if k == "t.cset":
        return d.count(a[2]) in a[3]
    if k == "t.tok1":
        t = _tok1(d, a[2])
        return t is None or (t.lower() if a[3] else t) in a[4]
    if k == "t.shp1":
        t = _tok1(d, a[2])
        return t is None or _shape(t) in a[3]
    if k == "t.b":
        return len(d) <= a[2] or d[a[2]] in a[3]
    if k == "t.e":
        return len(d) <= a[2] or d[len(d) - 1 - a[2]] in a[3]
    if k == "t.bc":
        return len(d) <= a[2] or _CLS[d[a[2]]] in a[3]
    if k == "t.ec":
        return len(d) <= a[2] or _CLS[d[len(d) - 1 - a[2]]] in a[3]
    if k == "t.plen":
        return _plen(d) >= a[2]
    cfg = a[2]
    if k == "t.bal":
        return struct(d, cfg) is not None
    if k in ("t.top", "t.ngrp", "t.out", "t.dmax", "t.dmin"):
        s = struct(d, cfg)
        if s is None:
            return True
        if k == "t.top":
            return s[1] == 1 and not s[2]
        if k == "t.ngrp":
            return s[1] in a[3]
        if k == "t.out":
            return s[2] <= a[3]
        if k == "t.dmax":
            return s[0] <= a[3]
        return s[0] >= a[3]
    if k == "t.keys":
        ks = keysets(d, cfg, a[3])
        return ks is None or ks[a[4] - 1] <= a[5]
    if k == "t.upunct":
        return _subset(_upunct(d, cfg), a[3])
    if k == "t.ushape":
        return _subset(_ushape(d, cfg), a[3])
    if k == "t.uword":
        return _subset(_uword(d, cfg), a[3])
    if k == "t.bigram":
        return _subset(_bigram(d, cfg), a[3])
    raise ValueError(k)


KINDS = ("t.pmin", "t.cls", "t.alpha", "t.end", "t.tcnt", "t.cmin", "t.cset", "t.tok1", "t.shp1", "t.b", "t.e", "t.bc",
         "t.ec", "t.plen", "t.bal",
         "t.top", "t.ngrp", "t.out", "t.dmax", "t.dmin", "t.keys", "t.upunct", "t.ushape", "t.uword", "t.bigram")
for _k in KINDS:
    EXTRA[_k] = _ev


# ---------------------------------------------------------------------------------------------------------- mining
def _setstat(vals, units):
    """vals: one collection (or None) per positive. Returns (frozenset of all values, nv, n1, units with a value)."""
    seen = {}
    ux = set()
    for vs, u in zip(vals, units):
        if vs is None:
            continue
        for x in vs:
            seen.setdefault(x, set()).add(u)
            ux.add(u)
    return frozenset(seen), len(seen), sum(1 for s in seen.values() if len(s) == 1), len(ux)


def _sstrat(nv, n1, u):
    return "e" if nv == 0 else "c" if nv == 1 else "s0" if n1 == 0 else "s1" if 3 * n1 <= u else "s3"


def _class_positions(out_add, v, D, units, kmax, emax, core):
    """Character class per position: (kind, v, k, classes seen) with unit statistics."""
    for kind, lim in (("t.bc", kmax), ("t.ec", emax)):
        for k in range(lim):
            vals = [(_CLS[d[k] if kind == "t.bc" else d[len(d) - 1 - k]],) if len(d) > k else () for d in D]
            V, nv, n1, ux = _setstat(vals, units)
            if nv:
                out_add((kind, v, k, V), ux, _sstrat(nv, n1, ux), core, nv=nv, n1=n1, k=k)


def mine_head(msgs, units):
    """Head atoms when no text view is supported but every positive starts with HEAD_MIN or more printable bytes."""
    n = min(_plen(m) for m in msgs)
    if n < HEAD_MIN:
        return []
    nu = len(set(units))
    v = ("id", 0)
    out = []

    def add(atom, u, sub, core, **kw):
        meta = {"kind": atom[0], "u": u, "nu": nu, "sub": "hd." + sub, "core": core, "psh": 0, "gain": 0, "plen": n}
        meta.update(kw)
        out.append((atom, meta))
    add(("t.plen", v, n), nu, "n", 1, um=len({u for m, u in zip(msgs, units) if _plen(m) == n}))
    _class_positions(add, v, msgs, units, min(n, POS_C), 0, 1)
    return out


def mine_view(v, info, D, units):
    """Every atom of the menu that holds on all the views D (one per training positive). meta["core"] marks the tier of
    closed-class structural atoms returned by mine_text; mine_text_all returns everything."""
    nu = len(set(units))
    vn = v[0]
    common = {"nu": nu, "psh": info["psh"], "gain": info["gain"]}
    out = []

    def add(atom, u, sub=None, core=0, **kw):
        meta = {"kind": atom[0], "u": u, "sub": vn if sub is None else vn + "." + sub, "core": core}
        meta.update(common)
        meta.update(kw)
        out.append((atom, meta))

    def addset(kind, head, vals, vmax=VOC_MAX, pre="", core=0, **kw):
        """Set-valued atom: the allowed set is everything seen. u = units that show a value (all units when the set is
        empty: the atom then states an absence that every unit supports)."""
        V, nv, n1, ux = _setstat(vals, units)
        if nv <= vmax and all(x is not None for x in vals):
            add((kind,) + head + (V,), ux if nv else nu, pre + _sstrat(nv, n1, ux), core, nv=nv, n1=n1, **kw)
        return nv

    # --- character classes
    pq = min(_pq(d) for d in D)
    if pq >= PMIN_Q:
        add(("t.pmin", v, pq), nu, "all" if pq == 16 else "part", 1, q=pq)
    V, nv, n1, ux = _setstat([frozenset(d.translate(_CLS)) for d in D], units)
    if nv < _NCLS:
        add(("t.cls", v, V), nu, "n1" if n1 else "n0", 1, nv=nv, n1=n1)
    addset("t.alpha", (v,), [frozenset(d) for d in D], ALPHA_MAX)
    _class_positions(add, v, D, units, POS_C, POS_CE, 0)
    # --- terminator
    k = 0
    last = D[0]
    while k < END_MAX and len(last) > k and last[len(last) - 1 - k] not in _ALNUM and all(
            len(d) > k and d[len(d) - 1 - k] == last[len(last) - 1 - k] for d in D):
        k += 1
    if k:
        s = last[len(last) - k:]
        add(("t.end", v, s), nu, None, int(vn in ("xp", "df")), slen=k)
        tc = [d.count(s) for d in D]
        addset("t.tcnt", (v, s), [(c,) for c in tc], 3, "", int(len(set(tc)) == 1), slen=k)
    # --- delimiters and first tokens
    sets = [set(d) for d in D]
    delims = sorted(set.intersection(*sets) - _ALNUM, key=lambda b: (sum(d.find(bytes((b,))) for d in D), b))[:MAX_DELIMS]
    for b in delims:
        db = bytes((b,))
        cnts = [d.count(db) for d in D]
        cmin = min(cnts)
        um = len({u for c, u in zip(cnts, units) if c == cmin})
        add(("t.cmin", v, db, cmin), nu, "1" if cmin == 1 else "2+", 0, cmin=cmin, um=um)
        one = len(set(cnts)) == 1
        addset("t.cset", (v, db), [(c,) for c in cnts], 3, ("1" if cmin == 1 else "N") if one else "", int(one and cmin == 1),
               cmin=cmin)
        toks = [_tok1(d, db) for d in D]
        if max(len(t) for t in toks) <= TOK_MAX:
            addset("t.tok1", (v, db, 0), [(t,) for t in toks])
            low = [t.lower() for t in toks]
            if len(set(low)) < len(set(toks)):
                addset("t.tok1", (v, db, 1), [(t,) for t in low], pre="ci.", ci=1)
        addset("t.shp1", (v, db), [(_shape(t),) for t in toks])
    # --- decoded positions (a chained view is not a byte-wise relabelling, so the baseline cannot see these)
    if vn in ("xp", "df"):
        for kind, kmax in (("t.b", POS_K), ("t.e", POS_E)):
            for k in range(kmax):
                vals = [((d[k] if kind == "t.b" else d[len(d) - 1 - k]),) if len(d) > k else () for d in D]
                V, nv, n1, ux = _setstat(vals, units)
                if nv:
                    add((kind, v, k, V), ux, _sstrat(nv, n1, ux), int(nv == 1), nv=nv, n1=n1, k=k)
    # --- brackets
    cfg = discover(D, units)
    if cfg is not None:
        st = [struct(d, cfg) for d in D]
        if any(s is None for s in st):
            cfg = None
    if cfg is not None:
        pairs, q, e = cfg
        depth = max(s[0] for s in st)
        dlow = min(s[0] for s in st)
        occ = max(sum(d.count(pairs[j:j + 1]) for j in range(0, len(pairs), 2)) for d in D)
        ev = {"depth": depth, "occ": occ, "quote": int(q >= 0), "esc": int(e >= 0), "npairs": len(pairs) // 2}
        tag = ("d1" if depth <= 1 else "d2") + ("q" if q >= 0 else "")
        add(("t.bal", v, cfg), nu, tag, 1, **ev)
        if all(s[1] == 1 and not s[2] for s in st):
            add(("t.top", v, cfg), nu, tag, 1, **ev)
        ng = [s[1] for s in st]
        addset("t.ngrp", (v, cfg), [(g,) for g in ng], 3, "", int(len(set(ng)) == 1), **ev)
        addset("t.out", (v, cfg), [s[2] for s in st], ALPHA_MAX, "", 1, **ev)
        add(("t.dmax", v, cfg, depth), nu, tag, 0, um=len({u for s, u in zip(st, units) if s[0] == depth}), **ev)
        add(("t.dmin", v, cfg, dlow), nu, tag, 1, um=len({u for s, u in zip(st, units) if s[0] == dlow}), **ev)
        if q >= 0:
            fol = [_followers(d, cfg) for d in D]
            seps = sorted(set.intersection(*fol) - set(pairs))[:2]
            for sep in seps:
                ks = [keysets(d, cfg, sep) for d in D]
                for dep in (1, 2):
                    vals = [x[dep - 1] for x in ks]
                    if any(vals):
                        addset("t.keys", (v, cfg, sep, dep), vals, VOC_MAX, "k%d." % dep, **ev)
    # --- skeleton (with the empty configuration when no bracket structure was found)
    scfg = _NOCFG if cfg is None else cfg
    ev = {"quote": int(scfg[1] >= 0), "esc": int(scfg[2] >= 0), "npairs": len(scfg[0]) // 2}
    pre = "q." if scfg[1] >= 0 else "br." if scfg[0] else "nc."
    addset("t.upunct", (v, scfg), [_upunct(d, scfg) for d in D], ALPHA_MAX, pre, **ev)
    addset("t.ushape", (v, scfg), [_ushape(d, scfg) for d in D], VOC_MAX, pre, **ev)
    addset("t.uword", (v, scfg), [_uword(d, scfg) for d in D], VOC_MAX, pre, **ev)
    addset("t.bigram", (v, scfg), [_bigram(d, scfg) for d in D], 4 * VOC_MAX, pre, **ev)
    return out[:MAX_ATOMS]


def mine_text_all(task, transforms=True):
    """Every text-structure invariant of the training positives: a list of (atom, meta); empty when no view is text."""
    U = task.U
    idx = list(bits(task.pos))
    msgs = [U.msgs[i] for i in idx]
    units = [task.unit[i] for i in idx]
    ch = choose_view(msgs, units, transforms)
    if ch is None:
        return mine_head(msgs, units) if msgs else []
    v, info = ch
    return mine_view(v, info, [_dec(v, m) for m in msgs], units)


def mine_text(task):
    """The closed-class structural tier of mine_text_all (meta["core"] == 1): printable share, character classes,
    constant terminator / delimiter counts, bracket balance and grouping, constant decoded positions of a chained view,
    and the head atoms. The open-class atoms (vocabularies, shapes, alphabets, count sets and bounds, the 2-local grammar)
    and the per-position character classes inside a text view (measured to be violated about as often as the baseline's
    constant bytes at 3-4 units) are left to mine_text_all, where their meta lets a prior grade them."""
    return [(a, meta) for a, meta in mine_text_all(task) if meta["core"]]
