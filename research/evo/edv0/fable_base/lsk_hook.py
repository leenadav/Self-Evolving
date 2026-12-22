#!/usr/bin/env python3
"""LSK-1 hook: rule transforms for limited supplied knowledge on fable-b0 (dev only, NEVER COUNTED).

Implements LSK-1 RULE rev 1.8 (edv0/phase2/lsk1/PLAN.md 332fcd91) with errata E1 (PLAN_ERRATA.md rev 1 bcf926b3) §2 (LSK-G: G1-G4) and §3.3 (LSK-V: exact matching,
WIDEN and CLOSED modes), plus the §4 controls. The driver is lsk_run.py. Nothing here reads a label: every transform sees
one emitted conjunction and the fold's TRAINING positives (with their groups) only.

Every atom a transform adds or changes is wrapped as ("lsk", tags, atom): it evaluates exactly like `atom`, and `tags`
names the items that touched it (G1..G4, or V:<item_id>). A rule holding a wrapped atom has source "supplied".

LSK-G (numbers fixed by the RULE, not tuned):
  G1  closed-slot lock = GT-LOCK-1 exactly (gt_lock.py 67e675e3, closed_slots copied verbatim): offsets j < min(64, shortest
      training positive), >= 2 training groups, no value seen in only one group -> AND ("b", j, values seen).
  G2  TLV-NEST-1 post-build hull (hull.py 4b619763, hull_atom copied verbatim) on tlvT, tlvK, tlvB only (no tlvL, no tlvN).
  G3  t.* token atoms (t.tok1, t.uword, t.keys): ASCII case-folded comparison; an unseen token is accepted when its character
      classes (upper, lower, digit, other) are a subset of the observed tokens' classes and its length is within their
      [min, max]. t.tok1 / t.uword become ("lsk.tok", atom, g3 params, exact, folded): a token passes if it is in the
      atom's own vocabulary, or in the supplied sets (LSK-V adds to them, so G3 never hides a supplied keyword), or
      passes the shape rule. t.keys becomes ("lsk.g3", atom, params) (LSK-V never touches t.keys).
  G4  in the order int16, then flag, then free (RULE §2, PI ruling 7), on byte slots with a plain b atom that G1 did not
      close: 2-byte integer at (j, j+1), where j carries such an atom and j + 1 is any byte offset not closed by G1;
      both bytes observed in the training positives; in one byte order the high byte has 1-2 distinct and the low byte
      >= 3 distinct observed values (big-endian first) -> the b atoms at j and j + 1 are replaced by the 16-bit range
      [min, max]; else flag (>= 3 distinct, OR has <= 4 set bits) -> any v with v & ~OR == 0; else free (>= 3 groups,
      distinct / groups >= 0.8) -> drop. A slot taken by int16 is not tried for flag or free. ("Slot" for j + 1 is a byte
      offset, not an atom: the RULE's "both bytes observed" is the condition, and a rule often constrains only one byte
      of a 16-bit field.)
LSK-V (one vocabulary file per family token, schema "lsk-vocab/2" of RULE §3.2, read mechanically at run time;
M1 never opens the content; check_vocab refuses any other key or shape):
  header       {"schema": "lsk-vocab/2", "token", "sources", "date", "items": [...]}
  binary item  {"item_id", "field", "kind": "binary", "offset", "width": 1|2|4, "byte_order": "be"|"le",
                exactly one of "values": [int] | "ranges": [[lo, hi]] | "open": true,
                "source_class", "source_url", "source_section"}
  text item    {"item_id", "field", "kind": "text", exactly one of "token_position": p | "header_name": str,
                "case_sensitive": bool, exactly one of "keywords": [str] | "open": true, the three source fields}
  Offsets count from the first byte of the first client payload (the bytes Fable's slots index). Exact matching, the
  RULE §3.3 table (anything else is "no coverage", counted):
  - binary width 1 at offset o (a width-1 "ranges" list is the values it covers): WIDEN widens the rule's slot atoms at o
    (b, bm, G4 flag) to observed U allowed; CLOSED also adds ("b", o, allowed U training-observed) if none is at o;
  - binary width 2: WIDEN widens only a G4 16-bit atom with the same offset and order (so only in G+V arms); CLOSED also
    adds a 16-bit atom (allowed U training-observed) at that offset, width and order if nothing constrains those bytes;
  - binary width 4: no coverage in both modes;
  - text token_position 0: WIDEN widens t.tok1 on the raw view ("id", 0) with the space delimiter; CLOSED also adds such a
    t.tok1 atom (keywords U the training positives' t.tok1 tokens) if the rule has none;
  - text token_position > 0: WIDEN no coverage; CLOSED adds a first-line token-at-position atom (keywords U observed);
  - text header_name: acts through its name only (keywords ignored): adds the name to a t.uword vocabulary in both
    modes, only when the name is one all-letters word; never a new atom. header_name with "open": no coverage;
  - "open": true drops the matched atom in both modes; no new atom.
  - CLOSED adds a width-1 or width-2 atom only if no atom of the touch set covers those bytes (PI ruling 5; RULE rev 1.8
    touch set, errata E1 bcf926b3): b, bm, lsk.flag, lsk.anyof, lsk.u (int16) and kif, which blocks at every fixed-offset byte it constrains
    in its key (kb/kbit) and its consequent (b j; z a..b-1; lf k..k+w-1; sum k..k+r-1; an lset consequent has none).
    Not in the set as stand-alone atoms: end-relative "e" (RT-15 F4) and lmin/lmax/lset/lmod, lf, z, sum, fd, cnt.
  case_sensitive false = a true ASCII fold (A-Z and a-z equal, nothing else changes) on both sides at evaluation.
  A training value outside the allowed set is a "spec conflict": counted, kept (training positives are valid).
  Every changed or added atom is wrapped ("lsk", tags, atom), so its supplied source stays visible.
  Post-build only: the transforms edit the final fitted rule after fable-b0's selection; nothing is re-selected. WIDEN
  accepts a superset of the base rule and CLOSED a subset of WIDEN on every row set (tested; lsk_run checks it on every
  design row of every arm and control draw and VOIDs the run otherwise).
"""
import hashlib
import random

