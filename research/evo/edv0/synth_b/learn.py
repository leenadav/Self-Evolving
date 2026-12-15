#!/usr/bin/env python3
"""SYNTH-B: a predicate learner that turns one family's labelled dev flows into a detector profile. Dev-only, opt-in.

Independent of the M1 lane's SYNTH-0 by design (a competing attempt). Python 3.9, standard library only, no LLM, no network.

Input: rows {"hex", "transport", "label"}; every other field (source ids, input ids, family_case) is dropped on load, so a
learner never sees a fixture id or a family name except the target label it is asked to learn.

Model (one profile per target label):
  * candidate predicates over a payload `d` of a given transport:
      byte    d[o] in V                 (o < 32 from the start; |V| <= 4)
      bits    d[o] & m == v             (the bits all positives agree on, when the byte itself varies; >= BITS_MIN bits)
      lenfield uint_w(d[o:o+w], endian) == len(d) - c      (w in 1, 2, 4; 0 <= c <= 64)
      minlen  len(d) >= n               (always added: the smallest positive length, and every read is guarded by it)
  * a predicate enters a rule's pool only if it holds on EVERY positive of the rule (Find-S), and a byte-set predicate
    only if its Good-Turing unseen mass (values seen once / positives) is <= GT_MAX and there are >= SET_PER_VALUE positives
    per value: a byte whose values are still turning up new in the dev sample is not a field we can name the values of. A lenfield needs >= 2 distinct positive lengths
    (otherwise it is only a pair of constants).
  * policy "full": the rule is the whole filtered pool, the most specific consistent conjunction (fewest false
    admissions). policy "minimal": a greedy subset of the pool that still rejects every dev negative (most general).
    policy "core": the strong invariants of the pool (length relations, text/grammar, single-valued bytes, the read guard)
    plus a greedy choice of weak ones (byte sets, bit masks) only while a dev negative still passes.
  * sequential covering: if no conjunction over all positives of a transport rejects every negative, positives are split
    on the single-valued byte with the largest consistent cover and the rest are learned again (at most MAX_RULES rules).
  * a positive the learner cannot cover consistently is left out and reported (uncovered), never forced.

The profile is JSON (see `profile()`); `predict()` evaluates it, and emit_go.py turns it into a Go validator.

  python3 learn.py learn TRAFFIC.jsonl LABEL [--policy full|minimal] [--out PROFILE.json]
  python3 learn.py cv TRAFFIC.jsonl LABEL [--folds 5]     stratified k-fold on the dev file, report-only
  python3 learn.py --self-test
"""
import argparse
import hashlib
import json
import os
import sys

MAX_OFFSET = 32
MAX_SET = 4
GT_MAX = 0.05
SET_PER_VALUE = 5
BITS_MIN = 4
MAX_LEN_C = 64
MAX_RULES = 3
TOL_FRAC = 0.15
TOL_MIN = 2
VERSION = "synth-b/1"


# The ONLY traffic a builder may read (PI ruling 14 Dec 17:04Z; Day 4 rev 3+): dev set 1. Any other path, or this path with
# other bytes, is refused before a row is parsed.
ALLOWED_TRAFFIC = {"/mnt/project-files/edv0/dev_traffic/traffic_dev.jsonl":
                   "a2e4836492fda525a33bb181e9f7a0b304e1cae35ae52d41b8d483821e45351f"}


class TrafficRefused(SystemExit):
    pass


def allowed(path):
    """Return the file's bytes if path is an allow-listed traffic file with its pinned sha256; raise TrafficRefused otherwise."""
    real = os.path.realpath(path)
    want = {os.path.realpath(k): v for k, v in ALLOWED_TRAFFIC.items()}.get(real)
    if want is None:
        raise TrafficRefused("traffic %r refused: builders read dev set 1 only (%s)" % (path, ", ".join(ALLOWED_TRAFFIC)))
    with open(real, "rb") as f:
        blob = f.read()
    if hashlib.sha256(blob).hexdigest() != want:
        raise TrafficRefused("traffic %r refused: sha256 differs from the pinned dev set 1 file" % path)
    return blob


def load(path):
    rows = []
    for line in allowed(path).decode().splitlines():
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        rows.append({"data": bytes.fromhex(r["hex"]), "transport": r["transport"], "label": r["label"]})
    return rows


TEXT = frozenset(list(range(32, 127)) + [9, 10, 13])
# SUPPLIED knowledge, declared in every profile: a small generic library of byte transforms under which a payload may be
# text (identity; XOR with one constant; XOR autokey, where each plaintext byte is XORed with the previous ciphertext byte
# and the first with a seed). It names no protocol; the learner picks the transform and key from the positives.
ALL_TRANSFORMS = [("id", 0)] + [("xor", k) for k in range(1, 256)] + [("autokey", k) for k in range(256)]
TRANSFORM_SETS = {"all": ALL_TRANSFORMS, "no-autokey": [t for t in ALL_TRANSFORMS if t[0] != "autokey"], "id": [("id", 0)],
                  "none": []}
