#!/usr/bin/env python3
"""GEN-MISS-1 census: why the true edit E is never generated (rules: edv0/gen_miss_1/GEN_MISS_RULES.md 6fe6c29d, as ruled by
the CF). Report only, dev, R, SELECTED-ON: counts with n and NO CLAIM ABOUT WHICH LEVER HELPS. Opt-in: imported by no loop,
harness or adapter code; it imports no loop code at import time. In real mode it calls run/operators.py (the value-list
functions) and run/edv0.library_files read-only on each unit's D0 tree. Python 3.9, standard library only.

Units: harness-mapped rows (classifier_stage.main) with stage S3, S4a, S4b or S4a-sys whose E is not within the first 63
DISTINCT positions of the gap's recorded full ordered list (a missing E is not within). n is what the tool derives.

Classes (CF rulings 12 Dec 12:52Z), first that applies, in order:
  C1 wrong-location   some change of E is outside every site of the gap's recorded localize record. NOT AVAILABLE when the
                      unit has no localize record: then C1 is never taken as "not covered" and the class is marked provisional.
  C2 missing-value    one-literal shape only; E's value is not in the value list (per reading, below)
  C3 value-capped     one-literal shape only; E's value is in the list but beyond the cap (8)
  C4 missing-operator E's shape is outside the closed hc_cls list ("other"), or E's shape is the one-literal shape and the
                      recorded head's run/operators.py has no one_atom_replace
  C5 multi-edit       E has more than one hunk or more than one changed token
  C6 generated-late   E is in the recorded order at a distinct position over 63
A shape in the closed list that is not the one-literal shape has an operator listed but no value test: C2/C3 are "not
defined", C4 is false, C5 and C6 are tested, and if none applies the class is "UNCLASSIFIED (shape X): operator exists,
value test not defined". Every test is printed for every unit (R-b, R-c), so a generated E never goes unseen.

Two readings of the value list, reported side by side for every unit with equal weight (CF ruling on R-a):
  reading A (as the PI wrote it)  the operator's knowledge list only (knowledge_values, first-seen; cap 8)
  reading B                       either source's uncapped list (knowledge, then library by distinct-file count; cap 8 each)
Reading B was proposed after the lane had seen the S3 census.

Shape of E (mechanical, hc_cls.shape_of on E's diff; comments after // dropped):
  only added lines: "registration add" if one has func init() or name["x"] = y; "table entry add" if all are "x": lines;
  else "line insertion". Only removed lines: "table entry remove" if all are "x": lines, else "line removal".
  One removed and one added line, tokenised (hc_cls.TOK_RE), compared with difflib: no change -> "single-line other";
  exactly one replaced token by one token: both comparison operators -> "comparison operator flip"; both literals ->
  "mask refit" after &, "comparison constant change" after a comparison operator, else "constant change (other)";
  inserted tokens with && or || and a comparison operator -> "condition term add" (removed ones -> "condition term
  remove"); else "single-line other". More lines -> "multi-line edit". Anything outside the closed list -> "other".
  The one-literal shape is "comparison constant change" whose changed token is one CMP_RE literal of run/operators.py.

  gen_miss_census.py --spec SPEC.json --edv0 EDV0_TREE [--out OUT.json]
  gen_miss_census.py --self-test
SPEC: {"rows": [rows.json ...], "cap": 8, "units": {"dk3:k2": {"gap_label": "g02", "ledger": RUN.jsonl, "gap_key": "G...",
       "d0_dir": DIR, "e_diff": FILE, "expect_e_id": "o...", "order_file": OUT.json (optional position-replay output)}}}
The output holds labels, ranks, positions and sha8s only: no value, no file path of the target, no family name.
"""
import argparse
import collections
import difflib
import hashlib
import json
import os
import re
import sys

CAP = 8
WITHIN = 63
IN_SCOPE = ("S3", "S4a", "S4b", "S4a-sys")
CLASSES = ("C1", "C2", "C3", "C4", "C5", "C6")
LABEL = ("dev, R, SELECTED-ON (units and rules written after reading the S3 census, the value-order census, DEV_TABLE rev 3 and "
         "TALLY_REV6); counts with n, no rates; no claim about which lever helps; class counts are not a ranking of causes")
ONE_LITERAL = ("comparison constant change",)
NA = "NOT AVAILABLE"
UNDEF = "not defined"
READINGS = {"A": ("knowledge",), "B": ("knowledge", "library")}
LIT = r"(0[xX][0-9a-fA-F]+|\d+|\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)')"
CMP_RE = re.compile(r"(==|!=|<=|>=|<|>)\s*" + LIT)   # equal to run/operators.CMP_RE; self-test and real mode check it
HERE = os.path.dirname(os.path.abspath(__file__))


