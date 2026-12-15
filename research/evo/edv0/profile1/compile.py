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
JS_MAX_LEN = JS_MAX_NUMBERS = 65536  # js size bound: decoded document bytes / number-token count (the tv output cap)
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
    "dispatch": (DISPATCH,
                 "func Select(prefix []byte) string {\n",
                 "func Select(prefix []byte) string {\n"
                 "\tif label := profile1Dispatch(prefix); label != \"\" { // profile/1 (dev-only), bounded first bytes\n"
                 "\t\treturn label\n\t}\n"),
}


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
        if "max_len" in a:
            out["max_len"] = _int(a["max_len"], 1, JS_MAX_LEN, "js.max_len")
        if "max_numbers" in a:
            out["max_numbers"] = _int(a["max_numbers"], 1, JS_MAX_NUMBERS, "js.max_numbers")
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
        if not {"depth", "num", "max_len", "max_numbers", "top", "keys_hex"} & set(out):
            raise ProfileError("js needs at least one of depth, num, max_len, max_numbers, top, keys_hex (else use tv json)")
        return out
    raise ProfileError("unknown atom %r" % k)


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
    fixed = len(atoms) - dec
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
    out = {"max_bytes": max_bytes, "decode_atoms": dec, "fixed_atoms": fixed, "lookup_bytes": _lookup_bytes(prof),
           "byte_visits_per_evaluation": one, "udp_byte_visits_per_datagram": 2 * one}
    if shape:  # menu rev 3 only: a profile without js gets the same report bytes as before
        out["js_atoms"] = shape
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
    is_object, top-level value types, raw top-level key tokens, number of number tokens). depth = open containers at the deepest point (scalar = 0);
    a key token is the bytes between its quotes, escapes not decoded."""
    depth = cur = maxnum = nums = 0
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
            nums += 1
        if cur == 1 and is_obj:
            top_types.append(kind)
        i = j
    return depth, maxnum, is_obj, top_types, top_keys, nums


def fit_js(xs):
    """Menu rev 3 fitting rule, shared by every arm: the js limits fitted on decoded positives xs (each a valid JSON document under
    the chosen (T, K, S) and mode: strict tv json, or lenient = the json atom's grammar, whose NaN/Infinity/-Infinity literals are
    number tokens). Use offer_js() to choose (T, K, S) and the mode. depth = max; num = max number-token length (omitted if no number or over JS_MAX_NUM);
    size bound: max_len = max decoded document bytes (omitted over JS_MAX_LEN), max_numbers = max count of number tokens (omitted
    if no number or over JS_MAX_NUMBERS), each never clamped; top and keys_hex
    only when every positive is an object; keys_hex omitted (not truncated) above JS_MAX_KEYS keys or JS_MAX_KEY_BYTES bytes a key.
    Returns the fields {depth, num?, max_len?, max_numbers?, top?, keys_hex?} (merge them with t/k/s into {"a": "js", ...}), or None for no positives."""
    if not xs:
        return None
    shapes = [js_shape(x) for x in xs]
    out = {"depth": max(sh[0] for sh in shapes)}
    if 0 < max(sh[1] for sh in shapes) <= JS_MAX_NUM:  # over the cap: omitted, never clamped (a clamp would refuse a positive)
        out["num"] = max(sh[1] for sh in shapes)
    if max(len(x) for x in xs) <= JS_MAX_LEN:  # size bound (selected after the wf-a stub-holdout FPs); omitted, never clamped
        out["max_len"] = max(len(x) for x in xs)
    if 0 < max(sh[5] for sh in shapes) <= JS_MAX_NUMBERS:
        out["max_numbers"] = max(sh[5] for sh in shapes)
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
    depth, maxnum, is_obj, types, keys, nums = js_shape(x)
    if "max_len" in a and len(x) > a["max_len"]:
        return False
    if "max_numbers" in a and nums > a["max_numbers"]:
        return False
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
    TCP (a stream): each clause and each lookup entry is a unit with a frame. A clause's frame is its lenfield's value + c (its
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
        return '%s(%s, %d, "%s", %d, %d, %d, %d, %d, %d, %s)' % (fn, var, a["s"], a["t"], a["k"], a.get("depth", -1),
                                                                a.get("num", -1), a.get("max_len", -1), a.get("max_numbers", -1),
                                                                top, keys)
    raise ValueError(k)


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


def _clause_frame(c):
    """How a TCP clause frames its message: ("lenfield", o, w, e, c) with the clause's widest lenfield, else ("fixed", n) with
    n = the furthest byte its start atoms read (at least its len_ge). Refuses what a fixed frame cannot evaluate."""
    lf = sorted({(a["o"], a["w"], a["e"], a["c"]) for a in c["atoms"] if a["a"] == "lenfield"}, key=lambda t: (-t[1], t[0], t[2], t[3]))
    if lf:
        return ("lenfield",) + lf[0]
    bad = [a["a"] for a in c["atoms"] if a["a"] in ("len_le",) + DECODE_ATOMS or a.get("at") == "end"]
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


def render(profiles, routed):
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
            L += ["func p1%sC%d(d []byte) bool {" % (g, i), "\treturn " + body, "}", ""]
            if c["transport"] == "udp":
                udp_fns.append("p1%sC%d" % (g, i))
                regs.append("\tp1Rules = append(p1Rules, P1Rule{%s, \"udp\", p1%sC%d, p1%sC%d, nil})" % (lit, g, i, g, i))
            else:
                pre = _prefix_atoms(c)
                pbody = " &&\n\t\t".join(go_atom(a) for a in pre) if pre else "len(d) > 0"
                L += ["func p1%sP%d(d []byte) bool {" % (g, i), "\treturn " + pbody, "}", ""]
                fr = _clause_frame(c)
                if fr[0] == "fixed":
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
    framed = "\n".join(L) + "\n"
    H = ["// Code generated by research/evo/edv0/profile1/compile.py (profile/1, dev-only research build). DO NOT EDIT.", "",
         "package engine", "", "import ("]
    if streams:
        H += ['\t"github.com/leenadav/protocol-detector/go/internal/contracts"',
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
    return framed, "\n".join(H) + "\n"


GO_JS_HELPER = r'''
// p1JSTypes is the order of menu rev 3 js.top types (bit i of the top mask = p1JSTypes[i]).
var p1JSTypes = [...]string{"array", "bool", "null", "number", "object", "string"}

// p1JS is the menu rev 3 JSON-structure atom: tv json on d[s:] (valid UTF-8, one strict RFC 8259 document), then the limits that
// are set (a negative argument / nil = unset): depth = open containers at the deepest point <= depth; every number token <= num
// bytes; maxLen: the decoded document is <= maxLen bytes; maxNumbers: at most maxNumbers number tokens; top (a bit mask over
// p1JSTypes): the document is an object and every top-level value type is in the mask; keys: the document is an object and
// every top-level key's raw token bytes (escapes not decoded) are in keys.
func p1JS(d []byte, s int, kind string, k int, depth, num, maxLen, maxNumbers, top int, keys []string) bool {
	return p1JSMode(d, s, kind, k, depth, num, maxLen, maxNumbers, top, keys, true)
}

// p1JSLenient is p1JS with mode "lenient": the json atom's grammar (RFC 8259 plus NaN, Infinity, -Infinity) instead of strict
// tv json; those literals count as number tokens.
func p1JSLenient(d []byte, s int, kind string, k int, depth, num, maxLen, maxNumbers, top int, keys []string) bool {
	return p1JSMode(d, s, kind, k, depth, num, maxLen, maxNumbers, top, keys, false)
}

func p1JSMode(d []byte, s int, kind string, k int, depth, num, maxLen, maxNumbers, top int, keys []string, strict bool) bool {
	if s > len(d) {
		return false
	}
	x, ok := p1TVDecode(d[s:], kind, k)
	if !ok || !utf8.Valid(x) || !p1JSONMode(x, strict) {
		return false
	}
	if maxLen >= 0 && len(x) > maxLen {
		return false
	}
	cur, maxDepth, maxNum, nums := 0, 0, 0, 0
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
				nums++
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
	if maxNumbers >= 0 && nums > maxNumbers {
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
    framed, hook = render(profs, routed)
    _write(tree, FRAMED, framed)
    _write(tree, HOOK, hook)
    touched = [FRAMED, HOOK]
    for key in ("udp", "tcp"):
        if _hook(tree, key):
            touched.append(HOOKS[key][0])
    if routed and _hook(tree, "dispatch"):
        touched.append(DISPATCH)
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
