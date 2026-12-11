"""Threshold search: a probe-driven candidate generator (Astra P1, measured in rnd/astra_apply, PR #395 and #398).

On the localised sites, find every REJECTING guard: a line `if T1 || T2 || ... {` whose true branch returns
parsing.Malformed or parsing.Unsupported, where some term Ti is `LHS OP INT` with a side-effect-free LHS. One probe
build instruments all of them (each probe runs only when the terms before it are false, so it sees exactly the inputs
for which that term decides and evaluates nothing the guard itself would not). One replay of the gap's positives records
LHS per hit. Positives are the gap's own inputs plus, with labels supplied, the dev inputs whose label equals a gap
input's label. With labels withheld no label is read: the positives are the gap's own inputs only.

A positive must keep every term of a rejecting guard false. A term whose current constant makes it true for a positive
is a certified wrong guard, and the generator proposes only edits that make it false for every positive:
  x <  K, x <= K   lower bound: K = min(x) (or min(x) - 1), the tightest; then library values below it
  x >  K, x >= K   upper bound: K = max(x) (or max(x) + 1), the tightest; then library values above it
  x != K           accepted-value set: the positives' values plus K, as `x != a && x != b` (parenthesised inside an
                   `||` chain); a single positive value also gets the one-atom replacement
  x == K           not proposed (dropping a term is not a threshold move)
Positives only: a labelled negative bounds nothing, because another path can make an input malformed. Soundness holds
for "every positive fixed"; the dev check still judges each candidate (partial fixes pass it, see RESULTS_PROPOSALS).

Cost: one probe build and one replay of the positives, charged as ONE check by the driver (an observation or probe = 1).
Python 3.9, standard library only. Orders candidates; it changes no verification, criterion, floor or cap."""
import hashlib
import json
import os
import re
import subprocess
import tempfile

from run import operators as OP

IF_RE = re.compile(r"^(\s*)if (.+) \{\s*$")
TERM_RE = re.compile(r"^\s*(?P<lhs>.+?)\s*(?P<op>==|!=|<=|>=|<|>)\s*(?P<lit>0[xX][0-9a-fA-F]+|\d+)\s*$")
SAFE_LHS = re.compile(r"^[\w.()\[\]+\-* :&|^]+$")
CALL_RE = re.compile(r"([A-Za-z_][\w.]*)\s*\(")
SAFE_CALLS = {"len", "cap", "int", "int64", "uint", "uint8", "uint16", "uint32", "uint64", "byte",
              "binary.BigEndian.Uint16", "binary.BigEndian.Uint32", "binary.BigEndian.Uint64",
              "binary.LittleEndian.Uint16", "binary.LittleEndian.Uint32", "binary.LittleEndian.Uint64"}
REJECT_RE = re.compile(r"\breturn\b.*\bparsing\.(Malformed|Unsupported)\(")
PROBE_TAG = "EVOPROBE"
MAX_POSITIVES = 200
MAX_NEGATIVES = 400
EXACT_ON_DEV = "EXACT-on-dev (R)"
MAX_LIB = 8


def split_or(cond):
    """Top-level `||` terms of a Go condition, or None when it holds a top-level `&&` (then it is not a plain disjunction)."""
    terms, depth, cur, i = [], 0, "", 0
    while i < len(cond):
        c = cond[i]
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        if depth == 0 and cond.startswith("||", i):
            terms.append(cur)
            cur, i = "", i + 2
            continue
        if depth == 0 and cond.startswith("&&", i):
            return None
        cur += c
        i += 1
    terms.append(cur)
    return [t.strip() for t in terms]


INIT_RE = re.compile(r"^\s*(?P<vars>[\w\s,]+?)\s*:=\s*(?P<rhs>.+?)\s*$")


def split_init(cond):
    """(init statement or "", condition) of `if INIT; COND`. A side-effecting init (a call outside SAFE_CALLS, a channel
    receive) gives (None, None): the guard abstains."""
    depth, cut = 0, None
    for i, c in enumerate(cond):
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == ";" and depth == 0:
            cut = i
            break
    if cut is None:
        return "", cond
    init, rest = cond[:cut].strip(), cond[cut + 1:].strip()
    m = INIT_RE.match(init)
    if not m or "<-" in init or not safe_lhs(m.group("rhs")):
        return None, None
    return init, rest