def sha8(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def jload(p):
    return json.loads(read(p))


def e_id(diff):
    return "o" + hashlib.sha256(diff.encode("utf-8")).hexdigest()[:16]


def unified(path, before, after):
    """The adapter's diff format (adapter.protocol apply_text_edit)."""
    return "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), "a/" + path, "b/" + path))


def hc():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "harness"))
    import hc_cls   # noqa: E402
    return hc_cls


# ---------------------------------------------------------------- recorded inputs
def read_ledger(path, gap):
    """The gap's first localize sites, knowledge_in records (in order), knowledge hash and order (ids) from a run.jsonl."""
    out = {"sites": None, "knowledge": [], "knowledge_sha256": None, "order": None, "n_candidates": None}
    seen_order = False
    for line in read(path).splitlines():
        p = json.loads(line).get("payload") or {}
        if p.get("gap") != gap or seen_order:
            continue
        st = p.get("stage")
        if st == "localize" and out["sites"] is None:
            out["sites"] = list(p.get("sites") or [])
        elif st == "knowledge_in":
            out["knowledge"].append(p.get("record"))
        elif st == "knowledge_hash" and out["knowledge_sha256"] is None:
            out["knowledge_sha256"] = p.get("knowledge_sha256")
        elif st == "order":
            out["order"] = [x[0] for x in p.get("order") or []]
            out["n_candidates"] = p.get("n_candidates")
            seen_order = True   # one round per gap: records after the first order belong to a later round
    return out


def parse_site(s):
    """'path:a-b origin' -> {'path', 'start_line', 'end_line'}."""
    loc = s.split()[0]
    p, rng = loc.rsplit(":", 1)
    a, b = rng.split("-")
    return {"path": p, "start_line": int(a), "end_line": int(b)}


def positions(order, eid):
    """(1-based raw position, 1-based distinct position) of the first occurrence of eid, or (None, None)."""
    if not order or eid not in order:
        return None, None
    raw = order.index(eid) + 1
    seen = []
    for x in order[:raw]:
        if x not in seen:
            seen.append(x)
    return raw, len(seen)


# ---------------------------------------------------------------- E's edit
def one_literal(diff, hcm):
    """For a one-line, one-token E: (path, line, old line, new line, literal start, literal end, new literal) or None."""
    fds = hcm.parse_diff(diff)
    if len(fds) != 1 or len(fds[0]["hunks"]) != 1:
        return None
    h = fds[0]["hunks"][0]
    rem = [l[1:] for l in h["lines"] if l[0] == "-"]
    add = [l[1:] for l in h["lines"] if l[0] == "+"]
    if len(rem) != 1 or len(add) != 1:
        return None
    old, new = rem[0], add[0]
    anc = hcm.anchors(diff)
    pre = 0
    while pre < min(len(old), len(new)) and old[pre] == new[pre]:
        pre += 1
    suf = 0
    while suf < min(len(old), len(new)) - pre and old[len(old) - 1 - suf] == new[len(new) - 1 - suf]:
        suf += 1
    code = old.split("//", 1)[0]
    for m in CMP_RE.finditer(code):
        s, t = m.start(2), m.end(2)
        if s <= pre and t >= len(old) - suf and new[:s] == old[:s] and new[len(new) - (len(old) - t):] == old[t:]:
            return {"path": fds[0]["path"], "line": anc[0][1], "old": old, "new": new, "s": s, "t": t,
                    "lit": old[s:t], "new_lit": new[s:len(new) - (len(old) - t)]}
    return None


def n_token_changes(diff, hcm):
    """Number of non-equal token runs over E's changed lines (the hc_cls tokenizer), and the number of hunks."""
    fds = hcm.parse_diff(diff)
    hunks = sum(len(fd["hunks"]) for fd in fds)
    rem = [l[1:].split("//", 1)[0] for fd in fds for h in fd["hunks"] for l in h["lines"] if l[0] == "-"]
    add = [l[1:].split("//", 1)[0] for fd in fds for h in fd["hunks"] for l in h["lines"] if l[0] == "+"]
    a, b = hcm.TOK_RE.findall("\n".join(rem)), hcm.TOK_RE.findall("\n".join(add))
    ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
    return hunks, len(ops)


# ---------------------------------------------------------------- the operator's value lists (one_atom_replace semantics)
def library_values(lib, lit, parse_lit):
    """The library source list one_atom_replace builds for literal `lit` (before skips): compatible tokens by most_common."""
    return [parse_lit(t) for t, _ in lib.most_common() if t[:1] == lit[:1] or (t[0].isdigit() and lit[0].isdigit())]


