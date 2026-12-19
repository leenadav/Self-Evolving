#!/usr/bin/env python3
"""Row universe with cached atom bitmasks, and the evaluation of atoms on payload bytes.

An ATOM is a hashable tuple describing a generic predicate over (payload bytes, transport). Every atom kind is
family-agnostic: its parameters (offsets, values, widths, adjustments) are always fitted from the training rows handed to a
learner; no atom carries a protocol constant. What IS chosen by a person is the menu of atom kinds itself and the search
caps of the miners (see the knowledge-leak audit in RESULT.md). The kinds:

  ("b",  k, V)            byte k from the start is in the set V            (holds vacuously when the message is shorter)
  ("e",  j, V)            byte j from the end (j = 0 is the last byte) in V (vacuous when shorter)
  ("bm", k, mask, val)    (byte k & mask) == val                           (vacuous when shorter)
  ("lmin", n) ("lmax", n) length bounds
  ("lset", L)             length in the set L
  ("lmod", m, r)          length mod m == r
  ("lf", k, w, order, adj, rel)   the integer field at offset k (width w, order "big"/"little"/"dec"/"hex") relates to the
                          length: rel "eq": value == len - adj; rel "le": value <= len - adj (a frame that may be followed
                          by more bytes); false when the field cannot be read
  ("tr", t)               transport == t

A RULE is a list of conjunctions (each a tuple of atoms); it matches when any conjunction holds entirely. The empty list
never matches (abstention).
"""

DEC = frozenset(range(0x30, 0x3A))                                   # ASCII digits
HEXD = DEC | frozenset(range(0x41, 0x47)) | frozenset(range(0x61, 0x67))   # ASCII hex digits, both cases


def read_int(m, k, w, order):
    """Integer field value or None. Binary orders read exactly w bytes; "dec"/"hex" read exactly w ASCII digits."""
    if k < 0 or len(m) < k + w:
        return None
    s = m[k:k + w]
    if order == "big" or order == "little":
        return int.from_bytes(s, order)
    if order == "dec":
        for c in s:
            if c not in DEC:
                return None
        return int(s)
    if order == "hex":
        for c in s:
            if c not in HEXD:
                return None
        return int(s, 16)
    raise ValueError(order)


def holds(a, m, transport=None):
    t = a[0]
    if t == "b":
        k = a[1]
        return len(m) <= k or m[k] in a[2]
    if t == "e":
        j = a[1]
        return len(m) <= j or m[len(m) - 1 - j] in a[2]
    if t == "bm":
        k = a[1]
        return len(m) <= k or (m[k] & a[2]) == a[3]
    if t == "lmin":
        return len(m) >= a[1]
    if t == "lmax":
        return len(m) <= a[1]
    if t == "lset":
        return len(m) in a[1]
    if t == "lmod":
        return len(m) % a[1] == a[2]
    if t == "lf":
        v = read_int(m, a[1], a[2], a[3])
        if v is None:
            return False
        return v == len(m) - a[4] if a[5] == "eq" else v <= len(m) - a[4]
    if t == "tr":
        return transport == a[1]
    f = EXTRA.get(t)
    if f is None:
        raise ValueError("unsupported atom kind %r" % (t,))
    return f(a, m, transport)


EXTRA = {}   # atom kind -> function(atom, msg, transport) -> bool; other modules register further generic kinds here


def bits(x):
    while x:
        low = x & -x
        yield low.bit_length() - 1
        x ^= low


class Universe:
    """All rows of the traffic file, with per-atom bitmasks (bit i <-> row i) cached."""

    def __init__(self, rows):
        self.n = len(rows)                # the row dicts (which hold the label strings) are deliberately not kept here
        self.msgs = [r["msg"] for r in rows]
        self.trs = [r["transport"] for r in rows]
        self.all = (1 << self.n) - 1
        self._cache = {}
        self._eq = {}

    def mask(self, a):
        c = self._cache.get(a)
        if c is None:
            t = a[0]
            if t == "b" or t == "e":
                c = self._absent(t, a[1])
                for v in a[2]:
                    c |= self._eqmask(t, a[1], v)
            else:
                c = 0
                for i in range(self.n):
                    if holds(a, self.msgs[i], self.trs[i]):
                        c |= 1 << i
            self._cache[a] = c
        return c

    def _table(self, t, k):
        key = (t, k)
        tab = self._eq.get(key)
        if tab is None:
            tab = {}
            for i, m in enumerate(self.msgs):
                if len(m) > k:
                    v = m[k] if t == "b" else m[len(m) - 1 - k]
                else:
                    v = -1
                tab[v] = tab.get(v, 0) | (1 << i)
            self._eq[key] = tab
        return tab

    def _eqmask(self, t, k, v):
        return self._table(t, k).get(v, 0)

    def _absent(self, t, k):
        return self._table(t, k).get(-1, 0)

    def conj_mask(self, atoms, within=None):
        c = self.all if within is None else within
        for a in atoms:
            c &= self.mask(a)
            if not c:
                break
        return c

    def rule_mask(self, rule, within=None):
        out = 0
        for conj in rule:
            out |= self.conj_mask(conj, within)
        return out
