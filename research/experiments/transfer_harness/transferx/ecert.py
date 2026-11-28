"""Template matcher and exact uniform-null acceptance probability for learner v3 (class E).

Model segments, in order of position:
  ("C", bytes)                      fixed bytes
  ("V", w)                          w unconstrained bytes
  ("E1", w, endian, u, anchor, d)   LENREL: value = rem/u + d, rem = bytes after this field to message end
                                    (anchor "end") or the whole message length (anchor "start"); rem % u == 0
  ("E3", d)                         VARINT length field, canonical base-128 of 1-4 bytes, value = rem + d,
                                    rem = bytes after the varint; must be the LAST structured segment
                                    (implementation limit 1, accepted by the Theorist in T-1b)
  ("E4", cw, endian, k, t, trailer) COUNTED: count field of cw bytes = number of k-byte elements, then
                                    elements, then a t-byte constant trailer; ends the structured prefix
  ("E2", tw, lw, endian, whole)     TLV region to the end of the message: tag tw bytes (unconstrained,
                                    fixed width per template), length lw bytes counting the value only or
                                    the whole element, 1-16 elements (implementation limit 2: fixed-width tags)

accept_prob_max(model) returns (max over null lengths L <= L_MAX of the exact probability that a uniform
random byte string of length L is accepted, argmax L). L_MAX = 512 is a stated range limit.
"""
import json
import math
import os

L_MAX = 512
MAX_ELEMS = 16
A = 256
HERE = os.path.dirname(os.path.abspath(__file__))
TLV_CACHE = os.path.join(HERE, "..", "results", "ecert_tlv_cache.json")


def varint_bytes(v):
    if v < 0:
        return None
    n = 1
    while v >= 128:
        v >>= 7
        n += 1
    return n if n <= 4 else None


def read_varint(m, o):
    """Canonical varint at o. Returns (value, nbytes) or None."""
    v = 0
    for i in range(4):
        if o + i >= len(m):
            return None
        b = m[o + i]
        v |= (b & 0x7F) << (7 * i)
        if not (b & 0x80):
            if i > 0 and (b & 0x7F) == 0:
                return None        # non-canonical (trailing zero group)
            return v, i + 1
    return None


def accepts(model, m):
    L = len(m)
    o = 0
    for s in model["segs"]:
        k = s[0]
        if k == "C":
            if m[o:o + len(s[1])] != s[1]:
                return False
            o += len(s[1])
        elif k == "V":
            o += s[1]
            if o > L:
                return False
        elif k == "E1":
            _, w, e, u, anchor, d = s
            if o + w > L:
                return False
            rem = (L - o - w) if anchor == "end" else L
            if rem % u or int.from_bytes(m[o:o + w], e) != rem // u + d:
                return False
            o += w
        elif k == "E3":
            r = read_varint(m, o)
            if r is None or r[0] != (L - o - r[1]) + s[1]:
                return False
            return True
        elif k == "E4":
            _, cw, e, kk, t, trailer = s
            if o + cw + t > L:
                return False
            rem = L - o - cw - t
            if rem % kk or int.from_bytes(m[o:o + cw], e) != rem // kk or m[L - t:] != trailer:
                return False
            return True
        elif k == "E2":
            _, tw, lw, e, whole = s
            pos = o
            c = 0
            while pos < L:
                if pos + tw + lw > L:
                    return False
                v = int.from_bytes(m[pos + tw:pos + tw + lw], e)
                size = (tw + lw + v) if not whole else v
                if whole and size < tw + lw:
                    return False
                pos += size
                c += 1
                if pos > L or c > MAX_ELEMS:
                    return False
            return pos == L and c >= 1
    return o <= L


def _tlv_table(tw, lw, whole):
    """f[R] = exact probability that uniform random bytes of length R tile into 1..16 TLV elements."""
    key = "%d,%d,%d" % (tw, lw, int(whole))
    cache = {}
    if os.path.exists(TLV_CACHE):
        cache = json.load(open(TLV_CACHE))
        if key in cache:
            return cache[key]
    R = L_MAX
    hdr = tw + lw
    pl = A ** (-lw)
    vmax = min(A ** lw - 1, R)
    g = [[0.0] * (R + 1) for _ in range(MAX_ELEMS + 1)]
    g[0][0] = 1.0
    for c in range(MAX_ELEMS):
        row, nxt = g[c], g[c + 1]
        for p in range(R + 1):
            gp = row[p]
            if gp == 0.0:
                continue
            gp *= pl
            if whole:
                for v in range(hdr, vmax + 1):
                    q = p + v
                    if q > R:
                        break
                    nxt[q] += gp
            else:
                for v in range(0, vmax + 1):
                    q = p + hdr + v
                    if q > R:
                        break
                    nxt[q] += gp
    f = [sum(g[c][r] for c in range(1, MAX_ELEMS + 1)) for r in range(R + 1)]
    cache[key] = f
    json.dump(cache, open(TLV_CACHE, "w"))
    return f


def prob_for_length(model, L):
    """Exact acceptance probability for uniform random bytes of length L."""
    p = 1.0
    o = 0
    for s in model["segs"]:
        k = s[0]
        if k == "C":
            o += len(s[1])
            p *= A ** (-len(s[1]))
            if o > L:
                return 0.0
        elif k == "V":
            o += s[1]
            if o > L:
                return 0.0
        elif k == "E1":
            _, w, e, u, anchor, d = s
            if o + w > L:
                return 0.0
            rem = (L - o - w) if anchor == "end" else L
            v = rem // u + d
            if rem % u or v < 0 or v >= A ** w:
                return 0.0
            p *= A ** (-w)
            o += w
        elif k == "E3":
            tot = 0.0
            for nb in range(1, 5):
                rem = L - o - nb
                if rem < 0:
                    continue
                v = rem + s[1]
                if v >= 0 and varint_bytes(v) == nb:
                    tot += A ** (-nb)
            return p * tot
        elif k == "E4":
            _, cw, e, kk, t, trailer = s
            rem = L - o - cw - t
            if rem < 0 or rem % kk or rem // kk >= A ** cw:
                return 0.0
            return p * A ** (-cw) * A ** (-t)
        elif k == "E2":
            _, tw, lw, e, whole = s
            R = L - o
            if R < 1 or R > L_MAX:
                return 0.0
            return p * _tlv_table(tw, lw, whole)[R]
    return p if o <= L else 0.0


def min_length(model):
    o = 0
    for s in model["segs"]:
        if s[0] == "C":
            o += len(s[1])
        elif s[0] == "V":
            o += s[1]
        elif s[0] == "E1":
            o += s[1]
        elif s[0] == "E3":
            return o + 1
        elif s[0] == "E4":
            return o + s[1] + s[4]
        elif s[0] == "E2":
            return o + s[1] + s[2]
    return o


def accept_prob_max(model):
    best, arg = 0.0, None
    for L in range(max(1, min_length(model)), L_MAX + 1):
        p = prob_for_length(model, L)
        if p > best:
            best, arg = p, L
    return best, arg


def cert_bits(model):
    p, _ = accept_prob_max(model)
    return float("inf") if p <= 0 else -math.log2(p)