# Named settings (red-team B1/B2), recorded in every profile. tolerance "0" is the gate-bound setting: no dev negative may pass.
# library "menu" (default, the freeze setting): transform atoms come only from the SHARED menu (struct0-transform-menu/2,
# sha256 a2fe8e2a...) as profile/1 tv atoms, with the shared compiler's semantics, so every arm and entrant has the same menu
# (CF ruling 14 Dec 17:03Z). library "own": SYNTH-B's earlier private text/json predicates, kept only to reproduce old numbers.
SETTINGS = {"tolerance": "default", "transforms": "all", "min_branch": 3, "library": "menu", "split": "byte", "js": "off"}
TRANSFORMS = ALL_TRANSFORMS
MENU_SHA256 = "a2fe8e2a3e7d1ab439b7b889f99496484d5f5cdcb23a2b1302d947a8432605cf"
SUPPLIED_MENU = "transform atoms: designer-knowledge menu, not discovered (struct0-transform-menu/2 %s)" % MENU_SHA256[:8]
MENU_VALIDATORS = ("json", "printable_balanced", "const_run")
SUPPLIED_JS = "js atom: JSON-specific designer knowledge (menu rev 3), selected on one dev family; keys_hex = vocabulary learned from the dev split"
_P1 = None


def _p1():
    """The shared profile/1 compiler module (research/evo/edv0/profile1/compile.py): tv semantics live there only."""
    global _P1
    if _P1 is None:
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profile1", "compile.py")
        spec = importlib.util.spec_from_file_location("profile1_compile", path)
        _P1 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_P1)
    return _P1


def menu_transforms():
    """The menu's transform settings in its fixed order (T, then parameter ascending), filtered by --transforms."""
    allowed = {t for t, _ in TRANSFORMS} | ({"base64", "zlib", "deflate"} if SETTINGS["transforms"] in ("all", "no-autokey") else set())
    out = [("id", 0)] + [("xor", k) for k in range(256)] + [("autokey", k) for k in range(256)]
    out += [("base64", 0), ("zlib", 0), ("deflate", 0)]
    return [t for t in out if t[0] in allowed]


def configure(tolerance="default", transforms="all", min_branch=3, library="menu", split="byte", js="off"):
    global TRANSFORMS
    if (tolerance not in ("default", "0") or transforms not in TRANSFORM_SETS or min_branch < 2 or library not in ("menu", "own")
            or split not in ("byte", "byte+menu") or js not in ("off", "on")):
        raise ValueError("tolerance default|0, transforms %s, min_branch >= 2, library menu|own, split byte|byte+menu, js off|on"
                         % "|".join(TRANSFORM_SETS))
    SETTINGS.update(tolerance=tolerance, transforms=transforms, min_branch=min_branch, library=library, split=split, js=js)
    TRANSFORMS = TRANSFORM_SETS[transforms]
SUPPLIED_TEXT = "text transforms: identity, xor-const, xor-autokey (generic obfuscation library)"
SUPPLIED_JSON = "grammar: one JSON document, RFC 8259 plus NaN/Infinity literals (generic grammar library)"


JSON_MAX_DEPTH = 64
_WS = b" \t\n\r"
_LITERALS = (b"true", b"false", b"null", b"NaN", b"Infinity", b"-Infinity")


def is_json(text):
    """Exactly one JSON document: RFC 8259 plus the NaN/Infinity/-Infinity literals, nesting <= JSON_MAX_DEPTH, no
    trailing data except whitespace. Our own grammar (emit_go.py ports it line for line), not any library's."""
    try:
        end = _value(text, _skip(text, 0), 0)
    except (IndexError, ValueError):
        return False
    return _skip(text, end) == len(text)


def _skip(t, i):
    while i < len(t) and t[i] in _WS:
        i += 1
    return i


def _value(t, i, depth):
    c = t[i]
    if c == 0x7B or c == 0x5B:  # { [
        if depth + 1 > JSON_MAX_DEPTH:
            raise ValueError("depth")
        close, i = (0x7D if c == 0x7B else 0x5D), _skip(t, i + 1)
        if t[i] == close:
            return i + 1
        while True:
            if c == 0x7B:
                if t[i] != 0x22:
                    raise ValueError("key")
                i = _skip(t, _string(t, i))
                if t[i] != 0x3A:
                    raise ValueError(":")
                i = _skip(t, i + 1)
            i = _skip(t, _value(t, i, depth + 1))
            if t[i] == close:
                return i + 1
            if t[i] != 0x2C:
                raise ValueError(",")
            i = _skip(t, i + 1)
    if c == 0x22:
        return _string(t, i)
    for lit in _LITERALS:
        if t.startswith(lit, i):
            return i + len(lit)
    return _number(t, i)