def source_rank(vs, lit, new_lit, parse_lit, fmt_like):
    """1-based emission index at which one_atom_replace would emit new_lit from list vs with NO cap (it skips the current
    value and unformattable ones; every other entry, duplicates included, takes a slot), and the number of slots. The rank
    counts exactly the k of run/operators.one_atom_replace, so 'emitted under cap c' <=> rank <= c."""
    cur = parse_lit(lit)
    k, rank = 0, None
    for v in vs:
        if v == cur:
            continue
        nv = fmt_like(v, lit)
        if nv is None:
            continue
        k += 1
        if rank is None and nv == new_lit:
            rank = k
    return rank, k


# ---------------------------------------------------------------- classification (pure)
def classify(u, reading, cap=CAP, within=WITHIN):
    """u: {in_order, distinct_position, covered (True/False/None = no localize record), shape, one_literal, one_atom_replace_exists,
    ranks{knowledge, library}, hunks, token_changes}; reading "A" or "B". Returns (class, provisional, tests)."""
    srcs = READINGS[reading]
    r = [u["ranks"].get(x) for x in srcs if u["ranks"].get(x) is not None]
    t = collections.OrderedDict()
    t["C1"] = NA if u["covered"] is None else (not u["covered"])
    lit_shape = u["shape"] in ONE_LITERAL
    if lit_shape and u["one_literal"]:
        t["C2"] = not r
        t["C3"] = bool(r) and min(r) > cap
    else:
        t["C2"] = t["C3"] = UNDEF
    t["C4"] = (u["shape"] == "other" or (lit_shape and not u["one_atom_replace_exists"])) and not u["in_order"]
    t["C5"] = u["hunks"] > 1 or u["token_changes"] > 1
    t["C6"] = bool(u["in_order"]) and u["distinct_position"] > within
    first = next((c for c in CLASSES if t[c] is True), None)
    if first is None and t["C2"] == UNDEF and not t["C4"]:
        first = "UNCLASSIFIED (shape %s): operator exists, value test not defined" % u["shape"]
    return first, t["C1"] == NA, t


def in_scope(stage, in_order, distinct_position, within=WITHIN):
    return stage in IN_SCOPE and not (in_order and distinct_position <= within)


def tally(units):
    """Counts with n per reading; no rates."""
    out = {"n": len(units), "note": "counts only; not a ranking of causes"}
    for rd in READINGS:
        c = collections.Counter(u["reading_" + rd]["class"] or "none" for u in units)
        keys = list(CLASSES) + sorted(k for k in c if k not in CLASSES)
        out["reading_" + rd] = {k: c.get(k, 0) for k in keys}
        out["reading_%s_provisional" % rd] = sum(1 for u in units if u["reading_" + rd]["provisional"])
    return out


# ---------------------------------------------------------------- real mode
def load_rows(paths):
    out = {}
    for p in paths:
        d = jload(p)
        for r in d["rows"]:
            out[r["knockout"]] = {"stage": r["classifier_stage"]["main"], "rows_file": os.path.basename(p), "rows_sha8": sha8(p)}
    return out