LMAX = 64
MIN_GROUPS = 2
CAP = 256
G2_KINDS = frozenset({"tlvT", "tlvK", "tlvB"})
G3_KINDS = ("t.tok1", "t.uword", "t.keys")
SLOT_KINDS = ("b", "bm", "lsk.flag")
SCHEMA = "lsk-vocab/2"
RAW_VIEW = ("id", 0)
KEY_MAX = 48                                     # m_text.KEY_MAX: t.uword compares a word's first 48 characters
HEADER_KEYS = frozenset({"schema", "token", "sources", "date", "items"})
_SRC = {"item_id", "field", "kind", "source_class", "source_url", "source_section", "open"}
ITEM_KEYS = {"binary": frozenset(_SRC | {"offset", "width", "byte_order", "values", "ranges"}),
             "text": frozenset(_SRC | {"token_position", "header_name", "case_sensitive", "keywords"})}


# ------------------------------------------------------------------ verbatim copies (pinned sources named above)
def closed_slots(pos):
    """pos: [(unit, msg)] -> {j: frozenset(values)} of the closed slots (>= MIN_GROUPS groups, no single-group value)."""
    if not pos:
        return {}
    units = {}
    for u, m in pos:
        units.setdefault(u, []).append(m)
    if len(units) < MIN_GROUPS:
        return {}
    lmin = min(len(m) for _, m in pos)
    out = {}
    for j in range(min(LMAX, lmin)):
        cnt = {}
        for ms in units.values():
            for v in {m[j] for m in ms}:
                cnt[v] = cnt.get(v, 0) + 1
        if all(c >= 2 for c in cnt.values()):
            out[j] = frozenset(cnt)
    return out


def _rng(s):
    lo, hi = min(s), max(s)
    return None if hi - lo + 1 > CAP else frozenset(range(lo, hi + 1))