def _string(t, i):
    i += 1
    while True:
        c = t[i]
        if c == 0x22:
            return i + 1
        if c < 0x20:
            raise ValueError("control")
        if c == 0x5C:
            e = t[i + 1]
            if e == 0x75:  # \uXXXX
                if len(t) < i + 6 or any(x not in b"0123456789abcdefABCDEF" for x in t[i + 2:i + 6]):
                    raise ValueError("u")
                i += 6
                continue
            if e not in b'"\\/bfnrt':
                raise ValueError("escape")
            i += 2
            continue
        i += 1


def _number(t, i):
    j = i + 1 if t[i] == 0x2D else i
    if t[j] == 0x30:
        j += 1
    elif 0x31 <= t[j] <= 0x39:
        while j < len(t) and 0x30 <= t[j] <= 0x39:
            j += 1
    else:
        raise ValueError("number")
    if j < len(t) and t[j] == 0x2E:
        j += 1
        if not (j < len(t) and 0x30 <= t[j] <= 0x39):
            raise ValueError("fraction")
        while j < len(t) and 0x30 <= t[j] <= 0x39:
            j += 1
    if j < len(t) and t[j] in b"eE":
        j += 1
        if j < len(t) and t[j] in b"+-":
            j += 1
        if not (j < len(t) and 0x30 <= t[j] <= 0x39):
            raise ValueError("exponent")
        while j < len(t) and 0x30 <= t[j] <= 0x39:
            j += 1
    return j


def decode(t, d):
    kind, k = t
    if kind == "id":
        return d
    if kind == "xor":
        return bytes(b ^ k for b in d)
    out, key = bytearray(), k
    for b in d:
        out.append(b ^ key)
        key = b
    return bytes(out)


def _uint(d, o, w, e):
    return int.from_bytes(d[o:o + w], "big" if e == "be" else "little")


def holds(p, d):
    k = p["k"]
    if k == "minlen":
        return len(d) >= p["n"]
    if k == "byte":
        return p["o"] < len(d) and d[p["o"]] in p["v"]
    if k == "bits":
        return p["o"] < len(d) and d[p["o"]] & p["m"] == p["v"]
    if k == "text":
        return bool(d) and all(b in TEXT for b in decode(p["t"], d))
    if k == "json":
        return is_json(decode(p["t"], d))
    if k == "lenfield":
        if p["o"] + p["w"] > len(d):
            return False
        return _uint(d, p["o"], p["w"], p["e"]) == len(d) - p["c"]
    if k == "tv":
        return _p1().atom_holds(_tv_atom(p), d)
    if k == "js":
        return _p1().js_holds(_js_atom(p), d)
    raise ValueError("unknown predicate kind %r" % k)


def _tv_atom(p):
    a = {"a": "tv", "t": p["t"], "k": p["p"], "s": p["s"], "v": p["v"]}
    if p["v"] == "const_run":
        a.update(hex=p["hex"], o=0)
    return a


def _js_atom(p):
    a = {"a": "js", "t": p["t"], "k": p["p"], "s": p["s"]}
    if p.get("mode") == "lenient":
        a["mode"] = "lenient"
    a.update({f: p[f] for f in ("depth", "num", "top", "keys_hex") if f in p})
    return a


def js_atom(pos, tv):
    """Menu rev 3 (--js on): ONE js atom under the tv json setting tv, its limits fitted on the decoded positives by the shared
    rule compile.fit_js (params from positives only). It is a weak predicate, so select() adds it only while tv json and the
    strong invariants still admit a negative (the use rule agreed with Baselines)."""
    P = _p1()
    decs = [P.tv_decode(tv["t"], tv["p"], bytes(r["data"][tv["s"]:])) for r in pos]
    fit = P.fit_js(decs)
    if not fit:
        return None
    return dict({"k": "js", "t": tv["t"], "p": tv["p"], "s": tv["s"]}, **fit)


def lenient_js_atom(pos, starts):
    """Menu rev 3 lenient mode: offered only when NO menu setting makes strict tv json hold on every positive. The first setting in
    the menu's order (T, parameter, start) on which every positive decodes to valid UTF-8 and the json atom's grammar (NaN and
    Infinity literals allowed) gives one lenient js atom, its limits fitted by compile.fit_js."""
    P = _p1()
    for t, k in menu_transforms():
        for s0 in starts:
            decs = []
            for r in pos:
                x = None if s0 > len(r["data"]) else P.tv_decode(t, k, bytes(r["data"][s0:]))
                try:
                    if x is None or x.decode("utf-8") is None or not P.is_json(x):
                        break
                except UnicodeDecodeError:
                    break
                decs.append(x)
            if len(decs) == len(pos):
                fit = P.fit_js(decs)
                return dict({"k": "js", "t": t, "p": k if t in ("xor", "autokey") else 0, "s": s0, "mode": "lenient"}, **fit)
    return None


