#!/usr/bin/env python3
"""Generic instrument + decoder, dev sandbox only (plan rev 2, step 3). Outside the counted path and the SYSTEM closure:
nothing in research/evo imports this file.

A port of the sprint's w3 instrument (one probe build: site values plus angelic/forced outcomes; a decoder that decides
every single edit of one family from those readings, with no candidate build) to real Go guards.

Probe build (one build):
  - before every rejecting guard `if T0 || T1 ... {` (next line returns parsing.Malformed/Unsupported, the same guards
    run/threshold.py instruments), one line prints the value of EVERY term, each under recover(), so a term the guard
    short-circuits is still read when it is safe and reads "?" when it would panic;
  - the guard's condition is wrapped as zzEvoFlip("<gid>", COND): with EVOFLIP=<gid>:relax the guard never rejects (every
    evaluation), with EVOFLIP=<gid>:tight it rejects at its first evaluation. That gives the outcome of an input with the
    guard relaxed or tightened, which one value replay cannot give (#409: a negative the term rejects may be rejected
    later anyway). A guard evaluated more than once (the same check for two fields) is relaxed on every evaluation, and
    the relaxed run's own readings show the later evaluations, so a constant that would still reject one of them is
    undecided, never guessed.
  - one helper file per touched package (zz_evoprobe.go).

Readings: each input replayed alone on the probe build (values per guard evaluation, outcome), then per guard one batch
replay with EVOFLIP set (forced outcomes). Every build and replay is counted in the returned meters.

Decoder, ONE edit family only: the integer constant of one `LHS OP INT` term of one guard. For each input, predict()
walks the guard's evaluations under the new constant: unchanged -> the base outcome; rejects where it passed (first
evaluation) -> the tightened outcome; passes where it rejected -> the relaxed outcome, provided no later evaluation in
the relaxed run would reject under the new constant. An edit is consistent when every input of the gap (must end
right) and every correctly handled input (must stay right) is predicted right; anything the readings cannot decide (a
"?" term, a rejection at a later evaluation) makes that edit undecided, never consistent. Constants are enumerated at the breakpoints of the observed values, so every distinct
behaviour on the replayed inputs is covered. Typed claim: EXACT-on-dev (R) only when the consistent edits form ONE
behaviour on the replayed inputs AND one constant; CLASS when more; abstain when none. EXACT-on-dev means
dev-indistinguishable, not correct. Other edit families (operators, route swaps, two edits) are not decoded: the claim
covers this family only, and the output says so.

  python3 -B instrument.py --self-test
"""
# ruff: noqa: UP031
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.join(HERE, "..", "..", "evo", "edv0")
sys.path.insert(0, EDV0)
from run import threshold as TS   # noqa: E402

TAG = "EVOG"
EXACT_ON_DEV = TS.EXACT_ON_DEV
FAMILY = "integer constant of one LHS OP INT term of one rejecting guard (single edit)"
HELPER = '''package %s

import (
	"os"
	"strconv"
)

func zzEvoV(f func() int64) (s string) {
	defer func() {
		if recover() != nil {
			s = "?"
		}
	}()
	return strconv.FormatInt(f(), 10)
}

func zzEvoB(f func() bool) (s string) {
	defer func() {
		if recover() != nil {
			s = "?"
		}
	}()
	if f() {
		return "T"
	}
	return "F"
}

func zzEvoFlip(id string, c bool) bool {
	switch os.Getenv("EVOFLIP") {
	case id + ":relax":
		return false
	case id + ":tight":
		return true
	}
	return c
}
'''
CMP_SPLIT = re.compile(r"==|!=|<=|>=|<|>")
# what a reader may evaluate (under recover, so a panic such as a short slice or a zero divisor reads "?"): the
# threshold search's safe expressions plus / and %
READ_SAFE = re.compile(r"^[\w.()\[\]+\-*/% :&|^]+$")


def readable(expr):
    return bool(READ_SAFE.match(expr)) and all(f in TS.SAFE_CALLS for f in TS.CALL_RE.findall(expr))
PKG_RE = re.compile(r"^package\s+(\w+)", re.M)


def gid(path, line):
    return "%s_%d" % (re.sub(r"\W", "_", path), line)