def hull_atom(a, kinds):
    k = a[0]
    if k not in kinds:
        return a
    if k in ("tlvL", "tlvN"):
        r = _rng(a[3])
        return a if r is None else a[:3] + (r,)
    if k == "tlvB":
        r = _rng(a[4])
        return a if r is None else a[:4] + (r,)
    if k in ("tlvT", "tlvK"):
        w = {len(t) for t in a[3]}
        if len(w) != 1 or 0 in w:
            return a
        w = w.pop()
        r = _rng([int.from_bytes(t, "big") for t in a[3]])
        return a if r is None else a[:3] + (frozenset(x.to_bytes(w, "big") for x in r),)
    return a


# ------------------------------------------------------------------ evaluation of the supplied kinds
def first_line_tokens(m):
    line = m.split(b"\n", 1)[0]
    if line.endswith(b"\r"):
        line = line[:-1]
    return line.split(b" ")


def _cls(c):
    c = ord(c) if isinstance(c, str) else c
    if 65 <= c <= 90:
        return "u"
    if 97 <= c <= 122:
        return "l"
    if 48 <= c <= 57:
        return "d"
    return "o"


_AFOLD_S = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def afold(t):
    """True ASCII fold (RULE §3.3): A-Z become a-z, no other character changes. bytes.lower() is ASCII-only already."""
    return t.lower() if isinstance(t, bytes) else t.translate(_AFOLD_S)


def g3_params(vocab):
    vs = list(vocab)
    if not vs:
        return None
    return (frozenset(afold(v) for v in vs), frozenset(_cls(c) for v in vs for c in v),
            min(len(v) for v in vs), max(len(v) for v in vs))


def g3_ok(t, p):
    folded, classes, lo, hi = p
    if afold(t) in folded:
        return True
    return lo <= len(t) <= hi and all(_cls(c) in classes for c in t)


def tok_ok(inner, g3p, exact, folded, t):
    """One token under an lsk.tok atom: in the rule's own vocabulary (with its own case rule), or in the supplied exact
    set, or ASCII-folded in the supplied folded set, or accepted by G3's shape rule when G3 applies (g3p not None)."""
    if inner[0] == "t.tok1":
        if (afold(t) if inner[3] else t) in inner[4]:
            return True
    elif t in inner[3]:
        return True
    return t in exact or afold(t) in folded or (g3p is not None and g3_ok(t, g3p))


def make_eval(holds, m_text):
    """The evaluator of every supplied kind, for core.EXTRA."""
    def ev(a, m, tr):
        k = a[0]
        if k == "lsk":
            return holds(a[2], m, tr)
        if k == "lsk.anyof":                    # (inner atom, offset, allowed): inner holds, or the byte is allowed
            j = a[2]
            return holds(a[1], m, tr) or (len(m) > j and m[j] in a[3])
        if k == "lsk.flag":                     # (offset, or-mask)
            j = a[1]
            return len(m) <= j or m[j] & ~a[2] & 255 == 0
        if k == "lsk.u":                        # (offset, width, order, ranges)
            j, w = a[1], a[2]
            if len(m) < j + w:
                return True
            v = int.from_bytes(m[j:j + w], a[3])
            return any(lo <= v <= hi for lo, hi in a[4])
        if k == "lsk.tokp":                     # (position, fold, allowed tokens)
            ts = first_line_tokens(m)
            if len(ts) <= a[1]:
                return True
            t = ts[a[1]]
            return (t.lower() if a[2] else t) in a[3]
        if k == "lsk.tok":                      # (inner t.tok1 / t.uword, g3 params or None, exact set, folded set)
            inner = a[1]
            d = m_text._dec(inner[1], m)
            if inner[0] == "t.tok1":
                t = m_text._tok1(d, inner[2])
                return t is None or tok_ok(inner, a[2], a[3], a[4], t)
            ws = m_text._uword(d, inner[2])
            return ws is None or all(tok_ok(inner, a[2], a[3], a[4], t) for t in ws)
        if k == "lsk.g3":                       # (inner t.keys atom, g3 params)
            inner, p = a[1], a[2]
            d = m_text._dec(inner[1], m)
            ks = m_text.keysets(d, inner[2], inner[3])
            return ks is None or all(g3_ok(t, p) for t in ks[inner[4] - 1])
        raise ValueError(k)
    return ev


