#!/usr/bin/env python3
"""Planted synthetic datasets for the relation learner (development; known truth for every type, with decoys). Python 3.9, standard library only."""
import random, struct
import relation_learner as R

KINDS = ("echo", "affine", "xor", "length", "checksum", "counter", "table")


def _rb(rng, n):
    return bytes(rng.randrange(256) for _ in range(n))


def _put(buf, off, w, e, v):
    b = bytearray(buf)
    if off < 0:
        off = len(b) + off
    b[off:off + w] = (v % (1 << (8 * w))).to_bytes(w, "big" if e == "be" else "little")
    return bytes(b)


def plant(kind, seed, lineages=4, per=40, noise=0.0, lineage_specific=False, null=False, sizes=None, broken_last=False):
    """-> (views, intra, truth). truth = dict(type, target offset, width, endian, ...). null=True plants nothing (random bytes with the same layout)."""
    rng = random.Random("%s|%d" % (kind, seed))
    w = rng.choice([1, 2, 4]) if kind in ("affine", "echo", "xor", "length", "counter") else (rng.choice([2, 4]) if kind == "checksum" else rng.choice([1, 2]))
    e = "be" if w == 1 else rng.choice(["be", "le"])
    toff = rng.randrange(0, 12)
    k0 = rng.randrange(1, 1 << (8 * w))
    src_off = toff + w + rng.randrange(0, 8)
    fam = None
    sp, en, tail = 0, "end", False
    if kind == "checksum":
        fam = rng.choice([f for f, (fw, _) in R.FAMILIES.items() if fw == w])
        tail = rng.random() < 0.5
        sp = rng.randrange(0, 5)
        if tail:
            toff = -w
            en = "field"
        else:
            sp = rng.choice([0, 1, 2, 4, 8])
            en = rng.choice(["end", "end-1", "end-2"])
            toff = rng.randrange(0, 8)
            if sp <= toff + w - 1 and sp > toff - 1 or True:
                pass
    views, order = [], 0
    for li in range(lineages):
        k = (k0 + (li * 37 if lineage_specific else 0)) % (1 << (8 * w)) or 1
        ctr = rng.randrange(1 << (8 * w))
        for i in range(sizes[li] if sizes else per):
            L = rng.randrange(28, 90)
            x = _rb(rng, L)
            y = _rb(rng, rng.randrange(28, 90))
            y0 = y
            if not null:
                if kind in ("echo", "affine", "xor"):
                    s = int.from_bytes(x[src_off:src_off + w], "big" if e == "be" else "little")
                    v = s if kind == "echo" else (s + k if kind == "affine" else s ^ k)
                    y = _put(y, toff, w, e, v)
                elif kind == "length":
                    x = _put(x, toff, w, e, 2 * L - 5 if w > 1 and False else L - 3 if L - 3 < (1 << (8 * w)) else L)
                    y = x
                elif kind == "checksum":
                    z = _put(x, toff, w, e, 0)
                    ts = len(z) + toff if toff < 0 else toff
                    seg = R._span(z, ts, w, sp, en)
                    v = R.FAMILIES[fam][1](seg) ^ (k if fam == "crc32" else 0)
                    x = _put(z, toff, w, e, v)
                    y = x
                elif kind == "counter":
                    x = _put(x, toff, w, e, ctr)
                    ctr = (ctr + k) % (1 << (8 * w))
                    y = x
                elif kind == "table":
                    sel = rng.choice([3, 7, 11])
                    x = _put(x, src_off, 1, "be", sel)
                    y = _put(y, toff, w, e, {3: 0x11, 7: 0x2222, 11: 0x33}[sel] + li * 0 if not lineage_specific else {3: 0x11, 7: 0x2222, 11: 0x33}[sel] + li)
            if ((noise and rng.random() < noise) or (broken_last and li == lineages - 1)) and not null:
                tgt = y if kind in ("echo", "affine", "xor", "table") else x
                tgt = _put(tgt, toff, w, e, rng.randrange(1 << (8 * w)))
                if kind in ("echo", "affine", "xor", "table"):
                    y = tgt
                else:
                    x = y = tgt
            if kind in ("echo", "affine", "xor", "table"):
                views.append((li, x, y, order))
            else:
                views.append((li, x, x, order))
            order += 1
    intra = kind in ("length", "checksum", "counter")
    truth = {"type": {"echo": "affine", "affine": "affine", "xor": "xor"}.get(kind, kind), "toff": toff, "w": w, "e": e, "src_off": src_off if kind in ("echo", "affine", "xor", "table") else None, "family": fam,
             "k": 0 if kind == "echo" else k0, "span": (sp, en) if kind == "checksum" else None}
    return views, intra, truth


