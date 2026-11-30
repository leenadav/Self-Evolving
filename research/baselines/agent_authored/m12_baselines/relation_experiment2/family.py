#!/usr/bin/env python3
"""Structural-dependency wrappers for the M3 development tasks (relation experiment 2). Python 3.9, standard library only.
A wrapper turns a task's message x into a wire message w with a structural dependency, so that a mutated w that breaks the dependency is rejected
(label None) before the engine's own label is computed. The wrapped engine is classify_w(w) = classify(x) if valid(w) else None.
Kinds: K1 outer length byte; K2 trailing 1-byte sum; K3 nested lengths (outer and inner); K4 outer length plus trailing 1-byte xor over everything before it.
Relation specs use the relation learner's format (length: target window, multiplier, constant; checksum: family, span)."""

KINDS = ("K1", "K2", "K3", "K4")
FIELD_END = False   # registered behaviour: a checksum span ending at "field" (up to the target) is not applied; post-hoc variant sets it True


def _xor8(b):
    r = 0
    for v in b:
        r ^= v
    return r


def wrap(kind, x):
    x = bytes(x)
    if kind == "K1":
        w = bytes([len(x)]) + x
    elif kind == "K2":
        w = x + bytes([sum(x) & 255])
    elif kind == "K3":
        w = bytes([len(x) + 1, len(x)]) + x
    elif kind == "K4":
        body = bytes([len(x) + 1]) + x
        w = body + bytes([_xor8(body)])
    else:
        raise ValueError(kind)
    if len(w) > 256 or (kind in ("K1", "K3", "K4") and len(x) + 1 > 255):
        return None
    return w


def unwrap(kind, w):
    """x if the dependency holds, else None."""
    w = bytes(w)
    if kind == "K1":
        return w[1:] if len(w) >= 1 and w[0] == len(w) - 1 else None
    if kind == "K2":
        return w[:-1] if len(w) >= 1 and w[-1] == (sum(w[:-1]) & 255) else None
    if kind == "K3":
        return w[2:] if len(w) >= 2 and w[0] == len(w) - 1 and w[1] == len(w) - 2 else None
    if kind == "K4":
        return w[1:-1] if len(w) >= 2 and w[0] == len(w) - 1 and w[-1] == _xor8(w[:-1]) else None
    raise ValueError(kind)


def valid(kind, w):
    return unwrap(kind, w) is not None


def wrapped_engine(kind, fn):
    def f(w):
        x = unwrap(kind, w)
        return None if x is None else fn(x)
    return f


def _len(off, const, width=1):
    return {"spec": {"type": "length", "target": {"offset": off, "width": width, "endian": "be"}, "multiplier": 1}, "constant": const, "status": "admitted"}


def _cks(fam, start=0, end="end-1"):
    return {"spec": {"type": "checksum", "target": {"offset": -1, "width": 1, "endian": "be"}, "family": fam, "span": {"start": start, "end": end}}, "constant": 0, "status": "admitted"}


def wrapper_relations(kind):
    """The generator-side truth about the wrapper (an oracle, never given to the learner)."""
    return {"K1": [_len(0, -1)], "K2": [_cks("sum8")], "K3": [_len(0, -1), _len(1, -2)], "K4": [_len(0, -1), _cks("xor8")]}[kind]


def inner_relations(layout, kind):
    """The inner layout's own length relations (read from the engine headers), shifted by the wrapper: h = header bytes before x, o = bytes the wrapper adds."""
    h = {"K1": 1, "K2": 0, "K3": 2, "K4": 1}[kind]
    o = {"K1": 1, "K2": 1, "K3": 2, "K4": 2}[kind]
    if layout == "L4":
        return [_len(h, -(o + 1))]         # x[0] = len(x) - 1 = len(w) - o - 1
    if layout == "L2":
        return [_len(h + 11, -(12 + o))]   # x[11] = len(x) - 12 = len(w) - o - 12
    return []


def _end_pos(tok, n):
    return {"field": None, "end": n, "end-1": n - 1, "end-2": n - 2, "end-4": n - 4, "end-8": n - 8}[tok]


_FAM = {"sum8": lambda b: sum(b) & 255, "xor8": _xor8}


def repair(msg, rels):
    """Re-apply relations: lengths first (target window = multiplier * len + constant, mod 2^(8w)), then checksums (sum8 or xor8 over the span, target excluded).
    Relation types or checksum families that are not implemented here are skipped (the caller counts them)."""
    b = bytearray(msg)
    for r in rels:
        sp = r["spec"]
        if sp["type"] != "length":
            continue
        t = sp["target"]; w = t["width"]; off = t["offset"] + (len(b) if t["offset"] < 0 else 0)
        if off < 0 or off + w > len(b):
            continue
        v = (sp["multiplier"] * len(b) + r["constant"]) % (1 << (8 * w))
        b[off:off + w] = v.to_bytes(w, "big" if t["endian"] == "be" else "little")
    for r in rels:
        sp = r["spec"]
        if sp["type"] != "checksum" or sp.get("family") not in _FAM:
            continue
        t = sp["target"]; w = t["width"]; off = t["offset"] + (len(b) if t["offset"] < 0 else 0)
        s, e = sp["span"]["start"], sp["span"]["end"]
        end = off if (e == "field" and FIELD_END) else _end_pos(e, len(b))
        if end is None or off < 0 or off + w > len(b) or end <= s:
            continue
        seg = bytearray(b[s:end])
        for i in range(max(off, s), min(off + w, end)):
            seg[i - s] = 0
        b[off:off + w] = _FAM[sp["family"]](bytes(seg)).to_bytes(w, "big")
    return bytes(b)


def self_test():
    import random
    for kind in KINDS:
        for L, inner in (("L4", bytes([5, 1, 2, 3, 4, 5])), ("L1", bytes(range(10))), ("L2", bytes(range(1, 31)))):
            x = inner if L != "L4" else bytes([len(inner) - 1]) + inner[1:]
            w = wrap(kind, x)
            assert w is not None and unwrap(kind, w) == x
            assert repair(w, wrapper_relations(kind)) == w, (kind, "oracle repair must keep a valid message")
            rng = random.Random(1)
            for _ in range(50):
                b = bytearray(w); i = rng.randrange(len(b)); b[i] = (b[i] + 1) % 256
                m = bytes(b)
                r = repair(m, wrapper_relations(kind))
                if i >= (2 if kind == "K3" else 1) and i < len(m) - (1 if kind in ("K2", "K4") else 0):
                    assert valid(kind, r), (kind, i)      # a payload byte changed: repair restores validity
            # a length-changing mutation is repaired too
            m = w + b"\x07"
            assert valid(kind, repair(m, wrapper_relations(kind))), kind
    print("family self-test ok")


if __name__ == "__main__":
    self_test()
