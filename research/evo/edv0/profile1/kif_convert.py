#!/usr/bin/env python3
"""Fable kif atom (fable_dev/m_rel.py, byte key) -> profile/1 kif atom (menu rev 5). Dev-only mapping helper for adapters.

  to_kif(("kif", ("kb", i, v), cons))  -> {"a": "kif", "o": i, "v": v, "then": [consequent]}
  group([kif atoms with one key])      -> one kif atom whose consequents are all of theirs (an implication distributes over AND)
A transport key ("ktr") or a single-bit key ("kbit") is refused: the conservative miner set never emits them."""


def then(cons):
    k = cons[0]
    if k == "lset":
        return {"c": "len", "ns": sorted(cons[1])}
    if k == "b":
        return {"c": "b", "o": cons[1], "vs": sorted(cons[2])}
    if k == "lf":
        _, o, w, order, adj, rel = cons
        if rel != "eq" or order not in ("big", "little"):
            raise ValueError("kif lf consequent must be eq with a binary order")
        return {"c": "lf", "o": o, "w": w, "e": "be" if order == "big" else "le", "adj": adj}
    if k == "z":
        return {"c": "z", "lo": cons[1], "hi": cons[2]}
    if k == "sum":
        return {"c": "sum", "o": cons[1], "r": cons[2], "adj": cons[3]}
    raise ValueError("unsupported kif consequent %r" % (k,))


def to_kif(a):
    if a[0] != "kif" or a[1][0] != "kb":
        raise ValueError("only byte-keyed kif atoms are ported (menu rev 5)")
    return {"a": "kif", "o": a[1][1], "v": a[1][2], "then": [then(a[2])]}


def group(atoms):
    keys = {a[1] for a in atoms}
    if len(keys) != 1:
        raise ValueError("group: all atoms must share one key")
    first = to_kif(atoms[0])
    first["then"] = [then(a[2]) for a in atoms]
    return first