def init_vars(init):
    m = INIT_RE.match(init or "")
    return [v.strip() for v in m.group("vars").split(",") if v.strip() and v.strip() != "_"] if m else []


def safe_lhs(lhs):
    return bool(SAFE_LHS.match(lhs)) and all(f in SAFE_CALLS for f in CALL_RE.findall(lhs))


def guards(path, lines, site_lines):
    """Eligible guard terms on the given 1-based lines: [{path, line, term, n_terms, terms, lhs, op, lit, k, indent}]."""
    out = []
    for n in site_lines:
        if n < 1 or n >= len(lines):
            continue
        m = IF_RE.match(lines[n - 1].split("//", 1)[0].rstrip())
        if not m or not REJECT_RE.search(lines[n]):
            continue
        init, cond = split_init(m.group(2))
        if init is None:
            continue
        terms = split_or(cond)
        if not terms:
            continue
        for i, t in enumerate(terms):
            tm = TERM_RE.match(t)
            if not tm or not safe_lhs(tm.group("lhs")):
                continue
            out.append({"path": path, "line": n, "term": i, "terms": terms, "lhs": tm.group("lhs"), "op": tm.group("op"),
                        "lit": tm.group("lit"), "k": OP.parse_lit(tm.group("lit")), "indent": m.group(1), "init": init})
    return out


def probe_id(g):
    return "%s_%d_%d" % (re.sub(r"\W", "_", g["path"]), g["line"], g["term"])


def probe_edits(files, gs):
    """{path: new text} with one probe line inserted above each guarded `if`. A probe for term i runs only when terms 0..i-1
    are false, so the probe never evaluates an expression the guard would have short-circuited."""
    by_file = {}
    for g in gs:
        by_file.setdefault(g["path"], []).append(g)
    out = {}
    for path, lst in by_file.items():
        lines = files[path].split("\n")
        for g in sorted(lst, key=lambda g: (-g["line"], -g["term"])):
            pr = "println(\"%s%s\", int64(%s))" % (PROBE_TAG, probe_id(g), g["lhs"])
            before = g["terms"][:g["term"]]
            if g.get("init"):   # same init, so the probe sees the guard's own variables; `_ = v` keeps Go's unused-variable rule quiet
                use = "".join("_ = %s; " % v for v in init_vars(g["init"]))
                stmt = "if %s; %s { %s%s }" % (g["init"], "!(%s)" % " || ".join(before) if before else "true", use, pr)
            else:
                stmt = "if !(%s) { %s }" % (" || ".join(before), pr) if before else pr
            lines.insert(g["line"] - 1, g["indent"] + stmt)
        out[path] = "\n".join(lines)
    return out


HIT_RE = re.compile(PROBE_TAG + r"(\S+) (-?\d+)")


def parse_hits(stderr):
    hits = {}
    for m in HIT_RE.finditer(stderr or ""):
        hits.setdefault(m.group(1), []).append(int(m.group(2)))
    return hits


def _int_lib(lib):
    out = {}
    for t, c in (lib or {}).items():
        try:
            v = OP.parse_lit(t)
        except ValueError:
            continue
        if isinstance(v, int):
            out[v] = max(out.get(v, 0), c)
    return out


