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
  On TCP a lenfield is a FRAME (the clause holds when the frame fits in the payload; bytes after it are the next message),
  while Fable's lf eq says field == len(payload): a TCP clause with a lenfield is logged "hull" (looser) once.
A profile is "exact" only if every atom of every clause is exact (and no TCP frame drop happened).

split_short=True (option, for the E2E chain) removes the short-message difference on UDP clauses: Fable's b/e/bm atom at
offset k holds vacuously when len <= k, so a conjunction is split into length intervals at the distinct thresholds k+1. The
clause for [lo, hi] carries len_ge lo / len_le hi and only the byte atoms readable at lo. On a message that is long enough,
this is the same conjunction; on a short one it is exactly Fable's vacuous reading. TCP clauses cannot carry len_le without a
lenfield, and a lenfield clause evaluates a frame, so TCP is not split: such a clause is logged "tighter" (it needs the
longest threshold). If the split would pass compile's 16-clause cap, the profile is left unsplit and the skip is logged.
"""
PROFILE_SCHEMA = "profile/1"
ENTRANT = "fable-b0"
MAX_OFFSET = 63
IN_MAX = 16
MAX_CLAUSES = 16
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


def _need(x):
    """Shortest message on which a byte atom can be read (None: not a vacuous byte atom)."""
    return x["o"] + 1 if "at" in x else None


def split_by_length(ats):
    """Length-interval clauses (atom lists) equal to Fable's vacuous reading of the conjunction `ats`."""
    lo0 = max([x["n"] for x in ats if x["a"] == "len_ge"] or [0])
    hi0 = min([x["n"] for x in ats if x["a"] == "len_le"] or [None], key=lambda v: float("inf") if v is None else v)
    rest = [x for x in ats if x["a"] not in ("len_ge", "len_le")]
    cuts = sorted({_need(x) for x in rest if _need(x) is not None and _need(x) > lo0})
    if not cuts:
        return [ats]
    bounds = [lo0] + cuts
    out = []
    for j, lo in enumerate(bounds):
        hi = bounds[j + 1] - 1 if j + 1 < len(bounds) else None
        if hi0 is not None:
            if lo > hi0:
                break
            hi = hi0 if hi is None else min(hi, hi0)
        c = [x for x in rest if _need(x) is None or _need(x) <= lo]
        if lo > 0:
            c.append({"a": "len_ge", "n": lo})
        if hi is not None:
            c.append({"a": "len_le", "n": hi})
        if c:
            out.append(c)
    return out


def tlv_atom(a):
    """(profile/1 atoms, status, note) for a fable_dev tlv* atom: the menu rev 6 tlv atom (profile1/tlv_convert.py, Synthesis
    lane), exact, or dropped with the converter's reason."""
    _profile1_path()
    try:
        from tlv_convert import to_tlv
    except ImportError:
        raise RuntimeError("tlv=True needs profile1/tlv_convert.py (menu rev 6, PR 533)")
    try:
        return [to_tlv(a)], "exact", None
    except ValueError as ex:
        return [], "dropped", "tlv: %s" % ex


def _profile1_path():
    import os
    import sys
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profile1")
    if p not in sys.path:
        sys.path.append(p)


def refuse_payload(doc, log):
    """FRAME-1 (payload=True): drop every payload clause that compile.canonical refuses (the FRAME_DESIGN rev 1 hold rule: fewer
    than 2 bytes fixed by start-anchored bytes/eq atoms inside the first 24, one byte fixed to two values; or length bounds
    that admit no payload), logged "refused". The same rule for every entrant: canonical decides, not the adapter. Any other
    ProfileError leaves the clause in place for the caller's own canonical() (as with payload off)."""
    _profile1_path()
    import compile as C
    kept, out = [], list(log)
    for c in doc["clauses"]:
        if c.get("frame") == "payload":
            try:
                C.canonical({"schema": PROFILE_SCHEMA, "label": doc["label"], "lookup": [], "clauses": [c]})
            except C.ProfileError as ex:
                if not str(ex).startswith("a payload clause"):
                    # not a payload rule (e.g. a clause over the 64-atom cap): keep the clause, so the caller's canonical() of
                    # the whole profile refuses it exactly as with payload off ("canonical refused"); never dropped silently
                    kept.append(c)
                    continue
                out.append({"clause": None, "kind": "*", "status": "refused", "note": "payload clause: %s" % ex})
                continue
        kept.append(c)
    return dict(doc, clauses=kept), out