def guard_lines(path, lines):
    """Every rejecting guard of a file: [{path, line, gid, indent, init, terms, ints: {term index: guard term dict}}]."""
    out = {}
    for n in range(1, len(lines)):
        m = TS.IF_RE.match(lines[n - 1].split("//", 1)[0].rstrip())
        if not m or not TS.REJECT_RE.search(lines[n]):
            continue
        init, cond = TS.split_init(m.group(2))
        terms = TS.split_or(cond) if init is not None else None
        if not terms:
            continue
        out[n] = {"path": path, "line": n, "gid": gid(path, n), "indent": m.group(1), "init": init, "cond": cond, "terms": terms,
                  "ints": {g["term"]: g for g in TS.guards(path, lines, [n])}}
    return [out[n] for n in sorted(out)]


def term_reader(g, i):
    """Go expression (a string) that reads term i of guard g safely, or a "?" literal when it cannot be read."""
    if i in g["ints"]:
        return "zzEvoV(func() int64 { return int64(%s) })" % g["ints"][i]["lhs"]
    t = g["terms"][i].lstrip("!").strip()
    parts = [p.strip() for p in CMP_SPLIT.split(t)]
    if all(p and readable(p) for p in parts):
        return "zzEvoB(func() bool { return %s })" % g["terms"][i]
    return '"?"'


def probe_files(files, gs):
    """{path: new text} for the probe build: per guard, the reading line and the flip wrapper; plus one helper file per
    touched package directory."""
    by_file, out = {}, {}
    for g in gs:
        by_file.setdefault(g["path"], []).append(g)
    for path, lst in by_file.items():
        lines = files[path].split("\n")
        for g in sorted(lst, key=lambda g: -g["line"]):
            old = lines[g["line"] - 1]
            m = TS.IF_RE.match(old.split("//", 1)[0].rstrip())
            body = (g["init"] + "; " if g["init"] else "") + 'zzEvoFlip("%s", %s)' % (g["gid"], g["cond"])
            lines[g["line"] - 1] = old.replace(m.group(2), body, 1)
            pr = 'println("%s%s", %s)' % (TAG, g["gid"], ", ".join(term_reader(g, i) for i in range(len(g["terms"]))))
            if g["init"]:
                use = "".join("_ = %s; " % v for v in TS.init_vars(g["init"]))
                pr = "if %s; true { %s%s }" % (g["init"], use, pr)
            lines.insert(g["line"] - 1, g["indent"] + pr)
        out[path] = "\n".join(lines)
        d = os.path.dirname(path)
        pkg = PKG_RE.search(files[path]).group(1)
        out.setdefault(os.path.join(d, "zz_evoprobe.go"), HELPER % pkg)
    return out


READ_RE = re.compile(TAG + r"(\S+)((?: \S+)*)")


def parse_readings(stderr):
    """{gid: [[term value, ...] per evaluation]}; a value is an int, True/False, or None ("?")."""
    out = {}
    for m in READ_RE.finditer(stderr or ""):
        vals = []
        for v in m.group(2).split():
            vals.append(True if v == "T" else False if v == "F" else None if v == "?" else int(v))
        out.setdefault(m.group(1), []).append(vals)
    return out


def guard_value(g, vals, sub=None):
    """The guard's value from term readings, Go's short-circuit order: True at the first true term; None if a term before
    it is unreadable. sub = (term index, constant) evaluates that term with a new constant."""
    for i, t in enumerate(g["terms"]):
        v = vals[i] if i < len(vals) else None
        if i in g["ints"]:
            if v is None or isinstance(v, bool):
                return None
            k = sub[1] if sub and sub[0] == i else g["ints"][i]["k"]
            v = TS.OP_FN[g["ints"][i]["op"]](v, k)
        elif sub and sub[0] == i:
            return None
        if v is None:
            return None
        if v:
            return True
    return False


def candidates(g, i, xs):
    """Every constant at which `x OP c` changes on the observed values xs, plus the current one (non-negative only)."""
    k, op = g["ints"][i]["k"], g["ints"][i]["op"]
    cs = {k}
    for x in xs:
        cs.update({x - 1, x, x + 1})
    return sorted(c for c in cs if c >= 0 and (op not in ("==", "!=") or c in set(xs) | {k}))