def menu_atoms(pos, starts):
    """Menu transform atoms that hold on EVERY positive (params from positives only): for each validator, the first kept
    setting in the menu's order (T, parameter, start). const_run's run = the longest common prefix of the decoded positives
    (2..32 bytes), the menu's const-run step on decoded bytes."""
    P = _p1()
    out = {}
    for t, k in menu_transforms():
        for s0 in starts:
            if len(out) == len(MENU_VALIDATORS):
                return [out[v] for v in MENU_VALIDATORS]
            decs = []
            for r in pos:
                x = None if s0 > len(r["data"]) else P.tv_decode(t, k, bytes(r["data"][s0:]))
                if x is None:
                    break
                decs.append(x)
            if len(decs) < len(pos):
                continue
            base = {"k": "tv", "t": t, "p": k if t in ("xor", "autokey") else 0, "s": s0}
            if "json" not in out and all(P.atom_holds({"a": "tv", "t": "id", "k": 0, "s": 0, "v": "json"}, x) for x in decs):
                out["json"] = dict(base, v="json")
            if "printable_balanced" not in out and all(P.printable_balanced(x) for x in decs):
                out["printable_balanced"] = dict(base, v="printable_balanced")
            if "const_run" not in out and t not in ("xor", "autokey"):  # menu rev 2: const_run not_with xor1/autokey
                run = decs[0][:32]
                for x in decs[1:]:
                    n = 0
                    while n < len(run) and n < len(x) and run[n] == x[n]:
                        n += 1
                    run = run[:n]
                if len(run) >= 2:
                    out["const_run"] = dict(base, v="const_run", hex=run.hex())
    return [out[v] for v in MENU_VALIDATORS if v in out]


def rule_holds(rule, row):
    return row["transport"] == rule["transport"] and all(holds(p, row["data"]) for p in rule["preds"])


def predict(prof, row):
    return any(rule_holds(r, row) for r in prof["rules"])


