#!/usr/bin/env python3
"""LSK-HOOK: opt-in supplied vocabulary for fable-b0 (dev only, NOT COUNTED).

Lee approved limited supplied knowledge (LSK) for dev improvement on 22 Dec. This module lets fable_b0.py read one
vocabulary file per family, <vocab dir>/<token>.json, and apply it ONLY to the rules learnt for that family when it is the
scored (outer) family. Inner tables and configuration picks are untouched, so the picks are exactly P4's and every
difference from P4 comes from the supplied items. Without --lsk-vocab nothing in this module runs and fable_b0.py is
byte-identical to P4.

Vocabulary file (schema "lsk-vocab/1"; integers are byte values, words are ASCII):
  {"schema": "lsk-vocab/1", "family": "<token>", "items": [
     {"id": "e1", "kind": "enum", "anchor": "start" | "end", "offset": 3, "values": [1, 2, 5], "mode": "seed" | "close"},
     {"id": "k1", "kind": "keywords", "words": ["get", "put"], "case": "insensitive" | "sensitive",
      "mode": "seed" | "require"}]}

What each item does to an emitted rule (a rule is Fable's one conjunction; an abstaining fold stays empty):
  enum seed       an acquired byte atom at that slot (b at offset from the start, e from the end) gets the supplied values
                  added to its set (it can only accept more). No acquired atom at the slot: nothing changes.
  enum close      the slot is locked: the acquired atom there (if any) is replaced by one whose set is the supplied values
                  plus the values the task's training positives show at that slot, so no training positive is rejected.
  keywords seed   every acquired first-token vocabulary atom (t.tok1) gets the supplied words added (lower case when that
                  atom folds case).
  keywords require  a first-token atom is added: the bytes before the first space, tab, CR or LF (at most 40) must be one of
                  the supplied words plus the first tokens of the task's training positives (folded when "insensitive").
Every atom an item touches is re-tagged with a supplied kind (lsk.b, lsk.e, lsk.tok1, lsk.kw) that evaluates exactly like
the acquired kind, and a rule holding one carries source "supplied" in the reports. Supplied and acquired effects are
reported apart: for each outer configuration the acquired-only rule (= P4) and the rule with supplied items are both
scored on the same held-out rows, and the rows gained and lost are counted by kind.

Control "shuffled": family F gets the vocabulary of the next family in sorted token order among those that have a file
(a cyclic shift, so no family keeps its own file when two or more files exist).
"""
import hashlib
import json
import os

SCHEMA = "lsk-vocab/1"
KINDS = ("enum", "keywords")
TOKEN_MAX = 40
SEPS = b" \t\r\n"

_S = {"vocab": None, "fam": None, "part": None, "out": None, "nested": None, "orig_make": None, "orig_outer": None}


def tok(label):
    return hashlib.sha256(label.encode()).hexdigest()[:8]


def _check_item(it, path):
    def bad(msg):
        raise SystemExit("%s: item %r: %s: refused" % (path, it.get("id"), msg))
    if not isinstance(it.get("id"), str) or it.get("kind") not in KINDS:
        bad("needs a string id and kind in %s" % (KINDS,))
    if it["kind"] == "enum":
        if it.get("anchor") not in ("start", "end") or it.get("mode") not in ("seed", "close"):
            bad("enum needs anchor start|end and mode seed|close")
        if not isinstance(it.get("offset"), int) or not 0 <= it["offset"] < 4096:
            bad("enum offset must be an int in 0..4095")
        v = it.get("values")
        if not v or not all(isinstance(x, int) and 0 <= x <= 255 for x in v):
            bad("enum values must be a non-empty list of byte values")
    else:
        if it.get("mode") not in ("seed", "require") or it.get("case") not in ("insensitive", "sensitive"):
            bad("keywords needs mode seed|require and case insensitive|sensitive")
        w = it.get("words")
        if not w or not all(isinstance(x, str) and x and len(x) <= TOKEN_MAX and x.isascii() for x in w):
            bad("keywords words must be non-empty ASCII strings of at most %d characters" % TOKEN_MAX)
        if any(c in x for x in w for c in " \t\r\n"):
            bad("a keyword holds a separator byte")