def to_profile(label, rule, transports=("tcp", "udp"), split_short=False, tlv=False, payload=False):
    """(doc, log). log = list of {"clause", "kind", "status", "note"}; doc["clauses"] may be empty (nothing expressible).
    tlv=True (menu rev 6, opt-in): tlv* atoms map to profile/1 tlv atoms instead of being dropped; a TCP clause without a
    lenfield (and without payload=True) leaves them out ("framed"), since they read the whole payload.
    payload=True (FRAME-1, opt-in): every TCP clause gets "frame": "payload" (judged on the whole client direction, as Fable
    reads a TCP payload): nothing is framed out on TCP, a lenfield is an exact length atom (as Fable's lf eq), split_short splits
    such clauses like UDP ones, and a clause canonical refuses (hold rule, unsatisfiable bounds) is dropped and logged "refused".
    Both off (default): the output is unchanged."""
    doc, log = _to_profile(label, rule, transports, split_short, tlv, payload)
    return refuse_payload(doc, log) if payload else (doc, log)


def _to_profile(label, rule, transports, split_short, tlv, payload):
    if split_short:
        doc, log = _to_profile(label, rule, transports, False, tlv, payload)
        clauses, extra = [], []
        for c in doc["clauses"]:
            if (c["transport"] == "udp" or c.get("frame") == "payload") and not any(x["a"] == "lenfield" for x in c["atoms"]):
                parts = split_by_length(c["atoms"])
                clauses += [dict({"transport": c["transport"], "atoms": a}, **({"frame": "payload"} if c.get("frame") else {}))
                            for a in parts]
                if len(parts) > 1:
                    extra.append({"clause": None, "kind": "split", "status": "exact", "note": "%s: %d length intervals" % (c["transport"], len(parts))})
            else:
                clauses.append(c)
                lo0 = max([x["n"] for x in c["atoms"] if x["a"] == "len_ge"] or [0])
                if any(_need(x) is not None and _need(x) > lo0 for x in c["atoms"]):
                    extra.append({"clause": None, "kind": "split", "status": "tighter",
                                  "note": "%s clause not split: short messages do not match" % c["transport"]})
        if len(clauses) > MAX_CLAUSES:
            return doc, log + [{"clause": None, "kind": "split", "status": "tighter",
                                "note": "split skipped: %d clauses > %d" % (len(clauses), MAX_CLAUSES)}]
        doc["clauses"] = clauses
        return doc, log + extra
    clauses, log = [], []
    for i, conj in enumerate(rule):
        ts = [a[1] for a in conj if a[0] == "tr"]
        ts = sorted(set(ts)) if ts else list(transports)
        ats = []
        for a in conj:
            if a[0] == "tr":
                log.append({"clause": i, "kind": "tr", "status": "exact", "note": None})
                continue
            out, st, note = tlv_atom(a) if tlv and a[0].startswith("tlv") else atom(a)
            log.append({"clause": i, "kind": a[0], "status": st, "note": note})
            ats += out
        for t in ts:
            cats = ats
            if t == "tcp" and payload:
                if cats:
                    clauses.append({"transport": t, "frame": "payload", "atoms": cats})
                else:
                    log.append({"clause": i, "kind": "*", "status": "dropped", "note": "clause empty on %s (would match everything)" % t})
                continue
            if t == "tcp" and not any(x["a"] == "lenfield" for x in ats):
                bad = [x for x in ats if x["a"] in ("len_le", "tlv") or x.get("at") == "end"]
                for x in bad:
                    log.append({"clause": i, "kind": x["a"], "status": "framed", "note": "tcp without lenfield"})
                cats = [x for x in ats if x not in bad]
            if t == "tcp" and any(x["a"] == "lenfield" for x in cats):
                log.append({"clause": i, "kind": "lf", "status": "hull", "note": "tcp lenfield is a frame: payload may be longer"})
            if cats:
                clauses.append({"transport": t, "atoms": cats})
            else:
                log.append({"clause": i, "kind": "*", "status": "dropped", "note": "clause empty on %s (would match everything)" % t})
    doc = {"schema": PROFILE_SCHEMA, "label": label, "entrant": ENTRANT, "lookup": [], "clauses": clauses}
    return doc, log


def exact(log):
    return all(x["status"] == "exact" for x in log)