def proposals(g, xs, lib):
    """[(new condition, value, kind)] for one violated guard term given the positives' values xs."""
    op, k, lit, lhs = g["op"], g["k"], g["lit"], g["lhs"]
    viol = [x for x in xs if OP_FN[op](x, k)]
    if not viol:
        return []
    ilib = _int_lib(lib)

    def term_cond(new_term):
        ts = list(g["terms"])
        ts[g["term"]] = new_term
        return (g["init"] + "; " if g.get("init") else "") + " || ".join(ts)
    out = []
    if op in ("<", "<=", ">", ">="):
        lo = op in ("<", "<=")
        tight = (min(xs) if op == "<" else min(xs) - 1) if lo else (max(xs) if op == ">" else max(xs) + 1)
        if tight < 0:
            return []
        ok = [v for v in ilib if (v <= tight if lo else v >= tight) and v != tight and v != k and v >= 0]
        ok.sort(key=lambda v: (-ilib[v], abs(v - tight), v))
        for v in [tight] + ok[:MAX_LIB]:
            nv = OP.fmt_like(v, lit)
            if nv is not None:
                out.append((term_cond("%s %s %s" % (lhs, op, nv)), v, "bound"))
    elif op == "!=":
        vals = sorted(set(xs) | {k})
        if all(v >= 0 for v in vals) and len(vals) <= 16:
            chain = " && ".join("%s != %s" % (lhs, OP.fmt_like(v, lit)) for v in vals)
            out.append((term_cond(chain if len(g["terms"]) == 1 else "(%s)" % chain), vals, "value_set"))
            if len(set(xs)) == 1:
                out.append((term_cond("%s != %s" % (lhs, OP.fmt_like(xs[0], lit))), xs[0], "replace"))
    return out


OP_FN = {">": lambda x, k: x > k, ">=": lambda x, k: x >= k, "<": lambda x, k: x < k, "<=": lambda x, k: x <= k,
         "!=": lambda x, k: x != k, "==": lambda x, k: x == k}


def reach_counts(gs, per_input, status, input_set, labels):
    """PR probe-reach (REACH_RULE.md, record-only, counts only). gs: the probed guard terms; per_input {input_id: parse_hits(stderr)}
    over the replayed inputs; status {input_id: hit|no-hit|TIMEOUT|CRASH}. reached = some input printed a line for the term (it was
    evaluated); term_true = some printed value makes THIS term true under its own operator and constant (per term, not "the guard
    rejects"); never_reached = no line from any replayed input (firm only when unresolved = 0: dev traffic only, not "unreachable")."""
    reached = term_true = 0
    for g in gs:
        pid, fn = probe_id(g), OP_FN[g["op"]]
        xs = [x for h in per_input.values() for x in h.get(pid, [])]
        if xs:
            reached += 1
            if any(fn(x, g["k"]) for x in xs):
                term_true += 1
    c = status_counts({i: status[i] for i in per_input if i in status})
    return {"guards": len(gs), "reached": reached, "term_true": term_true, "reached_never_term_true": reached - term_true,
            "never_reached": len(gs) - reached, "inputs": len(per_input), "unresolved": c[STATUS_TIMEOUT] + c[STATUS_CRASH],
            "timeout": c[STATUS_TIMEOUT], "crash": c[STATUS_CRASH], "input_set": input_set, "labels": labels}


def suspect(g, per_input, gap_ids, other_gaps=frozenset()):
    """A guard term is SUSPECT when some gap input makes it true (it rejects a broken input) and no other positive does
    (the inputs the detector already gets right pass it). A term that also rejects correctly handled positives is a
    guard on another path, such as another family's validator that the input is tried against, and is not proposed.
    Inputs of OTHER observed gaps are wrong today too (one knockout can split its inputs over several M1 gaps), so they
    are not counted as correctly handled."""
    pid, op, k = probe_id(g), OP_FN[g["op"]], g["k"]
    gap_true = any(op(x, k) for i in gap_ids for x in per_input.get(i, {}).get(pid, []))
    ok_true = any(op(x, k) for i, h in per_input.items() if i not in gap_ids and i not in other_gaps for x in h.get(pid, []))
    return gap_true and not ok_true


def edits(files, gs, hits, lib, per_input=None, gap_ids=None, other_gaps=frozenset()):
    """Edits (path, old line, new line, meta) for every guard term the positives contradict (and, given per-input hits and
    the gap's inputs, only for SUSPECT terms)."""
    out = []
    for g in gs:
        xs = hits.get(probe_id(g)) or []
        if not xs:
            continue
        if per_input is not None and not suspect(g, per_input, set(gap_ids or ()), other_gaps):
            continue
        lines = files[g["path"]].split("\n")
        old = lines[g["line"] - 1]
        m = IF_RE.match(old.split("//", 1)[0].rstrip())
        for cond, v, kind in proposals(g, xs, lib):
            new = old.replace(m.group(2), cond, 1)
            if new == old:
                continue
            out.append({"path": g["path"], "line": g["line"], "old": old, "new": new, "template": "threshold_search",
                        "value": v, "value_source": "probe", "kind": kind, "lib_freq": 0,
                        "probe": {"term": g["term"], "op": g["op"], "k": g["k"], "n_hits": len(xs), "x_min": min(xs), "x_max": max(xs)}})
    return out