def _dedupe(rows):
    seen, out = set(), []
    for r in rows:
        key = (r["transport"], r["data"])
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def find_s(pos):
    """Every candidate predicate that holds on all positives (they share one transport), after the support filters."""
    n = len(pos)
    minlen = min(len(r["data"]) for r in pos)
    pool = [{"k": "minlen", "n": minlen}]
    for o in range(min(MAX_OFFSET, minlen)):
        counts = {}
        for r in pos:
            counts[r["data"][o]] = counts.get(r["data"][o], 0) + 1
        if len(counts) > 1 and n >= 2:  # the bits every positive agrees on (Find-S at bit level)
            first, diff = pos[0]["data"][o], 0
            for r in pos:
                diff |= r["data"][o] ^ first
            m = 0xFF & ~diff
            if bin(m).count("1") >= BITS_MIN:
                pool.append({"k": "bits", "o": o, "m": m, "v": first & m})
        if len(counts) > MAX_SET:
            continue
        singletons = sum(1 for c in counts.values() if c == 1)
        if n < 2 or singletons / n > GT_MAX or (len(counts) > 1 and n < SET_PER_VALUE * len(counts)):
            continue
        pool.append({"k": "byte", "o": o, "v": sorted(counts)})
    if SETTINGS["library"] == "own":
        texts = [t for t in TRANSFORMS if all(r["data"] and all(b in TEXT for b in decode(t, r["data"])) for r in pos)]
        js = [t for t in texts if all(is_json(decode(t, r["data"])) for r in pos)]
        if js:  # library order: identity first, then xor keys, then autokey seeds
            pool += [{"k": "text", "t": list(js[0])}, {"k": "json", "t": list(js[0])}]
        elif texts:
            pool.append({"k": "text", "t": list(texts[0])})
    lenfields = []
    if len({len(r["data"]) for r in pos}) >= 2:
        for w in (1, 2, 4):
            for e in (("be",) if w == 1 else ("be", "le")):
                for o in range(0, min(MAX_OFFSET, minlen - w + 1)):
                    cs = {len(r["data"]) - _uint(r["data"], o, w, e) for r in pos}
                    if len(cs) == 1:
                        c = cs.pop()
                        if 0 <= c <= MAX_LEN_C:
                            lenfields.append({"k": "lenfield", "o": o, "w": w, "e": e, "c": c})
    pool += lenfields
    if SETTINGS["library"] == "menu" and SETTINGS["transforms"] != "none":
        # starts: 0 and the end of each start-anchored length field (the menu's starts)
        starts = sorted({0} | {p["o"] + p["w"] for p in lenfields if p["o"] + p["w"] <= 63})
        menu = menu_atoms(pos, starts)
        pool += menu
        if SETTINGS["js"] == "on":
            for tv in (m for m in menu if m["v"] == "json"):
                j = js_atom(pos, tv)
                if j is not None:
                    pool.append(j)
            if not any(m["v"] == "json" for m in menu):  # strict fails on some positive: try the lenient grammar
                j = lenient_js_atom(pos, starts)
                if j is not None:
                    pool.append(j)
    out, seen = [], set()
    for p in pool:
        key = json.dumps(p, sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def _priority(p):
    # structural first: a length relation, then a single-valued byte near the start, then a byte set; minlen last
    if p["k"] == "lenfield":
        return (0, p["o"])
    if p["k"] in ("text", "json", "tv", "js"):
        return (0, -1)
    if p["k"] == "byte":
        return (1 if len(p["v"]) == 1 else 2, p["o"])
    if p["k"] == "bits":
        return (2, p["o"])
    return (3, 0)


def _strong(p):
    """Strong invariants: a length relation, a text/grammar property, a single-valued byte, the read guard."""
    return p["k"] in ("lenfield", "text", "json", "tv", "minlen") or (p["k"] == "byte" and len(p["v"]) == 1)


def _rejects(p, negs):
    return {i for i, r in enumerate(negs) if not holds(p, r["data"])}


def select(pool, negs, policy, npos):
    """Return (predicates, tolerated negatives) of a rule, or None when the pool cannot separate.

    A negative that every pool predicate accepts is tolerated only if it carries a verdict label ("!malformed",
    "!incomplete", ...: the detector's deeper validation, which a header rule cannot express) and the tolerated count is at
    most max(TOL_MIN, TOL_FRAC x positives); it is then a counted dev false admission, never hidden. Another family's flow is
    never tolerated."""
    alive = set(range(len(negs)))
    for p in pool:
        alive -= _rejects(p, negs)
    cap = 0 if SETTINGS["tolerance"] == "0" else max(TOL_MIN, TOL_FRAC * npos)
    if any(not negs[i]["label"].startswith("!") for i in alive) or len(alive) > cap:
        return None
    tolerated = sorted(alive)
    if policy == "full":
        return list(pool), tolerated
    chosen, todo = [], set(range(len(negs))) - alive
    if policy == "core":  # start from the strong invariants, then add weak ones only while a negative still passes
        chosen = [p for p in pool if _strong(p)]
        for p in chosen:
            todo -= _rejects(p, negs)
    rej = [(_rejects(p, negs), p) for p in pool]
    while todo:
        best = max(rej, key=lambda t: (len(t[0] & todo), [-x for x in _priority(t[1])]))
        chosen.append(best[1])
        todo -= best[0]
    minlen = [p for p in pool if p["k"] == "minlen"]
    if minlen and minlen[0] not in chosen:
        chosen.append(minlen[0])  # keep the read guard explicit in every rule
    return sorted(chosen, key=_priority), tolerated


def learn_rules(pos, negs, policy):
    """Sequential covering over one transport. Returns (rules, uncovered positives)."""
    rules, todo, npos = [], list(pos), len(pos)
    while todo and len(rules) < MAX_RULES:
        got = select(find_s(todo), negs, policy, npos) if len(todo) >= SETTINGS["min_branch"] else None
        if got is not None:
            rules.append(got)
            todo = []
            break
        best = None  # split on the single-valued byte whose positive subset has the largest consistent cover
        for o in range(min(MAX_OFFSET, min(len(r["data"]) for r in todo))):
            for v in sorted({r["data"][o] for r in todo}):
                sub = [r for r in todo if r["data"][o] == v]
                if len(sub) < SETTINGS["min_branch"] or len(sub) == len(todo) or (best and len(sub) <= len(best[1])):
                    continue
                pr = select(find_s(sub), negs, policy, npos)
                if pr is not None:
                    best = (pr, sub)
        if SETTINGS["split"] == "byte+menu" and SETTINGS["library"] == "menu":
            for sub in menu_split_subsets(todo):  # entrant v2: only a strictly larger consistent subset replaces a byte split
                if best and len(sub) <= len(best[1]):
                    continue
                pr = select(find_s(sub), negs, policy, npos)
                if pr is not None:
                    best = (pr, sub)
        if best is None:
            break
        rules.append(best[0])
        ids = {id(r) for r in best[1]}
        todo = [r for r in todo if id(r) not in ids]
    return rules, todo


def menu_split_subsets(todo):
    """Entrant v2 "menu-atom split": positive subsets on which ONE shared-menu setting (T, parameter, s = 0, validator json or
    printable_balanced) holds, kept only when it holds on MORE THAN HALF of the current positives (a validator that holds by
    coincidence on a few binary positives must not split them), largest first. Why: one positive the strict validator refuses
    (e.g. a NaN literal) removes the tv atom from Find-S on the whole set; splitting on the atom keeps it for the rest."""
    P = _p1()
    seen, out = set(), []
    for t, k in menu_transforms():
        for v in ("json", "printable_balanced"):
            a = {"a": "tv", "t": t, "k": k, "s": 0, "v": v}
            idx = tuple(i for i, r in enumerate(todo) if P.atom_holds(a, bytes(r["data"])))
            if 2 * len(idx) > len(todo) and SETTINGS["min_branch"] <= len(idx) < len(todo) and idx not in seen:
                seen.add(idx)
                out.append([todo[i] for i in idx])
    return sorted(out, key=len, reverse=True)


def profile(rows, label, policy="core"):
    pos = _dedupe([r for r in rows if r["label"] == label])
    if not pos:
        raise SystemExit("no dev rows carry label %r" % label)
    out, uncovered, tolerated = [], 0, set()
    for t in sorted({r["transport"] for r in pos}):
        tp = [r for r in pos if r["transport"] == t]
        negs = _dedupe([r for r in rows if r["label"] != label and r["transport"] == t])
        rules, left = learn_rules(tp, negs, policy)
        uncovered += len(left)
        for preds, tol in rules:
            out.append({"transport": t, "preds": preds})
            tolerated.update(negs[i]["data"].hex() + negs[i]["transport"] for i in tol)
    settings = {k: v for k, v in SETTINGS.items() if k != "js" or v != "off"}  # --js off: output byte-identical to v1/v2
    return {"version": VERSION, "label": label, "policy": policy, "settings": settings, "rules": out,
            "supplied": sorted({SUPPLIED_TEXT if p["k"] == "text" else SUPPLIED_JSON if p["k"] == "json" else
                                SUPPLIED_JS if p["k"] == "js" else SUPPLIED_MENU
                                for r in out for p in r["preds"] if p["k"] in ("text", "json", "tv", "js")}),
            "train": {"positives": len(pos), "uncovered": uncovered, "tolerated_negatives": len(tolerated), "rows": len(rows),
                      "rows_sha256": _rows_sha(rows)},
            "provenance": "acquired"}


def _rows_sha(rows):
    h = hashlib.sha256()
    for r in rows:
        h.update(("%s|%s|%s\n" % (r["transport"], r["label"], r["data"].hex())).encode())
    return h.hexdigest()


def _gkey(r):
    return hashlib.sha256((r["transport"] + r["data"].hex()).encode()).hexdigest()


def _score(pairs):
    tp = sum(1 for h, t in pairs if h and t)
    fp = sum(1 for h, t in pairs if h and not t)
    fn = sum(1 for h, t in pairs if t and not h)
    tn = len(pairs) - tp - fp - fn
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None}