SUPPLIED_KINDS = ("lsk", "lsk.anyof", "lsk.flag", "lsk.u", "lsk.tokp", "lsk.tok", "lsk.g3")


def register(core, m_text):
    ev = make_eval(core.holds, m_text)
    for k in SUPPLIED_KINDS:
        core.EXTRA[k] = ev


def is_supplied(conj):
    return any(a[0] == "lsk" for a in conj)


# ------------------------------------------------------------------ rule transforms
class Work:
    """A conjunction under transformation: [(atom, tags)]. pos: [(unit, msg)] of the fold's training positives."""

    def __init__(self, conj, pos):
        self.items = [(a, frozenset()) for a in conj]
        self.pos = pos
        self.stats = {}

    def bump(self, key, n=1):
        self.stats[key] = self.stats.get(key, 0) + n

    def put(self, i, atom, tag):
        tags = self.items[i][1]
        self.items[i] = (atom, tags | {tag})

    def add(self, atom, tag):
        self.items.append((atom, frozenset({tag})))

    def drop(self, i):
        del self.items[i]

    def observed(self, j):
        return {m[j] for _, m in self.pos if len(m) > j}

    def conj(self):
        return tuple(a if not tags else ("lsk", tuple(sorted(tags)), a) for a, tags in self.items)


def g1(w):
    lk = closed_slots(w.pos)
    for j, v in sorted(lk.items()):
        w.add(("b", j, v), "G1")
    w.bump("G1_locks", len(lk))
    return set(lk)


def g2(w):
    for i, (a, _) in enumerate(list(w.items)):
        h = hull_atom(a, G2_KINDS)
        if h is not a:
            w.put(i, h, "G2")
            w.bump("G2_hulls")


def g3(w):
    for i, (a, _) in enumerate(list(w.items)):
        if a[0] in G3_KINDS:
            vocab = a[4] if a[0] == "t.tok1" else (a[3] if a[0] == "t.uword" else a[5])
            p = g3_params(vocab)
            if p is not None:
                w.put(i, ("lsk.tok", a, p, frozenset(), frozenset()) if a[0] != "t.keys" else ("lsk.g3", a, p), "G3")
                w.bump("G3_atoms")


def g4(w, closed):
    """G4 on slots with a plain b atom that G1 did not close (G1's own lock atoms are excluded by `closed`)."""
    def slots():
        return {a[1]: i for i, (a, _) in enumerate(w.items) if a[0] == "b" and a[1] not in closed}
    groups = {u for u, _ in w.pos}
    done = set()
    for j in sorted(slots()):
        if j in done or j + 1 in closed or j + 1 in done:
            continue
        for order, hi_j, lo_j in (("big", j, j + 1), ("little", j + 1, j)):
            if 1 <= len(w.observed(hi_j)) <= 2 and len(w.observed(lo_j)) >= 3:   # both bytes observed (ruling 7)
                vals = [int.from_bytes(m[j:j + 2], order) for _, m in w.pos if len(m) >= j + 2]
                if not vals:
                    continue
                for k in (j + 1, j):
                    s = slots()
                    if k in s:
                        w.drop(s[k])
                w.add(("lsk.u", j, 2, order, ((min(vals), max(vals)),)), "G4")
                w.bump("G4_int16")
                done |= {j, j + 1}
                break
    for j, i in sorted(slots().items(), reverse=True):
        if j in done:
            continue
        obs = w.observed(j)
        orm = 0
        for v in obs:
            orm |= v
        if len(obs) >= 3 and bin(orm).count("1") <= 4:
            w.put(i, ("lsk.flag", j, orm), "G4")
            w.bump("G4_flag")
        elif len(groups) >= 3 and len(obs) / len(groups) >= 0.8:
            w.drop(i)
            w.bump("G4_free")


def apply_g(w, skip=()):
    closed = g1(w) if "G1" not in skip else set()
    if "G2" not in skip:
        g2(w)
    if "G3" not in skip:
        g3(w)
    if "G4" not in skip:
        g4(w, closed)