def positives(ad, m1, labels="supplied"):
    """Gap inputs plus (labels supplied only) the dev inputs that carry a gap input's label, sorted, capped."""
    gin = list(ad._gap_ids(m1)) if hasattr(ad, "_gap_ids") else []
    by_id = getattr(ad, "by_id", {})
    if labels != "supplied":   # withheld: no supplied label may choose the probe inputs
        return sorted(i for i in gin if i in by_id)[:MAX_POSITIVES]
    labs = {by_id[i].get("label") for i in gin if i in by_id and by_id[i].get("label")}
    ids = set(i for i in gin if i in by_id) | {m["input_id"] for m in getattr(ad, "meta", []) if m.get("label") in labs}
    return sorted(ids)[:MAX_POSITIVES]


DEFAULT_TIMEOUT = 60   # seconds per input, the value before PR A; the default behaviour is unchanged
STATUS_HIT, STATUS_NO_HIT, STATUS_TIMEOUT, STATUS_CRASH = "hit", "no-hit", "TIMEOUT", "CRASH"


def status_counts(status):
    """{hit, no-hit, TIMEOUT, CRASH: n} over a {input_id: status} map (counts only)."""
    return {s: sum(1 for v in status.values() if v == s) for s in (STATUS_HIT, STATUS_NO_HIT, STATUS_TIMEOUT, STATUS_CRASH)}


def replay_stderr(ad, artifact, ids, timeout=DEFAULT_TIMEOUT, status=None):
    """{input_id: stderr} replaying each input alone through a probe build (so each hit belongs to one input).
    `status`, if a dict, is filled with {input_id: hit | no-hit | TIMEOUT}: a timed-out replay still returns "" in the result
    (as before), but is no longer indistinguishable from a no-hit there. Without `status` nothing else changes."""
    from adapter.protocol import frames as FR, observe as OB
    out = {}
    with open(OB.content_for(artifact), "rb") as f:
        pack = f.read()
    with tempfile.TemporaryDirectory(prefix="evo_probe_") as tmp:
        with open(os.path.join(tmp, "content.json"), "wb") as f:
            f.write(pack)
        for iid in ids:
            c = FR.to_session_case(iid, ad._input_bytes(iid))
            if c is None:
                continue
            cp = os.path.join(tmp, "cases.json")
            with open(cp, "w") as f:
                json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": [c]}, f)
            try:
                p = subprocess.run([artifact, "replay", "--cases", cp, "--out", os.path.join(tmp, "r.json")],
                                   capture_output=True, text=True, timeout=timeout, check=False)
                out[iid] = p.stderr
                if status is not None:
                    # hit: a probe line was printed; CRASH: a non-zero exit with no hit; no-hit: a clean exit with none
                    status[iid] = STATUS_HIT if parse_hits(p.stderr) else (STATUS_CRASH if p.returncode != 0 else STATUS_NO_HIT)
            except subprocess.TimeoutExpired:
                out[iid] = ""
                if status is not None:
                    status[iid] = STATUS_TIMEOUT
    return out


def negatives(ad, m1, labels, exclude):
    """Inputs for G (typed admission, record-only): dev inputs outside every observed gap and outside the positives. With
    labels supplied, only those whose supplied label is a rejection ("!..."); withheld: no label is read (the replay's own
    attribution, a guard term that rejects the input on the probe build, decides). Sorted by id, capped."""
    by_id = getattr(ad, "by_id", {})
    ids = [i for i in sorted(by_id) if i not in exclude]
    if labels == "supplied":
        ids = [i for i in ids if str(by_id[i].get("label") or "").startswith("!")]
    return ids[:MAX_NEGATIVES]