def unit_evidence(name, spec, stage, OP, E, hcm, cap):
    led = read_ledger(spec["ledger"], spec["gap_key"])
    diff = read(spec["e_diff"])
    eid = e_id(diff)
    ev = {"unit": name, "gap": spec["gap_label"], "stage": stage, "e_id_matches_expected": eid == spec.get("expect_e_id"),
          "ledger_sha8": sha8(spec["ledger"]), "knowledge_sha256_8": (led["knowledge_sha256"] or "")[:8],
          "n_knowledge_records": len(led["knowledge"])}
    order, src = led["order"], "ledger order record"
    if spec.get("order_file"):
        of = jload(spec["order_file"])
        ev["order_file_equals_ledger"] = (of.get("order_ids") == led["order"]) if led["order"] is not None else None
        order, src = of.get("order_ids"), "position replay %s" % sha8(spec["order_file"])
    ev["position_source"] = "%s (ledger %s)" % (src, ev["ledger_sha8"]) if "ledger" in src else src
    ev["lower_bound"] = order is None or (led["n_candidates"] is not None and len(order) < led["n_candidates"])
    raw, dis = positions(order, eid)
    ev.update(in_order=raw is not None, position=raw, distinct_position=dis, n_order=len(order or []))
    ev["localize_recorded"] = led["sites"] is not None
    sites = [parse_site(s) for s in (led["sites"] or [])]
    ev["n_sites_recorded"] = len(sites)
    ev["sites_maybe_truncated"] = len(sites) >= 10   # the localize record keeps the first 10 sites
    rk = hcm.covering_rank(sites, diff) if ev["localize_recorded"] else None
    ev["covered"] = (rk is not None) if ev["localize_recorded"] else None
    ev["site_rank"] = rk + 1 if rk is not None else None
    ev["shape"] = hcm.closed_shape(hcm.shape_of(diff))
    ev["one_atom_replace_exists"] = hasattr(OP, "one_atom_replace")
    ev["hunks"], ev["token_changes"] = n_token_changes(diff, hcm)
    ol = one_literal(diff, hcm)
    ev["one_literal"] = ol is not None
    ev["ranks"], ev["slots"] = {}, {}
    if ol is not None:
        kv = OP.knowledge_values(led["knowledge"])
        lib = OP.library(E.library_files(type("D0", (), {"clone_dir": spec["d0_dir"]})()))
        for srcn, vs in (("knowledge", kv), ("library", library_values(lib, ol["lit"], OP.parse_lit))):
            ev["ranks"][srcn], ev["slots"][srcn] = source_rank(vs, ol["lit"], ol["new_lit"], OP.parse_lit, OP.fmt_like)
        text = read(os.path.join(spec["d0_dir"], ol["path"]))
        lines = text.split("\n")
        ev["d0_line_equals_e_old"] = lines[ol["line"] - 1] == ol["old"]
        ctl = {}
        for tag, mv in (("cap", cap), ("uncapped", 10 ** 9)):
            es = OP.one_atom_replace(ol["path"], lines, [ol["line"]], kv, lib, mv)
            ctl["e_generated_" + tag] = any(e["new"] == ol["new"] for e in es)
            if tag == "cap":
                ids = []
                for e in es:
                    if text.count(e["old"]) == 1:
                        ids.append(e_id(unified(ol["path"], text, text.replace(e["old"], e["new"], 1))))
                ctl["regen_at_e_line"] = len(ids)
                ctl["regen_in_order"] = sum(1 for i in ids if order and i in order)
        r = [x for x in ev["ranks"].values() if x is not None]
        ctl["rank_agrees_with_operator"] = ctl["e_generated_cap"] == (bool(r) and min(r) <= cap) and ctl["e_generated_uncapped"] == bool(r)
        ev["control"] = ctl
        ev["e_diff_format_equals_loop"] = E.Run._unified(ol["path"], text, text.replace(ol["old"] + "\n", ol["new"] + "\n", 1)) == diff
    for rd in READINGS:
        c, prov, t = classify(ev, rd, cap)
        ev["reading_" + rd] = {"class": c, "provisional": prov, "tests": t}
    return ev


def run(spec_path, edv0, out_path=None):
    spec = jload(spec_path)
    cap = spec.get("cap", CAP)
    sys.path.insert(0, edv0)
    from run import operators as OP, edv0 as E   # noqa: E402  (read-only use)
    assert OP.CMP_RE.pattern == CMP_RE.pattern, "CMP_RE differs from run/operators.py"
    hcm = hc()
    rows = load_rows(spec["rows"])
    units, skipped, missing = [], [], []
    for ko in sorted(rows):
        st = rows[ko]["stage"]
        if st not in IN_SCOPE:
            continue
        if ko not in spec["units"]:
            missing.append(ko)
            continue
        ev = unit_evidence(ko, spec["units"][ko], st, OP, E, hcm, cap)
        if in_scope(st, ev["in_order"], ev["distinct_position"]):
            units.append(ev)
        else:
            skipped.append({"unit": ko, "gap": ev["gap"], "stage": st, "distinct_position": ev["distinct_position"]})
    res = {"tool": "gen_miss_census", "tool_sha8": sha8(os.path.abspath(__file__)), "label": LABEL, "readings": {"A": "knowledge list only (as the PI wrote it)",
           "B": "either source's uncapped list; proposed after the lane had seen the S3 census"}, "cap": cap, "within": WITHIN,
           "operators_sha8": sha8(os.path.join(edv0, "run", "operators.py")), "rows": {k: v for k, v in rows.items()},
           "units": units, "excluded_within_63": skipped, "in_scope_stage_without_spec": missing, "tally": tally(units)}
    s = json.dumps(res, indent=1, sort_keys=True)
    if out_path:
        with open(out_path, "w") as f:
            f.write(s + "\n")
    print(s)
    return res


