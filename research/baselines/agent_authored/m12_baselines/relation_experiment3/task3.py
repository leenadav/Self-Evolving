#!/usr/bin/env python3
"""Relation experiment 3 task family: missing-check tasks with a hidden trailing-byte dependency. Python 3.9, standard library only.
Wire kinds (w = x + [trailer], trailer = f(prefix)): K5 sum + 0x5A; K6 sum over even positions; K7 sum xor length; K8 xor + 0x21 (all expressible in primsearch's vocabulary,
none in the relation learner's families) and K9 CRC-8 (poly 0x07), which is OUTSIDE the vocabulary (a negative control for the search)."""
import primsearch as P

KINDS = ("K5", "K6", "K7", "K8", "K9")
EXPR = {
    "K5": ("none", ("S", 0, "field"), None, ("+", 0x5A)),
    "K6": ("none", ("E", 0, 0, "field"), None, None),
    "K7": ("^", ("S", 0, "field"), ("L",), None),
    "K8": ("none", ("X", 0, "field"), None, ("+", 0x21)),
}


def crc8(b):
    c = 0
    for v in b:
        c ^= v
        for _ in range(8):
            c = ((c << 1) ^ 0x07) & 255 if c & 128 else (c << 1) & 255
    return c


def trailer(kind, w_with_placeholder):
    if kind == "K9":
        return crc8(w_with_placeholder[:-1])
    return P.ev(EXPR[kind], w_with_placeholder, -1)


def wrap(kind, x):
    w = bytes(x) + b"\x00"
    if len(w) > 256:
        return None
    return bytes(x) + bytes([trailer(kind, w)])


def unwrap_positional(w):
    return w[:-1]


def valid(kind, w):
    return len(w) >= 2 and w[-1] == trailer(kind, w)


def corrupt(w, rng):
    b = bytearray(w)
    b[-1] = (b[-1] + rng.choice((1, 2, 3, 5, 17, 101))) % 256
    return bytes(b)


def check_holds(cand, w):
    """cand = (toff, expr) in primsearch's form."""
    toff, expr = cand
    if expr == "crc8":
        return len(w) >= 2 and w[-1] == crc8(w[:-1])
    return P.holds(expr, toff, w)


def true_cand(kind):
    return (-1, EXPR[kind]) if kind != "K9" else None


def blind_space():
    """A's space: every concrete expression (constants enumerated) of depth 1 and the constant-free depth 2 over the same terminals, trailing-byte target only."""
    out = []
    for t in P.TERMS:
        out.append((-1, ("none", t, None, None)))
    for cop in ("+", "^"):
        for t in P.TERMS:
            for c in range(256):
                out.append((-1, ("none", t, None, (cop, c))))
    for op in ("+", "^"):
        for i, a in enumerate(P.TERMS):
            for b in P.TERMS[i + 1:]:
                out.append((-1, (op, a, b, None)))
    return out


def self_test():
    import random
    rng = random.Random(2)
    for k in KINDS:
        for n in (3, 9, 30):
            x = bytes(rng.randrange(256) for _ in range(n))
            w = wrap(k, x)
            assert valid(k, w) and not valid(k, corrupt(w, rng))
            if k != "K9":
                assert check_holds(true_cand(k), w) and not check_holds(true_cand(k), corrupt(w, rng))
    bs = blind_space()
    assert len(bs) == 17 + 2 * 17 * 256 + 2 * (17 * 16 // 2), len(bs)
    for k in KINDS[:4]:
        assert any(c == true_cand(k) for c in bs) or k == "K6" and any(c == true_cand(k) for c in bs), k
    print("task3 self-test ok; blind space", len(bs))


if __name__ == "__main__":
    self_test()