def _allowed_bytes(it):
    if "values" in it:
        return frozenset(it["values"])
    out = set()
    for lo, hi in it["ranges"]:
        out |= set(range(lo, min(hi, 255) + 1))
    return frozenset(out)


def _allowed_ranges(it):
    if "values" in it:
        return tuple((v, v) for v in sorted(set(it["values"])))
    return tuple((lo, hi) for lo, hi in it["ranges"])


def _touches(a, lo, hi):
    """True if slot atom a constrains a byte in [lo, hi)."""
    k = a[0]
    if k in SLOT_KINDS:
        return lo <= a[1] < hi
    if k == "lsk.anyof":
        return lo <= a[2] < hi
    if k == "lsk.u":
        return a[1] < hi and lo < a[1] + a[2]
    if k == "kif":                               # every fixed-offset byte of its key and consequent (RULE rev 1.8)
        return any(s < hi and lo < e for s, e in _kif_spans(a))
    return False


def _kif_spans(a):
    """Byte spans [s, e) at fixed offsets that a kif atom constrains: the key byte (kb / kbit) and the consequent's bytes
    (b j; z a..b-1; lf k, width w; sum k, r bytes). Transport keys and lset consequents have none."""
    cond, cons = a[1], a[2]
    out = []
    if cond[0] in ("kb", "kbit"):
        out.append((cond[1], cond[1] + 1))
    c = cons[0]
    if c == "b":
        out.append((cons[1], cons[1] + 1))
    elif c == "z":
        out.append((cons[1], cons[2]))
    elif c in ("lf", "sum"):
        out.append((cons[1], cons[1] + cons[2]))
    return out


def _v_binary(w, it, mode, tag):
    o, wd = it["offset"], it["width"]
    if wd == 4:                                  # RULE §3.3 table: width 4 is "no coverage" in both modes
        return False
    order = "big" if it["byte_order"] == "be" else "little"
    opened = bool(it.get("open"))
    hit = False
    for i in reversed(range(len(w.items))):
        a = w.items[i][0]
        if wd == 1 and a[0] in SLOT_KINDS and a[1] == o:
            hit = True
            if opened:
                w.drop(i)
            elif a[0] == "b":
                w.put(i, ("b", o, frozenset(a[2]) | _allowed_bytes(it)), tag)
            else:
                w.put(i, ("lsk.anyof", a, o, _allowed_bytes(it)), tag)
        elif wd == 1 and a[0] == "lsk.anyof" and a[2] == o:
            hit = True
            if opened:
                w.drop(i)
            else:
                w.put(i, ("lsk.anyof", a[1], o, frozenset(a[3]) | _allowed_bytes(it)), tag)
        elif wd > 1 and a[0] == "lsk.u" and a[1] == o and a[2] == wd and a[3] == order:
            hit = True
            if opened:
                w.drop(i)
            else:
                w.put(i, ("lsk.u", o, wd, order, tuple(sorted(set(a[4]) | set(_allowed_ranges(it))))), tag)
    if not hit and mode == "closed" and not opened and not any(_touches(a, o, o + wd) for a, _ in w.items):
        if wd == 1:
            seen = w.observed(o)
            allowed = _allowed_bytes(it)
            w.bump("V_conflict_values", len(seen - allowed))
            w.add(("b", o, allowed | frozenset(seen)), tag)
        else:
            seen = {int.from_bytes(m[o:o + wd], order) for _, m in w.pos if len(m) >= o + wd}
            rs = _allowed_ranges(it)
            w.bump("V_conflict_values", sum(1 for v in seen if not any(lo <= v <= hi for lo, hi in rs)))
            w.add(("lsk.u", o, wd, order, tuple(sorted(set(rs) | {(v, v) for v in seen}))), tag)
        w.bump("V_added")
        hit = True
    return hit


def _tok_widen(a, exact, folded):
    """t.tok1 / t.uword (plain or lsk.tok) -> lsk.tok with the supplied tokens added; G3's params kept if present."""
    if a[0] == "lsk.tok":
        return ("lsk.tok", a[1], a[2], frozenset(a[3]) | exact, frozenset(a[4]) | folded)
    return ("lsk.tok", a, None, frozenset(exact), frozenset(folded))