def kfold(rows, label, folds=5, policy="core"):
    """Payload-grouped, stratified, deterministic k-fold on the dev rows, report-only.

    Every copy of one (transport, payload) lands in the same fold, so a byte copy can never sit on both sides. Folds are
    assigned by sha256 order within the positive groups and within the negative groups, so the result does not depend on
    row order or on any id. Beside the learner: MEMORISE (label F iff the exact payload was labelled F in training)."""
    groups = {}
    for r in rows:
        groups.setdefault(_gkey(r), []).append(r)
    pos_keys = sorted(k for k, g in groups.items() if any(r["label"] == label for r in g))
    neg_keys = sorted(k for k in groups if k not in set(pos_keys))
    fold_of = {k: i % folds for i, k in enumerate(pos_keys)}
    fold_of.update({k: i % folds for i, k in enumerate(neg_keys)})
    learner, memo = [], []
    for k in range(folds):
        train = [r for key, g in groups.items() if fold_of[key] != k for r in g]
        test = [r for key, g in groups.items() if fold_of[key] == k for r in g]
        if not test or not any(r["label"] == label for r in train):
            continue
        prof = profile(train, label, policy)
        seen = {_gkey(r) for r in train if r["label"] == label}
        for r in test:
            truth = r["label"] == label
            learner.append((predict(prof, r), truth))
            memo.append((_gkey(r) in seen, truth))
    out = {"label": label, "policy": policy, "folds": folds, "grouped_by": "transport+payload"}
    out.update(_score(learner))
    out["memorise"] = _score(memo)
    return out


def permuted(rows, label, folds=5, policy="core", seed=1):
    """Control: the same k-fold after a seeded shuffle of the labels over rows; a learner that finds structure here is
    finding noise."""
    import random
    labels = [r["label"] for r in rows]
    random.Random(seed).shuffle(labels)
    return kfold([dict(r, label=lab) for r, lab in zip(rows, labels)], label, folds, policy)