def predict(g, sub, evs, ok_base, relax, ok_tight):
    """Is the input's outcome right with term sub = (index, constant)? evs: the guard's evaluations on the base run;
    relax: (evaluations, right?) of the run with the guard never rejecting, or None; ok_tight: right? with the guard
    rejecting at its first evaluation. Returns (right?, branch) or (None, why) when the readings cannot decide."""
    for n, ev in enumerate(evs):
        b, v = guard_value(g, ev), guard_value(g, ev, sub)
        if b is None or v is None:
            return None, "unreadable term"
        if not b and not v:
            continue
        if v and not b:
            return (ok_tight, "tight") if n == 0 and ok_tight is not None else (None, "rejects at a later evaluation")
        if v and b:
            return ok_base, "base"
        if relax is None:   # b and not v: the input now passes where it was rejected
            return None, "no relaxed run"
        revs, ok_relax = relax
        for ev2 in revs[n + 1:]:
            v2 = guard_value(g, ev2, sub)
            if v2 is None or v2:
                return None, "later evaluation unreadable or rejecting"
        return ok_relax, "relax"
    return ok_base, "base"


def open_side(op, c, cands, xs):
    """Which sides of a consistent constant no observed value closes: "above" when c is the largest candidate (nothing was
    observed beyond it), "below" when it is the smallest above 0; for == / != an unobserved value is "any" (every unobserved
    value behaves the same)."""
    if op in ("==", "!="):
        return ["any"] if c not in set(xs) else []
    out = []
    if c == max(cands):
        out.append("above")
    if c == min(cands) and c > 0:
        out.append("below")
    return out


def decode(gs, readings, base_ok, relax, tight_ok, must_fix, must_keep):
    """readings: {input: {gid: [evaluations]}} (base run); base_ok: {input: right?}; relax: {(gid, input): (evaluations,
    right?)} from the run where that guard never rejects (only for inputs it rejects); tight_ok: {(gid, input): right?}
    from the run where it rejects at once (only for inputs it passes). An edit is consistent when every input of the gap
    and every correctly handled input is predicted right; an input the readings cannot decide makes the edit undecided.
    Returns (consistent edits, undecided count)."""
    inputs = sorted(set(must_fix) | set(must_keep))
    cons, undecided = [], 0
    for g in gs:
        reach = {j: (readings.get(j) or {}).get(g["gid"], []) for j in inputs}
        # inputs that never reach the guard keep their outcome: a gap input there cannot be fixed by this guard
        if any(not reach[j] and not base_ok.get(j) for j in must_fix):
            continue
        for i in g["ints"]:
            xs = sorted({ev[i] for j in inputs for ev in reach[j] if i < len(ev) and isinstance(ev[i], int) and not isinstance(ev[i], bool)})
            cands = candidates(g, i, xs)
            for c in cands:
                if c == g["ints"][i]["k"]:
                    continue
                sig, ok = [], True
                for j in inputs:
                    r, why = predict(g, (i, c), reach[j], base_ok.get(j), relax.get((g["gid"], j)), tight_ok.get((g["gid"], j)))
                    if r is None:
                        ok = None
                        break
                    if not r:
                        ok = False
                        break
                    sig.append(why)
                if ok is None:
                    undecided += 1
                elif ok:
                    cons.append({"gid": g["gid"], "path": g["path"], "line": g["line"], "term": i, "op": g["ints"][i]["op"],
                                 "k": g["ints"][i]["k"], "c": c, "behaviour": (g["gid"], i, tuple(sig)),
                                 # no reading separates c from the constants beyond it: the class is open on that side
                                 "open": open_side(g["ints"][i]["op"], c, cands, xs)})
    return cons, undecided


def type_claim(cons):
    """EXACT-on-dev (R) only for ONE behaviour on the replayed inputs and one constant; CLASS for more; abstain for none."""
    if not cons:
        return {"claim": "abstain", "n_behaviours": 0}
    beh, opn = {}, {}
    for e in cons:
        beh.setdefault(e["behaviour"], []).append(e["c"])
        opn.setdefault(e["behaviour"], set()).update(e.get("open") or [])
    classes = [{"gid": b[0], "term": b[1], "S": min(cs), "G": max(cs), "n": len(cs), "open": sorted(opn[b])}
               for b, cs in sorted(beh.items(), key=lambda t: (t[0][0], t[0][1], min(t[1])))]
    # one program: one behaviour, one constant, and readings close it on both sides
    one = len(classes) == 1 and classes[0]["S"] == classes[0]["G"] and not classes[0]["open"]
    return {"claim": EXACT_ON_DEV if one else "CLASS", "n_behaviours": len(classes), "classes": classes[:20], "family": FAMILY}