def load_vocab(vocab_dir, targets, control="none"):
    """{family token: (items, file sha256, file token)} for the targets that have a file. control 'shuffled' rotates the
    files among those families. A file whose 'family' field is not its own name, or for a non-target, is refused."""
    found = {}
    target_toks = set(targets)
    for name in sorted(os.listdir(vocab_dir)):
        if not name.endswith(".json"):
            continue
        t = name[:-5]
        path = os.path.join(vocab_dir, name)
        with open(path, "rb") as f:
            raw = f.read()
        d = json.loads(raw)
        if d.get("schema") != SCHEMA or d.get("family") != t:
            raise SystemExit("%s: schema must be %s and family must equal the file name: refused" % (path, SCHEMA))
        if t not in target_toks:
            raise SystemExit("%s: %s is not a target family of this run: refused" % (path, t))
        for it in d.get("items") or []:
            _check_item(it, path)
        found[t] = (d["items"], hashlib.sha256(raw).hexdigest(), t)
    if control == "shuffled":
        keys = sorted(found)
        if len(keys) < 2:
            raise SystemExit("shuffled control needs vocabulary files for at least two families: refused")
        found = {k: found[keys[(i + 1) % len(keys)]] for i, k in enumerate(keys)}
    elif control != "none":
        raise SystemExit("unknown --lsk-control %r: refused" % control)
    return found


def first_token(m):
    end = len(m)
    for c in SEPS:
        i = m.find(bytes([c]))
        if 0 <= i < end:
            end = i
    return m[:end][:TOKEN_MAX]


def _slot(m, anchor, k):
    if len(m) <= k:
        return None
    return m[k] if anchor == "start" else m[len(m) - 1 - k]


def apply_items(conj, items, pos_msgs):
    """The conjunction with the supplied items applied (see the module docstring). pos_msgs: the task's training positives.
    Returns (new conjunction, ids of the items that changed it)."""
    out = list(conj)
    used = []
    for it in items:
        if it["kind"] == "enum":
            short = "b" if it["anchor"] == "start" else "e"
            k = it["offset"]
            hit = [i for i, a in enumerate(out) if a[0] in (short, "lsk." + short) and a[1] == k]
            if it["mode"] == "seed":
                for i in hit:
                    out[i] = ("lsk." + short, k, frozenset(out[i][2]) | frozenset(it["values"]))
                if hit:
                    used.append(it["id"])
            else:
                seen = {v for v in (_slot(m, it["anchor"], k) for m in pos_msgs) if v is not None}
                atom = ("lsk." + short, k, frozenset(it["values"]) | frozenset(seen))
                for i in reversed(hit):
                    del out[i]
                out.append(atom)
                used.append(it["id"])
        else:
            fold = it["case"] == "insensitive"
            words = frozenset(w.encode().lower() if fold else w.encode() for w in it["words"])
            if it["mode"] == "seed":
                hit = [i for i, a in enumerate(out) if a[0] in ("t.tok1", "lsk.tok1")]
                for i in hit:
                    a = out[i]
                    add = frozenset(w.lower() for w in words) if a[3] else words
                    out[i] = ("lsk.tok1",) + tuple(a[1:4]) + (frozenset(a[4]) | add,)
                if hit:
                    used.append(it["id"])
            else:
                seen = {first_token(m).lower() if fold else first_token(m) for m in pos_msgs}
                out.append(("lsk.kw", int(fold), words | frozenset(seen)))
                used.append(it["id"])
    return tuple(out), used


def is_supplied(conj):
    return any(str(a[0]).startswith("lsk.") for a in conj)


def register(core_extra, holds, text_ev):
    """Register the supplied kinds; each evaluates exactly like the acquired kind it re-tags."""
    core_extra["lsk.b"] = lambda a, m, tr: holds(("b",) + tuple(a[1:]), m, tr)
    core_extra["lsk.e"] = lambda a, m, tr: holds(("e",) + tuple(a[1:]), m, tr)
    core_extra["lsk.tok1"] = lambda a, m, tr: text_ev(("t.tok1",) + tuple(a[1:]), m, tr)
    core_extra["lsk.kw"] = lambda a, m, tr: (first_token(m).lower() if a[1] else first_token(m)) in a[2]