def _inner(a):
    return a[1] if a[0] == "lsk.tok" else a


def _v_text(w, it, mode, tag):
    fold = not it["case_sensitive"]
    opened = bool(it.get("open"))
    hit = False
    if "token_position" in it:
        kws = [k.encode("ascii") for k in it.get("keywords") or []]
        exact, folded = (frozenset(), frozenset(afold(k) for k in kws)) if fold else (frozenset(kws), frozenset())
        p = it["token_position"]
        for i in reversed(range(len(w.items))):
            a = w.items[i][0]
            inner = _inner(a)
            if p == 0 and inner[0] == "t.tok1" and inner[1] == RAW_VIEW and inner[2] == b" ":
                hit = True
                if opened:
                    w.drop(i)
                else:
                    w.put(i, _tok_widen(a, exact, folded), tag)
        if not hit and mode == "closed" and not opened and p == 0:
            # RULE §3.3 table: token 0 gets a new t.tok1 keyword atom (raw view, space delimiter) when the rule has none;
            # "seen" is what t.tok1 itself reads on the training positives (no space: t.tok1 accepts, nothing seen).
            seen = set()
            for _, m in w.pos:
                i = m.find(b" ")
                if i >= 0:
                    seen.add(afold(m[:i]) if fold else m[:i])
            allowed = {afold(k) if fold else k for k in kws}
            w.bump("V_conflict_values", len(seen - allowed))
            w.add(("t.tok1", RAW_VIEW, b" ", int(fold), frozenset(allowed | seen)), tag)
            w.bump("V_added")
            hit = True
        elif not hit and mode == "closed" and not opened and not any(a[0] == "lsk.tokp" and a[1] == p for a, _ in w.items):
            seen = set()
            for _, m in w.pos:
                ts = first_line_tokens(m)
                if len(ts) > p:
                    seen.add(afold(ts[p]) if fold else ts[p])
            allowed = {afold(k) if fold else k for k in kws}
            w.bump("V_conflict_values", len(seen - allowed))
            w.add(("lsk.tokp", p, int(fold), frozenset(allowed | seen)), tag)
            w.bump("V_added")
            hit = True
    else:
        # header_name acts through its name only; keywords ignored; "open" = no coverage (RULE §3.3, PI ruling 6)
        name = it["header_name"]
        if name.isascii() and name.isalpha() and not opened:
            exact, folded = (frozenset(), frozenset({afold(name[:KEY_MAX])})) if fold else \
                (frozenset({name[:KEY_MAX]}), frozenset())
            for i in range(len(w.items)):
                a = w.items[i][0]
                if _inner(a)[0] == "t.uword":
                    hit = True
                    w.put(i, _tok_widen(a, exact, folded), tag)
    return hit


def apply_v(w, items, mode):
    """LSK-V items, exact matching; mode 'widen' or 'closed'. Counts proposed / matched / no coverage in w.stats."""
    for it in items:
        tag = "V:" + it["item_id"]
        w.bump("V_proposed")
        hit = _v_binary(w, it, mode, tag) if it["kind"] == "binary" else _v_text(w, it, mode, tag)
        w.bump("V_matched" if hit else "V_no_coverage")


def transform(conj, pos, g=False, g_skip=(), v_items=None, v_mode=None):
    """One conjunction -> (new conjunction, stats). pos: [(unit, msg)] training positives of the fold."""
    w = Work(conj, pos)
    if g:
        apply_g(w, g_skip)
    if v_items:
        apply_v(w, v_items, v_mode)
    return w.conj(), w.stats


# ------------------------------------------------------------------ vocabulary files and controls
def _int(x):
    return type(x) is int                        # a JSON true/false is not an int here