def self_test():
    src = "package framed\n\nfunc f(data []byte) error {\n\tif len(data) < 37 || data[0] != 2 {\n\t\treturn parsing.Malformed(\"x\")\n\t}\n\treturn nil\n}\n"
    gs = guard_lines("go/internal/framed/f.go", src.split("\n"))
    assert len(gs) == 1 and gs[0]["line"] == 4 and set(gs[0]["ints"]) == {0, 1}
    out = probe_files({"go/internal/framed/f.go": src}, gs)
    t = out["go/internal/framed/f.go"].split("\n")
    assert t[3].strip().startswith('println("EVOGgo_internal_framed_f_go_4", zzEvoV(func() int64 { return int64(len(data)) })'), t[3]
    assert t[4].strip() == 'if zzEvoFlip("go_internal_framed_f_go_4", len(data) < 37 || data[0] != 2) {', t[4]
    assert out["go/internal/framed/zz_evoprobe.go"].startswith("package framed")
    assert readable("length%4") and readable("n/2") and not readable("f(x)")
    assert term_reader({"ints": {}, "terms": ["length%4 != 0"]}, 0) == "zzEvoB(func() bool { return length%4 != 0 })"
    r = parse_readings("EVOGa_4 36 2\nnoise\nEVOGa_4 5 ?\n")
    assert r == {"a_4": [[36, 2], [5, None]]}
    g = dict(gs[0], gid="a_4")
    assert guard_value(g, [36, 2]) is True and guard_value(g, [36, 2], (0, 36)) is False and guard_value(g, [40, None]) is None
    assert guard_value(g, [10, None]) is True, "short-circuit: the unreadable second term is never needed"
    # gap input i1 (len 36: right only when relaxed); kept: k1 (44, passes), k2 (20, rejected and must stay rejected: its relaxed
    # outcome is wrong), k3 (30, rejected here, but its relaxed outcome is also right: later code rejects it)
    rd = {"i1": {"a_4": [[36, 2]]}, "k1": {"a_4": [[44, 2]]}, "k2": {"a_4": [[20, 2]]}, "k3": {"a_4": [[30, 2]]}}
    base_ok = {"i1": False, "k1": True, "k2": True, "k3": True}
    relax = {("a_4", "i1"): ([[36, 2]], True), ("a_4", "k2"): ([[20, 2]], False), ("a_4", "k3"): ([[30, 2]], True)}
    tight = {("a_4", "k1"): False}
    cons, und = decode([g], rd, base_ok, relax, tight, ["i1"], ["k1", "k2", "k3"])
    assert und == 0 and sorted(e["c"] for e in cons) == [21, 29, 30, 31, 35, 36], sorted(e["c"] for e in cons)   # breakpoints only
    tc = type_claim(cons)
    assert tc["claim"] == "CLASS" and [(c["S"], c["G"]) for c in tc["classes"]] == [(21, 30), (31, 36)], tc   # differ on k3 only
    relax[("a_4", "k3")] = ([[30, 2]], False)   # now k3 must stay rejected by this guard: constants 31..36
    tc = type_claim(decode([g], rd, base_ok, relax, tight, ["i1"], ["k1", "k2", "k3"])[0])
    assert tc["n_behaviours"] == 1 and (tc["classes"][0]["S"], tc["classes"][0]["G"]) == (31, 36) and tc["claim"] == "CLASS", tc
    rd["k4"], base_ok["k4"], relax[("a_4", "k4")] = {"a_4": [[35, 2]]}, True, ([[35, 2]], False)   # a negative at 35 pins the bound
    tc = type_claim(decode([g], rd, base_ok, relax, tight, ["i1"], ["k1", "k2", "k3", "k4"])[0])
    assert tc["claim"] == EXACT_ON_DEV and (tc["classes"][0]["S"], tc["classes"][0]["G"]) == (36, 36), tc
    # the same guard evaluated twice (two fields): the relaxed run shows a second evaluation at 20; a constant above 20 that
    # lets 36 through still rejects the second field, so it is undecided; a constant at or below 20 passes both
    relax2 = ([[36, 2], [20, 2]], True)
    assert predict(g, (0, 30), [[36, 2]], False, relax2, None)[0] is None
    assert predict(g, (0, 10), [[36, 2]], False, relax2, None) == (True, "relax")
    # nothing observed above the gap input: the class is open above, never EXACT
    one = {"i1": {"a_4": [[36, 2]]}}
    tc = type_claim(decode([g], one, {"i1": False}, {("a_4", "i1"): ([[36, 2]], True)}, {}, ["i1"], [])[0])
    assert tc["claim"] == "CLASS" and tc["classes"][0]["open"] == ["below"], tc
    assert type_claim([])["claim"] == "abstain"
    print("instrument self-test ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