def type_term(op, pos, neg):
    """The sound type of one guard term's repair, record-only. pos: the values the positives showed at the term (each must
    be ACCEPTED: the term false); neg: the values at which the term rejected a negative on the probe build (each must stay
    rejected). S = the constants the positives allow, G = the constants the negatives allow; the consistent set is S & G.
    One constant left: EXACT-on-dev (R) (dev-indistinguishable, not "correct"); several or an open side: CLASS; none:
    abstain. Value sets (`!=`) are never one program (every unseen value is free): CLASS, or abstain on a conflict."""
    pos, neg = sorted(set(pos)), sorted(set(neg))
    if op == "!=":
        clash = sorted(set(pos) & set(neg))
        return {"claim": "abstain" if clash else "CLASS", "must_accept": pos, "must_reject": neg, "conflict": clash}
    lo = hi = None
    if op == ">":
        lo, hi = (max(pos) if pos else None), (min(neg) - 1 if neg else None)
    elif op == ">=":
        lo, hi = (max(pos) + 1 if pos else None), (min(neg) if neg else None)
    elif op == "<":
        lo, hi = (max(neg) + 1 if neg else None), (min(pos) if pos else None)
    elif op == "<=":
        lo, hi = (max(neg) if neg else None), (min(pos) - 1 if pos else None)
    else:
        return {"claim": "abstain", "reason": "operator %s" % op}
    if lo is not None and hi is not None and lo > hi:
        return {"claim": "abstain", "lo": lo, "hi": hi, "reason": "positives and negatives conflict"}
    if lo is not None and lo == hi:
        return {"claim": EXACT_ON_DEV, "lo": lo, "hi": hi}
    return {"claim": "CLASS", "lo": lo, "hi": hi}


BOUND_OPS = (">", ">=", "<", "<=")


def relax_to(op, v):
    """The constant at which the term no longer rejects the value v (a negative's value), the bound side kept."""
    return {">": v, ">=": v + 1, "<": v, "<=": v - 1}[op]


def still_rejected(op, neg, admitted):
    """The negative values the term still rejects at the admitted constant (all of them when it is unknown)."""
    if not isinstance(admitted, int):
        return sorted(set(neg))
    rej = {">": lambda v: v > admitted, ">=": lambda v: v >= admitted, "<": lambda v: v < admitted, "<=": lambda v: v <= admitted}[op]
    return sorted(v for v in set(neg) if rej(v))


def nearest_first(op, neg):
    """Negative values, the one closest to the positives first (the first that binds is the bound)."""
    return sorted(set(neg), reverse=op in ("<", "<="))


def term_line(line, t, c):
    """`line` (the guard as it reads now) with term t's constant set to c, in the literal's own format; None if it cannot."""
    m = IF_RE.match(line.split("//", 1)[0].rstrip())
    nv = OP.fmt_like(c, t["lit"]) if c >= 0 else None
    if not m or nv is None:
        return None
    ts = list(t["terms"])
    ts[t["term"]] = "%s %s %s" % (t["lhs"], t["op"], nv)
    cond = (t["init"] + "; " if t.get("init") else "") + " || ".join(ts)
    return line.replace(m.group(2), cond, 1)