# ---------------------------------------------------------------- self-test (synthetic only)
def self_test():
    class _Lib(collections.Counter):
        pass
    parse = lambda s: s if s.startswith(("\"", "'")) else int(s, 0)
    fmt = lambda v, m: (None if isinstance(v, str) else ("0x%02x" % v if m.startswith("0x") else str(v)))
    # source_rank: skips the current value and unformattable entries; duplicates take a slot
    assert source_rank([5, "x", 7, 7, 9], "5", "9", parse, fmt) == (3, 3)
    assert source_rank([1, 2], "5", "9", parse, fmt) == (None, 2)
    lib = _Lib({"10": 3, "\"a\"": 2, "0x20": 1})
    assert library_values(lib, "7", parse) == [10, 32]
    base = {"in_order": False, "distinct_position": None, "covered": True, "shape": "comparison constant change",
            "one_literal": True, "one_atom_replace_exists": True, "ranks": {"knowledge": None, "library": None}, "hunks": 1, "token_changes": 1}
    c = lambda rd="B", **k: classify(dict(base, **k), rd)[0]
    assert c(covered=False) == "C1"
    assert c() == "C2" and c("A") == "C2"
    lib10 = {"knowledge": None, "library": 10}
    assert c(ranks=lib10) == "C3" and c("A", ranks=lib10) == "C2"            # the two readings differ here
    assert c(ranks={"knowledge": 3, "library": None}) is None                # emitted under the cap, not in the order
    assert c(shape="other", one_literal=False) == "C4"
    assert c(one_atom_replace_exists=False, one_literal=False) == "C4"
    assert c(shape="comparison operator flip", one_literal=False).startswith("UNCLASSIFIED (shape comparison operator flip)")
    assert c(shape="multi-line edit", one_literal=False, in_order=True, distinct_position=5, hunks=2) == "C5"
    assert c(shape="condition term add", one_literal=False, in_order=True, distinct_position=80) == "C6"
    assert c(ranks={"knowledge": 2, "library": None}, in_order=True, distinct_position=89) == "C6"
    f, prov, t = classify(dict(base, covered=None, ranks=lib10), "B")
    assert f == "C3" and prov and t["C1"] == NA                              # no localize record: never "not covered"
    f, prov, t = classify(dict(base, covered=False, in_order=True, distinct_position=200, ranks={"knowledge": 1, "library": None}), "A")
    assert f == "C1" and t["C6"] is True and t["C2"] is False and t["C3"] is False and not prov   # R-b, R-c
    assert in_scope("S3", False, None) and not in_scope("S4a-sys", True, 12) and in_scope("S4a", True, 64) and not in_scope("S2", False, None)
    assert positions(["a", "b", "a", "c"], "c") == (4, 3) and positions(["a"], "z") == (None, None)
    assert parse_site("go/internal/x/y.go:10-20 m1") == {"path": "go/internal/x/y.go", "start_line": 10, "end_line": 20}
    hcm = hc()
    before = "package p\n\nfunc f(n int) bool {\n\treturn n == 0x10 // c\n}\n"
    diff = unified("go/internal/p/p.go", before, before.replace("0x10", "0x12"))
    ol = one_literal(diff, hcm)
    assert ol and ol["line"] == 4 and ol["lit"] == "0x10" and ol["new_lit"] == "0x12", ol
    assert hcm.shape_of(diff) == "comparison constant change" and n_token_changes(diff, hcm) == (1, 1)
    far = before + "".join("\nvar v%d = %d" % (i, i) for i in range(12)) + "\n"
    two = unified("go/internal/p/p.go", far, far.replace("0x10", "0x12").replace("var v11 = 11", "var v11 = 12"))
    assert one_literal(two, hcm) is None and n_token_changes(two, hcm) == (2, 2)
    tok2 = unified("go/internal/p/p.go", before, before.replace("n == 0x10", "m == 0x11"))
    assert one_literal(tok2, hcm) is None and n_token_changes(tok2, hcm) == (1, 2)
    flip = unified("go/internal/p/p.go", before, before.replace("==", "!="))
    assert one_literal(flip, hcm) is None
    us = [{"reading_A": {"class": "C2", "provisional": False}, "reading_B": {"class": "C3", "provisional": True}}] * 2
    tl = tally(us)
    assert tl["n"] == 2 and tl["reading_A"]["C2"] == 2 and tl["reading_B"]["C3"] == 2 and tl["reading_B_provisional"] == 2
    print("self-test ok: source rank, library list, classes C1-C6 in order under readings A and B, NOT AVAILABLE, UNCLASSIFIED, scope, positions, sites, E parsing, tally")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--spec")
    ap.add_argument("--edv0")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if not (a.spec and a.edv0):
        ap.error("--spec and --edv0 are required")
    run(a.spec, a.edv0, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