def check_vocab(d, tok):
    def bad(msg):
        raise SystemExit("vocabulary %s: %s: refused" % (tok, msg))
    if not isinstance(d, dict) or set(d) != HEADER_KEYS:
        bad("header keys must be exactly %s" % sorted(HEADER_KEYS))
    if d["schema"] != SCHEMA or d["token"] != tok:
        bad("schema must be %s and token must equal the file name" % SCHEMA)
    if not isinstance(d["sources"], str) or not d["sources"] or not isinstance(d["date"], str) or not d["date"]:
        bad("sources and date must be non-empty strings")
    if not isinstance(d["items"], list):
        bad("items must be a list")
    seen = set()
    for it in d["items"]:
        if not isinstance(it, dict):
            bad("an item is not an object")
        iid = it.get("item_id")
        if not isinstance(iid, str) or not iid or iid in seen:
            bad("item_id missing or repeated")
        seen.add(iid)
        extra = set(it) - ITEM_KEYS.get(it.get("kind"), set())
        if extra:
            bad("item %s has keys outside lsk-vocab/2: %s" % (iid, sorted(extra)))
        for key in ("field", "source_class", "source_url", "source_section"):
            if not isinstance(it.get(key), str) or not it[key]:
                bad("item %s needs a non-empty %s" % (iid, key))
        if sum(k in it for k in ("values", "ranges", "open", "keywords")) != 1:
            bad("item %s needs exactly one of values/ranges/open/keywords" % iid)
        if "open" in it and it["open"] is not True:
            bad("item %s: open must be true" % iid)
        if it.get("kind") == "binary":
            wd = it.get("width")
            if not _int(wd) or wd not in (1, 2, 4) or it.get("byte_order") not in ("be", "le") \
                    or not _int(it.get("offset")) or it["offset"] < 0 or "keywords" in it:
                bad("binary item %s needs offset >= 0, width 1/2/4, byte_order be/le" % iid)
            top = 256 ** wd - 1
            if "values" in it and not (it["values"] and all(_int(v) and 0 <= v <= top for v in it["values"])):
                bad("binary item %s values out of range" % iid)
            if "ranges" in it and not (it["ranges"] and all(
                    isinstance(r, list) and len(r) == 2 and all(_int(x) for x in r)
                    and 0 <= r[0] <= r[1] <= top for r in it["ranges"])):
                bad("binary item %s ranges malformed" % iid)
        elif it.get("kind") == "text":
            if ("token_position" in it) == ("header_name" in it) or not isinstance(it.get("case_sensitive"), bool):
                bad("text item %s needs token_position or header_name, and case_sensitive" % iid)
            if "header_name" in it and not (isinstance(it["header_name"], str) and it["header_name"]
                                            and it["header_name"].isascii()):
                bad("text item %s header_name" % iid)
            if "token_position" in it and not (_int(it["token_position"]) and it["token_position"] >= 0):
                bad("text item %s token_position" % iid)
            if "values" in it or "ranges" in it:
                bad("text item %s takes keywords or open" % iid)
            if "keywords" in it and not (it["keywords"] and all(
                    isinstance(k, str) and k and k.isascii() and " " not in k for k in it["keywords"])):
                bad("text item %s keywords" % iid)
        else:
            bad("item %s kind must be binary or text" % iid)
    return d["items"]


COVERAGE_CLASSES = ("w1", "w2", "w4_no_coverage", "tok0", "tok_gt0", "header", "open")


def coverage_class(it):
    """RULE §3.2 validator class of one valid item."""
    if it.get("open"):
        return "open"
    if it["kind"] == "binary":
        return {1: "w1", 2: "w2", 4: "w4_no_coverage"}[it["width"]]
    if "header_name" in it:
        return "header"
    return "tok0" if it["token_position"] == 0 else "tok_gt0"


def file_kind(items):
    """Kind of a file for control (ii): "binary" when at least half its items are binary, so a tie or an empty file
    counts as binary (RT-15 F5)."""
    nb = sum(1 for it in items if it["kind"] == "binary")
    return "binary" if nb * 2 >= len(items) else "text"


def seed_rng(tag, manifest_sha, k):
    return random.Random(int(hashlib.sha256(("LSK-1|%s|%s|%d" % (tag, manifest_sha, k)).encode()).hexdigest(), 16))


_POOLS = {"u": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "l": "abcdefghijklmnopqrstuvwxyz", "d": "0123456789",
          "o": "!#$%&'*+-./:=?@^_`|~"}


