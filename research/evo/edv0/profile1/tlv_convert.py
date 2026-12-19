#!/usr/bin/env python3
"""menu rev 6 (TLV-1): one fable_dev tlv atom (tuple form, research/evo/edv0/fable_dev/m_tlv.py) -> one profile/1 "tlv" atom.
Pure. Only the conservative menu converts (fable_dev/plain.py: fixed-width length codes, starts as offsets); a grammar with the
top-bit escape code "v" or with starts keyed by the transport raises ValueError (the caller drops the atom and counts it)."""


def _grammar(g):
    S, tw, le, incl, pad = g
    if isinstance(S[0], tuple):
        raise ValueError("starts keyed by the transport are not in the menu")
    if le == "v":
        raise ValueError('the top-bit escape length code "v" is not in the menu')
    return {"s": list(S), "tw": tw, "le": le, "incl": incl, "pad": pad}


def _step(s):
    return s if isinstance(s, int) else bytes(s).hex()


def to_tlv(a):
    kind = a[0]
    if not kind.startswith("tlv"):
        raise ValueError("not a tlv atom: %r" % (kind,))
    k = kind[3:] or "tlv"
    out = {"a": "tlv", "k": k, "gs": [_grammar(g) for g in a[1]]}
    if k == "tlv":
        pass
    elif k == "g":
        out["c"] = [[None if p is None else bytes(p).hex(), bytes(t).hex()] for p, t in sorted(a[2], key=repr)]
    elif k in ("X", "L", "B", "T", "K", "N", "M"):
        out["path"] = [_step(s) for s in a[2]]
        if k in ("L", "N"):
            out["ns"] = sorted(a[3])
        elif k == "B":
            out["j"], out["vs"] = a[3], sorted(a[4])
        elif k in ("T", "K"):
            out["tags"] = sorted(bytes(t).hex() for t in a[3])
        elif k == "M":
            out["n"] = a[3]
    else:
        raise ValueError("unknown tlv kind %r" % (kind,))
    return out
