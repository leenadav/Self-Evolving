#!/usr/bin/env python3
"""profile/1 compiler: the ONE shared compiler from the declarative rule format to a Go patch (PI ruling 14 Dec 16:56Z).

Every rule-synthesis entrant and every NEWPROTO-ARMS arm (MEMORISE and "STRUCT-0 conjunction alone" included) emits profile/1
JSON (schema: PROFILE1.md beside this file). This compiler writes the Go validator, registration and hooks into a SCRATCH
protocol-detector export, deterministically. Dev-only research tool; Python 3.9, standard library only, no network.

  python3 compile.py check PROFILE.json [...]                validate and print the canonical form
  python3 compile.py apply TREE PROFILE.json [...] [--report R.json]
  python3 compile.py --self-test

What `apply` writes (regenerated as a whole on every call; the hooks are inserted once):
  go/internal/protocols/framed/profile1_rules.go  per-label clauses, UDP validator, TCP framed parser, registry, helpers
  go/internal/engine/profile1_hook.go             TCP parser factories, family names, the engine's calls into the registry
  go/internal/engine/datagram.go                  after candidate selection: a matching UDP rule ADDS its label to the candidates
  go/internal/engine/inspector.go                 on the generic unknown path: a matching TCP prefix selects the label
  go/internal/engine/dispatch.go                  ONLY when a first byte the rule admits is routed elsewhere by the dispatch table:
                                                  a check at the top of Select, bounded to those first-byte values
  go/internal/content/pack.json, go/internal/serve/catalog.json   ONLY when the label has no entry: a minimal entry
The report says which dispatch path and which catalog action each label got. A hook anchor that does not occur exactly once is an
error (this tree is not the base the compiler targets). Go identifiers come from sha256(label); the label is the only family
text that reaches Go, as a string literal.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import zlib

SCHEMA = "profile/1"
LABEL_RE = re.compile(r"^[a-z0-9][a-z0-9./+-]{0,40}$")
LOOKAHEAD = 24  # engine.Lookahead at e5c0f90
PAYLOAD_MAX = 16384  # FRAME-1: a TCP "payload" clause judges at most this many client bytes (the detector's default per direction)
MAX_CLAUSES, MAX_ATOMS, MAX_LOOKUP, MAX_OFFSET = 16, 64, 4096, 63
MAX_DECODE_ATOMS = 16  # text/json atoms per profile (each one is a full pass over the message)
MAX_LOOKUP_BYTES = 1 << 18  # all lookup entries together, as compiled (TCP entries cut to LOOKAHEAD)
LENFIELD_C_MIN = -4  # a field may count up to 4 bytes more than the payload (STRUCT-0 adjust range)
FIELD_ATOMS = ("eq", "in", "mask", "range")
DECODE_ATOMS = ("text", "json", "tv", "js")
TV_TRANSFORMS = ("id", "xor", "autokey", "base64", "zlib", "deflate")  # the shared transform menu (struct0-transform-menu/1)
TV_VALIDATORS = ("json", "printable_balanced", "const_run")
TV_CAP = 65536  # zlib / raw deflate output cap (menu: output_cap_bytes)
JS_TYPES = ("array", "bool", "null", "number", "object", "string")  # menu rev 3 js.top value types
JS_MAX_KEYS, JS_MAX_KEY_BYTES, JS_MAX_NUM = 64, 64, 4096
# menu rev 4 (TEXT-1): "ft", the text-structure group of the fable_dev learner (fable_dev/m_text.py _ev, identity view only),
# ported byte-exactly. Generic structure atom, Fable section 9 class D design convention; no protocol constants, no family
# names; every parameter is learnt per rule.
FT_KINDS = ("alpha", "b", "bal", "bc", "bigram", "cls", "cmin", "cset", "dmax", "dmin", "e", "ec", "end", "keys", "ngrp",
            "out", "plen", "pmin", "shp1", "tcnt", "tok1", "top", "upunct", "ushape", "uword")
FT_CFG_KINDS = ("bal", "top", "ngrp", "out", "dmax", "dmin", "keys", "upunct", "ushape", "uword", "bigram")
FT_KEY_MAX, FT_SHAPE_RUNS, FT_DEPTH_CAP = 48, 12, 64  # fable_dev/m_text.py KEY_MAX, SHAPE_RUNS, DEPTH_CAP
FT_MAX_SET, FT_MAX_ATOMS = 256, 64  # values per set; ft atoms per profile
FT_CLASSES = "Aa0 pwzch"  # fable_dev/m_text.py _class_of letters
# menu rev 5 (KIF-1): "kif", the keyed implication of the fable_dev learner (fable_dev/m_rel.py _kif) with a byte key, as its
# conservative miner set emits it (plain.mine_rel_plain_all drops transport keys; single-bit keys are off), ported byte-exactly.
# Generic atom (Fable section 9 class G: the key is a decision stump); no protocol constants, no family names; every offset,
# value and adjustment is learnt per rule. One kif atom holds one key and the conjunction of its consequents, which is the
# conjunction of Fable's kif atoms with that key (an implication distributes over AND).
KIF_THEN = ("len", "b", "lf", "z", "sum")  # m_rel consequents: lset, b, lf (eq), z, sum
KIF_MAX_THEN = 16  # consequents per kif atom
KIF_MAX_SET = 16  # values per len/b set (Fable's miner emits singletons; the cap bounds the worst case)
KIF_ADJ = (-8, 64)  # fable_dev/m_rel.py ADJ: the generic range of length adjustments
FRAMED = "go/internal/protocols/framed/profile1_rules.go"
HOOK = "go/internal/engine/profile1_hook.go"
DISPATCH = "go/internal/engine/dispatch.go"
PACK = "go/internal/content/pack.json"
CATALOG = "go/internal/serve/catalog.json"
HOOKS = {
    "udp": ("go/internal/engine/datagram.go",
            "\tcandidates := d.candidates(data, hint)\n",
            "\tcandidates := d.candidates(data, hint)\n"
            "\tif label := profile1Datagram(data); label != \"\" && hint == \"\" { // profile/1 (dev-only)\n"
            "\t\tcandidates = append(candidates, label)\n\t}\n"),
    "tcp": ("go/internal/engine/inspector.go",
            "\t\tif candidate == Unknown {\n",
            "\t\tif candidate == Unknown { // profile/1 (dev-only): the generic unknown path\n"
            "\t\t\tif label := profile1Stream(probe); label != \"\" {\n\t\t\t\tcandidate = label\n\t\t\t}\n\t\t}\n"
            "\t\tif candidate == Unknown {\n"),
    # FRAME-1, only when some profile has a TCP "payload" clause: at a TRUSTED end of the client direction (END_REASONS) the
    # compiled rule tests its payload clauses on everything the direction carried (Inspector.End had no parser call)
    "end": ("go/internal/engine/inspector.go",
            "\tif in.candidate == \"\" && len(in.prefix) > 0 && in.sigs.Wants(\"unknown-tcp\") {\n",
            "\tif events := profile1End(in, reason); events != nil { // profile/1 (dev-only): TCP payload frames, trusted end\n"
            "\t\treturn events\n\t}\n"
            "\tif in.candidate == \"\" && len(in.prefix) > 0 && in.sigs.Wants(\"unknown-tcp\") {\n"),
    # FRAME_DESIGN rev 1 (ENDPATH A), only with a payload clause: a held payload stream whose parser fails on arrival (buffer past
    # p1PayloadMax) or that reaches the byte allowance goes down the engine's own unknown path with the held bytes
    "pfail": ("go/internal/engine/inspector.go",
              "\tconsumed, err := in.parser.Feed(chunk)\n\tif err != nil {\n\t\tevents, _ := in.failed(err)\n",
              "\tconsumed, err := in.parser.Feed(chunk)\n\tif err != nil {\n"
              "\t\tif events, ok := profile1FeedFail(in, err); ok { // profile/1 (dev-only): held payload stream -> unknown path\n"
              "\t\t\treturn events\n\t\t}\n\t\tevents, _ := in.failed(err)\n"),
    # FRAME_DESIGN rev 1 (ENDPATH E), only with a payload clause: on the unknown path, a payload rule that must see more bytes
    # (fewer than HOLD_K fixed bytes seen) makes the engine wait as Select's Wait does; anchored on the inserted "tcp" hook line
    "pwait": ("go/internal/engine/inspector.go",
              "\t\tif candidate == Unknown { // profile/1 (dev-only): the generic unknown path\n",
              "\t\tif candidate == Unknown && profile1Wait(probe) { // profile/1 (dev-only): payload hold test needs more bytes\n"
              "\t\t\tcandidate = Wait\n\t\t}\n"
              "\t\tif candidate == Unknown { // profile/1 (dev-only): the generic unknown path\n"),
    "pbudget": ("go/internal/engine/inspector.go",
                "\tif in.Metrics.BytesInspected >= in.cfg.MaxBytes {\n\t\treturn in.finish(in.observation(contracts.BudgetExhausted, \"Byte budget exhausted\"), contracts.Updated)\n",
                "\tif in.Metrics.BytesInspected >= in.cfg.MaxBytes {\n"
                "\t\tif events, ok := profile1FeedFail(in, parsing.Budget(\"Byte budget exhausted\")); ok { // profile/1 (dev-only)\n"
                "\t\t\treturn events\n\t\t}\n"
                "\t\treturn in.finish(in.observation(contracts.BudgetExhausted, \"Byte budget exhausted\"), contracts.Updated)\n"),
    "dispatch": (DISPATCH,
                 "func Select(prefix []byte) string {\n",
                 "func Select(prefix []byte) string {\n"
                 "\tif label := profile1Dispatch(prefix); label != \"\" { // profile/1 (dev-only), bounded first bytes\n"
                 "\t\treturn label\n\t}\n"),
}


# FRAME-1: the End reasons that mean "the direction ended at a trusted boundary, every byte before it delivered": the session
# tracker's contiguous client FIN, the library host's EndEOF, and "fin", the end a replay stream case states (the replay passes a
# stream case's "end" text to Inspector.End verbatim; the frozen fixtures use "fin" for a FIN and the tracker's retirement
# sentences otherwise). Retirement (RST, idle, capture end, truncation, limits) and an aborted or reset end may cut a turn (a
# gap, a lost tail), so payload clauses never decide on them. Each entry: (file, reason, text that must occur exactly once in
# the file); apply refuses a tree where it does not (the tree is not the base the compiler targets).
END_REASONS = (("go/internal/session/tracker.go", "Observed contiguous TCP FIN before initial message completed", None),
               ("go/detector/vocab.go", "Direction ended before identification", None),
               ("go/internal/replay/replay.go", "fin", "all = append(all, in.End(*c.End)...)"))


class ProfileError(ValueError):
    pass


# ----------------------------------------------------------------------------------------------------------- validation

def _int(x, lo, hi, what):
    if not isinstance(x, int) or isinstance(x, bool) or not lo <= x <= hi:
        raise ProfileError("%s must be an integer in %d..%d, got %r" % (what, lo, hi, x))
    return x


def _atom(a):
    if not isinstance(a, dict) or "a" not in a:
        raise ProfileError("an atom must be an object with key 'a'")
    k = a["a"]
    if k in ("len_ge", "len_le"):
        return {"a": k, "n": _int(a.get("n"), 0, 1 << 20, k + ".n")}
    if k in FIELD_ATOMS:
        out = {"a": k, "at": a.get("at", "start"), "o": _int(a.get("o"), 0, MAX_OFFSET, k + ".o"),
               "w": a.get("w", 1), "e": a.get("e", "be")}
        if out["at"] not in ("start", "end") or out["w"] not in (1, 2, 4) or out["e"] not in ("be", "le"):
            raise ProfileError("%s: at must be start|end, w 1|2|4, e be|le" % k)
        if out["w"] == 1:
            out["e"] = "be"
        top = (1 << (8 * out["w"])) - 1
        if k == "eq":
            out["v"] = _int(a.get("v"), 0, top, "eq.v")
        elif k == "in":
            vs = a.get("vs")
            if not isinstance(vs, list) or not 1 <= len(vs) <= 16:
                raise ProfileError("in.vs must list 1..16 values")
            out["vs"] = sorted({_int(v, 0, top, "in.vs") for v in vs})
        elif k == "mask":
            out["m"], out["v"] = _int(a.get("m"), 1, top, "mask.m"), _int(a.get("v"), 0, top, "mask.v")
            if out["v"] & ~out["m"]:
                raise ProfileError("mask.v has bits outside mask.m (the atom could never hold)")
        else:
            out["lo"], out["hi"] = _int(a.get("lo"), 0, top, "range.lo"), _int(a.get("hi"), 0, top, "range.hi")
            if out["lo"] > out["hi"]:
                raise ProfileError("range.lo > range.hi")
        return out
    if k == "bytes":
        h = a.get("hex")
        if not isinstance(h, str) or not re.fullmatch(r"(?:[0-9a-f]{2}){1,32}", h):
            raise ProfileError("bytes.hex must be 1..32 lowercase hex bytes")
        at = a.get("at", "start")
        if at not in ("start", "end"):
            raise ProfileError("bytes.at must be start|end")
        return {"a": k, "at": at, "o": _int(a.get("o"), 0, MAX_OFFSET, "bytes.o"), "hex": h}
    if k == "lenfield":
        out = {"a": k, "o": _int(a.get("o"), 0, MAX_OFFSET, "lenfield.o"), "w": a.get("w"), "e": a.get("e", "be"),
               "c": _int(a.get("c"), LENFIELD_C_MIN, 65535, "lenfield.c")}
        if out["w"] not in (1, 2, 4) or out["e"] not in ("be", "le"):
            raise ProfileError("lenfield: w 1|2|4, e be|le")
        if out["w"] == 1:
            out["e"] = "be"
        return out
    if k in ("text", "json"):
        t = a.get("t")
        if t not in ("id", "xor", "autokey"):
            raise ProfileError("%s.t must be id|xor|autokey" % k)
        return {"a": k, "t": t, "k": 0 if t == "id" else _int(a.get("k"), 0, 255, k + ".k")}
    if k == "tv":
        t, v = a.get("t"), a.get("v")
        if t not in TV_TRANSFORMS or v not in TV_VALIDATORS:
            raise ProfileError("tv.t must be one of %s and tv.v one of %s" % (TV_TRANSFORMS, TV_VALIDATORS))
        out = {"a": k, "t": t, "k": _int(a.get("k"), 0, 255, "tv.k") if t in ("xor", "autokey") else 0,
               "s": _int(a.get("s", 0), 0, MAX_OFFSET, "tv.s"), "v": v}
        if v == "const_run":
            h = a.get("hex")
            if not isinstance(h, str) or not re.fullmatch(r"(?:[0-9a-f]{2}){1,32}", h):
                raise ProfileError("tv const_run needs hex: 1..32 lowercase hex bytes")
            out["hex"], out["o"] = h, _int(a.get("o", 0), 0, MAX_OFFSET, "tv.o")
        return out
    if k == "js":  # menu rev 3: JSON structure limits under a tv json transform (narrowing only)
        t = a.get("t")
        if t not in TV_TRANSFORMS:
            raise ProfileError("js.t must be one of %s" % (TV_TRANSFORMS,))
        out = {"a": k, "t": t, "k": _int(a.get("k"), 0, 255, "js.k") if t in ("xor", "autokey") else 0,
               "s": _int(a.get("s", 0), 0, MAX_OFFSET, "js.s")}
        mode = a.get("mode", "strict")
        if mode not in ("strict", "lenient"):
            raise ProfileError('js.mode must be "strict" (default, = tv json) or "lenient" (= the json atom\'s grammar)')
        if mode == "lenient":  # strict is the default and is not written, so strict profiles keep their canonical bytes
            out["mode"] = "lenient"
        if "depth" in a:
            out["depth"] = _int(a["depth"], 0, 64, "js.depth")
        if "num" in a:
            out["num"] = _int(a["num"], 1, JS_MAX_NUM, "js.num")
        if "top" in a:
            top = a["top"]
            if not isinstance(top, list) or not top or any(x not in JS_TYPES for x in top):
                raise ProfileError("js.top must list 1..6 of %s" % (JS_TYPES,))
            out["top"] = sorted(set(top))
        if "keys_hex" in a:
            ks = a["keys_hex"]
            if (not isinstance(ks, list) or not 1 <= len(ks) <= JS_MAX_KEYS
                    or any(not isinstance(h, str) or not re.fullmatch(r"(?:[0-9a-f]{2}){0,%d}" % JS_MAX_KEY_BYTES, h) for h in ks)):
                raise ProfileError("js.keys_hex must list 1..%d raw keys of 0..%d lowercase hex bytes" % (JS_MAX_KEYS, JS_MAX_KEY_BYTES))
            out["keys_hex"] = sorted(set(ks))
        if not {"depth", "num", "top", "keys_hex"} & set(out):
            raise ProfileError("js needs at least one of depth, num, top, keys_hex (else use tv json)")
        return out
    if k == "ft":
        return _ft_atom(a)
    if k == "kif":
        return _kif_atom(a)
    if k == "tlv":
        return _tlv_atom(a)
    raise ProfileError("unknown atom %r" % k)


def _kif_then(t):
    """One consequent of a kif atom in canonical form (m_rel cons: lset, b, lf eq, z, sum)."""
    if not isinstance(t, dict) or t.get("c") not in KIF_THEN:
        raise ProfileError("a kif consequent must be an object whose c is one of %s" % (KIF_THEN,))
    c = t["c"]
    if c == "len":
        ns = t.get("ns")
        if not isinstance(ns, list) or not 1 <= len(ns) <= KIF_MAX_SET:
            raise ProfileError("kif len.ns must list 1..%d lengths" % KIF_MAX_SET)
        out = {"c": c, "ns": sorted({_int(n, 0, 1 << 20, "kif len.ns") for n in ns})}
    elif c == "b":
        vs = t.get("vs")
        if not isinstance(vs, list) or not 1 <= len(vs) <= KIF_MAX_SET:
            raise ProfileError("kif b.vs must list 1..%d byte values" % KIF_MAX_SET)
        out = {"c": c, "o": _int(t.get("o"), 0, MAX_OFFSET, "kif b.o"), "vs": sorted({_int(v, 0, 255, "kif b.vs") for v in vs})}
    elif c == "lf":
        out = {"c": c, "o": _int(t.get("o"), 0, MAX_OFFSET, "kif lf.o"), "w": t.get("w"), "e": t.get("e", "be"),
               "adj": _int(t.get("adj"), KIF_ADJ[0], KIF_ADJ[1], "kif lf.adj")}
        if out["w"] not in (1, 2, 4) or out["e"] not in ("be", "le"):
            raise ProfileError("kif lf: w 1|2|4, e be|le")
        if out["w"] == 1:
            out["e"] = "be"
    elif c == "z":
        out = {"c": c, "lo": _int(t.get("lo"), 0, MAX_OFFSET, "kif z.lo"), "hi": _int(t.get("hi"), 1, MAX_OFFSET + 1, "kif z.hi")}
        if out["lo"] >= out["hi"]:
            raise ProfileError("kif z: lo < hi")
    else:
        out = {"c": c, "o": _int(t.get("o"), 0, MAX_OFFSET, "kif sum.o"), "r": _int(t.get("r"), 2, 4, "kif sum.r"),
               "adj": _int(t.get("adj"), KIF_ADJ[0], KIF_ADJ[1], "kif sum.adj")}
    if set(t) - set(out) - ({"e"} if c == "lf" else set()):
        raise ProfileError("kif %s: unknown keys %s" % (c, sorted(set(t) - set(out))))
    return out


def _kif_atom(a):
    """{"a": "kif", "o": key offset, "v": key value, "then": [consequents]} (menu rev 5)."""
    if set(a) - {"a", "o", "v", "then"}:
        raise ProfileError("kif: unknown keys %s" % sorted(set(a) - {"a", "o", "v", "then"}))
    then = a.get("then")
    if not isinstance(then, list) or not 1 <= len(then) <= KIF_MAX_THEN:
        raise ProfileError("kif.then must list 1..%d consequents" % KIF_MAX_THEN)
    cs = sorted({_key(x): x for x in (_kif_then(t) for t in then)}.values(), key=_key)
    return {"a": "kif", "o": _int(a.get("o"), 0, MAX_OFFSET, "kif.o"), "v": _int(a.get("v"), 0, 255, "kif.v"), "then": cs}


def _ft_hexset(a, name, max_len):
    hs = a.get(name)
    if (not isinstance(hs, list) or len(hs) > FT_MAX_SET
            or any(not isinstance(h, str) or not re.fullmatch(r"(?:[0-9a-f]{2}){0,%d}" % max_len, h) for h in hs)):
        raise ProfileError("ft.%s must list <= %d strings of 0..%d lowercase hex bytes" % (name, FT_MAX_SET, max_len))
    return sorted(set(hs))


def _ft_intset(a, name, lo, hi):
    vs = a.get(name)
    if not isinstance(vs, list) or len(vs) > FT_MAX_SET:
        raise ProfileError("ft.%s must list <= %d values" % (name, FT_MAX_SET))
    return sorted({_int(v, lo, hi, "ft." + name) for v in vs})


def _ft_atom(a):
    """menu rev 4: one fable_dev text atom (identity view). Field names: o offset, n number, hex bytes, vs value set, ns count
    set, toks token set (hex), pairs/q/e the bracket configuration, sep/lvl the key separator and depth, lower the case flag,
    grams the bigram set ([c1, c2] code points 0..259)."""
    kind = a.get("k")
    if kind not in FT_KINDS:
        raise ProfileError("ft.k must be one of %s" % (FT_KINDS,))
    out = {"a": "ft", "k": kind}
    if kind in FT_CFG_KINDS:
        pairs = a.get("pairs", "")
        if not isinstance(pairs, str) or not re.fullmatch(r"(?:[0-9a-f]{4}){0,16}", pairs):
            raise ProfileError("ft.pairs must be 0..16 open/close byte pairs in lowercase hex")
        if len(set(bytes.fromhex(pairs))) != len(pairs) // 2:
            raise ProfileError("ft.pairs bytes must all differ (an opener is never a closer or another pair's byte)")
        out["pairs"], out["q"], out["e"] = pairs, _int(a.get("q", -1), -1, 255, "ft.q"), _int(a.get("e", -1), -1, 255, "ft.e")
        if kind == "keys" and out["q"] < 0:
            raise ProfileError("ft keys needs a quote byte")
    if kind in ("b", "e", "bc", "ec"):
        out["o"] = _int(a.get("o"), 0, 1 << 16, "ft.o")
        out["vs"] = _ft_intset(a, "vs", 0, 255)
        if kind in ("bc", "ec") and any(chr(v) not in FT_CLASSES for v in out["vs"]):
            raise ProfileError("ft %s.vs must be class letters %r" % (kind, FT_CLASSES))
    elif kind in ("pmin", "plen"):
        out["n"] = _int(a.get("n"), 0, 16 if kind == "pmin" else 1 << 20, "ft.n")
    elif kind in ("cls", "alpha"):
        out["vs"] = _ft_intset(a, "vs", 0, 255)
        if kind == "cls" and any(chr(v) not in FT_CLASSES for v in out["vs"]):
            raise ProfileError("ft cls.vs must be class letters %r" % FT_CLASSES)
    elif kind in ("end", "tcnt", "cmin", "cset", "tok1", "shp1"):
        h = a.get("hex")
        if not isinstance(h, str) or not re.fullmatch(r"(?:[0-9a-f]{2}){%d,32}" % (0 if kind == "end" else 1), h):
            raise ProfileError("ft.hex must be lowercase hex bytes (1..32; end: 0..32)")
        out["hex"] = h
        if kind == "cmin":
            out["n"] = _int(a.get("n"), 0, 1 << 20, "ft.n")
        elif kind in ("tcnt", "cset"):
            out["ns"] = _ft_intset(a, "ns", 0, 1 << 20)
        elif kind == "tok1":
            out["lower"] = _int(a.get("lower", 0), 0, 1, "ft.lower")
            out["toks"] = _ft_hexset(a, "toks", 1 << 16)
        elif kind == "shp1":
            out["toks"] = _ft_hexset(a, "toks", FT_SHAPE_RUNS)
    elif kind == "ngrp":
        out["ns"] = _ft_intset(a, "ns", 0, 1 << 20)
    elif kind == "out":
        out["vs"] = _ft_intset(a, "vs", 0, 256)  # 256 = a quoted token outside every group
    elif kind in ("dmax", "dmin"):
        out["n"] = _int(a.get("n"), 0, FT_DEPTH_CAP, "ft.n")
    elif kind == "keys":
        out["sep"], out["lvl"] = _int(a.get("sep"), 0, 255, "ft.sep"), _int(a.get("lvl"), 1, 2, "ft.lvl")
        out["toks"] = _ft_hexset(a, "toks", FT_KEY_MAX)
    elif kind == "upunct":
        out["vs"] = _ft_intset(a, "vs", 0, 255)
    elif kind in ("ushape", "uword"):
        out["toks"] = _ft_hexset(a, "toks", FT_SHAPE_RUNS if kind == "ushape" else FT_KEY_MAX)
    elif kind == "bigram":
        gs = a.get("grams")
        if not isinstance(gs, list) or len(gs) > FT_MAX_SET * 4 or any(
                not isinstance(g, list) or len(g) != 2 or any(not isinstance(c, int) or not 0 <= c <= 259 for c in g) for g in gs):
            raise ProfileError("ft.grams must list <= %d pairs of code points 0..259" % (FT_MAX_SET * 4))
        out["grams"] = sorted({tuple(g) for g in gs})
        out["grams"] = [list(g) for g in out["grams"]]
    return out


# menu rev 6 (TLV-1): "tlv", the nested tag-length-value group of the fable_dev learner (fable_dev/m_tlv.py, conservative menu of
# fable_dev/plain.py: fixed-width length fields, starts as offsets, never keyed by the transport). Every grammar, address, tag,
# length, byte and count is a per-rule parameter; nothing is enumerated here.
TLV_KINDS = ("B", "K", "L", "M", "N", "T", "X", "g", "tlv")
TLV_LES = ("1", "2b", "2l", "4b", "4l")  # fable_dev/plain.py FIXED_LES (the top-bit escape code "v" is not in the menu)
TLV_DEPTH = 8  # fable_dev/m_tlv.py DEPTH: nesting levels of the tree
TLV_MAX_STARTS, TLV_MAX_GS, TLV_MAX_SET, TLV_MAX_ATOMS = 3, 4, 256, 64  # starts per grammar; aliases per atom; set size; per profile
TLV_MAX_GRAMMARS = 4  # distinct grammars per profile (each is parsed once per clause evaluation; fable-b0's rules use <= 3)


def _tlv_tag(h, what):
    if not isinstance(h, str) or not re.fullmatch(r"(?:[0-9a-f]{2}){0,2}", h):
        raise ProfileError("tlv.%s must be 0..2 lowercase hex bytes, got %r" % (what, h))
    return h


def _tlv_grammar(g):
    if not isinstance(g, dict) or set(g) - {"s", "tw", "le", "incl", "pad"}:
        raise ProfileError("a tlv grammar is an object with keys s, tw, le, incl, pad")
    s = g.get("s")
    if (not isinstance(s, list) or not 1 <= len(s) <= TLV_MAX_STARTS
            or [_int(x, 0, MAX_OFFSET, "tlv.s") for x in s] != sorted(set(s))):
        raise ProfileError("tlv grammar s must list 1..%d strictly increasing offsets 0..%d" % (TLV_MAX_STARTS, MAX_OFFSET))
    if g.get("le") not in TLV_LES:
        raise ProfileError("tlv grammar le must be one of %s" % (TLV_LES,))
    pad = g.get("pad")
    if pad not in (1, 2, 4) or isinstance(pad, bool):
        raise ProfileError("tlv grammar pad must be 1, 2 or 4")
    return {"s": list(s), "tw": _int(g.get("tw"), 0, 2, "tlv.tw"), "le": g["le"], "incl": _int(g.get("incl"), 0, 1, "tlv.incl"),
            "pad": pad}


def _tlv_atom(a):
    kind = a.get("k")
    if kind not in TLV_KINDS:
        raise ProfileError("tlv.k must be one of %s" % (TLV_KINDS,))
    gs = a.get("gs")
    if not isinstance(gs, list) or not 1 <= len(gs) <= TLV_MAX_GS:
        raise ProfileError("tlv.gs must list 1..%d grammars" % TLV_MAX_GS)
    out = {"a": "tlv", "k": kind, "gs": sorted({_key(g): g for g in map(_tlv_grammar, gs)}.values(), key=_key)}
    if kind == "g":
        cs = a.get("c")
        if not isinstance(cs, list) or not 1 <= len(cs) <= TLV_MAX_SET or any(not isinstance(c, list) or len(c) != 2 for c in cs):
            raise ProfileError("tlv g.c must list 1..%d [parent, tag] keys (parent null = top level)" % TLV_MAX_SET)
        out["c"] = sorted({_key(c): c for c in ([None if p is None else _tlv_tag(p, "c"), _tlv_tag(t, "c")] for p, t in cs)}.values(),
                          key=_key)
        return out
    if kind == "tlv":
        return out
    path = a.get("path")
    if not isinstance(path, list) or len(path) > TLV_DEPTH:
        raise ProfileError("tlv.path must list 0..%d steps" % TLV_DEPTH)
    steps = []
    for i, st in enumerate(path):
        if isinstance(st, str):
            steps.append(_tlv_tag(st, "path"))
        elif kind in ("X", "L", "B", "T") and i == len(path) - 1:
            steps.append(_int(st, -256, 255, "tlv.path index"))
        else:
            raise ProfileError("tlv.path: an index step may only end the path of X, L, B or T")
    if kind == "T" and (not steps or not isinstance(steps[-1], int)):
        raise ProfileError("tlv T.path must end with an index step")
    out["path"] = steps
    if kind in ("L", "N"):
        vs = a.get("ns")
        if not isinstance(vs, list) or not 1 <= len(vs) <= TLV_MAX_SET:
            raise ProfileError("tlv %s.ns must list 1..%d values" % (kind, TLV_MAX_SET))
        out["ns"] = sorted({_int(v, 0, (1 << 32) - 1, "tlv.ns") for v in vs})
    elif kind == "B":
        vs = a.get("vs")
        if not isinstance(vs, list) or not 1 <= len(vs) <= TLV_MAX_SET:
            raise ProfileError("tlv B.vs must list 1..%d bytes" % TLV_MAX_SET)
        out["j"], out["vs"] = _int(a.get("j"), 0, 1 << 16, "tlv.j"), sorted({_int(v, 0, 255, "tlv.vs") for v in vs})
    elif kind in ("T", "K"):
        ts = a.get("tags")
        if not isinstance(ts, list) or not 1 <= len(ts) <= TLV_MAX_SET:
            raise ProfileError("tlv %s.tags must list 1..%d tags" % (kind, TLV_MAX_SET))
        out["tags"] = sorted({_tlv_tag(t, "tags") for t in ts})
    elif kind == "M":
        out["n"] = _int(a.get("n"), 0, 1 << 20, "tlv.n")
    return out


def _key(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


def canonical(prof):
    """Validate one profile/1 document and return its canonical form (sorted, deduplicated atoms and clauses)."""
    if not isinstance(prof, dict) or prof.get("schema") != SCHEMA:
        raise ProfileError("schema must be %r" % SCHEMA)
    label = prof.get("label")
    if not isinstance(label, str) or not LABEL_RE.match(label):
        raise ProfileError("label %r is not a plain label token" % (label,))
    unknown = set(prof) - {"schema", "label", "entrant", "clauses", "lookup", "notes"}
    if unknown:
        raise ProfileError("unknown top-level keys %s" % sorted(unknown))
    clauses = prof.get("clauses", [])
    lookup = prof.get("lookup", [])
    if not isinstance(clauses, list) or len(clauses) > MAX_CLAUSES:
        raise ProfileError("at most %d clauses" % MAX_CLAUSES)
    if not isinstance(lookup, list) or len(lookup) > MAX_LOOKUP:
        raise ProfileError("at most %d lookup entries" % MAX_LOOKUP)
    cl = {}
    for c in clauses:
        if not isinstance(c, dict) or c.get("transport") not in ("tcp", "udp"):
            raise ProfileError("each clause needs transport tcp|udp")
        atoms = c.get("atoms")
        if not isinstance(atoms, list) or not 1 <= len(atoms) <= MAX_ATOMS:
            raise ProfileError("each clause needs 1..%d atoms" % MAX_ATOMS)
        atoms = sorted({_key(_atom(a)): _atom(a) for a in atoms}.values(), key=_key)
        cc = {"transport": c["transport"], "atoms": atoms}
        if "frame" in c:  # FRAME-1: kept only when set, so clauses without it canonicalise as before
            if c["frame"] != "payload" or c["transport"] != "tcp":
                raise ProfileError('frame: only "payload", and only on a tcp clause (a datagram already is the payload)')
            cc["frame"] = "payload"
            le = [a["n"] for a in atoms if a["a"] == "len_le"]
            ge = max([a["n"] for a in atoms if a["a"] == "len_ge"] + [1])
            if le and min(le) < ge:  # a payload is 1..PAYLOAD_MAX bytes: such a clause never holds
                raise ProfileError("a payload clause whose length bounds admit no payload (len_le %d < %d) can never hold"
                                   % (min(le), ge))
            fb = fixed_bytes(cc)
            if fb is None:
                raise ProfileError("a payload clause whose start atoms fix one byte to two values can never hold")
            if len(fb) < HOLD_K:  # FRAME_DESIGN rev 1: the hold test needs HOLD_K fixed bytes inside LOOKAHEAD
                raise ProfileError("a payload clause needs at least %d bytes fixed by start-anchored bytes/eq atoms inside the "
                                   "first %d bytes (it has %d)" % (HOLD_K, LOOKAHEAD, len(fb)))
        cl[_key(cc)] = cc
    lk = {}
    for e in lookup:
        if not isinstance(e, dict) or e.get("transport") not in ("tcp", "udp") or e.get("near", 0) not in (0, 2):
            raise ProfileError("lookup entries need transport tcp|udp and near 0|2")
        if not isinstance(e.get("hex"), str) or not re.fullmatch(r"(?:[0-9a-f]{2})+", e["hex"]):
            raise ProfileError("lookup hex must be lowercase hex bytes")
        ee = {"transport": e["transport"], "hex": e["hex"], "near": e.get("near", 0)}
        lk[_key(ee)] = ee
    out = {"schema": SCHEMA, "label": label, "entrant": str(prof.get("entrant", "")),
           "clauses": [cl[k] for k in sorted(cl)], "lookup": [lk[k] for k in sorted(lk)]}
    if sum(a["a"] in DECODE_ATOMS for c in out["clauses"] for a in c["atoms"]) > MAX_DECODE_ATOMS:
        raise ProfileError("at most %d text/json/tv/js atoms per profile" % MAX_DECODE_ATOMS)
    if sum(a["a"] == "ft" for c in out["clauses"] for a in c["atoms"]) > FT_MAX_ATOMS:
        raise ProfileError("at most %d ft atoms per profile" % FT_MAX_ATOMS)
    if sum(a["a"] == "tlv" for c in out["clauses"] for a in c["atoms"]) > TLV_MAX_ATOMS:
        raise ProfileError("at most %d tlv atoms per profile" % TLV_MAX_ATOMS)
    if len({_key(g) for c in out["clauses"] for a in c["atoms"] if a["a"] == "tlv" for g in a["gs"]}) > TLV_MAX_GRAMMARS:
        raise ProfileError("at most %d distinct tlv grammars per profile" % TLV_MAX_GRAMMARS)
    if _lookup_bytes(out) > MAX_LOOKUP_BYTES:
        raise ProfileError("lookup entries exceed %d bytes in all (TCP entries count their first %d bytes)"
                           % (MAX_LOOKUP_BYTES, LOOKAHEAD))
    _tcp_frame(out)  # refuses TCP clauses the framing cannot evaluate
    return out


def _lookup_bytes(prof):
    return sum(min(len(e["hex"]) // 2, LOOKAHEAD) if e["transport"] == "tcp" else len(e["hex"]) // 2 for e in prof["lookup"])


def is_empty(prof):
    return not prof["clauses"] and not prof["lookup"]


def cost_bound(prof, max_bytes=65536):
    """Worst-case work of one evaluation of the compiled rule, in byte visits, for a message of max_bytes bytes (the engine's
    default byte budget; UDP datagrams over it are refused before the hook, and the stream parser never buffers more).
    Each text/json/tv atom decodes and scans the message once (2 visits a byte; zlib/deflate read the input and write and
    scan at most TV_CAP output bytes); a fixed atom reads <= 32 bytes; a lookup entry
    costs its length (exact) or 5 cells a byte plus the edit slack (NEAR, banded DP). Each TCP unit is tested at most once per
    stream; its frame need is O(1) per segment. UDP evaluates the rule twice (the candidate hook and the validator)."""
    atoms = [a for c in prof["clauses"] for a in c["atoms"]]
    dec = sum(a["a"] in DECODE_ATOMS for a in atoms)
    fts = [a for a in atoms if a["a"] == "ft"]
    kifs = [a for a in atoms if a["a"] == "kif"]
    tlvs = [a for a in atoms if a["a"] == "tlv"]
    fixed = len(atoms) - dec - len(fts) - len(kifs) - len(tlvs)
    inflate = sum(a["a"] in ("tv", "js") and a["t"] in ("zlib", "deflate") for a in atoms)  # reads input, writes, scans <= TV_CAP
    shape = sum(a["a"] == "js" for a in atoms)
    # menu rev 3: a js atom scans the decoded document once more; with keys_hex each top-level key is binary-searched in the
    # sorted list (<= 7 compares of <= key length + 1 bytes), so <= 8 visits a decoded byte
    shape_w = sum(8 if "keys_hex" in a else 1 for a in atoms if a["a"] == "js")
    look = 0
    for e in prof["lookup"]:
        n = min(len(e["hex"]) // 2, LOOKAHEAD) if e["transport"] == "tcp" else len(e["hex"]) // 2
        look += 5 * (n + 3) if e["near"] else n
    one = 2 * (dec - inflate) * max_bytes + inflate * (max_bytes + 2 * TV_CAP) + 32 * fixed + look
    # each js atom is sized at TV_CAP when ANY atom of the profile inflates: an over-estimate for a non-inflating js atom, never
    # an under-estimate
    one += shape_w * max(max_bytes, TV_CAP if inflate else 0)
    # menu rev 4: an ft atom makes at most 4 passes over the message (unescape, skeleton, symbols or the one-pass bracket stack,
    # and the set test; set members are compared linearly, at most FT_MAX_SET a byte, which the Go helper bounds per atom)
    one += 4 * len(fts) * max_bytes
    # menu rev 5: a kif atom reads its key byte, then per consequent at most its bytes (len 0, b 1, lf w, z hi - lo, sum r) plus
    # one length compare
    one += sum(1 + sum(1 + {"len": 0, "b": 1, "lf": t.get("w", 0), "z": t.get("hi", 0) - t.get("lo", 0), "sum": t.get("r", 0)}[t["c"]]
                       for t in a["then"]) for a in kifs)
    # menu rev 6: a clause builds each distinct grammar's tree once per evaluation (the Go clause owns a p1TLVCache). The header
    # bytes of one tree are disjoint, so scanning a start reads each byte at most once (|s| starts at most), storing the tiling
    # start's records and scanning and storing every value below them read each byte at most 3 times more; each atom then walks,
    # per grammar of its own, at most one node a byte (1)
    for c in prof["clauses"]:
        gk = {_key(g): g for a in c["atoms"] if a["a"] == "tlv" for g in a["gs"]}
        one += (sum(len(g["s"]) + 3 for g in gk.values()) + sum(len(a["gs"]) for a in c["atoms"] if a["a"] == "tlv")) * max_bytes
    out = {"max_bytes": max_bytes, "decode_atoms": dec, "fixed_atoms": fixed, "lookup_bytes": _lookup_bytes(prof),
           "byte_visits_per_evaluation": one, "udp_byte_visits_per_datagram": 2 * one}
    if shape:  # menu rev 3 only: a profile without js gets the same report bytes as before
        out["js_atoms"] = shape
    if fts:  # menu rev 4 only, likewise
        out["ft_atoms"] = len(fts)
    if kifs:  # menu rev 5 only, likewise
        out["kif_atoms"] = len(kifs)
    if tlvs:  # menu rev 6 only, likewise
        out["tlv_atoms"] = len(tlvs)
    return out


def sha256_profile(prof):
    return hashlib.sha256(_key(canonical(prof)).encode()).hexdigest()


# ------------------------------------------------------------------------------------------------- reference semantics

def _field(d, at, o, w, e):
    start = o if at == "start" else len(d) - o - w
    if start < 0 or start + w > len(d):
        return None
    return int.from_bytes(d[start:start + w], "big" if e == "be" else "little")


def decode(t, k, d):
    if t == "id":
        return bytes(d)
    if t == "xor":
        return bytes(b ^ k for b in d)
    out, key = bytearray(), k
    for b in d:
        out.append(b ^ key)
        key = b
    return bytes(out)


_TEXT = frozenset(list(range(0x20, 0x7f)) + [9, 10, 13])


def is_json(t, strict=False):
    """One JSON document: RFC 8259 plus NaN/Infinity/-Infinity (not when strict), nesting <= 64, only whitespace after it."""
    def skip(i):
        while i < len(t) and t[i] in b" \t\n\r":
            i += 1
        return i

    def string(i):
        i += 1
        while i < len(t):
            c = t[i]
            if c == 0x22:
                return i + 1
            if c < 0x20:
                raise ValueError
            if c == 0x5C:
                if i + 1 >= len(t):
                    raise ValueError
                e = t[i + 1]
                if e == 0x75:
                    if len(t) < i + 6 or any(x not in b"0123456789abcdefABCDEF" for x in t[i + 2:i + 6]):
                        raise ValueError
                    i += 6
                    continue
                if e not in b'"\\/bfnrt':
                    raise ValueError
                i += 2
                continue
            i += 1
        raise ValueError

    def number(i):
        j = i + 1 if i < len(t) and t[i] == 0x2D else i
        if j < len(t) and t[j] == 0x30:
            j += 1
        elif j < len(t) and 0x31 <= t[j] <= 0x39:
            while j < len(t) and 0x30 <= t[j] <= 0x39:
                j += 1
        else:
            raise ValueError
        if j < len(t) and t[j] == 0x2E:
            j += 1
            if not (j < len(t) and 0x30 <= t[j] <= 0x39):
                raise ValueError
            while j < len(t) and 0x30 <= t[j] <= 0x39:
                j += 1
        if j < len(t) and t[j] in b"eE":
            j += 1
            if j < len(t) and t[j] in b"+-":
                j += 1
            if not (j < len(t) and 0x30 <= t[j] <= 0x39):
                raise ValueError
            while j < len(t) and 0x30 <= t[j] <= 0x39:
                j += 1
        return j

    def value(i, depth):
        if i >= len(t):
            raise ValueError
        c = t[i]
        if c in (0x7B, 0x5B):
            if depth + 1 > 64:
                raise ValueError
            close, i = (0x7D if c == 0x7B else 0x5D), skip(i + 1)
            if i < len(t) and t[i] == close:
                return i + 1
            while True:
                if c == 0x7B:
                    if i >= len(t) or t[i] != 0x22:
                        raise ValueError
                    i = skip(string(i))
                    if i >= len(t) or t[i] != 0x3A:
                        raise ValueError
                    i = skip(i + 1)
                i = skip(value(i, depth + 1))
                if i >= len(t):
                    raise ValueError
                if t[i] == close:
                    return i + 1
                if t[i] != 0x2C:
                    raise ValueError
                i = skip(i + 1)
        if c == 0x22:
            return string(i)
        for lit in (b"true", b"false", b"null") + (() if strict else (b"NaN", b"Infinity", b"-Infinity")):
            if t.startswith(lit, i):
                return i + len(lit)
        return number(i)

    try:
        return skip(value(skip(0), 0)) == len(t)
    except ValueError:
        return False


_B64 = re.compile(rb"[A-Za-z0-9+/]*={0,2}")


def tv_decode(t, k, b):
    """The menu's transforms; None when the input is not a valid encoding (the atom is then false)."""
    if t in ("id", "xor", "autokey"):
        return decode(t, k, b)
    if t == "base64":  # standard alphabet, padding optional: [A-Za-z0-9+/]* then 0..2 '='; with '=', length % 4 == 0
        if not _B64.fullmatch(b) or (b"=" in b and len(b) % 4):
            return None
        body = b.rstrip(b"=")
        if len(body) % 4 == 1:
            return None
        return base64.b64decode(body + b"=" * (-len(body) % 4))
    z = zlib.decompressobj(15 if t == "zlib" else -15)  # the whole input is one stream, checksum (zlib) verified
    try:
        out = z.decompress(b, TV_CAP + 1)
    except zlib.error:
        return None
    if len(out) > TV_CAP or not z.eof or z.unused_data or z.unconsumed_tail:
        return None
    return out