def permuted_b(rows, label, b=19, folds=5, policy="core"):
    """B independent shuffles (seeds 1..B), the whole pipeline refit each time (Astra Q3, Day 4 rev 5 section 4a). Reports
    per-shuffle TP/FP and how many shuffles reach P >= 0.99 and R >= 0.80 (any such shuffle is a red flag)."""
    runs = [permuted(rows, label, folds, policy, seed) for seed in range(1, b + 1)]
    hit = [r for r in runs if (r["precision"] or 0) >= 0.99 and (r["recall"] or 0) >= 0.80]
    return {"B": b, "seeds": "1..%d" % b, "tp": [r["tp"] for r in runs], "fp": [r["fp"] for r in runs],
            "shuffles_any_tp": sum(1 for r in runs if r["tp"]), "shuffles_meeting_bars": len(hit)}


def to_profile1(prof):
    """The same rules in profile/1 (research/evo/edv0/profile1/PROFILE1.md), the shared compiler's input."""
    clauses = []
    for r in prof["rules"]:
        atoms = []
        for q in r["preds"]:
            k = q["k"]
            if k == "minlen":
                atoms.append({"a": "len_ge", "n": q["n"]})
            elif k == "byte" and len(q["v"]) == 1:
                atoms.append({"a": "eq", "at": "start", "o": q["o"], "w": 1, "v": q["v"][0]})
            elif k == "byte":
                atoms.append({"a": "in", "at": "start", "o": q["o"], "w": 1, "vs": list(q["v"])})
            elif k == "bits":
                atoms.append({"a": "mask", "at": "start", "o": q["o"], "w": 1, "m": q["m"], "v": q["v"]})
            elif k == "lenfield":
                atoms.append({"a": "lenfield", "o": q["o"], "w": q["w"], "e": q["e"], "c": q["c"]})
            elif k == "tv":
                atoms.append(_tv_atom(q))
            elif k == "js":
                atoms.append(_js_atom(q))
            else:
                atoms.append({"a": k, "t": q["t"][0], "k": q["t"][1]})
        clauses.append({"transport": r["transport"], "atoms": atoms})
    return {"schema": "profile/1", "label": prof["label"], "entrant": "synth-b/%s/%s" % (prof["policy"], prof["version"]),
            "clauses": clauses}


def _synthetic():
    """A planted family: [len u16 LE][0x00][0x14|0x34][4 random] + body, over UDP; decoys share the length layout."""
    import random
    rnd = random.Random(7)
    rows = []
    for i in range(30):
        body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(4, 40)))
        d = bytearray(8) + body
        d[0:2] = len(d).to_bytes(2, "little")
        d[2] = 0
        d[3] = (0x14, 0x34)[i % 2]
        d[4:8] = bytes(rnd.randrange(256) for _ in range(4))
        rows.append({"data": bytes(d), "transport": "udp", "label": "fam"})
    for i in range(60):
        body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(8, 48)))
        d = bytearray(body)
        if i % 3 == 0:  # same length field, wrong type byte
            d[0:2] = len(d).to_bytes(2, "little")
            d[2], d[3] = 0, 0x99
        rows.append({"data": bytes(d), "transport": "udp", "label": "other"})
        rows.append({"data": bytes(d[:20]), "transport": "tcp", "label": "other"})
    return rows