def _rand_token(rng, like):
    return "".join(rng.choice(_POOLS[_cls(c)]) for c in like)


def control_locrand(vocab, manifest_sha, k):
    """(i) locators kept, values random (same count and width; a range keeps its span; open stays open; a keyword becomes
    a random token of the same character classes and length)."""
    rng = seed_rng("locrand", manifest_sha, k)
    out = {}
    for tok in sorted(vocab):
        items = []
        for it in vocab[tok]:
            it = dict(it)
            if it["kind"] == "binary":
                top = 256 ** it["width"] - 1
                if "values" in it:
                    n = len(set(it["values"]))
                    vals = set()
                    while len(vals) < n:
                        vals.add(rng.randint(0, top))
                    it["values"] = sorted(vals)
                elif "ranges" in it:
                    rs = []
                    for lo, hi in it["ranges"]:
                        s = rng.randint(0, top - (hi - lo))
                        rs.append([s, s + hi - lo])
                    it["ranges"] = rs
            else:
                if "keywords" in it:
                    it["keywords"] = [_rand_token(rng, kw) for kw in it["keywords"]]
                if "header_name" in it:
                    it["header_name"] = _rand_token(rng, it["header_name"])
            items.append(it)
        out[tok] = items
    return out


def control_derange(vocab, manifest_sha, k):
    """(ii) each family gets another family's vocabulary of the same kind; a kind with one family keeps none.
    Returns (vocab, mapping {token: source token or None})."""
    rng = seed_rng("derange", manifest_sha, k)
    by = {}
    for tok in sorted(vocab):
        by.setdefault(file_kind(vocab[tok]), []).append(tok)
    out, mapping = {}, {}
    for kind in sorted(by):
        toks = by[kind]
        if len(toks) < 2:
            for t in toks:
                mapping[t] = None
            continue
        while True:
            perm = toks[:]
            rng.shuffle(perm)
            if all(a != b for a, b in zip(toks, perm)):
                break
        for t, src in zip(toks, perm):
            out[t] = vocab[src]
            mapping[t] = src
    return out, mapping


def control_random(vocab, manifest_sha, k):
    """(iii) size- and width-matched random: same items, positions and widths; every closed value set becomes the same
    number of uniform values (a range counts its span, capped at 256); open stays open; keywords and header names become
    random tokens of the same character classes and length, as in (i) (RULE rev 1.5 §4)."""
    rng = seed_rng("random", manifest_sha, k)
    out = {}
    for tok in sorted(vocab):
        items = []
        for it in vocab[tok]:
            it = dict(it)
            if it["kind"] == "binary" and not it.get("open"):
                top = 256 ** it["width"] - 1
                n = len(set(it["values"])) if "values" in it else min(CAP, sum(hi - lo + 1 for lo, hi in it["ranges"]))
                it.pop("ranges", None)
                it["values"] = sorted({rng.randint(0, top) for _ in range(n)})
            elif it["kind"] == "text":                # rev 1.5: as in (i), charset class and length kept
                if "keywords" in it:
                    it["keywords"] = [_rand_token(rng, kw) for kw in it["keywords"]]
                if "header_name" in it:
                    it["header_name"] = _rand_token(rng, it["header_name"])
            items.append(it)
        out[tok] = items
    return out


def value_share(real, ctl):
    """Share of the real allowed values (by item locator) that the control's items at the same locator also allow."""
    def loc(it):
        if it["kind"] == "binary":
            return ("b", it["offset"], it["width"], it["byte_order"])
        return ("t", it.get("token_position"), it.get("header_name"))

    def vals(items):
        s = set()
        for it in items:
            if "values" in it:
                s |= {(loc(it), v) for v in it["values"]}
            elif "ranges" in it:
                for lo, hi in it["ranges"]:
                    s |= {(loc(it), v) for v in range(lo, min(hi, lo + 4095) + 1)}
            elif "keywords" in it:
                s |= {(loc(it), kw) for kw in it["keywords"]}
        return s
    a, b = vals(real), vals(ctl)
    return round(len(a & b) / len(a), 4) if a else None