def install(nested, vocab, out_dir):
    """Patch nested (in this process, before its pool forks) so that the outer learner of a family with a vocabulary file
    applies it. Inner scoring and picks are untouched. The replacements are module-level functions, so the pool can
    pickle them by name."""
    import core
    import m_text
    register(core.EXTRA, core.holds, m_text._ev)
    _S.update(vocab=vocab, out=out_dir, nested=nested, orig_make=nested.make_learner, orig_outer=nested._outer_fo)
    nested.make_learner = make_learner
    nested._outer_fo = outer_fo


def make_learner(E, tau, cover, gate=0, clean=None):
    base = _S["orig_make"](E, tau, cover, gate, clean)
    fam = _S["fam"]
    if fam is None or fam not in _S["vocab"]:
        return base
    items = _S["vocab"][fam][0]

    def learner(task):
        from core import bits
        rule = base(task)
        if not rule:
            return rule
        pos = [task.U.msgs[i] for i in bits(task.pos)]
        return [apply_items(c, items, pos)[0] for c in rule]
    return learner


def outer_fo(args):
    nested = _S["nested"]
    fo_idx, cfgs, _ = args
    B = nested._W["B"]
    fam = tok(B.targets[fo_idx])
    _S["fam"] = fam
    try:
        res = _S["orig_outer"](args)
        if fam in _S["vocab"]:
            _write_split(nested, B, fo_idx, cfgs, fam)
    finally:
        _S["fam"] = None
    return res


def _write_split(nested, B, fo_idx, cfgs, fam):
    """Supplied vs acquired, per configuration: acquired-only rule (P4) and the rule with supplied items on the same rows."""
    fo = B.targets[fo_idx]
    items, fsha, ftok = _S["vocab"][fam]
    per = {}
    for cfg in cfgs:
        e, c, t, u = cfg
        E = nested.engine(e)
        prior = E.prior(exclude=(fo,), removed=B.related(fo))
        r0 = B.cv(fo, _S["orig_make"](E, t, c, u), removed=0, ctx=prior, detail=True)
        r1 = B.cv(fo, nested.make_learner(E, t, c, u), removed=0, ctx=prior, detail=True)
        m0, m1 = set(r0["miss_rows"]), set(r1["miss_rows"])
        f0, f1 = set(r0["fp_rows"]), set(r1["fp_rows"])

        def bang(s):
            return sum(1 for i in s if B.bang >> i & 1)
        per[json.dumps(list(cfg))] = {
            "acquired": nested.slim(r0), "with_supplied": nested.slim(r1),
            "tp_gained": len(m0 - m1), "tp_lost": len(m1 - m0),
            "fpb_gained": bang(f1 - f0), "fpb_removed": bang(f0 - f1),
            "fpo_gained": len(f1 - f0) - bang(f1 - f0), "fpo_removed": len(f0 - f1) - bang(f0 - f1),
            "folds_source_supplied": sum(1 for rule in r1["rules"] if any(is_supplied(cj) for cj in rule)),
            "folds": len(r1["rules"])}
    d = os.path.join(_S["out"], "lsk", _S["part"] or "result")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, fam + ".json"), "w") as f:
        json.dump({"family": fam, "vocab_file": ftok, "vocab_sha256": fsha, "item_ids": [it["id"] for it in items],
                   "by_config": per}, f, indent=1, sort_keys=True)


def set_part(part):
    _S["part"] = part


def collect(out_dir, js):
    """Supplied vs acquired per point and family, read back from the per-family files (written by the pool workers)."""
    out = {}
    for part in ("result", "shuffled"):
        d = os.path.join(out_dir, "lsk", part)
        r = js.get(part)
        if r is None or not os.path.isdir(d):
            continue
        files = {}
        for n in sorted(os.listdir(d)):
            if n.endswith(".json"):
                with open(os.path.join(d, n)) as f:
                    files[n[:-5]] = json.load(f)
        tab = {}
        for point, picks in r["picks"].items():
            tab[point] = {fam: dict(files[fam]["by_config"][json.dumps(cfg)], vocab_file=files[fam]["vocab_file"])
                          for fam, cfg in sorted(picks.items()) if fam in files}
        out[part] = tab
    return out