def self_test():
    rows = _synthetic()
    full = profile(rows, "fam", "full")
    assert len(full["rules"]) == 1 and full["train"]["uncovered"] == 0, full
    kinds = {(p["k"], p.get("o")) for p in full["rules"][0]["preds"]}
    assert ("lenfield", 0) in kinds and ("byte", 3) in kinds and ("byte", 2) in kinds, kinds
    assert all(predict(full, r) == (r["label"] == "fam") for r in rows)
    mini = profile(rows, "fam", "minimal")
    assert len(mini["rules"][0]["preds"]) <= len(full["rules"][0]["preds"])
    assert all(predict(mini, r) == (r["label"] == "fam") for r in rows)
    # a byte with fresh values in the sample (Good-Turing mass > GT_MAX) never becomes a set predicate
    assert not any(p["k"] == "byte" and p["o"] in (4, 5, 6, 7) for p in full["rules"][0]["preds"])
    # two variants that no single conjunction separates -> two rules via the split
    two = [dict(r) for r in rows]
    for i in range(12):
        two.append({"data": b"\xab" + bytes([i, i, i]) + b"\x07" * 4, "transport": "udp", "label": "fam"})
    p2 = profile(two, "fam", "full")
    assert len(p2["rules"]) == 2 and p2["train"]["uncovered"] == 0, p2["rules"]
    assert all(predict(p2, r) == (r["label"] == "fam") for r in two)
    cv = kfold(rows, "fam")
    assert cv["fp"] == 0 and cv["recall"] == 1.0, cv
    assert cv["memorise"]["tp"] == 0, cv  # no byte copies cross folds
    import random
    shuffled = list(rows)
    random.Random(3).shuffle(shuffled)
    assert kfold(shuffled, "fam") == cv  # invariant under row order
    assert profile(shuffled, "fam", "full")["rules"] == full["rules"]
    assert profile(shuffled, "fam")["rules"] == profile(rows, "fam")["rules"]
    perm = permuted(rows, "fam")
    assert perm["tp"] <= 2, perm
    assert permuted_b(rows, "fam", b=3)["shuffles_meeting_bars"] == 0
    try:
        configure(tolerance="0")
        strict = profile(rows, "fam")
        assert strict["settings"]["tolerance"] == "0" and strict["train"]["tolerated_negatives"] == 0
        configure(transforms="none")
        assert not any(p["k"] in ("text", "json", "tv") for r in profile(rows, "fam")["rules"] for p in r["preds"])
    finally:
        configure()
    p1 = to_profile1(full)
    assert p1["schema"] == "profile/1" and len(p1["clauses"]) == len(full["rules"])
    # source ids never reach the learner; only the allow-listed file (path AND sha256) is ever read
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "t.jsonl")
        with open(path, "w") as f:
            f.write(json.dumps({"hex": "00", "transport": "udp", "label": "x", "source": "id=secret"}) + "\n")
        try:
            load(path)
            raise AssertionError("a traffic file outside the allowlist was read")
        except TrafficRefused:
            pass
        with open(path, "rb") as f:
            pin = {path: hashlib.sha256(f.read()).hexdigest()}
        saved = dict(ALLOWED_TRAFFIC)
        try:
            ALLOWED_TRAFFIC.clear()
            ALLOWED_TRAFFIC.update(pin)
            assert set(load(path)[0]) == {"data", "transport", "label"}
            with open(path, "a") as f:
                f.write("\n ")
            try:
                load(path)
                raise AssertionError("an allow-listed path with other bytes was read")
            except TrafficRefused:
                pass
        finally:
            ALLOWED_TRAFFIC.clear()
            ALLOWED_TRAFFIC.update(saved)
    print("synth-b learn self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("learn")
    a.add_argument("traffic")
    a.add_argument("label")
    a.add_argument("--policy", choices=("full", "core", "minimal"), default="core")
    a.add_argument("--out")
    a.add_argument("--profile1", help="also write the profile in profile/1 form (the shared compiler's input)")
    c = sub.add_parser("cv")
    c.add_argument("traffic")
    c.add_argument("label")
    c.add_argument("--folds", type=int, default=5)
    c.add_argument("--policy", choices=("full", "core", "minimal"), default="core")
    c.add_argument("--shuffles", type=int, default=19)
    for x in (a, c):
        x.add_argument("--tolerance", choices=("default", "0"), default="default")
        x.add_argument("--transforms", choices=sorted(TRANSFORM_SETS), default="all")
        x.add_argument("--library", choices=("menu", "own"), default="menu",
                       help="menu: the shared transform menu as tv atoms (the freeze setting); own: the old private predicates")
        x.add_argument("--min-branch", type=int, default=3)
        x.add_argument("--split", choices=("byte", "byte+menu"), default="byte",
                       help="byte+menu: covering may also split on a shared-menu atom held by > half the positives (entrant v2)")
        x.add_argument("--js", choices=("off", "on"), default="off",
                       help="on: menu rev 3 js atom (compile.fit_js) offered under each tv json atom, used only while a negative "
                            "still passes (SELECTED-ON one dev family; JSON-specific designer knowledge)")
    args = ap.parse_args(argv)
    if args.cmd in ("learn", "cv"):
        configure(args.tolerance, args.transforms, args.min_branch, args.library, args.split, args.js)
    if args.self_test:
        self_test()
        return 0
    if args.cmd == "learn":
        prof = profile(load(args.traffic), args.label, args.policy)
        text = json.dumps(prof, indent=1, sort_keys=True) + "\n"
        if args.out:
            with open(args.out, "w") as f:
                f.write(text)
        else:
            sys.stdout.write(text)
        if args.profile1:
            with open(args.profile1, "w") as f:
                f.write(json.dumps(to_profile1(prof), indent=1, sort_keys=True) + "\n")
        return 0
    if args.cmd == "cv":
        rows = load(args.traffic)
        print(json.dumps({"settings": dict(SETTINGS), "cv": kfold(rows, args.label, args.folds, args.policy),
                          "permuted_control": permuted_b(rows, args.label, args.shuffles, args.folds, args.policy)},
                         sort_keys=True))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
