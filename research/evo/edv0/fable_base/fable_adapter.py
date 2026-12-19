#!/usr/bin/env python3
"""Fable rule -> profile/1 adapter (FABLE-BASE-1, dev, NOT COUNTED). Pure: no file reads, no compile.py changes.

A Fable rule is a list of conjunctions of atoms (fable_dev/core.py). to_profile() maps each conjunction to one profile/1
clause per transport, atom by atom, and logs every atom with a status:
  exact      the profile/1 atom decides the same as the Fable atom on every message that is long enough to read it
             (Fable's byte atoms hold VACUOUSLY on a message too short to reach the byte; profile/1's are false there:
             the profile is stricter on such short messages, and the agreement check measures it)
  hull       mapped to a LOOSER profile/1 atom (lset -> its [min, max] length range; a byte set > 16 values -> its range)
  dropped    no profile/1 atom expresses it; it is left out, so the clause is LOOSER (kind counted)
  framed     a TCP clause without a lenfield cannot carry len_le / end-anchored atoms (compile.canonical refuses them): left out
A profile is "exact" only if every atom of every clause is exact (and no TCP frame drop happened).
"""
PROFILE_SCHEMA = "profile/1"
ENTRANT = "fable-b0"
MAX_OFFSET = 63
IN_MAX = 16
LENFIELD_C_MIN = -4
ORDER = {"big": "be", "little": "le"}


def _byte_set(at, o, vals):
    vals = sorted(vals)
    if o > MAX_OFFSET:
        return [], "dropped", "offset > 63"
    if len(vals) == 1:
        return [{"a": "eq", "at": at, "o": o, "w": 1, "e": "be", "v": vals[0]}], "exact", None
    if len(vals) <= IN_MAX:
        return [{"a": "in", "at": at, "o": o, "w": 1, "e": "be", "vs": vals}], "exact", None
    lo, hi = vals[0], vals[-1]
    if hi - lo + 1 == len(vals):
        return [{"a": "range", "at": at, "o": o, "w": 1, "e": "be", "lo": lo, "hi": hi}], "exact", None
    if lo == 0 and hi == 255:
        return [], "dropped", "byte set > 16 values spanning 0..255"
    return [{"a": "range", "at": at, "o": o, "w": 1, "e": "be", "lo": lo, "hi": hi}], "hull", "byte set > 16 values -> range"


def atom(a):
    """(profile/1 atoms, status, note) for one Fable atom (tuple form). Transport atoms are handled by to_profile."""
    k = a[0]
    if k == "b":
        return _byte_set("start", a[1], a[2])
    if k == "e":
        return _byte_set("end", a[1], a[2])
    if k == "bm":
        if a[1] > MAX_OFFSET:
            return [], "dropped", "offset > 63"
        if a[2] == 0:
            return [], "exact", "mask 0 always holds"
        return [{"a": "mask", "at": "start", "o": a[1], "w": 1, "e": "be", "m": a[2], "v": a[3] & a[2]}], "exact", None
    if k == "lmin":
        return [{"a": "len_ge", "n": a[1]}], "exact", None
    if k == "lmax":
        return [{"a": "len_le", "n": a[1]}], "exact", None
    if k == "lset":
        L = sorted(a[1])
        out = [{"a": "len_ge", "n": L[0]}, {"a": "len_le", "n": L[-1]}]
        return out, ("exact" if L[-1] - L[0] + 1 == len(L) else "hull"), (None if L[-1] - L[0] + 1 == len(L) else "length set -> range")
    if k == "lf":
        _, o, w, order, adj, rel = a
        if rel != "eq":
            return [], "dropped", "lf rel %s" % rel
        if order not in ORDER:
            return [], "dropped", "lf order %s" % order
        if w not in (1, 2, 4):
            return [], "dropped", "lf width %d" % w
        if o > MAX_OFFSET or adj < LENFIELD_C_MIN:
            return [], "dropped", "lf offset/adjust out of the profile/1 range"
        return [{"a": "lenfield", "o": o, "w": w, "e": ORDER[order], "c": adj}], "exact", None
    return [], "dropped", "kind %s" % k


def to_profile(label, rule, transports=("tcp", "udp")):
    """(doc, log). log = list of {"clause", "kind", "status", "note"}; doc["clauses"] may be empty (nothing expressible)."""
    clauses, log = [], []
    for i, conj in enumerate(rule):
        ts = [a[1] for a in conj if a[0] == "tr"]
        ts = sorted(set(ts)) if ts else list(transports)
        ats = []
        for a in conj:
            if a[0] == "tr":
                log.append({"clause": i, "kind": "tr", "status": "exact", "note": None})
                continue
            out, st, note = atom(a)
            log.append({"clause": i, "kind": a[0], "status": st, "note": note})
            ats += out
        for t in ts:
            cats = ats
            if t == "tcp" and not any(x["a"] == "lenfield" for x in ats):
                bad = [x for x in ats if x["a"] == "len_le" or x.get("at") == "end"]
                for x in bad:
                    log.append({"clause": i, "kind": x["a"], "status": "framed", "note": "tcp without lenfield"})
                cats = [x for x in ats if x not in bad]
            if cats:
                clauses.append({"transport": t, "atoms": cats})
            else:
                log.append({"clause": i, "kind": "*", "status": "dropped", "note": "clause empty on %s (would match everything)" % t})
    doc = {"schema": PROFILE_SCHEMA, "label": label, "entrant": ENTRANT, "lookup": [], "clauses": clauses}
    return doc, log


def exact(log):
    return all(x["status"] == "exact" for x in log)