def printable_balanced(x):
    """Non-empty; >= 90% of bytes printable ASCII (0x20..0x7e, tab, LF, CR); ()[]{} properly nested and closed; an even
    number of double quotes. Brackets inside quotes count too (a byte-level rule, not a parser)."""
    if not x or 10 * sum(b in _TEXT for b in x) < 9 * len(x) or x.count(b'"') % 2:
        return False
    stack, pair = [], {0x29: 0x28, 0x5D: 0x5B, 0x7D: 0x7B}
    for b in x:
        if b in (0x28, 0x5B, 0x7B):
            stack.append(b)
        elif b in pair:
            if not stack or stack.pop() != pair[b]:
                return False
    return not stack


def tv_holds(a, d):
    if a["s"] > len(d):
        return False
    x = tv_decode(a["t"], a["k"], bytes(d[a["s"]:]))
    if x is None:
        return False
    if a["v"] == "json":
        try:
            x.decode("utf-8")
        except UnicodeDecodeError:
            return False
        return is_json(x, strict=True)
    if a["v"] == "printable_balanced":
        return printable_balanced(x)
    w = bytes.fromhex(a["hex"])
    return x[a["o"]:a["o"] + len(w)] == w


def js_shape(x):
    """Structure of ONE valid JSON document x (call only after is_json(x, strict) holds; in lenient mode the NaN, Infinity and
    -Infinity literals are number tokens): (depth, longest number token,
    is_object, top-level value types, raw top-level key tokens). depth = open containers at the deepest point (scalar = 0);
    a key token is the bytes between its quotes, escapes not decoded."""
    depth = cur = maxnum = 0
    top_types, top_keys, i, n = [], [], 0, len(x)
    is_obj = False
    expect_key = False  # inside a depth-1 object, at a key position
    while i < n:
        c = x[i]
        if c in b" \t\n\r,:":
            if c == 0x2C and cur == 1 and is_obj:
                expect_key = True
            i += 1
            continue
        if c in (0x7B, 0x5B):
            if cur == 0:
                is_obj = c == 0x7B
                expect_key = is_obj
            elif cur == 1 and is_obj:
                top_types.append("object" if c == 0x7B else "array")
            cur += 1
            depth = max(depth, cur)
            i += 1
            continue
        if c in (0x7D, 0x5D):
            cur -= 1
            i += 1
            continue
        if c == 0x22:
            j = i + 1
            while x[j] != 0x22:
                j += 2 if x[j] == 0x5C else 1
            if cur == 1 and is_obj and expect_key:
                top_keys.append(bytes(x[i + 1:j]))
                expect_key = False
            elif cur == 1 and is_obj:
                top_types.append("string")
            i = j + 1
            continue
        j = i
        while j < n and x[j] not in b" \t\n\r,:]}":
            j += 1
        tok = bytes(x[i:j])
        if tok in (b"true", b"false"):
            kind = "bool"
        elif tok == b"null":
            kind = "null"
        else:
            kind = "number"
            maxnum = max(maxnum, len(tok))
        if cur == 1 and is_obj:
            top_types.append(kind)
        i = j
    return depth, maxnum, is_obj, top_types, top_keys