def search(ad, sites, m1, lib, file_text, unified, runner=None, max_guards=64, labels="supplied", typing=False, probe_status=False, timeout=DEFAULT_TIMEOUT):
    """Run the threshold search over the localised sites. Returns (edits, info). `unified(path, old_text, new_text)` makes a
    unified diff; `runner(diff, ids)` -> {id: stderr} (default: build with the adapter, replay each input alone).
    info: {eligible, probed, positives, violated, probe_built} (probe_built False means no check was spent)."""
    files, gs = {}, []
    for s in sites:
        rel = s.get("path") or s["file"]
        if rel not in files:
            try:
                files[rel] = file_text(rel)
            except (OSError, ValueError):
                files[rel] = ""
        for g in guards(rel, files[rel].split("\n"), range(s["start_line"], s["end_line"] + 1)):
            if not any(probe_id(g) == probe_id(h) for h in gs):
                gs.append(g)
    gs = gs[:max_guards]
    info = {"eligible": len(gs), "positives": 0, "violated": 0, "probe_built": False}
    if not gs:
        return [], info
    ids = positives(ad, m1, labels)
    info["positives"] = len(ids)
    if not ids:
        return [], info
    new = probe_edits(files, gs)
    diff = "".join(unified(p, files[p], new[p]) for p in sorted(new))
    info["probe_diff_sha256"] = hashlib.sha256(diff.encode("utf-8")).hexdigest()
    if runner is None:
        def runner(d, ii):
            b = ad.build(d)
            if not b.get("ok"):
                return None
            info["probe_artifact_sha256"] = b.get("artifact_sha256")   # the probe build, hashed in the ledger record
            if probe_status:
                st = {}
                res = replay_stderr(ad, b["artifact"], ii, timeout=timeout, status=st)
                info["_probe_status"] = st
                return res
            return replay_stderr(ad, b["artifact"], ii, timeout=timeout)
    gin = set(ad._gap_ids(m1)) if hasattr(ad, "_gap_ids") else set()
    # the inputs of every other gap of the adapter's last M1 report (the detector gets those wrong today as well)
    other = {i for g in (getattr(ad, "report", None) or {}).get("gaps") or [] for i in (g.get("input_cluster") or {}).get("input_ids") or []} - gin
    negs = negatives(ad, m1, labels, gin | other | set(ids)) if typing else []
    errs = runner(diff, ids + negs)   # the negatives (typing only) ride on the same probe build and the same replay batch
    # popped by the driver before logging (--meters): one build, one replay per input (negatives included), the values printed
    info["_meters"] = {"builds": 1, "replays": len(ids) + len(negs), "observed_values": sum(len(v) for x in (errs or {}).values() for v in parse_hits(x).values())}
    if errs is None:
        info["probe_error"] = "probe build failed"
        return [], info
    info["probe_built"] = True
    if probe_status and "_probe_status" in info:   # opt-in: counts only in the ledger (the per-input map is popped by the driver)
        info["probe_status"] = status_counts(info["_probe_status"])
        info["probe_timeout_s"] = timeout
    hits, per_input = {}, {}
    for iid in ids:
        per_input[iid] = parse_hits(errs.get(iid, ""))
        for pid, xs in per_input[iid].items():
            hits.setdefault(pid, []).extend(xs)
    if probe_status and "_probe_status" in info:   # opt-in (REACH_RULE.md): aggregate counts over the gap's positives, no names
        info["probe_reach"] = reach_counts(gs, per_input, info["_probe_status"], "gap positives", labels)
    info["other_gap_inputs"] = len(other & set(ids))
    out = edits(files, gs, hits, lib, per_input, gin, other)
    # suspect guard sites, with or without a proposal: the route search (run/route.py) reads them
    info["suspects"] = sorted({(g["path"], g["line"]) for g in gs if hits.get(probe_id(g)) and suspect(g, per_input, gin, other)})
    info["violated"] = len({(e["path"], e["line"], e["probe"]["term"]) for e in out})
    info["hit_sites"] = len(hits)
    if typing:   # popped by the driver before logging: per proposed term, the values that make S and G
        neg_true = {}
        for iid in negs:
            for pid, xs in parse_hits(errs.get(iid, "")).items():
                neg_true.setdefault(pid, []).extend(xs)
        terms = {}
        for e in out:
            g = next(h for h in gs if (h["path"], h["line"], h["term"]) == (e["path"], e["line"], e["probe"]["term"]))
            pid = probe_id(g)
            terms[pid] = {"path": g["path"], "line": g["line"], "term": g["term"], "op": g["op"], "k": g["k"],
                          "lhs": g["lhs"], "lit": g["lit"], "terms": g["terms"], "init": g.get("init") or "",
                          "pos": sorted({x for i in ids if i not in other for x in per_input[i].get(pid, [])}), "neg": sorted({x for x in neg_true.get(pid, []) if OP_FN[g["op"]](x, g["k"])})}
        info["_typing"] = {"terms": terms, "n_negatives": len(negs), "negatives_by": "supplied rejection label" if labels == "supplied" else "label-free"}
    return out, info
