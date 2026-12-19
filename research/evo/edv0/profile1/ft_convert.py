#!/usr/bin/env python3
"""menu rev 4 (TEXT-1): one fable_dev text atom (tuple form, research/evo/edv0/fable_dev/m_text.py) -> one profile/1 "ft" atom.
Pure. Only the identity view converts; any other view raises ValueError (the caller drops the atom and counts it)."""


def _hex(b):
    return bytes(b).hex()


def _cfg(c):
    pairs, q, e = c
    return {"pairs": _hex(pairs), "q": q, "e": e}


def to_ft(a):
    kind = a[0]
    if not kind.startswith("t."):
        raise ValueError("not a text atom: %r" % (kind,))
    if tuple(a[1]) != ("id", 0) and a[1][0] != "id":
        raise ValueError("view %r: only the identity view has an ft atom" % (a[1],))
    k = kind[2:]
    out = {"a": "ft", "k": k}
    if k in ("pmin", "plen"):
        out["n"] = a[2]
    elif k in ("cls", "alpha"):
        out["vs"] = sorted(a[2])
    elif k == "end":
        out["hex"] = _hex(a[2])
    elif k in ("tcnt", "cset"):
        out.update(hex=_hex(a[2]), ns=sorted(a[3]))
    elif k == "cmin":
        out.update(hex=_hex(a[2]), n=a[3])
    elif k == "tok1":
        out.update(hex=_hex(a[2]), lower=int(bool(a[3])), toks=sorted(_hex(t) for t in a[4]))
    elif k == "shp1":
        out.update(hex=_hex(a[2]), toks=sorted(_hex(t) for t in a[3]))
    elif k in ("b", "e", "bc", "ec"):
        out.update(o=a[2], vs=sorted(a[3]))
    elif k in ("bal", "top"):
        out.update(_cfg(a[2]))
    elif k == "ngrp":
        out.update(_cfg(a[2]), ns=sorted(a[3]))
    elif k == "out":
        out.update(_cfg(a[2]), vs=sorted(a[3]))
    elif k in ("dmax", "dmin"):
        out.update(_cfg(a[2]), n=a[3])
    elif k == "keys":
        out.update(_cfg(a[2]), sep=a[3], lvl=a[4], toks=sorted(t.encode("latin-1").hex() for t in a[5]))
    elif k == "upunct":
        out.update(_cfg(a[2]), vs=sorted(a[3]))
    elif k in ("ushape", "uword"):
        out.update(_cfg(a[2]), toks=sorted(t.encode("latin-1").hex() for t in a[3]))
    elif k == "bigram":
        out.update(_cfg(a[2]), grams=sorted([ord(g[0]), ord(g[1])] for g in a[3]))
    else:
        raise ValueError("unknown text kind %r" % (kind,))
    return out