def fit_js(xs):
    """Menu rev 3 fitting rule, shared by every arm: the js limits fitted on decoded positives xs (each a valid JSON document under
    the chosen (T, K, S) and mode: strict tv json, or lenient = the json atom's grammar, whose NaN/Infinity/-Infinity literals are
    number tokens). Use offer_js() to choose (T, K, S) and the mode. depth = max; num = max number-token length (omitted if no number or over JS_MAX_NUM); top and keys_hex
    only when every positive is an object; keys_hex omitted (not truncated) above JS_MAX_KEYS keys or JS_MAX_KEY_BYTES bytes a key.
    Returns the fields {depth, num?, top?, keys_hex?} (merge them with t/k/s into {"a": "js", ...}), or None for no positives."""
    if not xs:
        return None
    shapes = [js_shape(x) for x in xs]
    out = {"depth": max(sh[0] for sh in shapes)}
    if 0 < max(sh[1] for sh in shapes) <= JS_MAX_NUM:  # over the cap: omitted, never clamped (a clamp would refuse a positive)
        out["num"] = max(sh[1] for sh in shapes)
    if all(sh[2] for sh in shapes):
        out["top"] = sorted({t for sh in shapes for t in sh[3]}) or None
        if out["top"] is None:
            del out["top"]
        keys = sorted({k.hex() for sh in shapes for k in sh[4]})
        if keys and len(keys) <= JS_MAX_KEYS and all(len(k) // 2 <= JS_MAX_KEY_BYTES for k in keys):
            out["keys_hex"] = keys
    return out


def menu_settings():
    """The shared menu's (T, K) settings in its fixed order: id, xor 0..255, autokey 0..255, base64, zlib, deflate."""
    return [("id", 0)] + [("xor", k) for k in range(256)] + [("autokey", k) for k in range(256)] + [
        ("base64", 0), ("zlib", 0), ("deflate", 0)]


def offer_js(datas, starts=(0,), settings=None):
    """Menu rev 3 OFFER rule, shared by every entrant and arm: the one js atom to offer for positive payloads datas, or None.
    Pass 1 (strict): the first setting in menu order (settings, default menu_settings(); then each start in starts, ascending)
    on which every positive decodes to valid UTF-8 and strict tv json holds. Pass 2 (lenient), only if pass 1 finds none: the first
    setting on which every positive passes the json atom's grammar instead; the atom then carries "mode": "lenient". Limits:
    fit_js on those decoded positives. The caller adds it as a weak predicate (only while a negative still passes)."""
    settings = menu_settings() if settings is None else list(settings)
    for strict in (True, False):
        for t, k in settings:
            for s in sorted(set(starts)):
                xs = []
                for d in datas:
                    x = None if s > len(d) else tv_decode(t, k, bytes(d[s:]))
                    try:
                        if x is None or x.decode("utf-8") is None or not is_json(x, strict=strict):
                            break
                    except UnicodeDecodeError:
                        break
                    xs.append(x)
                if xs and len(xs) == len(datas):
                    a = dict({"a": "js", "t": t, "k": k if t in ("xor", "autokey") else 0, "s": s}, **fit_js(xs))
                    if not strict:
                        a["mode"] = "lenient"
                    return _atom(a)
    return None


def js_holds(a, d):
    if a["s"] > len(d):
        return False
    x = tv_decode(a["t"], a["k"], bytes(d[a["s"]:]))
    if x is None:
        return False
    try:
        x.decode("utf-8")
    except UnicodeDecodeError:
        return False
    if not is_json(x, strict=a.get("mode", "strict") == "strict"):
        return False
    depth, maxnum, is_obj, types, keys = js_shape(x)
    if "depth" in a and depth > a["depth"]:
        return False
    if "num" in a and maxnum > a["num"]:
        return False
    if ("top" in a or "keys_hex" in a) and not is_obj:
        return False
    if "top" in a and any(t not in a["top"] for t in types):
        return False
    if "keys_hex" in a:
        allowed = {bytes.fromhex(h) for h in a["keys_hex"]}
        if any(k not in allowed for k in keys):
            return False
    return True


def atom_holds(a, d):
    k = a["a"]
    if k == "len_ge":
        return len(d) >= a["n"]
    if k == "len_le":
        return len(d) <= a["n"]
    if k in FIELD_ATOMS:
        f = _field(d, a["at"], a["o"], a["w"], a["e"])
        if f is None:
            return False
        if k == "eq":
            return f == a["v"]
        if k == "in":
            return f in a["vs"]
        if k == "mask":
            return f & a["m"] == a["v"]
        return a["lo"] <= f <= a["hi"]
    if k == "bytes":
        b = bytes.fromhex(a["hex"])
        start = a["o"] if a["at"] == "start" else len(d) - a["o"] - len(b)
        return start >= 0 and d[start:start + len(b)] == b
    if k == "lenfield":
        f = _field(d, "start", a["o"], a["w"], a["e"])
        return f is not None and f == len(d) - a["c"]
    if k == "text":
        x = decode(a["t"], a["k"], d)
        return bool(x) and all(b in _TEXT for b in x)
    if k == "json":
        return is_json(decode(a["t"], a["k"], d))
    if k == "tv":
        return tv_holds(a, d)
    if k == "js":
        return js_holds(a, d)
    if k == "ft":
        return ft_holds(a, d)
    if k == "kif":
        return kif_holds(a, d)
    if k == "tlv":
        return tlv_holds(a, d)
    raise ValueError(k)


def kif_then(t, d):
    """One kif consequent on d, as core.holds of the m_rel consequent atom."""
    c = t["c"]
    if c == "len":  # ("lset", L)
        return len(d) in t["ns"]
    if c == "b":  # ("b", j, V): vacuous when d is too short
        return len(d) <= t["o"] or d[t["o"]] in t["vs"]
    if c == "lf":  # ("lf", k, w, order, adj, "eq"): false when the field cannot be read
        f = _field(d, "start", t["o"], t["w"], t["e"])
        return f is not None and f == len(d) - t["adj"]
    if c == "z":  # ("z", a, b): bytes a..b-1 are zero, bytes past the end ignored
        return not any(d[t["lo"]:t["hi"]])
    o, r = t["o"], t["r"]  # ("sum", k, r, adj): false when unreadable
    return len(d) >= o + r and sum(d[o:o + r]) == len(d) - t["adj"]


def kif_holds(a, d):
    """m_rel._kif with a byte key: true when d is too short to carry the key or the key byte has another value; else every
    consequent holds."""
    if len(d) <= a["o"] or d[a["o"]] != a["v"]:
        return True
    return all(kif_then(t, d) for t in a["then"])


# ------------------------------------------------------------------- menu rev 4: ft (fable_dev text group, identity view)
def _ft_class(b):
    if 65 <= b <= 90:
        return "A"
    if 97 <= b <= 122:
        return "a"
    if 48 <= b <= 57:
        return "0"
    if b == 32:
        return " "
    if 33 <= b <= 126:
        return "p"
    if b in (9, 10, 13):
        return "w"
    if b == 0:
        return "z"
    if b < 128:
        return "c"
    return "h"


_FT_CLS = bytes(ord(_ft_class(b)) for b in range(256))
_FT_LET = frozenset(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
_FT_DIG = frozenset(range(0x30, 0x3A))
_FT_ALNUM_S = frozenset(chr(b) for b in _FT_LET | _FT_DIG)
_FT_SHP = bytes(ord("a") if b in _FT_LET else ord("0") if b in _FT_DIG else ord("x") for b in range(256))
_FT_PRINT_B = bytes(range(32, 127)) + b"\t\n\r"
_FT_RUN_B = re.compile(rb"(.)\1+", re.S)
_FT_NONPRINT = re.compile(rb"[^\x20-\x7e\t\n\r]")
_FT_LET_S = re.compile("[A-Za-z]+")
_FT_DIG_S = re.compile("[0-9]+")
_FT_TOK_S = re.compile("[a0]+")
_FT_WORD_S = re.compile("(?<![A-Za-z0-9])[A-Za-z]+(?![A-Za-z0-9])")
_FT_QM, _FT_PH, _FT_BEG, _FT_FIN = chr(256), chr(257), chr(258), chr(259)


def _ft_skel(d, q, e):
    """fable_dev m_text._skel: escapes removed, every quoted token replaced by one marker; None when a quote is left open."""
    s = d.decode("latin-1")
    if e >= 0:
        s = re.sub(re.escape(chr(e)) + ".", "", s, flags=re.S)
    if q >= 0:
        parts = s.split(chr(q))
        s = _FT_QM.join(parts[0::2]) if len(parts) & 1 else None
    return s


def _ft_struct(d, pairs, q, e):
    """fable_dev m_text.struct: (max depth, top-level groups, frozenset of code points outside all groups) or None."""
    s = _ft_skel(d, q, e)
    if s is None:
        return None
    if not pairs:
        return (0, 0, frozenset(ord(ch) for ch in set(s)))
    cls = "[^" + "".join(re.escape(chr(b)) for b in pairs) + "]*"
    rx = re.compile("|".join(re.escape(chr(pairs[j])) + cls + re.escape(chr(pairs[j + 1])) for j in range(0, len(pairs), 2)), re.S)
    br = frozenset(chr(b) for b in pairs)
    depth = 0
    while depth <= FT_DEPTH_CAP:
        s2 = rx.sub(_FT_PH, s)
        if len(s2) == len(s) and s2 == s:
            break
        s = s2
        depth += 1
    left = set(s)
    if left & br or depth > FT_DEPTH_CAP:
        return None
    left.discard(_FT_PH)
    return (depth, s.count(_FT_PH), frozenset(ord(ch) for ch in left))


def _ft_keysets(d, pairs, q, e, sep):
    """fable_dev m_text.keysets: (quoted tokens at depth 1, at depth 2) directly followed by sep; None when a quote is open."""
    s = d.decode("latin-1")
    if e >= 0:
        s = re.sub(re.escape(chr(e)) + ".", "", s, flags=re.S)
    parts = s.split(chr(q))
    if not len(parts) & 1:
        return None
    opens = [chr(pairs[j]) for j in range(0, len(pairs), 2)]
    closes = [chr(pairs[j]) for j in range(1, len(pairs), 2)]
    sc = chr(sep)
    depth = 0
    k1, k2 = set(), set()
    for j in range(0, len(parts) - 1, 2):
        seg = parts[j]
        if seg:
            for o in opens:
                depth += seg.count(o)
            for c in closes:
                depth -= seg.count(c)
        if parts[j + 2][:1] == sc:
            if depth == 1:
                k1.add(parts[j + 1][:FT_KEY_MAX])
            elif depth == 2:
                k2.add(parts[j + 1][:FT_KEY_MAX])
    return (frozenset(k1), frozenset(k2))


def _ft_symbols(s):
    return _FT_DIG_S.sub("0", _FT_LET_S.sub("a", s))


def _ft_tok1(d, db):
    i = d.find(db)
    return None if i < 0 else d[:i]


def _ft_shape(tok):
    return _FT_RUN_B.sub(rb"\1", tok.translate(_FT_SHP))[:FT_SHAPE_RUNS]


def _ft_hexes(a):
    return frozenset(bytes.fromhex(h) for h in a["toks"])


def ft_holds(a, d):
    """menu rev 4: fable_dev m_text._ev for one atom on the identity view, byte for byte."""
    k = a["k"]
    if k == "pmin":
        n = len(d)
        return (16 if n == 0 else (n - len(d.translate(None, _FT_PRINT_B))) * 16 // n) >= a["n"]
    if k == "cls":
        return frozenset(d.translate(_FT_CLS)) <= frozenset(a["vs"])
    if k == "alpha":
        return frozenset(d) <= frozenset(a["vs"])
    if k == "end":
        return d.endswith(bytes.fromhex(a["hex"]))
    if k == "tcnt":
        return d.count(bytes.fromhex(a["hex"])) in a["ns"]
    if k == "cmin":
        return d.count(bytes.fromhex(a["hex"])) >= a["n"]
    if k == "cset":
        return d.count(bytes.fromhex(a["hex"])) in a["ns"]
    if k == "tok1":
        t = _ft_tok1(d, bytes.fromhex(a["hex"]))
        return t is None or (t.lower() if a["lower"] else t) in _ft_hexes(a)
    if k == "shp1":
        t = _ft_tok1(d, bytes.fromhex(a["hex"]))
        return t is None or _ft_shape(t) in _ft_hexes(a)
    if k == "b":
        return len(d) <= a["o"] or d[a["o"]] in a["vs"]
    if k == "e":
        return len(d) <= a["o"] or d[len(d) - 1 - a["o"]] in a["vs"]
    if k == "bc":
        return len(d) <= a["o"] or _FT_CLS[d[a["o"]]] in a["vs"]
    if k == "ec":
        return len(d) <= a["o"] or _FT_CLS[d[len(d) - 1 - a["o"]]] in a["vs"]
    if k == "plen":
        m = _FT_NONPRINT.search(d)
        return (len(d) if m is None else m.start()) >= a["n"]
    pairs, q, e = bytes.fromhex(a["pairs"]), a["q"], a["e"]
    if k == "bal":
        return _ft_struct(d, pairs, q, e) is not None
    if k in ("top", "ngrp", "out", "dmax", "dmin"):
        st = _ft_struct(d, pairs, q, e)
        if st is None:
            return True
        if k == "top":
            return st[1] == 1 and not st[2]
        if k == "ngrp":
            return st[1] in a["ns"]
        if k == "out":
            return st[2] <= frozenset(a["vs"])
        if k == "dmax":
            return st[0] <= a["n"]
        return st[0] >= a["n"]
    if k == "keys":
        ks = _ft_keysets(d, pairs, q, e, a["sep"])
        return ks is None or ks[a["lvl"] - 1] <= frozenset(bytes.fromhex(h).decode("latin-1") for h in a["toks"])
    s = _ft_skel(d, q, e)
    if s is None:                      # fable_dev _subset(None, allowed) is True
        return True
    if k == "upunct":
        return frozenset(ord(ch) for ch in set(s) - _FT_ALNUM_S if ord(ch) < 256) <= frozenset(a["vs"])
    if k == "ushape":
        return frozenset(t[:FT_SHAPE_RUNS] for t in _FT_TOK_S.findall(_ft_symbols(s))) <= frozenset(
            bytes.fromhex(h).decode("latin-1") for h in a["toks"])
    if k == "uword":
        return frozenset(t[:FT_KEY_MAX] for t in _FT_WORD_S.findall(s)) <= frozenset(
            bytes.fromhex(h).decode("latin-1") for h in a["toks"])
    if k == "bigram":
        t = _ft_symbols(s)
        return frozenset(map(str.__add__, _FT_BEG + t, t + _FT_FIN)) <= frozenset(chr(g[0]) + chr(g[1]) for g in a["grams"])
    raise ValueError(k)


# ------------------------------------------------------------------- menu rev 6: tlv (fable_dev nested tag-length-value group)
def _tlv_parse(m, p, end, tw, le, incl, pad, base):
    """fable_dev m_tlv.parse (fixed-width length codes): records of m[p:end] as (tag, value_start, value_end), or None when the
    region does not tile exactly."""
    out = []
    while p < end:
        q = p + tw
        if le == "1":
            if q >= end:
                return None
            n = m[q]
            q += 1
        else:
            w = 2 if le[0] == "2" else 4
            if q + w > end:
                return None
            n = int.from_bytes(m[q:q + w], "big" if le[1] == "b" else "little")
            q += w
        if incl:
            n -= q - p
            if n < 0:
                return None
        ve = q + n
        if ve > end:
            return None
        out.append((m[p:p + tw], q, ve))
        p = ve
        if pad > 1:
            r = (p - base) % pad
            if r:
                p += pad - r
                if p > end:
                    return None
    return out


def _tlv_nodes(m, b, e, g, base, depth):
    """fable_dev m_tlv._nodes: nodes (tag, vb, ve, kids); kids None when the value does not tile or the depth limit is reached,
    () when the value is empty."""
    recs = _tlv_parse(m, b, e, g["tw"], g["le"], g["incl"], g["pad"], base)
    if recs is None:
        return None
    out = []
    for t, vb, ve in recs:
        if vb == ve:
            kids = ()
        elif depth + 1 >= TLV_DEPTH:
            kids = None
        else:
            kids = _tlv_nodes(m, vb, ve, g, vb, depth + 1)
        out.append((t, vb, ve, kids))
    return tuple(out)


def _tlv_tree(g, m):
    """fable_dev m_tlv.tree with starts as offsets: the tree read at the first start at which m tiles with >= 1 record."""
    for s in g["s"]:
        t = _tlv_nodes(m, s, len(m), g, s, 0) if 0 <= s < len(m) else None
        if t:
            return t
    return None


def _tlv_seqs(top, path):
    groups = [top]
    for t in path:
        groups = [n[3] for grp in groups for n in grp if n[0] == t and n[3]]
        if not groups:
            break
    return groups


def _tlv_at(top, path):
    if not path:
        return []
    last = path[-1]
    if isinstance(last, int):
        return [grp[last] for grp in _tlv_seqs(top, path[:-1]) if -len(grp) <= last < len(grp)]
    return [n for grp in _tlv_seqs(top, path[:-1]) for n in grp if n[0] == last]


def _tlv_ok_tree(top, keys):
    stack = [(top, None)]
    while stack:
        grp, p = stack.pop()
        for n in grp:
            if (p, n[0]) in keys:
                if n[3] is None:
                    return False
                if n[3]:
                    stack.append((n[3], n[0]))
    return True


def tlv_holds(a, d):
    """fable_dev m_tlv._h_* on payload d (the atom's alias grammars gs: tlv/g/X hold under SOME grammar that tiles d; L, B, T,
    K, N, M must hold under EVERY grammar that tiles d and are vacuous when none does)."""
    k = a["k"]
    trees = [t for t in (_tlv_tree(g, d) for g in a["gs"]) if t is not None]
    if k == "tlv":
        return bool(trees)
    if k == "g":
        keys = {(None if p is None else bytes.fromhex(p), bytes.fromhex(t)) for p, t in a["c"]}
        return any(_tlv_ok_tree(t, keys) for t in trees)
    path = [bytes.fromhex(s) if isinstance(s, str) else s for s in a["path"]]
    if k == "X":
        return any(_tlv_at(t, path) for t in trees)
    if k == "L":
        ns = set(a["ns"])
        return all(n[2] - n[1] in ns for t in trees for n in _tlv_at(t, path))
    if k == "B":
        j, vs = a["j"], set(a["vs"])
        return all(not n[2] - n[1] > j or d[n[1] + j] in vs for t in trees for n in _tlv_at(t, path))
    if k == "T":
        tags = {bytes.fromhex(h) for h in a["tags"]}
        return all(n[0] in tags for t in trees for n in _tlv_at(t, path))
    seqs = [grp for t in trees for grp in _tlv_seqs(t, path)]
    if k == "K":
        tags = {bytes.fromhex(h) for h in a["tags"]}
        return all(n[0] in tags for grp in seqs for n in grp)
    if k == "N":
        return all(len(grp) in set(a["ns"]) for grp in seqs)
    if k == "M":
        return all(len(grp) >= a["n"] for grp in seqs)
    raise ValueError(k)


def levenshtein_le2(a, b):
    if abs(len(a) - len(b)) > 2:
        return False
    # banded DP: only cells with |i - j| <= 2
    rows = [[0] * 5 for _ in range(len(a) + 1)]
    big = 3
    for i in range(len(a) + 1):
        for di in range(5):
            j = i + di - 2
            if j < 0 or j > len(b):
                rows[i][di] = big
                continue
            if i == 0:
                rows[i][di] = min(j, big)
                continue
            if j == 0:
                rows[i][di] = min(i, big)
                continue
            best = rows[i - 1][di] + (a[i - 1] != b[j - 1])  # diagonal: (i-1, j-1) is band index di
            if di + 1 < 5:
                best = min(best, rows[i - 1][di + 1] + 1)  # (i-1, j)
            if di > 0:
                best = min(best, rows[i][di - 1] + 1)  # (i, j-1)
            rows[i][di] = min(best, big)
    return rows[len(a)][len(b) - len(a) + 2] <= 2


def matches(prof, transport, d):
    """Reference semantics of a canonical profile on one client first payload d.

    UDP: a clause holds on d, or a lookup entry equals d (or is within Levenshtein 2 when near).
    TCP (a stream): a "payload" clause (FRAME-1) holds when 1 <= len(d) <= PAYLOAD_MAX and every atom holds on d, as on UDP;
    the engine decides it when the client direction ends (the whole direction, so d must be one client turn). Any other TCP
    clause and each lookup entry is a unit with a frame. A clause's frame is its lenfield's value + c (its
    widest lenfield), or the furthest byte its start atoms read; a lookup entry is its first LOOKAHEAD (24) bytes and that is its
    frame, so it is decided on the dispatch lookahead and never waits for bytes a stream may not send. The label holds when
    some unit's frame fits in d and the unit holds on d[:frame] (exact, or NEAR for a lookup entry). Bytes after the frame are
    the next message and are not seen. This is what the compiled stream parser decides as the bytes arrive.
    prof may be raw: it is put in canonical form first."""
    prof = canonical(prof)
    if transport == "udp":
        for c in prof["clauses"]:
            if c["transport"] == "udp" and all(atom_holds(a, d) for a in c["atoms"]):
                return True
        for e in prof["lookup"]:
            if e["transport"] == "udp":
                b = bytes.fromhex(e["hex"])
                if d == b or (e["near"] == 2 and levenshtein_le2(d, b)):
                    return True
        return False
    for c in prof["clauses"]:
        if c["transport"] != "tcp":
            continue
        if c.get("frame") == "payload":
            if 1 <= len(d) <= PAYLOAD_MAX and all(atom_holds(a, d) for a in c["atoms"]):
                return True
            continue
        n = _need(_clause_frame(c), d)
        if n is not None and 0 < n <= len(d) and all(atom_holds(a, d[:n]) for a in c["atoms"]):
            return True
    for e in prof["lookup"]:
        if e["transport"] == "tcp":
            b = bytes.fromhex(e["hex"])[:LOOKAHEAD]
            if len(d) >= len(b) and (d[:len(b)] == b or (e["near"] == 2 and levenshtein_le2(d[:len(b)], b))):
                return True
    return False


# --------------------------------------------------------------------------------------------------------- Go rendering

def gid(label):
    return "P" + hashlib.sha256(label.encode()).hexdigest()[:10]


def _go_field(a, var="d"):
    return "p1Get(%s, %s, %d, %d, %s)" % (var, "true" if a["at"] == "start" else "false", a["o"], a["w"],
                                         "true" if a["e"] == "be" else "false")


def go_atom(a, var="d"):
    k = a["a"]
    if k == "len_ge":
        return "len(%s) >= %d" % (var, a["n"])
    if k == "len_le":
        return "len(%s) <= %d" % (var, a["n"])
    if k == "eq":
        return "p1Eq(%s, %d)" % (_go_field(a, var), a["v"])
    if k == "in":
        return "p1In(%s, []uint64{%s})" % (_go_field(a, var), ", ".join(str(v) for v in a["vs"]))
    if k == "mask":
        return "p1Mask(%s, %d, %d)" % (_go_field(a, var), a["m"], a["v"])
    if k == "range":
        return "p1Range(%s, %d, %d)" % (_go_field(a, var), a["lo"], a["hi"])
    if k == "bytes":
        return 'p1Bytes(%s, %s, %d, "%s")' % (var, "true" if a["at"] == "start" else "false", a["o"],
                                             "".join("\\x%02x" % b for b in bytes.fromhex(a["hex"])))
    if k == "lenfield":
        return "p1LenField(%s, %d, %d, %s, %d)" % (var, a["o"], a["w"], "true" if a["e"] == "be" else "false", a["c"])
    if k == "text":
        return 'p1Text(p1Decode(%s, "%s", %d))' % (var, a["t"], a["k"])
    if k == "json":
        return 'p1JSON(p1Decode(%s, "%s", %d))' % (var, a["t"], a["k"])
    if k == "tv":
        return 'p1TV(%s, %d, "%s", %d, "%s", %d, "%s")' % (var, a["s"], a["t"], a["k"], a["v"], a.get("o", 0),
                                                       "".join("\\x%02x" % b for b in bytes.fromhex(a.get("hex", ""))))
    if k == "js":
        top = -1 if "top" not in a else sum(1 << JS_TYPES.index(t) for t in a["top"])
        keys = "nil" if "keys_hex" not in a else "[]string{%s}" % ", ".join(
            '"%s"' % "".join("\\x%02x" % b for b in bytes.fromhex(h)) for h in a["keys_hex"])
        fn = "p1JSLenient" if a.get("mode") == "lenient" else "p1JS"
        return '%s(%s, %d, "%s", %d, %d, %d, %d, %s)' % (fn, var, a["s"], a["t"], a["k"], a.get("depth", -1), a.get("num", -1),
                                                        top, keys)
    if k == "kif":
        return "(!p1KifKey(%s, %d, %d) || %s)" % (var, a["o"], a["v"], " && ".join(_go_kif_then(t, var) for t in a["then"]))
    if k == "ft":
        def gs(b):
            return '"%s"' % "".join("\\x%02x" % x for x in b)

        def ints(xs):
            return "nil" if not xs else "[]int{%s}" % ", ".join(str(x) for x in xs)
        ns = a.get("ns", [])
        if a["k"] == "bigram":
            ns = sorted(g[0] * 1000 + g[1] for g in a["grams"])
        toks = a.get("toks")
        tl = "nil" if not toks else "[]string{%s}" % ", ".join(gs(bytes.fromhex(h)) for h in toks)
        return 'p1FT(%s, "%s", %d, %d, %s, %s, %s, %s, %s, %s, %d, %d, %d, %d)' % (
            var, a["k"], a.get("o", 0), a.get("n", 0), gs(bytes.fromhex(a.get("hex", ""))), ints(a.get("vs", [])), ints(ns), tl,
            "true" if a.get("lower") else "false", gs(bytes.fromhex(a.get("pairs", ""))), a.get("q", -1), a.get("e", -1),
            a.get("sep", 0), a.get("lvl", 0))
    if k == "tlv":
        def gq(h):
            return '"%s"' % "".join("\\x%02x" % x for x in bytes.fromhex(h))

        def ints(xs):
            return "nil" if not xs else "[]int{%s}" % ", ".join(str(x) for x in xs)
        gs = "[]p1TLVG{%s}" % ", ".join("{%s, %d, \"%s\", %s, %d}" % (ints(g["s"]), g["tw"], g["le"], "true" if g["incl"] else "false",
                                                                     g["pad"]) for g in a["gs"])
        path = a.get("path", [])
        pl = "nil" if not path else "[]p1TLVStep{%s}" % ", ".join(
            "{\"\", %d, true}" % st if isinstance(st, int) else "{%s, 0, false}" % gq(st) for st in path)
        cs = a.get("c")
        kl = "nil" if not cs else "[]p1TLVKey{%s}" % ", ".join(
            "{%s, %s, %s}" % ("true" if par is None else "false", gq(par or ""), gq(t)) for par, t in cs)
        tags = a.get("tags")
        tl = "nil" if not tags else "[]string{%s}" % ", ".join(gq(t) for t in tags)
        return 'p1TLV(%s, &tc, "%s", %s, %s, %s, %s, %d, %d, %s)' % (var, a["k"], gs, pl, kl, ints(a.get("ns", a.get("vs", []))),
                                                             a.get("n", 0), a.get("j", 0), tl)
    raise ValueError(k)


def _go_kif_then(t, var):
    """Go call of one kif consequent (function calls, so go vet sees no constant-folded comparisons)."""
    c = t["c"]
    if c == "len":
        return "p1KifLen(%s, %s)" % (var, ", ".join(str(n) for n in t["ns"]))
    if c == "b":
        return "p1KifByte(%s, %d, %s)" % (var, t["o"], ", ".join(str(v) for v in t["vs"]))
    if c == "lf":
        return "p1LenField(%s, %d, %d, %s, %d)" % (var, t["o"], t["w"], "true" if t["e"] == "be" else "false", t["adj"])
    if c == "z":
        return "p1KifZero(%s, %d, %d)" % (var, t["lo"], t["hi"])
    return "p1KifSum(%s, %d, %d, %d)" % (var, t["o"], t["r"], t["adj"])


def _prefix_atoms(c):
    """The atoms stream dispatch can check on at most LOOKAHEAD bytes: start-anchored fields and byte strings that end
    within it, and the minimum length bounded by it."""
    out = []
    ge = max([a["n"] for a in c["atoms"] if a["a"] == "len_ge"] or [0])
    if ge:
        out.append({"a": "len_ge", "n": min(ge, LOOKAHEAD)})
    for a in c["atoms"]:
        if a["a"] in FIELD_ATOMS and a["at"] == "start" and a["o"] + a["w"] <= LOOKAHEAD:
            out.append(a)
        elif a["a"] == "bytes" and a["at"] == "start" and a["o"] + len(a["hex"]) // 2 <= LOOKAHEAD:
            out.append(a)
    return out


HOLD_K = 2  # FRAME_DESIGN rev 1 (ENDPATH E): fixed design constant, with LOOKAHEAD; not tuned after results


def fixed_bytes(c):
    """{position: byte} that a clause's start-anchored `bytes` and `eq` atoms fix inside the first LOOKAHEAD bytes (`in`, `mask`
    and `range` fix nothing); None when two atoms fix one position to different bytes. One home for the payload refusal and
    the payload hold test (Go: the p1H functions are generated from this map)."""
    m = {}
    for a in c["atoms"]:
        if a["a"] == "bytes" and a["at"] == "start" and a["o"] + len(a["hex"]) // 2 <= LOOKAHEAD:
            vals = bytes.fromhex(a["hex"])
        elif a["a"] == "eq" and a["at"] == "start" and a["o"] + a["w"] <= LOOKAHEAD:
            vals = a["v"].to_bytes(a["w"], "big" if a["e"] == "be" else "little")
        else:
            continue
        for i, v in enumerate(vals):
            if m.setdefault(a["o"] + i, v) != v:
                return None
    return m


def hold(c, d):
    """The payload hold test on the bytes seen so far (Python twin of the generated Go): 1 hold (every fixed byte inside d
    matches and at least HOLD_K were seen), -1 no (a seen fixed byte differs, or LOOKAHEAD bytes seen without a hold), 0 wait."""
    seen = 0
    for p, v in sorted(fixed_bytes(c).items()):
        if p < len(d):
            if d[p] != v:
                return -1
            seen += 1
    if seen >= HOLD_K:
        return 1
    return -1 if len(d) >= LOOKAHEAD else 0


def _clause_frame(c):
    """How a TCP clause frames its message: ("lenfield", o, w, e, c) with the clause's widest lenfield, else ("fixed", n) with
    n = the furthest byte its start atoms read (at least its len_ge). Refuses what a fixed frame cannot evaluate.
    A "payload" clause (FRAME-1) is ("payload",): its frame is the whole client direction, so every atom is allowed."""
    if c.get("frame") == "payload":
        return ("payload",)
    lf = sorted({(a["o"], a["w"], a["e"], a["c"]) for a in c["atoms"] if a["a"] == "lenfield"}, key=lambda t: (-t[1], t[0], t[2], t[3]))
    if lf:
        return ("lenfield",) + lf[0]
    bad = [a["a"] for a in c["atoms"] if a["a"] in ("len_le", "ft", "kif", "tlv") + DECODE_ATOMS or a.get("at") == "end"]
    if bad:
        raise ProfileError("a TCP clause without a lenfield cannot use %s (its frame has no end)" % sorted(set(bad)))
    need = [a["n"] for a in c["atoms"] if a["a"] == "len_ge"]
    need += [a["o"] + a["w"] for a in c["atoms"] if a["a"] in FIELD_ATOMS]
    need += [a["o"] + len(a["hex"]) // 2 for a in c["atoms"] if a["a"] == "bytes"]
    return ("fixed", max(need + [1]))


def _tcp_frame(prof):
    """Validate the TCP part of a profile (each clause must be frameable). Returns the per-clause frames, or None."""
    tcp = [c for c in prof["clauses"] if c["transport"] == "tcp"]
    return [_clause_frame(c) for c in tcp] if tcp else None


def _need(frame, d):
    """Bytes the unit needs before it can be tested on d: an int, None while unknown, -1 when impossible."""
    if frame[0] == "fixed":
        return frame[1]
    _, o, w, e, c = frame
    f = _field(d, "start", o, w, e)
    if f is None:
        return None
    return f + c if f + c >= o + w else -1


def first_bytes(c):
    """The first-byte values a TCP clause admits (None = unconstrained)."""
    allowed = set(range(256))
    for a in c["atoms"]:
        if a["a"] in FIELD_ATOMS and a["at"] == "start" and a["o"] == 0:
            shift = 8 * (a["w"] - 1) if a["e"] == "be" else 0
            if a["a"] == "eq":
                vals = {(a["v"] >> shift) & 0xFF}
            elif a["a"] == "in":
                vals = {(v >> shift) & 0xFF for v in a["vs"]}
            elif a["a"] == "mask":
                m, v = (a["m"] >> shift) & 0xFF, (a["v"] >> shift) & 0xFF
                vals = {b for b in range(256) if b & m == v}
            else:
                vals = set(range(256)) if a["w"] > 1 else set(range(a["lo"], a["hi"] + 1))
            allowed &= vals
        elif a["a"] == "bytes" and a["at"] == "start" and a["o"] == 0:
            allowed &= {int(a["hex"][:2], 16)}
    return None if len(allowed) == 256 else sorted(allowed)


def dispatch_table(text):
    """Static read of engine/dispatch.go's firstByte table: {byte: route}; unknown bytes are absent."""
    m = re.search(r"var firstByte = func\(\) \[256\]string \{(.*?)\n\}\(\)", text, re.S)
    if not m:
        raise SystemExit("dispatch.go: firstByte table not found; this tree is not the base the compiler targets")
    body, table = m.group(1), {}
    t = re.search(r'range \[\]byte\("((?:[^"\\]|\\.)*)"\)', body)
    if t:
        for ch in bytes(t.group(1), "ascii").decode("unicode_escape").encode("latin-1"):
            table[ch] = "text"
    mp = re.search(r"map\[byte\]string\{(.*?)\}\s*\{", body, re.S)
    if mp:
        for num, fam in re.findall(r"(0x[0-9a-fA-F]+|\d+)\s*:\s*\"([^\"]+)\"", mp.group(1)):
            table[int(num, 0)] = fam
    amb = re.search(r"range \[\]byte\{([^}]*)\}", body)
    if amb:
        for num in re.findall(r"0x[0-9a-fA-F]+|\d+", amb.group(1)):
            table[int(num, 0)] = "ambiguous"
    return table


def _has_payload(profiles):
    return any(c.get("frame") == "payload" for p in profiles for c in p["clauses"])


def render(profiles, routed, end_hooked=False):
    """Go text for framed/ and engine/ given canonical profiles (sorted by label) and {label: bounded first bytes}."""
    L = ["// Code generated by research/evo/edv0/profile1/compile.py (profile/1, dev-only research build). DO NOT EDIT.", "",
         "package framed", "", "import (", '\t"bytes"', '\t"compress/flate"', '\t"compress/zlib"', '\t"encoding/base64"',
         '\t"encoding/binary"', '\t"io"', '\t"unicode/utf8"', "",
         '\t"github.com/leenadav/protocol-detector/go/internal/parsing"', ")", "",
         "// P1Rule is one compiled profile/1 clause or lookup set. Prefix is what stream dispatch can check on its lookahead.",
         "type P1Rule struct {", "\tLabel, Transport string", "\tMatch, Prefix    func(d []byte) bool",
         "\tFirst            []byte // bounded dispatch first bytes; nil means the unknown path only", "}", "",
         "var p1Rules []P1Rule", ""]
    streams = []
    for prof in profiles:
        label, g = prof["label"], gid(prof["label"])
        lit = json.dumps(label)
        regs, udp_fns, tcp_units = [], [], []
        for i, c in enumerate(prof["clauses"]):
            body = " &&\n\t\t".join(go_atom(a) for a in c["atoms"])
            tc = (["\tvar tc p1TLVCache // menu rev 6: one tree per grammar per evaluation", "\tdefer tc.release()"]
                  if any(a["a"] == "tlv" for a in c["atoms"]) else [])
            L += ["func p1%sC%d(d []byte) bool {" % (g, i)] + tc + ["\treturn " + body, "}", ""]
            if c["transport"] == "udp":
                udp_fns.append("p1%sC%d" % (g, i))
                regs.append("\tp1Rules = append(p1Rules, P1Rule{%s, \"udp\", p1%sC%d, p1%sC%d, nil})" % (lit, g, i, g, i))
            else:
                if c.get("frame") == "payload":  # FRAME_DESIGN rev 1: the dispatch check of a payload clause is its hold test
                    fbs = ", ".join("{%d, 0x%02x}" % (p, v) for p, v in sorted(fixed_bytes(c).items()))
                    L += ["func p1%sH%d(d []byte) int { return p1Hold(d, []p1FB{%s}) }" % (g, i, fbs), "",
                          "func p1%sP%d(d []byte) bool { return p1%sH%d(d) == 1 }" % (g, i, g, i), ""]
                else:
                    pre = _prefix_atoms(c)
                    pbody = " &&\n\t\t".join(go_atom(a) for a in pre) if pre else "len(d) > 0"
                    L += ["func p1%sP%d(d []byte) bool {" % (g, i), "\treturn " + pbody, "}", ""]
                fr = _clause_frame(c)
                if fr[0] == "payload":  # FRAME-1: never decided on arrival; EndInput tests it at the end of the direction
                    L += ["func p1%sN%d(b []byte) int { return p1NeedPayload(b) }" % (g, i), ""]
                    regs.append("\tp1Payload[%s] = append(p1Payload[%s], p1%sC%d)" % (lit, lit, g, i))
                    regs.append("\tp1HoldAt[len(p1Rules)] = p1%sH%d" % (g, i))
                elif fr[0] == "fixed":
                    L += ["func p1%sN%d(_ []byte) int { return %d }" % (g, i, fr[1]), ""]
                else:
                    _, o, w, e, cc = fr
                    L += ["func p1%sN%d(b []byte) int { return p1NeedLen(b, %d, %d, %s, %d) }" % (g, i, o, w, "true" if e == "be" else "false", cc), ""]
                tcp_units.append("{p1%sN%d, p1%sC%d}" % (g, i, g, i))
                fb = routed.get(label, {}).get(i)
                first = "[]byte{%s}" % ", ".join("0x%02x" % b for b in fb) if fb else "nil"
                regs.append("\tp1Rules = append(p1Rules, P1Rule{%s, \"tcp\", p1%sC%d, p1%sP%d, %s})" % (lit, g, i, g, i, first))
        tcp_lookup = [e for e in prof["lookup"] if e["transport"] == "tcp"]
        if tcp_lookup:
            L += ["var p1%sTLookup = []p1Entry{" % g]
            for e in tcp_lookup:
                view = bytes.fromhex(e["hex"])[:LOOKAHEAD]  # a TCP entry is its first LOOKAHEAD bytes (see matches)
                L.append('\t{"%s", %s},' % ("".join("\\x%02x" % b for b in view), "true" if e["near"] else "false"))
            L += ["}", "", "func p1%sTP(d []byte) bool { return p1LookupPrefix(p1%sTLookup, d) }" % (g, g), ""]
            fb = routed.get(label, {}).get("L")
            first = "[]byte{%s}" % ", ".join("0x%02x" % b for b in fb) if fb else "nil"
            regs.append("\tp1Rules = append(p1Rules, P1Rule{%s, \"tcp\", p1%sTP, p1%sTP, %s})" % (lit, g, g, first))
        udp_lookup = [e for e in prof["lookup"] if e["transport"] == "udp"]
        if udp_lookup:
            L += ["var p1%sLookup = []p1Entry{" % g]
            for e in udp_lookup:
                view = bytes.fromhex(e["hex"])  # a UDP entry is the whole datagram
                L.append('\t{"%s", %s},' % ("".join("\\x%02x" % b for b in view), "true" if e["near"] else "false"))
            L += ["}", "", "func p1%sL(d []byte) bool { return p1Lookup(p1%sLookup, d) }" % (g, g), ""]
            udp_fns.append("p1%sL" % g)
            regs.append("\tp1Rules = append(p1Rules, P1Rule{%s, \"udp\", p1%sL, p1%sL, nil})" % (lit, g, g))
        reason = json.dumps("profile/1 compiled rule; payload fields are not emitted")
        row = '[]parsing.Row{{Field: "application_protocol", Value: %s, Provenance: "wire", Strength: "structural"}}' % lit
        if udp_fns:
            L += ["func p1%sDatagram(d []byte, limits Limits) (*Datagram, error) {" % g,
                  "\tif limits.MaxBytes > 0 && len(d) > limits.MaxBytes {",
                  '\t\treturn nil, parsing.Budget("datagram exceeds the byte budget")', "\t}",
                  "\tif %s {" % " || ".join("%s(d)" % f for f in udp_fns),
                  "\t\treturn &Datagram{Protocol: %s, Reason: %s, Evidence: %s}, nil" % (lit, reason, row), "\t}",
                  '\treturn nil, parsing.Unsupported("payload outside the compiled rule")', "}", ""]
            regs.append("\tdatagramValidators[%s] = p1%sDatagram" % (lit, g))
        if tcp_units or tcp_lookup:
            units = "[]p1Unit{%s}" % ", ".join(tcp_units)
            lk = "p1%sTLookup" % g if tcp_lookup else "nil"
            L += ["// NewP1%s is the stream parser of a compiled TCP rule (clauses and lookup entries as framed units)." % g,
                  "func NewP1%s(maxBytes int) parsing.Parser {" % g,
                  "\treturn &P1Stream{label: %s, units: append(%s, p1LookupUnits(%s)...), maxBytes: maxBytes," % (lit, units, lk),
                  "\t\tresult: &parsing.Result{ProtocolName: %s, Reason: %s, Extra: %s, Scope: \"initial_message\", ALPN: []string{}}}" % (lit, reason, row),
                  "}", ""]
            streams.append((label, g))
        L += ["func init() {"] + regs + ["}", ""]
    L += GO_HELPERS.strip("\n").split("\n")
    if any(a["a"] == "js" for p in profiles for c in p["clauses"] for a in c["atoms"]):
        L += [""] + GO_JS_HELPER.strip("\n").split("\n")  # menu rev 3; absent otherwise (default path byte-identical)
    if any(a["a"] == "ft" for p in profiles for c in p["clauses"] for a in c["atoms"]):
        L += [""] + GO_FT_HELPER.strip("\n").split("\n")  # menu rev 4; absent otherwise (default path byte-identical)
    if any(a["a"] == "kif" for p in profiles for c in p["clauses"] for a in c["atoms"]):
        L += [""] + GO_KIF_HELPER.strip("\n").split("\n")  # menu rev 5; absent otherwise (default path byte-identical)
    if any(a["a"] == "tlv" for p in profiles for c in p["clauses"] for a in c["atoms"]):
        L += [""] + GO_TLV_HELPER.strip("\n").split("\n")  # menu rev 6; absent otherwise (default path byte-identical)
        L.insert(L.index('\t"io"') + 1, '\t"sync"')  # the arena pool; the import exists only with the helper
    payload = _has_payload(profiles)
    if payload:
        L += [""] + GO_PAYLOAD_HELPER.strip("\n").split("\n")  # FRAME-1; absent otherwise (default path byte-identical)
    framed = "\n".join(L) + "\n"
    H = ["// Code generated by research/evo/edv0/profile1/compile.py (profile/1, dev-only research build). DO NOT EDIT.", "",
         "package engine", "", "import ("]
    if streams or end_hooked:
        H += ['\t"github.com/leenadav/protocol-detector/go/internal/contracts"']
    if streams:
        H += [
              '\t"github.com/leenadav/protocol-detector/go/internal/parsing"']
    H += ['\t"github.com/leenadav/protocol-detector/go/internal/protocols/framed"', ")", "",
          'func profile1Datagram(d []byte) string { return framed.P1Label("udp", d, false) }', "",
          'func profile1Stream(prefix []byte) string { return framed.P1Label("tcp", prefix, false) }', "",
          'func profile1Dispatch(prefix []byte) string { return framed.P1Label("tcp", prefix, true) }', "",
          "// profile1_hook.go sorts after inspector.go, so the factory registry exists when this init runs.", "func init() {",
          "\tif factories == nil {", '\t\tpanic("profile/1 hook ran before the factory registry")', "\t}"]
    for label, g in streams:
        H += ["\tfactories[%s] = func(cfg contracts.Config) (parsing.Parser, error) {" % json.dumps(label),
              "\t\treturn framed.NewP1%s(cfg.MaxBytes), nil" % g, "\t}"]
    H += ["\tknown := map[string]bool{}", "\tfor _, f := range families {", "\t\tknown[f] = true", "\t}",
          "\tfor _, l := range framed.P1Labels() {", "\t\tif !known[l] {", "\t\t\tfamilies = append(families, l)", "\t\t}",
          "\t}", "}"]
    if payload:
        H += [""] + GO_PAYLOAD_END.strip("\n").split("\n")
    elif end_hooked:  # the tree kept the end hook from an earlier apply: it must still build
        H += ["", "func profile1End(_ *Inspector, _ string) []contracts.Event { return nil } // FRAME-1 hook kept; no payload clause"]
        H += ["", "func profile1FeedFail(_ *Inspector, _ error) ([]contracts.Event, bool) { return nil, false }"]
        H += ["", "func profile1Wait(_ []byte) bool { return false }"]
    return framed, "\n".join(H) + "\n"


GO_KIF_HELPER = r'''
// Menu rev 5 kif (fable_dev/m_rel.py _kif, byte key): p1KifKey is the key (d is long enough to carry byte o and it equals v);
// the consequents are p1KifLen (len(d) is one of ns), p1KifByte (byte o is one of vs, or d is too short), p1LenField (the
// shared lenfield: the field equals len(d) - adj, false when unreadable), p1KifZero (bytes lo..hi-1 are all zero, bytes past
// the end ignored) and p1KifSum (the sum of the r bytes at o equals len(d) - adj, false when they cannot be read).
func p1KifKey(d []byte, o int, v byte) bool { return len(d) > o && d[o] == v }

func p1KifLen(d []byte, ns ...int) bool {
	for _, n := range ns {
		if len(d) == n {
			return true
		}
	}
	return false
}

func p1KifByte(d []byte, o int, vs ...byte) bool {
	if len(d) <= o {
		return true
	}
	for _, v := range vs {
		if d[o] == v {
			return true
		}
	}
	return false
}

func p1KifZero(d []byte, lo, hi int) bool {
	for i := lo; i < hi && i < len(d); i++ {
		if d[i] != 0 {
			return false
		}
	}
	return true
}

func p1KifSum(d []byte, o, r, adj int) bool {
	if len(d) < o+r {
		return false
	}
	s := 0
	for _, b := range d[o : o+r] {
		s += int(b)
	}
	return s == len(d)-adj
}
'''
GO_PAYLOAD_HELPER = r'''
// FRAME-1: TCP "payload" clauses. Such a unit is never decided on arrival (its need is unknown while the buffer holds at most
// p1PayloadMax bytes, impossible beyond); EndInput tests it once, at the end of the client direction, on the whole buffer.
const p1PayloadMax = %d

var p1Payload = map[string][]func([]byte) bool{}

func p1NeedPayload(b []byte) int {
	if len(b) > p1PayloadMax {
		return -2
	}
	return -1
}

// EndInput is called by the engine when the client direction ended and nothing was cut by the byte allowance: true means the
// stream holds one of the rule's payload clauses (the parser is then done).
func (p *P1Stream) EndInput() bool {
	if p.done || !p.started || len(p.buf) == 0 || len(p.buf) > p1PayloadMax {
		return false
	}
	for _, t := range p1Payload[p.label] {
		if t(p.buf) {
			p.done, p.buf = true, nil
			return true
		}
	}
	return false
}

// Held is what the stream holds (the bytes fed so far, up to the parser's byte limit); nil once done.
func (p *P1Stream) Held() []byte { return p.buf }

// FRAME_DESIGN rev 1 (ENDPATH E): the hold test of a payload clause on the bytes seen so far (compile.hold): 1 hold, -1 no,
// 0 wait for more bytes (fewer than p1HoldK fixed bytes seen and fewer than p1HoldLookahead bytes).
const (
	p1HoldK         = %d
	p1HoldLookahead = %d
)

type p1FB struct {
	pos int
	val byte
}

func p1Hold(d []byte, fb []p1FB) int {
	seen := 0
	for _, f := range fb {
		if f.pos < len(d) {
			if d[f.pos] != f.val {
				return -1
			}
			seen++
		}
	}
	if seen >= p1HoldK {
		return 1
	}
	if len(d) >= p1HoldLookahead {
		return -1
	}
	return 0
}

// p1HoldAt maps a rule's index in p1Rules to its hold test (payload clauses only).
var p1HoldAt = map[int]func([]byte) int{}

// P1StreamPick is the unknown-path stream check with payload hold tests: the first TCP rule (compile order) whose check holds
// gives its label; a payload rule that must see more bytes first makes the engine wait (wait = true), as Select's Wait does.
func P1StreamPick(d []byte) (label string, wait bool) {
	for i, r := range p1Rules {
		if r.Transport != "tcp" {
			continue
		}
		if r.Prefix(d) {
			return r.Label, false
		}
		if h := p1HoldAt[i]; h != nil && h(d) == 0 {
			return "", true
		}
	}
	return "", false
}

// HasPayload: the stream's label has at least one payload clause (only those parsers are decided by profile1End).
func (p *P1Stream) HasPayload() bool { return len(p1Payload[p.label]) > 0 }

// P1PayloadLabel is the stream dispatch check restricted to rules of labels with a payload clause (end of direction only).
func P1PayloadLabel(prefix []byte) string {
	for _, r := range p1Rules {
		if r.Transport == "tcp" && len(p1Payload[r.Label]) > 0 && r.Prefix(prefix) {
			return r.Label
		}
	}
	return ""
}
''' % (PAYLOAD_MAX, HOLD_K, LOOKAHEAD)

GO_PAYLOAD_END = r'''
// profile1End (FRAME-1, dev-only): at a trusted end of the client direction (a contiguous FIN, the host's EndEOF, or a replay
// stream case's "fin") a compiled
// TCP rule tests its payload clauses on everything the direction carried, only when the byte allowance cut nothing (this
// direction's own count). Retirement and aborted ends decide nothing (a turn may be cut). A stream the rule's parser holds and
// no clause accepts at that end gets status unknown, as on arrival. A prefix that dispatch left waiting (a
// Wait on fewer than Lookahead bytes) is checked against labels with a payload clause. nil = no change.
func profile1End(in *Inspector, reason string) []contracts.Event {
	trusted := (reason == %s || reason == %s || reason == %s) && in.Metrics.BytesReceived <= in.cfg.MaxBytes
	if in.parser == nil {
		// a waiting prefix: only a payload hold test can leave one where the base dispatch says Unknown (the base took the
		// unknown path on arrival); a prefix the base itself waits on keeps the engine's own end
		if in.candidate != "" || len(in.prefix) == 0 || Select(in.prefix) != Unknown {
			return nil
		}
		if trusted {
			if label := framed.P1PayloadLabel(in.prefix); label != "" {
				if parser, err := factory(label, in.cfg); err == nil {
					if _, err := parser.Feed(in.prefix); err == nil {
						e, ok := parser.(interface{ EndInput() bool })
						if parser.Done() || (ok && e.EndInput()) {
							in.candidate, in.parser = label, parser
							in.Metrics.CandidatesSelected++
							in.Boundary, in.hasBoundary = in.Metrics.BytesReceived, true
							return in.finish(in.identified(), contracts.Updated)
						}
					}
				}
			}
		}
		return profile1Unknown(in, in.prefix, true, false)
	}
	e, ok := in.parser.(p1Held)
	if !ok || !e.HasPayload() {
		return nil // a parser of a label without a payload clause keeps the engine's own end (e.g. a truncated frame: incomplete)
	}
	held := e.Held()
	if trusted && e.EndInput() {
		in.Boundary, in.hasBoundary = in.Metrics.BytesReceived, true
		return in.finish(in.identified(), contracts.Updated)
	}
	// not accepted (no trusted end, the allowance cut, or no payload clause holds): the engine's own unknown path, final
	return profile1Unknown(in, held, true, true)
}

// profile1Wait (FRAME_DESIGN rev 1): true when the first unknown-path rule to answer is a payload rule that needs more bytes.
func profile1Wait(prefix []byte) bool {
	_, wait := framed.P1StreamPick(prefix)
	return wait
}

type p1Held interface {
	EndInput() bool
	HasPayload() bool
	Held() []byte
}

// profile1FeedFail (FRAME_DESIGN rev 1): a held payload stream whose parser failed on arrival (past p1PayloadMax) or that
// reached the byte allowance takes the engine's unknown path with the held bytes. Other parsers: not handled here.
func profile1FeedFail(in *Inspector, err error) ([]contracts.Event, bool) {
	e, ok := in.parser.(p1Held)
	if !ok || !e.HasPayload() {
		return nil, false
	}
	if pe, ok := err.(*parsing.Error); !ok || (pe.Kind != "budget" && pe.Kind != "unsupported") {
		return nil, false
	}
	return profile1Unknown(in, e.Held(), false, true), true
}

// profile1Unknown hands held bytes to the engine's own unknown path, as Feed does when Select says Unknown: the candidate is
// dropped, the bytes (cut to the unknown buffer's limit) become the unknown buffer, and unknownObservation decides (or the plain
// unknown outcome when no buffer is configured). Same final answer as the base once the stream ends; later in time.
func profile1Unknown(in *Inspector, held []byte, final, selected bool) []contracts.Event {
	in.candidate, in.parser = "", nil
	in.prefix = in.prefix[:0]
	if selected {
		in.Metrics.CandidatesSelected--
	}
	if in.unknownLimit > 0 {
		in.unknown = append([]byte{}, pySlice(held, in.unknownLimit)...)
		in.hasUnknown = true
		return in.unknownObservation("Prefix outside supported protocol families", final || in.unknownFull())
	}
	return in.finish(in.observation(contracts.Unknown, "Prefix outside supported protocol families"), contracts.Updated)
}
''' % tuple(json.dumps(r) for _, r, _ in END_REASONS)


GO_FT_HELPER = r'''
// menu rev 4 (TEXT-1): the ft atom, the text-structure group of the fable_dev learner (identity view), ported byte for byte
// from compile.ft_holds. A skeleton is a sequence of code points: bytes 0..255, p1FTQM (256) for a quoted token.
const (
	p1FTQM       = 256
	p1FTKeyMax   = 48
	p1FTShapeMax = 12
	p1FTDepthCap = 64
)

func p1FTClass(b byte) byte {
	switch {
	case b >= 'A' && b <= 'Z':
		return 'A'
	case b >= 'a' && b <= 'z':
		return 'a'
	case b >= '0' && b <= '9':
		return '0'
	case b == ' ':
		return ' '
	case b >= 33 && b <= 126:
		return 'p'
	case b == 9 || b == 10 || b == 13:
		return 'w'
	case b == 0:
		return 'z'
	case b < 128:
		return 'c'
	}
	return 'h'
}

func p1FTPrint(b byte) bool { return (b >= 0x20 && b <= 0x7e) || b == 9 || b == 10 || b == 13 }

func p1FTLetter(c int) bool { return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') }

func p1FTAlnum(c int) bool { return p1FTLetter(c) || (c >= '0' && c <= '9') }

// p1FTInInts and p1FTInStrs: binary search in a set the compiler emits sorted (ints ascending; strings in byte order, which
// is the order of their lowercase hex in the profile).
func p1FTInInts(v int, set []int) bool {
	lo, hi := 0, len(set)
	for lo < hi {
		m := int(uint(lo+hi) >> 1)
		if set[m] < v {
			lo = m + 1
		} else {
			hi = m
		}
	}
	return lo < len(set) && set[lo] == v
}

func p1FTInStrs(v []byte, set []string) bool {
	lo, hi := 0, len(set)
	for lo < hi {
		m := int(uint(lo+hi) >> 1)
		if set[m] < string(v) {
			lo = m + 1
		} else {
			hi = m
		}
	}
	return lo < len(set) && set[lo] == string(v)
}

// p1FTUnescape removes every escape byte e together with the byte after it (a trailing e stays), as re.sub(e + ".", "").
func p1FTUnescape(d []byte, e int) []byte {
	if e < 0 {
		return d
	}
	out := make([]byte, 0, len(d))
	for i := 0; i < len(d); i++ {
		if int(d[i]) == e && i+1 < len(d) {
			i++
			continue
		}
		out = append(out, d[i])
	}
	return out
}

// p1FTSkel is m_text._skel: escapes removed, every quoted token one p1FTQM; ok false when a quote is left open.
func p1FTSkel(d []byte, q, e int) ([]int, bool) {
	u := p1FTUnescape(d, e)
	if q >= 0 {
		n := 0
		for _, b := range u {
			if int(b) == q {
				n++
			}
		}
		if n%2 == 1 {
			return nil, false
		}
	}
	s := make([]int, 0, len(u))
	in := false
	for _, b := range u {
		if q >= 0 && int(b) == q {
			if !in {
				s = append(s, p1FTQM)
			}
			in = !in
			continue
		}
		if !in {
			s = append(s, int(b))
		}
	}
	return s, true
}

// p1FTStruct is m_text.struct in one pass. m_text replaces every innermost "open, non-brackets, its close" group by one
// placeholder, round after round, and counts the rounds; with pairwise distinct bracket bytes (the validator requires it) that
// empties the brackets exactly when they are properly nested, a group goes in the round equal to its height, so the rounds
// equal the deepest nesting, the placeholders left are the top-level groups and the rest is what lies outside every group.
// ok false when a quote is open, the brackets are not properly nested or the nesting passes p1FTDepthCap.
func p1FTStruct(d []byte, pairs string, q, e int) (depth int, groups int, left map[int]bool, ok bool) {
	s, ok := p1FTSkel(d, q, e)
	if !ok {
		return 0, 0, nil, false
	}
	var closer [256]int
	var isClose [256]bool
	for j := 0; j+1 < len(pairs); j += 2 {
		closer[pairs[j]] = int(pairs[j+1]) + 1
		isClose[pairs[j+1]] = true
	}
	left = map[int]bool{}
	stack := make([]int, 0, 8)
	for _, c := range s {
		if c < 256 && closer[c] != 0 {
			stack = append(stack, closer[c]-1)
			if len(stack) > depth {
				depth = len(stack)
			}
			continue
		}
		if c < 256 && isClose[c] {
			if len(stack) == 0 || stack[len(stack)-1] != c {
				return 0, 0, nil, false
			}
			stack = stack[:len(stack)-1]
			if len(stack) == 0 {
				groups++
			}
			continue
		}
		if len(stack) == 0 {
			left[c] = true
		}
	}
	if len(stack) != 0 || depth > p1FTDepthCap {
		return 0, 0, nil, false
	}
	return depth, groups, left, true
}

// p1FTKeys is m_text.keysets for one depth level (1 or 2): every quoted token directly followed by sep at that depth must be
// in toks (cut to p1FTKeyMax bytes). True when a quote is open.
func p1FTKeys(d []byte, pairs string, q, e, sep, lvl int, toks []string) bool {
	u := p1FTUnescape(d, e)
	var parts [][]byte
	start := 0
	for i, b := range u {
		if int(b) == q {
			parts = append(parts, u[start:i])
			start = i + 1
		}
	}
	parts = append(parts, u[start:])
	if len(parts)%2 == 0 {
		return true
	}
	depth := 0
	for j := 0; j+1 < len(parts); j += 2 {
		for _, b := range parts[j] {
			for k := 0; k+1 < len(pairs); k += 2 {
				if b == pairs[k] {
					depth++
				}
				if b == pairs[k+1] {
					depth--
				}
			}
		}
		next := parts[j+2]
		if len(next) > 0 && int(next[0]) == sep && depth == lvl {
			tok := parts[j+1]
			if len(tok) > p1FTKeyMax {
				tok = tok[:p1FTKeyMax]
			}
			if !p1FTInStrs(tok, toks) {
				return false
			}
		}
	}
	return true
}

// p1FTSymbols is m_text._symbols (every letter run becomes 'a', then every digit run '0') in one pass: the 'a' of a letter
// run is not a digit, so the digit runs of the first pass's output are exactly those of the input.
func p1FTSymbols(s []int) []int {
	out := make([]int, 0, len(s))
	for i := 0; i < len(s); i++ {
		switch {
		case p1FTLetter(s[i]):
			for i+1 < len(s) && p1FTLetter(s[i+1]) {
				i++
			}
			out = append(out, 'a')
		case s[i] >= '0' && s[i] <= '9':
			for i+1 < len(s) && s[i+1] >= '0' && s[i+1] <= '9' {
				i++
			}
			out = append(out, '0')
		default:
			out = append(out, s[i])
		}
	}
	return out
}

func p1FTBytes(s []int) []byte {
	b := make([]byte, len(s))
	for i, c := range s {
		b[i] = byte(c)
	}
	return b
}

// p1FTSkelSubset evaluates the skeleton kinds upunct, ushape, uword (true when a quote is open, as m_text._subset(None)).
func p1FTSkelSubset(d []byte, kind string, q, e int, vs []int, toks []string) bool {
	s, ok := p1FTSkel(d, q, e)
	if !ok {
		return true
	}
	switch kind {
	case "upunct":
		for _, c := range s {
			if c < 256 && !p1FTAlnum(c) && !p1FTInInts(c, vs) {
				return false
			}
		}
		return true
	case "ushape":
		t := p1FTSymbols(s)
		for i := 0; i < len(t); i++ {
			if t[i] != 'a' && t[i] != '0' {
				continue
			}
			j := i
			for j < len(t) && (t[j] == 'a' || t[j] == '0') {
				j++
			}
			tok := t[i:j]
			if len(tok) > p1FTShapeMax {
				tok = tok[:p1FTShapeMax]
			}
			if !p1FTInStrs(p1FTBytes(tok), toks) {
				return false
			}
			i = j - 1
		}
		return true
	case "uword":
		for i := 0; i < len(s); i++ {
			if !p1FTLetter(s[i]) {
				continue
			}
			j := i
			for j < len(s) && p1FTLetter(s[j]) {
				j++
			}
			before := i > 0 && p1FTAlnum(s[i-1])
			after := j < len(s) && p1FTAlnum(s[j])
			if !before && !after {
				tok := s[i:j]
				if len(tok) > p1FTKeyMax {
					tok = tok[:p1FTKeyMax]
				}
				if !p1FTInStrs(p1FTBytes(tok), toks) {
					return false
				}
			}
			i = j - 1
		}
		return true
	}
	return false
}

// p1FTBigram: every adjacent pair of the symbol string, with 258 in front and 259 behind, is in grams (pairs c1*1000+c2).
func p1FTBigram(d []byte, q, e int, grams []int) bool {
	s, ok := p1FTSkel(d, q, e)
	if !ok {
		return true
	}
	t := append(append([]int{258}, p1FTSymbols(s)...), 259)
	for i := 0; i+1 < len(t); i++ {
		if !p1FTInInts(t[i]*1000+t[i+1], grams) {
			return false
		}
	}
	return true
}

func p1FTTok1(d []byte, delim string) ([]byte, bool) {
	i := bytes.Index(d, []byte(delim))
	if i < 0 {
		return nil, false
	}
	return d[:i], true
}

// p1FTShape is m_text._shape: letters -> 'a', digits -> '0', others -> 'x', runs collapsed, cut to p1FTShapeMax.
func p1FTShape(t []byte) []byte {
	out := make([]byte, 0, len(t))
	for _, b := range t {
		c := byte('x')
		if p1FTLetter(int(b)) {
			c = 'a'
		} else if b >= '0' && b <= '9' {
			c = '0'
		}
		if len(out) == 0 || out[len(out)-1] != c {
			out = append(out, c)
		}
	}
	if len(out) > p1FTShapeMax {
		out = out[:p1FTShapeMax]
	}
	return out
}

func p1FTLower(t []byte) []byte {
	out := make([]byte, len(t))
	for i, b := range t {
		if b >= 'A' && b <= 'Z' {
			b += 32
		}
		out[i] = b
	}
	return out
}

// p1FT is one ft atom: kind k with its fields (o, n, hex, vs, ns, toks, lower, pairs, q, e, sep, lvl), as compile.ft_holds.
func p1FT(d []byte, k string, o, n int, hx string, vs, ns []int, toks []string, lower bool, pairs string, q, e, sep, lvl int) bool {
	switch k {
	case "pmin":
		if len(d) == 0 {
			return 16 >= n
		}
		pr := 0
		for _, b := range d {
			if p1FTPrint(b) {
				pr++
			}
		}
		return pr*16/len(d) >= n
	case "cls":
		for _, b := range d {
			if !p1FTInInts(int(p1FTClass(b)), vs) {
				return false
			}
		}
		return true
	case "alpha":
		for _, b := range d {
			if !p1FTInInts(int(b), vs) {
				return false
			}
		}
		return true
	case "end":
		return bytes.HasSuffix(d, []byte(hx))
	case "tcnt", "cset":
		return p1FTInInts(bytes.Count(d, []byte(hx)), ns)
	case "cmin":
		return bytes.Count(d, []byte(hx)) >= n
	case "tok1", "shp1":
		t, found := p1FTTok1(d, hx)
		if !found {
			return true
		}
		if k == "shp1" {
			return p1FTInStrs(p1FTShape(t), toks)
		}
		if lower {
			t = p1FTLower(t)
		}
		return p1FTInStrs(t, toks)
	case "b", "bc":
		if len(d) <= o {
			return true
		}
		if k == "bc" {
			return p1FTInInts(int(p1FTClass(d[o])), vs)
		}
		return p1FTInInts(int(d[o]), vs)
	case "e", "ec":
		if len(d) <= o {
			return true
		}
		b := d[len(d)-1-o]
		if k == "ec" {
			return p1FTInInts(int(p1FTClass(b)), vs)
		}
		return p1FTInInts(int(b), vs)
	case "plen":
		i := 0
		for i < len(d) && p1FTPrint(d[i]) {
			i++
		}
		return i >= n
	case "bal":
		_, _, _, ok := p1FTStruct(d, pairs, q, e)
		return ok
	case "top", "ngrp", "out", "dmax", "dmin":
		depth, groups, left, ok := p1FTStruct(d, pairs, q, e)
		if !ok {
			return true
		}
		switch k {
		case "top":
			return groups == 1 && len(left) == 0
		case "ngrp":
			return p1FTInInts(groups, ns)
		case "out":
			for c := range left {
				if !p1FTInInts(c, vs) {
					return false
				}
			}
			return true
		case "dmax":
			return depth <= n
		}
		return depth >= n
	case "keys":
		return p1FTKeys(d, pairs, q, e, sep, lvl, toks)
	case "upunct", "ushape", "uword":
		return p1FTSkelSubset(d, k, q, e, vs, toks)
	case "bigram":
		return p1FTBigram(d, q, e, ns)
	}
	return false
}
'''

GO_TLV_HELPER = r'''
// menu rev 6 (TLV-1): the tlv atom, the nested tag-length-value group of the fable_dev learner (conservative menu), ported byte
// for byte from compile.tlv_holds. A tree is a flat arena of records; the children of a record are arena[kb:kb+kn], and ok is
// false when its value does not tile (or the depth limit is reached; Python: kids None). A region is scanned without allocating
// before its records are stored, so a start or a value that does not tile costs one read of its header bytes and no memory.
// Each clause function that holds a tlv atom owns one p1TLVCache: a grammar's tree is built once per clause evaluation, into an
// arena sized once to the most records the datagram can hold (headers are disjoint) and returned to a pool when the clause ends.
const p1TLVDepth = 8

var p1TLVPool = sync.Pool{New: func() any { return new([]p1TLVNode) }}

type p1TLVG struct {
	s    []int
	tw   int
	le   string
	incl bool
	pad  int
}

type p1TLVStep struct {
	tag string
	idx int
	ix  bool
}

type p1TLVKey struct {
	top      bool
	par, tag string
}

type p1TLVNode struct {
	tb, vb, ve, kb, kn int32
	ok                 bool
}

type p1TLVTree struct {
	a      []p1TLVNode
	tb, tn int32 // the top-level records: a[tb:tb+tn]
	tiles  bool
	buf    *[]p1TLVNode // the pooled arena behind a
}

type p1TLVCache struct {
	gs []p1TLVG
	ts []p1TLVTree
}

// p1TLVNext reads the record at p of the region [p, end): it returns the value bounds and the next record start, or ok false.
func p1TLVNext(d []byte, p, end int, g *p1TLVG, base int) (vb, ve, next int, ok bool) {
	q := p + g.tw
	var n int64
	if g.le == "1" {
		if q >= end {
			return 0, 0, 0, false
		}
		n = int64(d[q])
		q++
	} else {
		w := 2
		if g.le[0] == '4' {
			w = 4
		}
		if q+w > end {
			return 0, 0, 0, false
		}
		for i := 0; i < w; i++ {
			b := d[q+i]
			if g.le[1] == 'l' {
				b = d[q+w-1-i]
			}
			n = n<<8 | int64(b)
		}
		q += w
	}
	if g.incl {
		n -= int64(q - p)
		if n < 0 {
			return 0, 0, 0, false
		}
	}
	if int64(q)+n > int64(end) {
		return 0, 0, 0, false
	}
	ve = q + int(n)
	next = ve
	if g.pad > 1 {
		if r := (next - base) % g.pad; r != 0 {
			next += g.pad - r
			if next > end {
				return 0, 0, 0, false
			}
		}
	}
	return q, ve, next, true
}

// p1TLVScan: the number of records of [p, end) when it tiles exactly, else -1.
func p1TLVScan(d []byte, p, end int, g *p1TLVG, base int) int {
	n := 0
	for p < end {
		_, _, next, ok := p1TLVNext(d, p, end, g, base)
		if !ok {
			return -1
		}
		p = next
		n++
	}
	return n
}

// p1TLVNodes stores the records of [b, e) (known to tile, cnt of them) and their subtrees; it returns where they start.
func p1TLVNodes(d []byte, b, e, cnt int, g *p1TLVG, depth int, t *p1TLVTree) int32 {
	kb := int32(len(t.a))
	for p := b; p < e; {
		vb, ve, next, _ := p1TLVNext(d, p, e, g, b)
		t.a = append(t.a, p1TLVNode{tb: int32(p), vb: int32(vb), ve: int32(ve)})
		p = next
	}
	for i := kb; i < kb+int32(cnt); i++ {
		vb, ve := int(t.a[i].vb), int(t.a[i].ve)
		switch {
		case vb == ve:
			t.a[i].ok = true
		case depth+1 >= p1TLVDepth:
		default:
			if c := p1TLVScan(d, vb, ve, g, vb); c >= 0 {
				k := p1TLVNodes(d, vb, ve, c, g, depth+1, t)
				t.a[i].kb, t.a[i].kn, t.a[i].ok = k, int32(c), true
			}
		}
	}
	return kb
}

func p1TLVBuild(d []byte, g *p1TLVG) p1TLVTree {
	for _, s := range g.s {
		if s < 0 || s >= len(d) {
			continue
		}
		if c := p1TLVScan(d, s, len(d), g, s); c > 0 {
			hdr := g.tw + 1
			if g.le != "1" {
				hdr = g.tw + int(g.le[0]-'0')
			}
			buf := p1TLVPool.Get().(*[]p1TLVNode)
			if most := (len(d)-s)/hdr + 1; cap(*buf) < most {
				*buf = make([]p1TLVNode, 0, most)
			}
			t := p1TLVTree{a: (*buf)[:0], tn: int32(c), tiles: true, buf: buf}
			t.tb = p1TLVNodes(d, s, len(d), c, g, 0, &t)
			return t
		}
	}
	return p1TLVTree{}
}

// release returns the clause's arenas to the pool; the trees are not used after the clause returns.
func (c *p1TLVCache) release() {
	for i := range c.ts {
		if b := c.ts[i].buf; b != nil {
			*b = c.ts[i].a[:0]
			p1TLVPool.Put(b)
		}
	}
}

func p1TLVSame(a, b *p1TLVG) bool {
	if a.tw != b.tw || a.le != b.le || a.incl != b.incl || a.pad != b.pad || len(a.s) != len(b.s) {
		return false
	}
	for i := range a.s {
		if a.s[i] != b.s[i] {
			return false
		}
	}
	return true
}

func (c *p1TLVCache) tree(d []byte, g *p1TLVG) *p1TLVTree {
	for i := range c.gs {
		if p1TLVSame(&c.gs[i], g) {
			return &c.ts[i]
		}
	}
	c.gs = append(c.gs, *g)
	c.ts = append(c.ts, p1TLVBuild(d, g))
	return &c.ts[len(c.ts)-1]
}

func p1TLVTag(d []byte, n *p1TLVNode, g *p1TLVG) []byte { return d[n.tb : n.tb+int32(g.tw)] }

// p1TLVSeqs: the record sequences reached from the top level through the tag steps of path, as arena ranges.
func p1TLVSeqs(d []byte, t *p1TLVTree, g *p1TLVG, path []p1TLVStep) [][2]int32 {
	groups := [][2]int32{{t.tb, t.tn}}
	for _, st := range path {
		var next [][2]int32
		for _, grp := range groups {
			for i := grp[0]; i < grp[0]+grp[1]; i++ {
				if n := &t.a[i]; n.kn > 0 && string(p1TLVTag(d, n, g)) == st.tag {
					next = append(next, [2]int32{n.kb, n.kn})
				}
			}
		}
		groups = next
		if len(groups) == 0 {
			break
		}
	}
	return groups
}

// p1TLVAt calls f on every record at path (a final index step selects one child of each sequence, negative from the end)
// until f returns false; it reports whether f never did.
func p1TLVAt(d []byte, t *p1TLVTree, g *p1TLVG, path []p1TLVStep, f func(n *p1TLVNode) bool) bool {
	if len(path) == 0 {
		return true
	}
	last := path[len(path)-1]
	for _, grp := range p1TLVSeqs(d, t, g, path[:len(path)-1]) {
		if last.ix {
			i := int32(last.idx)
			if i < 0 {
				i += grp[1]
			}
			if i >= 0 && i < grp[1] && !f(&t.a[grp[0]+i]) {
				return false
			}
			continue
		}
		for i := grp[0]; i < grp[0]+grp[1]; i++ {
			if n := &t.a[i]; string(p1TLVTag(d, n, g)) == last.tag && !f(n) {
				return false
			}
		}
	}
	return true
}

func p1TLVOkTree(d []byte, t *p1TLVTree, g *p1TLVG, keys []p1TLVKey) bool {
	type item struct {
		kb, kn int32
		top    bool
		par    []byte
	}
	stack := []item{{t.tb, t.tn, true, nil}}
	for len(stack) > 0 {
		it := stack[len(stack)-1]
		stack = stack[:len(stack)-1]
		for i := it.kb; i < it.kb+it.kn; i++ {
			n := &t.a[i]
			tag := p1TLVTag(d, n, g)
			if !p1TLVHasKey(keys, it.top, it.par, tag) {
				continue
			}
			if !n.ok {
				return false
			}
			if n.kn > 0 {
				stack = append(stack, item{n.kb, n.kn, false, tag})
			}
		}
	}
	return true
}

func p1TLVHasKey(keys []p1TLVKey, top bool, par, tag []byte) bool {
	for _, k := range keys {
		if k.top == top && (top || k.par == string(par)) && k.tag == string(tag) {
			return true
		}
	}
	return false
}

func p1TLVHasInt(xs []int, v int) bool { // xs sorted ascending
	lo, hi := 0, len(xs)
	for lo < hi {
		m := int(uint(lo+hi) >> 1)
		if xs[m] < v {
			lo = m + 1
		} else {
			hi = m
		}
	}
	return lo < len(xs) && xs[lo] == v
}

func p1TLVHasStr(xs []string, v []byte) bool {
	for _, x := range xs {
		if x == string(v) {
			return true
		}
	}
	return false
}

// p1TLV evaluates one tlv atom: tlv, g and X hold under SOME alias grammar that tiles d; L, B, T, K, N and M hold under EVERY
// grammar that tiles d (vacuous when none does). ns: the lengths (L), counts (N) or byte values (B), sorted.
func p1TLV(d []byte, c *p1TLVCache, kind string, gs []p1TLVG, path []p1TLVStep, keys []p1TLVKey, ns []int, n, j int, tags []string) bool {
	for gi := range gs {
		g := &gs[gi]
		t := c.tree(d, g)
		if !t.tiles {
			continue
		}
		switch kind {
		case "tlv":
			return true
		case "g":
			if p1TLVOkTree(d, t, g, keys) {
				return true
			}
		case "X":
			if !p1TLVAt(d, t, g, path, func(*p1TLVNode) bool { return false }) {
				return true
			}
		case "L":
			if !p1TLVAt(d, t, g, path, func(r *p1TLVNode) bool { return p1TLVHasInt(ns, int(r.ve-r.vb)) }) {
				return false
			}
		case "B":
			if !p1TLVAt(d, t, g, path, func(r *p1TLVNode) bool {
				return int(r.ve-r.vb) <= j || p1TLVHasInt(ns, int(d[int(r.vb)+j]))
			}) {
				return false
			}
		case "T":
			if !p1TLVAt(d, t, g, path, func(r *p1TLVNode) bool { return p1TLVHasStr(tags, p1TLVTag(d, r, g)) }) {
				return false
			}
		default: // K, N, M: every record sequence at path
			for _, grp := range p1TLVSeqs(d, t, g, path) {
				switch kind {
				case "K":
					for i := grp[0]; i < grp[0]+grp[1]; i++ {
						if !p1TLVHasStr(tags, p1TLVTag(d, &t.a[i], g)) {
							return false
						}
					}
				case "N":
					if !p1TLVHasInt(ns, int(grp[1])) {
						return false
					}
				default:
					if int(grp[1]) < n {
						return false
					}
				}
			}
		}
	}
	switch kind {
	case "tlv", "g", "X":
		return false
	}
	return true
}
'''

GO_JS_HELPER = r'''
// p1JSTypes is the order of menu rev 3 js.top types (bit i of the top mask = p1JSTypes[i]).
var p1JSTypes = [...]string{"array", "bool", "null", "number", "object", "string"}

// p1JS is the menu rev 3 JSON-structure atom: tv json on d[s:] (valid UTF-8, one strict RFC 8259 document), then the limits that
// are set (a negative argument / nil = unset): depth = open containers at the deepest point <= depth; every number token <= num
// bytes; top (a bit mask over p1JSTypes): the document is an object and every top-level value type is in the mask; keys: the
// document is an object and every top-level key's raw token bytes (escapes not decoded) are in keys.
func p1JS(d []byte, s int, kind string, k int, depth, num, top int, keys []string) bool {
	return p1JSMode(d, s, kind, k, depth, num, top, keys, true)
}

// p1JSLenient is p1JS with mode "lenient": the json atom's grammar (RFC 8259 plus NaN, Infinity, -Infinity) instead of strict
// tv json; those literals count as number tokens.
func p1JSLenient(d []byte, s int, kind string, k int, depth, num, top int, keys []string) bool {
	return p1JSMode(d, s, kind, k, depth, num, top, keys, false)
}

func p1JSMode(d []byte, s int, kind string, k int, depth, num, top int, keys []string, strict bool) bool {
	if s > len(d) {
		return false
	}
	x, ok := p1TVDecode(d[s:], kind, k)
	if !ok || !utf8.Valid(x) || !p1JSONMode(x, strict) {
		return false
	}
	cur, maxDepth, maxNum := 0, 0, 0
	isObj, expectKey := false, false
	typeOK := func(t string) bool {
		if top < 0 {
			return true
		}
		for i, n := range p1JSTypes {
			if n == t {
				return top&(1<<uint(i)) != 0
			}
		}
		return false
	}
	keyOK := func(key []byte) bool { // keys is sorted (canonical keys_hex order is byte order): binary search, <= 7 compares
		if keys == nil {
			return true
		}
		lo, hi := 0, len(keys)
		for lo < hi {
			m := (lo + hi) / 2
			if keys[m] < string(key) {
				lo = m + 1
			} else {
				hi = m
			}
		}
		return lo < len(keys) && keys[lo] == string(key)
	}
	for i := 0; i < len(x); {
		c := x[i]
		switch {
		case c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == ':':
			i++
		case c == ',':
			if cur == 1 && isObj {
				expectKey = true
			}
			i++
		case c == '{' || c == '[':
			if cur == 0 {
				isObj = c == '{'
				expectKey = isObj
			} else if cur == 1 && isObj {
				t := "array"
				if c == '{' {
					t = "object"
				}
				if !typeOK(t) {
					return false
				}
			}
			cur++
			if cur > maxDepth {
				maxDepth = cur
			}
			i++
		case c == '}' || c == ']':
			cur--
			i++
		case c == '"':
			j := i + 1
			for x[j] != '"' {
				if x[j] == '\\' {
					j += 2
				} else {
					j++
				}
			}
			if cur == 1 && isObj && expectKey {
				if !keyOK(x[i+1 : j]) {
					return false
				}
				expectKey = false
			} else if cur == 1 && isObj && !typeOK("string") {
				return false
			}
			i = j + 1
		default:
			j := i
			for j < len(x) && x[j] != ' ' && x[j] != '\t' && x[j] != '\n' && x[j] != '\r' && x[j] != ',' && x[j] != ':' && x[j] != ']' && x[j] != '}' {
				j++
			}
			tok := string(x[i:j])
			t := "number"
			switch tok {
			case "true", "false":
				t = "bool"
			case "null":
				t = "null"
			default:
				if j-i > maxNum {
					maxNum = j - i
				}
			}
			if cur == 1 && isObj && !typeOK(t) {
				return false
			}
			i = j
		}
	}
	if depth >= 0 && maxDepth > depth {
		return false
	}
	if num >= 0 && maxNum > num {
		return false
	}
	if (top >= 0 || keys != nil) && !isObj {
		return false
	}
	return true
}
'''

GO_HELPERS = r'''
var _ = binary.BigEndian

const p1TVCap = 65536 // zlib / raw deflate output cap (the shared transform menu)

// p1TV is the transform-validator atom: decode d[s:] with the menu transform, then test the validator. A bad encoding, an
// incomplete or trailing-garbage stream, or an output over p1TVCap makes it false.
func p1TV(d []byte, s int, kind string, k int, validator string, o int, want string) bool {
	if s > len(d) {
		return false
	}
	out, ok := p1TVDecode(d[s:], kind, k)
	if !ok {
		return false
	}
	switch validator {
	case "json":
		return utf8.Valid(out) && p1JSONMode(out, true)
	case "printable_balanced":
		return p1PrintableBalanced(out)
	}
	return len(out) >= o+len(want) && string(out[o:o+len(want)]) == want
}

func p1TVDecode(b []byte, kind string, k int) ([]byte, bool) {
	switch kind {
	case "id", "xor", "autokey":
		return p1Decode(b, kind, k), true
	case "base64":
		n := len(b)
		for n > 0 && b[n-1] == '=' {
			n--
		}
		if len(b)-n > 2 || (n < len(b) && len(b)%4 != 0) || n%4 == 1 {
			return nil, false
		}
		for _, c := range b[:n] {
			if !((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '+' || c == '/') {
				return nil, false
			}
		}
		m, err := base64.RawStdEncoding.DecodeString(string(b[:n]))
		if err != nil {
			return nil, false
		}
		return m, true
	}
	r := bytes.NewReader(b) // an io.ByteReader: flate reads exactly the stream's bytes, so trailing bytes stay in r
	var zr io.ReadCloser
	if kind == "zlib" {
		var err error
		if zr, err = zlib.NewReader(r); err != nil {
			return nil, false
		}
	} else {
		zr = flate.NewReader(r)
	}
	out, err := io.ReadAll(io.LimitReader(zr, p1TVCap+1))
	if err != nil || len(out) > p1TVCap || r.Len() != 0 {
		return nil, false
	}
	return out, true // ReadAll ended on io.EOF: the stream reached its end (and, for zlib, its checksum held)
}

// p1PrintableBalanced: non-empty, >= 90% printable ASCII (0x20..0x7e, tab, LF, CR), ()[]{} properly nested and closed, and an
// even number of double quotes (byte-level: brackets inside quotes count too).
func p1PrintableBalanced(x []byte) bool {
	if len(x) == 0 {
		return false
	}
	printable, quotes := 0, 0
	var stack []byte
	for _, b := range x {
		if (b >= 0x20 && b <= 0x7e) || b == 9 || b == 10 || b == 13 {
			printable++
		}
		switch b {
		case '"':
			quotes++
		case '(', '[', '{':
			stack = append(stack, b)
		case ')', ']', '}':
			open := map[byte]byte{')': '(', ']': '[', '}': '{'}[b]
			if len(stack) == 0 || stack[len(stack)-1] != open {
				return false
			}
			stack = stack[:len(stack)-1]
		}
	}
	return 10*printable >= 9*len(x) && quotes%2 == 0 && len(stack) == 0
}

type p1Entry struct {
	payload string
	near    bool
}

// P1Label returns the label of the first rule of the transport that holds (TCP: on the dispatch prefix), or "".
// bounded = true answers only for rules with bounded first bytes whose list holds d[0] (the top-of-Select hook).
func P1Label(transport string, d []byte, bounded bool) string {
	for _, r := range p1Rules {
		if r.Transport != transport {
			continue
		}
		if bounded {
			if r.First == nil || len(d) == 0 || !p1HasByte(r.First, d[0]) {
				continue
			}
		}
		if r.Prefix(d) {
			return r.Label
		}
	}
	return ""
}

// P1Labels are every label with a compiled rule.
func P1Labels() []string {
	var out []string
	seen := map[string]bool{}
	for _, r := range p1Rules {
		if !seen[r.Label] {
			seen[r.Label] = true
			out = append(out, r.Label)
		}
	}
	return out
}

func p1HasByte(list []byte, b byte) bool {
	for _, x := range list {
		if x == b {
			return true
		}
	}
	return false
}

// p1Field reads an unsigned field; ok is false when it lies outside d.
func p1Field(d []byte, fromStart bool, o, w int, bigEndian bool) uint64 {
	v, _ := p1FieldOK(d, fromStart, o, w, bigEndian)
	return v
}

func p1FieldOK(d []byte, fromStart bool, o, w int, bigEndian bool) (uint64, bool) {
	start := o
	if !fromStart {
		start = len(d) - o - w
	}
	if start < 0 || start+w > len(d) {
		return 0, false
	}
	b := d[start : start+w]
	switch {
	case w == 1:
		return uint64(b[0]), true
	case w == 2 && bigEndian:
		return uint64(binary.BigEndian.Uint16(b)), true
	case w == 2:
		return uint64(binary.LittleEndian.Uint16(b)), true
	case bigEndian:
		return uint64(binary.BigEndian.Uint32(b)), true
	default:
		return uint64(binary.LittleEndian.Uint32(b)), true
	}
}

type p1F struct {
	v  uint64
	ok bool
}

func p1Get(d []byte, fromStart bool, o, w int, bigEndian bool) p1F {
	v, ok := p1FieldOK(d, fromStart, o, w, bigEndian)
	return p1F{v, ok}
}

func p1Eq(f p1F, v uint64) bool { return f.ok && f.v == v }

func p1In(f p1F, vs []uint64) bool {
	if !f.ok {
		return false
	}
	for _, v := range vs {
		if f.v == v {
			return true
		}
	}
	return false
}

func p1Mask(f p1F, m, v uint64) bool { return f.ok && f.v&m == v }

func p1Range(f p1F, lo, hi uint64) bool { return f.ok && f.v >= lo && f.v <= hi }

func p1Bytes(d []byte, fromStart bool, o int, want string) bool {
	start := o
	if !fromStart {
		start = len(d) - o - len(want)
	}
	return start >= 0 && start+len(want) <= len(d) && string(d[start:start+len(want)]) == want
}

func p1LenField(d []byte, o, w int, bigEndian bool, c int) bool {
	v, ok := p1FieldOK(d, true, o, w, bigEndian)
	return ok && int64(v) == int64(len(d))-int64(c)
}

func p1Decode(d []byte, kind string, k int) []byte {
	out := make([]byte, len(d))
	key := byte(k)
	for i, b := range d {
		switch kind {
		case "id":
			out[i] = b
		case "xor":
			out[i] = b ^ byte(k)
		default:
			out[i] = b ^ key
			key = b
		}
	}
	return out
}

func p1Text(t []byte) bool {
	if len(t) == 0 {
		return false
	}
	for _, b := range t {
		if !((b >= 0x20 && b <= 0x7e) || b == 9 || b == 10 || b == 13) {
			return false
		}
	}
	return true
}

func p1Lookup(entries []p1Entry, d []byte) bool {
	for _, e := range entries {
		if string(d) == e.payload || (e.near && p1NearK(d, []byte(e.payload), 2)) {
			return true
		}
	}
	return false
}

// p1LookupPrefix is the dispatch check of TCP lookup entries. Each entry is at most the 24-byte lookahead long (the compiler
// cuts it), so the check is the full test: the first len(entry) bytes equal the entry, or are within 2 edits of it for NEAR.
func p1LookupPrefix(entries []p1Entry, d []byte) bool {
	for _, e := range entries {
		if len(d) < len(e.payload) {
			continue
		}
		b := d[:len(e.payload)]
		if string(b) == e.payload || (e.near && p1NearK(b, []byte(e.payload), 2)) {
			return true
		}
	}
	return false
}

// p1NearK reports Levenshtein distance <= k with a band of width 2k+1.
func p1NearK(a, b []byte, k int) bool {
	if k > 4 || len(a)-len(b) > k || len(b)-len(a) > k {
		return false
	}
	big, width := k+1, 2*k+1 // k <= 4 (NEAR 2, or 4 on a dispatch prefix): the band fits fixed arrays, no allocation
	var pa, ca [9]int
	prev, cur := pa[:width], ca[:width]
	for i := 0; i <= len(a); i++ {
		for di := 0; di < width; di++ {
			j := i + di - k
			switch {
			case j < 0 || j > len(b):
				cur[di] = big
			case i == 0:
				cur[di] = p1Min(j, big)
			case j == 0:
				cur[di] = p1Min(i, big)
			default:
				best := prev[di]
				if a[i-1] != b[j-1] {
					best++
				}
				if di+1 < width {
					best = p1Min(best, prev[di+1]+1)
				}
				if di > 0 {
					best = p1Min(best, cur[di-1]+1)
				}
				cur[di] = p1Min(best, big)
			}
		}
		prev, cur = cur, prev
	}
	return prev[len(b)-len(a)+k] <= k
}

// p1Unit is one framed test of a TCP stream: need reports the frame length (-1 while unknown, -2 impossible).
type p1Unit struct {
	need func(b []byte) int
	test func(b []byte) bool
}

func p1NeedLen(b []byte, o, w int, bigEndian bool, c int) int {
	v, ok := p1FieldOK(b, true, o, w, bigEndian)
	if !ok {
		return -1
	}
	n := int(v) + c
	if n < o+w {
		return -2
	}
	return n
}

func p1LookupUnits(entries []p1Entry) []p1Unit {
	var out []p1Unit
	for _, e := range entries {
		e := e
		out = append(out, p1Unit{func(_ []byte) int { return len(e.payload) }, func(b []byte) bool {
			return string(b) == e.payload || (e.near && p1NearK(b, []byte(e.payload), 2))
		}})
	}
	return out
}

// P1Stream decides a compiled TCP rule as the bytes arrive: the first unit whose frame has arrived and holds identifies the
// stream; when every unit's frame has arrived and none holds, the stream is outside the rule.
type P1Stream struct {
	label    string
	units    []p1Unit
	maxBytes int
	buf      []byte
	live     []p1Unit // undecided units: a unit whose frame arrived and failed leaves (tested once; a segment is O(live))
	started  bool
	done     bool
	result   *parsing.Result
}

func (p *P1Stream) Done() bool { return p.done }

func (p *P1Stream) Result() *parsing.Result {
	if !p.done {
		return nil
	}
	return p.result
}

func (p *P1Stream) Feed(data []byte) (int, error) {
	if p.done {
		return 0, nil
	}
	prev, take := len(p.buf), len(data)
	if room := p.maxBytes - prev; take > room {
		take = room
	}
	p.buf = append(p.buf, data[:take]...)
	if !p.started {
		p.live, p.started = append([]p1Unit(nil), p.units...), true
	}
	keep := p.live[:0]
	for _, u := range p.live {
		n := u.need(p.buf)
		switch {
		case n == -2:
			continue
		case n == -1 || n > len(p.buf):
			keep = append(keep, u)
			continue
		case n > 0 && u.test(p.buf[:n]):
			p.done = true
			p.buf = nil
			used := n - prev
			if used < 0 {
				used = 0
			}
			return used, nil
		}
	}
	p.live = keep
	if len(keep) == 0 {
		return take, parsing.Unsupported("stream outside the compiled rule")
	}
	if take < len(data) {
		return take, parsing.Budget("stream exceeds the byte budget before the compiled rule decides")
	}
	return take, nil
}

func p1Min(a, b int) int {
	if a < b {
		return a
	}
	return b
}

// p1JSON: one JSON document (RFC 8259 plus NaN, Infinity, -Infinity), nesting <= 64, only whitespace after it.
func p1JSON(t []byte) bool { return p1JSONMode(t, false) }

// p1JSONMode: one JSON document; strict refuses the NaN / Infinity / -Infinity literals (RFC 8259 only).
func p1JSONMode(t []byte, strict bool) bool {
	end, ok := p1Value(t, p1Skip(t, 0), 0, strict)
	return ok && p1Skip(t, end) == len(t)
}

func p1Skip(t []byte, i int) int {
	for i < len(t) && (t[i] == ' ' || t[i] == '\t' || t[i] == '\n' || t[i] == '\r') {
		i++
	}
	return i
}

func p1Value(t []byte, i, depth int, strict bool) (int, bool) {
	if i >= len(t) {
		return 0, false
	}
	c := t[i]
	if c == '{' || c == '[' {
		if depth+1 > 64 {
			return 0, false
		}
		closer := byte(']')
		if c == '{' {
			closer = '}'
		}
		i = p1Skip(t, i+1)
		if i < len(t) && t[i] == closer {
			return i + 1, true
		}
		for {
			var ok bool
			if c == '{' {
				if i >= len(t) || t[i] != '"' {
					return 0, false
				}
				if i, ok = p1String(t, i); !ok {
					return 0, false
				}
				i = p1Skip(t, i)
				if i >= len(t) || t[i] != ':' {
					return 0, false
				}
				i = p1Skip(t, i+1)
			}
			if i, ok = p1Value(t, i, depth+1, strict); !ok {
				return 0, false
			}
			i = p1Skip(t, i)
			if i >= len(t) {
				return 0, false
			}
			if t[i] == closer {
				return i + 1, true
			}
			if t[i] != ',' {
				return 0, false
			}
			i = p1Skip(t, i+1)
		}
	}
	if c == '"' {
		return p1String(t, i)
	}
	for n, lit := range []string{"true", "false", "null", "NaN", "Infinity", "-Infinity"} {
		if strict && n > 2 {
			break
		}
		if len(t)-i >= len(lit) && string(t[i:i+len(lit)]) == lit {
			return i + len(lit), true
		}
	}
	return p1Number(t, i)
}

func p1Hex(b byte) bool {
	return (b >= '0' && b <= '9') || (b >= 'a' && b <= 'f') || (b >= 'A' && b <= 'F')
}

func p1String(t []byte, i int) (int, bool) {
	i++
	for i < len(t) {
		c := t[i]
		switch {
		case c == '"':
			return i + 1, true
		case c < 0x20:
			return 0, false
		case c == '\\':
			if i+1 >= len(t) {
				return 0, false
			}
			e := t[i+1]
			if e == 'u' {
				if len(t) < i+6 || !p1Hex(t[i+2]) || !p1Hex(t[i+3]) || !p1Hex(t[i+4]) || !p1Hex(t[i+5]) {
					return 0, false
				}
				i += 6
				continue
			}
			switch e {
			case '"', '\\', '/', 'b', 'f', 'n', 'r', 't':
				i += 2
			default:
				return 0, false
			}
		default:
			i++
		}
	}
	return 0, false
}

func p1Digit(t []byte, j int) bool { return j < len(t) && t[j] >= '0' && t[j] <= '9' }

func p1Number(t []byte, i int) (int, bool) {
	j := i
	if j < len(t) && t[j] == '-' {
		j++
	}
	switch {
	case j < len(t) && t[j] == '0':
		j++
	case j < len(t) && t[j] >= '1' && t[j] <= '9':
		for p1Digit(t, j) {
			j++
		}
	default:
		return 0, false
	}
	if j < len(t) && t[j] == '.' {
		j++
		if !p1Digit(t, j) {
			return 0, false
		}
		for p1Digit(t, j) {
			j++
		}
	}
	if j < len(t) && (t[j] == 'e' || t[j] == 'E') {
		j++
		if j < len(t) && (t[j] == '+' || t[j] == '-') {
			j++
		}
		if !p1Digit(t, j) {
			return 0, false
		}
		for p1Digit(t, j) {
			j++
		}
	}
	return j, true
}
'''


# ----------------------------------------------------------------------------------------------------------- applying

def _read(tree, rel):
    with open(os.path.join(tree, rel)) as f:
        return f.read()


def _write(tree, rel, text):
    with open(os.path.join(tree, rel), "w") as f:
        f.write(text)


def _hook(tree, key):
    rel, old, new = HOOKS[key]
    s = _read(tree, rel)
    if s.count(new) == 1:
        return False
    if s.count(old) != 1:
        raise SystemExit("%s: hook anchor occurs %d times; this tree is not the base the compiler targets" % (rel, s.count(old)))
    _write(tree, rel, s.replace(old, new))
    return True


def _catalog(tree, label, transports):
    """Add a minimal entry for label where the content pack or the serve catalog has none. Returns the action taken."""
    actions = []
    pack_rel, cat_rel = PACK, CATALOG
    pack = json.loads(_read(tree, pack_rel))
    if not any(a.get("name") == label for a in pack.get("applications", [])):
        # neutral required values: the pack's own vocabulary for a synthesized signature, lowest risk, no text or ports
        pack["applications"].append({"name": label, "category": "custom", "subcategory": "custom-signature",
                                     "technology": "unknown", "risk": 1,
                                     "description": "", "characteristics": [], "standard_ports": [], "secure_ports": [],
                                     "implicitly_uses": [], "depends_on": [], "container": None, "aliases": []})
        cp = _content_tool(tree)
        if cp is not None:  # the tree's own digest code: the Go loader refuses a pack whose stated digests differ
            comps = dict(pack["release"]["components"])
            comps["application_catalog"] = cp.application_component(pack["applications"])
            pack["release"]["components"] = comps
            pack["release"]["digest"] = cp.release_digest(comps)
        _write(tree, pack_rel, json.dumps(pack, indent=1, sort_keys=True) + "\n")
        actions.append("pack")
    cat_text = _read(tree, cat_rel)
    cat = json.loads(cat_text)
    fams = cat.get("protocols") if isinstance(cat, dict) else None
    if fams is not None and not any(f.get("family") == label for f in fams):
        fams.append({"family": label, "transports": sorted(transports), "scope": "initial_message", "profile": "",
                     "requires_hint": False})
        _write(tree, cat_rel, json.dumps(cat, indent=1) + "\n")
        actions.append("catalog")
    return "minimal entry added (%s)" % "+".join(actions) if actions else "present"


def _content_tool(tree):
    """The tree's tools/content_pack.py (protocol-detector code at the pinned base), or None in a toy tree."""
    import importlib.util
    path = os.path.join(tree, "tools", "content_pack.py")
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("profile1_tree_content_pack", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def apply(tree, profiles, catalog=True):
    """Compile canonical-or-raw profiles into tree. Returns the compile report (deterministic).
    catalog=False is the code-only mode (PI nopack ruling): no content-pack or serve-catalog entry is written, whatever the tree
    holds; the label comes from the rule code alone. The default (True) is unchanged."""
    profs = sorted((canonical(p) for p in profiles), key=lambda p: p["label"])
    if len({p["label"] for p in profs}) != len(profs):
        raise ProfileError("one profile per label")
    report = {"schema": SCHEMA, "compiler_sha256": _self_sha(), "labels": [],
              "empty": [p["label"] for p in profs if is_empty(p)]}
    profs = [p for p in profs if not is_empty(p)]
    if not profs:  # an empty profile (no clause, no lookup entry) is a no-op: the tree is left byte-identical
        report["touched"] = []
        return report
    table = dispatch_table(_read(tree, DISPATCH))
    routed = {}
    for p in profs:
        entry = {"label": p["label"], "profile_sha256": hashlib.sha256(_key(p).encode()).hexdigest(), "entrant": p["entrant"],
                 "clauses": len(p["clauses"]), "lookup": len(p["lookup"]),
                 "atoms": sum(len(c["atoms"]) for c in p["clauses"]) + len(p["lookup"]), "dispatch": {},
                 "cost": cost_bound(p)}
        for i, c in enumerate(p["clauses"]):
            if c["transport"] != "tcp":
                entry["dispatch"][str(i)] = "udp: candidate list"
                continue
            fb = first_bytes(c)
            hit = sorted(b for b in (fb or []) if b in table)
            if fb is None:
                entry["dispatch"][str(i)] = "unknown-path only (first byte unconstrained, no bounded hook)"
            elif hit:
                routed.setdefault(p["label"], {})[i] = hit
                entry["dispatch"][str(i)] = "unknown-path + bounded first bytes %s" % ["0x%02x" % b for b in hit]
            else:
                entry["dispatch"][str(i)] = "unknown-path"
            if c.get("frame") == "payload":  # FRAME-1: report only for payload clauses (others keep their bytes)
                entry["dispatch"][str(i)] += ("; frame payload: decided at the end of the client direction (a trusted FIN / EOF only),"
                                              " on <= %d bytes the allowance did not cut; an open connection decides only"
                                              " when it ends" % PAYLOAD_MAX)
        tl = [e for e in p["lookup"] if e["transport"] == "tcp"]
        if tl:
            hit = sorted({int(e["hex"][:2], 16) for e in tl} & set(table))
            if hit:
                routed.setdefault(p["label"], {})["L"] = hit
            entry["dispatch"]["lookup"] = ("unknown-path" + (" + bounded first bytes %s" % ["0x%02x" % b for b in hit] if hit else "")
                                           + (" (NEAR: a flow whose first byte differs from every entry's reaches only the unknown path)"
                                              if any(e["near"] for e in tl) else ""))
        entry["catalog"] = (_catalog(tree, p["label"], {c["transport"] for c in p["clauses"]} | {e["transport"] for e in p["lookup"]})
                            if catalog else "code-only: not written")
        report["labels"].append(entry)
    end_hooked = _read(tree, HOOKS["end"][0]).count(HOOKS["end"][2]) == 1
    framed, hook = render(profs, routed, end_hooked)
    _write(tree, FRAMED, framed)
    _write(tree, HOOK, hook)
    touched = [FRAMED, HOOK]
    for key in ("udp", "tcp"):
        if _hook(tree, key):
            touched.append(HOOKS[key][0])
    if routed and _hook(tree, "dispatch"):
        touched.append(DISPATCH)
    if _has_payload(profs):
        for rel, lit_, anchor in END_REASONS:
            if _read(tree, rel).count(anchor or '"%s"' % lit_) != 1:
                raise SystemExit("%s: end reason %r (%r) does not occur exactly once; this tree is not the base the compiler "
                                 "targets" % (rel, lit_, anchor or lit_))
    if _has_payload(profs):  # FRAME-1 only; never without one
        for key in ("end", "pfail", "pbudget", "pwait"):
            if _hook(tree, key) and HOOKS[key][0] not in touched:
                touched.append(HOOKS[key][0])
    report["touched"] = touched
    report["framed_sha256"] = hashlib.sha256(framed.encode()).hexdigest()
    report["hook_sha256"] = hashlib.sha256(hook.encode()).hexdigest()
    return report


def _self_sha():
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ------------------------------------------------------------------------------------------------------------ self-test

def _toy_tree(t):
    files = {
        "go/internal/engine/datagram.go": "package engine\n\nfunc x() {\n" + HOOKS["udp"][1] + "}\n",
        "go/internal/engine/inspector.go": "package engine\n\nfunc y() {\n" + HOOKS["tcp"][1] + "\t\t}\n}\n",
        DISPATCH: ("package engine\n\nvar firstByte = func() [256]string {\n\tvar table [256]string\n"
                   "\tfor _, b := range []byte(\"ABC\") {\n\t\ttable[b] = \"text\"\n\t}\n"
                   "\tfor b, family := range map[byte]string{0x16: \"toy-x\", 5: \"toy-y\"} {\n\t\ttable[b] = family\n\t}\n"
                   "\tfor _, b := range []byte{0, 0x81} {\n\t\ttable[b] = \"ambiguous\"\n\t}\n\treturn table\n}()\n\n"
                   + HOOKS["dispatch"][1] + "\treturn \"\"\n}\n"),
        PACK: json.dumps({"applications": [{"name": "known"}]}) + "\n",
        CATALOG: json.dumps({"protocols": [{"family": "known"}]}) + "\n",
    }
    for rel, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(t, rel)), exist_ok=True)
        _write(t, rel, text)
    os.makedirs(os.path.join(t, os.path.dirname(FRAMED)), exist_ok=True)


def self_test():
    import shutil
    import tempfile
    prof = {"schema": SCHEMA, "label": "toy-a", "entrant": "self-test", "clauses": [
        {"transport": "udp", "atoms": [{"a": "len_ge", "n": 4}, {"a": "lenfield", "o": 0, "w": 2, "e": "le", "c": 0},
                                       {"a": "eq", "at": "start", "o": 2, "w": 1, "v": 0}]},
        {"transport": "tcp", "atoms": [{"a": "len_ge", "n": 12}, {"a": "mask", "at": "start", "o": 0, "w": 1, "m": 0xfe, "v": 0x16},
                                       {"a": "lenfield", "o": 8, "w": 4, "e": "be", "c": 12}]}],
        "lookup": [{"transport": "udp", "hex": "deadbeef", "near": 2}]}
    c = canonical(prof)
    assert canonical(c) == c and sha256_profile(prof) == sha256_profile(c)
    # reference semantics
    d = bytearray(10)
    d[0:2] = (10).to_bytes(2, "little")
    assert matches(c, "udp", bytes(d)) and not matches(c, "udp", bytes(d[:9]))
    assert matches(c, "udp", bytes.fromhex("deadbe")) and matches(c, "udp", bytes.fromhex("deadbeefff"))
    assert not matches(c, "udp", bytes.fromhex("de")) and levenshtein_le2(b"abcd", b"abXd") and not levenshtein_le2(b"abcd", b"wxyz")
    t = bytearray(20)
    t[0], t[8:12] = 0x17, (8).to_bytes(4, "big")
    assert matches(c, "tcp", bytes(t))
    for bad in ({"schema": SCHEMA, "label": "Bad Label", "clauses": [{"transport": "udp", "atoms": [{"a": "len_ge", "n": 1}]}]},
                {"schema": SCHEMA, "label": "x", "clauses": [{"transport": "tcp", "atoms": [{"a": "text", "t": "id"}]}]},
                {"schema": SCHEMA, "label": "x", "clauses": [{"transport": "udp", "atoms": [{"a": "mask", "o": 0, "m": 1, "v": 2}]}]},
                {"schema": SCHEMA, "label": "x", "clauses": [{"transport": "udp", "atoms": [{"a": "text", "t": "xor", "k": i}]}
                                                            for i in range(MAX_DECODE_ATOMS + 1)]},
                {"schema": SCHEMA, "label": "x", "lookup": [{"transport": "udp", "hex": "%04x" % i + "00" * 64, "near": 0}
                                                           for i in range(4096)]},
                {"schema": SCHEMA, "label": "x", "clauses": [{"transport": "udp", "atoms": [
                    {"a": "lenfield", "o": 0, "w": 1, "c": LENFIELD_C_MIN - 1}]}]},
                {"schema": SCHEMA, "label": "x", "family_doc": "text", "clauses": [{"transport": "udp", "atoms": [{"a": "len_ge", "n": 1}]}]}):
        try:
            canonical(bad)
            raise AssertionError("accepted %.200r" % (bad,))
        except ProfileError:
            pass
    empty = canonical({"schema": SCHEMA, "label": "x"})
    assert is_empty(empty) and not matches(empty, "udp", b"x") and not matches(empty, "tcp", b"x")
    neg = canonical({"schema": SCHEMA, "label": "x", "clauses": [{"transport": "udp", "atoms": [
        {"a": "lenfield", "o": 0, "w": 1, "c": -2}]}]})
    assert matches(neg, "udp", bytes([5, 1, 2])) and not matches(neg, "udp", bytes([3, 1, 2]))  # field = len + 2
    assert matches({"schema": SCHEMA, "label": "x", "clauses": [{"transport": "udp", "atoms": [{"a": "len_ge", "n": 1}]}]},
                   "udp", b"a")  # raw (non-canonical) input is canonicalised
    assert cost_bound(c)["byte_visits_per_evaluation"] == 32 * 6 + 5 * (4 + 3)
    assert first_bytes(c["clauses"][0] if c["clauses"][0]["transport"] == "tcp" else c["clauses"][1]) == [0x16, 0x17]
    tmp = tempfile.mkdtemp()
    try:
        a, b = os.path.join(tmp, "a"), os.path.join(tmp, "b")
        _toy_tree(a)
        _toy_tree(b)
        ra, rb = apply(a, [prof]), apply(b, [dict(prof)])
        assert ra == rb and _read(a, FRAMED) == _read(b, FRAMED)  # deterministic
        disp = [v for e in ra["labels"] for v in e["dispatch"].values()]
        assert any("bounded first bytes ['0x16']" in v for v in disp), disp  # 0x16 is routed to another family, 0x17 is not
        assert DISPATCH in ra["touched"] and ra["labels"][0]["catalog"].startswith("minimal entry added")
        framed = _read(a, FRAMED)
        assert "toy" not in framed.replace('"toy-a"', "")  # the label is the only family text in Go
        assert '"toy-a"' in framed and gid("toy-a") in framed
        e = os.path.join(tmp, "e")
        _toy_tree(e)
        before = {f: _read(e, f) for f in ("go/internal/engine/datagram.go", "go/internal/engine/inspector.go", DISPATCH, PACK)}
        re_ = apply(e, [{"schema": SCHEMA, "label": "toy-e"}])
        assert re_["touched"] == [] and re_["empty"] == ["toy-e"] and not os.path.exists(os.path.join(e, FRAMED))
        assert before == {f: _read(e, f) for f in before}  # empty profile = no-op, byte-identical tree
        apply(a, [prof])  # re-apply: hooks are not doubled
        assert _read(a, HOOKS["udp"][0]).count("profile1Datagram") == 1
        assert json.loads(_read(a, PACK))["applications"][-1] == {
            "name": "toy-a", "category": "custom", "subcategory": "custom-signature", "technology": "unknown", "risk": 1,
            "description": "", "characteristics": [],
            "standard_ports": [], "secure_ports": [], "implicitly_uses": [], "depends_on": [], "container": None, "aliases": []}
        _write(a, HOOKS["tcp"][0], "package engine\n")
        try:
            apply(a, [prof])
            raise AssertionError("a missing anchor was accepted")
        except SystemExit:
            pass
    finally:
        shutil.rmtree(tmp)
    print("profile/1 compiler self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check")
    c.add_argument("profiles", nargs="+")
    a = sub.add_parser("apply")
    a.add_argument("tree")
    a.add_argument("profiles", nargs="+")
    a.add_argument("--report")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0

    def load(p):
        with open(p) as f:
            return json.load(f)
    try:
        if args.cmd == "check":
            for p in args.profiles:
                print(json.dumps({"path": p, "sha256": sha256_profile(load(p)), "canonical": canonical(load(p))}, sort_keys=True))
            return 0
        if args.cmd == "apply":
            rep = apply(args.tree, [load(p) for p in args.profiles])
            text = json.dumps(rep, indent=1, sort_keys=True) + "\n"
            if args.report:
                with open(args.report, "w") as f:
                    f.write(text)
            sys.stdout.write(text)
            return 0
    except ProfileError as e:
        print("profile/1 error: %s" % e, file=sys.stderr)
        return 2
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