def matches(rel, truth):
    s = rel["spec"]
    t = s["target"]
    echo = truth["type"] == "affine" and not truth["k"]       # byte equality does not depend on endianness
    if truth["type"] == "table":     # a table over a sub-window of the planted field is the same relation
        if s["type"] != "table" or not (truth["toff"] <= t["offset"] < truth["toff"] + truth["w"]) or s["selector_offset"] != truth["src_off"]:
            return False
        return True
    if truth["type"] == "xor" and s["type"] == "xor" and t["offset"] == truth["toff"] and t["width"] == truth["w"] and s["source"]["offset"] == truth["src_off"]:
        c = rel["constant"]       # XOR with a constant is the same function in either endianness once the constant is byte-reversed
        k = truth["k"]
        return c == k or c == int.from_bytes(k.to_bytes(truth["w"], "big" if truth["e"] == "be" else "little"), "little" if truth["e"] == "be" else "big")
    if s["type"] != truth["type"] or t["offset"] != truth["toff"] or t["width"] != truth["w"] or (truth["w"] > 1 and t["endian"] != truth["e"] and not echo):
        return False
    if truth["type"] == "checksum" and s["family"] != truth["family"]:
        return False
    if truth["type"] in ("affine", "xor") and (s["source"]["offset"] != truth["src_off"] or (truth["k"] and rel["constant"] != truth["k"])):
        return False
    if truth["type"] in ("affine", "xor") and not truth["k"] and rel["constant"] != 0:
        return False
    if truth["type"] == "table" and s["selector_offset"] != truth["src_off"]:
        return False
    return True


def plant_conditional(kind, seed, lineages=4, per=40, null=False, whole=False, one_lineage=False):
    """A relation (affine, xor, length or checksum) that holds only where a selector byte is one of 1 or 2 values (25 % to 60 % of views); the target is random elsewhere.
    whole=True plants it on all views (vacuous condition); one_lineage=True makes it hold in the first lineage only. Returns (views, intra, truth, cond)."""
    rng = random.Random("cond|%s|%d" % (kind, seed))
    w = rng.choice([2, 4]) if kind == "checksum" else rng.choice([1, 2, 4])
    e = "be" if w == 1 else rng.choice(["be", "le"])
    toff = rng.randrange(0, 6) if kind != "checksum" else rng.choice([-w, rng.randrange(0, 6)])
    src_off = 8 + rng.randrange(0, 8)
    sel_off = 20 + rng.randrange(0, 6)
    vals = rng.sample(range(0, 256), rng.choice([1, 2]))
    k0 = rng.randrange(1, 1 << (8 * w))
    fam = rng.choice([f for f, (fw, _) in R.FAMILIES.items() if fw == w]) if kind == "checksum" else None
    sp, en = (0, "field") if toff < 0 else (rng.choice([0, 1, 2]), "end")
    views = []
    for li in range(lineages):
        for i in range(per):
            L = rng.randrange(30, 80)
            x = bytearray(rng.randrange(256) for _ in range(L))
            inside = whole or (rng.random() < 0.45)
            if one_lineage and li > 0:
                inside = False
            x[sel_off] = rng.choice(vals) if inside else rng.choice([v for v in range(256) if v not in vals])
            y = bytearray(rng.randrange(256) for _ in range(rng.randrange(30, 80)))
            if kind in ("affine", "xor"):
                if inside and not null:
                    s = int.from_bytes(bytes(x[src_off:src_off + w]), "big" if e == "be" else "little")
                    y = bytearray(_put(bytes(y), toff, w, e, (s + k0) if kind == "affine" else (s ^ k0)))
                views.append((li, bytes(x), bytes(y), len(views)))
            else:
                if kind == "length":
                    if inside and not null:
                        x = bytearray(_put(bytes(x), toff, w, e, L - 3))
                else:
                    if inside and not null:
                        z = _put(bytes(x), toff, w, e, 0)
                        ts = len(z) + toff if toff < 0 else toff
                        seg = R._span(z, ts, w, sp, en)
                        x = bytearray(_put(z, toff, w, e, R.FAMILIES[fam][1](seg) ^ (k0 if fam == "crc32" else 0)))
                views.append((li, bytes(x), bytes(x), len(views)))
    intra = kind in ("length", "checksum")
    truth = {"type": kind, "toff": toff, "w": w, "e": e, "src_off": src_off if kind in ("affine", "xor") else None, "family": fam, "k": k0 if kind in ("affine", "xor") else 0, "span": (sp, en) if kind == "checksum" else None}
    return views, intra, truth, {"selector_offset": sel_off, "values": sorted(vals)}


def matches_conditional(rel, truth, cond):
    if not rel.get("conditional"):
        return False
    c = rel["condition"]
    if c["selector_offset"] != cond["selector_offset"] or c["values"] != cond["values"]:
        return False
    return matches(rel, truth)
