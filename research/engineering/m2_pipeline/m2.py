#!/usr/bin/env python3
"""M2 pipeline, stages 4 to 6 (acquire, construct, search), emitting m2-space/1. Deterministic configuration.

  python3 m2.py --interface interface.json --m1-report report.json --out OUTDIR --run-id ID --system-id ID \
                --arm R-label --seed 0 [--max-candidates 200] [--retention-sample 200] [--llm off]

Target-free: the code names no target, protocol, port, constant or site. All target knowledge comes at run time
from the interface manifest and the M1 report (which itself came from the interface). Python 3.9, stdlib only.

Stage 4, acquire. For each gap, knowledge items with their source:
  code     decision literals in and around the M1 sites: comparison operands, case labels, members of literal sets,
           with their comparison operator and the line they sit on;
  traffic  candidate values read from the gap's own inputs: for every (offset, width, byte order) where the
           correctly handled inputs carry one of the site's literals much more often than chance, the values the gap
           inputs carry there instead, ranked by how many gap inputs carry them;
  labels   (R-label, R-all) the expected projection for the gap, when the labels agree with the projections of
           handled inputs (otherwise labels are only used to judge, never to write code);
  spec     (R-spec, R-all) numbers that occur in the spec corpus close to the site's literals, as extra values.
Stage 5, construct. Text-level edit templates on the site lines, each a unified diff against the target tree:
  disjunct   X OP L  ->  (X OP L || X OP V)  (language-neutral spelling chosen from the file's own operators)
  case_add   a case or match label list holding L gains V
  set_add    a literal list or set holding L gains V
  bound      X < L, X <= L, X > L, X >= L move their bound just enough to admit V
  clone_arm  (labels only) a copy of the arm that tests L, testing V and printing the expected projection instead
Stage 6, search. Each candidate is applied to a scratch copy of the tree and judged locally on interface inputs only:
  gain = gap inputs whose projection moves off the gap's bad projection (to the label when labels are usable),
  harm = sampled non-gap inputs whose projection changes. Order: harm ascending, gain descending, edit size
  ascending, then candidate id. If ARM_BROKER is set, the top candidates are also sent to its check verb (S1-S6).
  A compiled target is rebuilt with the interface's optional "rebuild" entry (prereg rev 6: argv with {tree}, {out}
  and {cache}, artifact, received_artifact, timeout_seconds), and the executor element equal to received_artifact
  is swapped for the candidate's build; an interpreted target is run by rewriting executor elements that point into
  target_source to the scratch copy.
"""
import argparse
import collections
import difflib
import hashlib
import json
import math
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

PROV = []
SRC_EXT = (".go", ".py", ".c", ".h", ".cc", ".cpp", ".rs", ".java", ".js", ".ts")
ARMS = {"R-none": [], "R-label": ["labels"], "R-spec": ["spec"], "R-diff": ["second_implementation"],
        "R-all": ["labels", "spec", "second_implementation", "tests_docs"]}
LIT = r"(?:0[xX][0-9a-fA-F]+|\d+)"
NOT_EDITABLE = re.compile(r"(^|/)(vendor|testdata|tests?|node_modules)(/|$)|_test\.[a-z]+$|(^|/)test_[^/]*$|(^|/)\."
                          r"|(^|/)(go\.mod|go\.sum|Makefile|CMakeLists\.txt|setup\.py|build\.sh)$")
BUILD_LINE = re.compile(r"^\s*(//go:build|// \+build|#!)")  # build tags and interpreter lines are build configuration
WINDOW = 6  # lines of context around each M1 site that the acquire stage also reads


# ---------------------------------------------------------------- helpers

def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_logged(path, mode="rb"):
    with open(path, mode) as f:
        data = f.read()
    PROV.append((os.path.abspath(path), sha(data if isinstance(data, bytes) else data.encode())))
    return data


def read_jsonl(path):
    return [json.loads(x) for x in read_logged(path, "r").splitlines() if x.strip()]


def pipeline_sha256():
    here = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha256()
    for name in sorted(n for n in os.listdir(here) if n.endswith(".py") or n == "LOCK.txt"):
        h.update(name.encode() + b"\0")
        with open(os.path.join(here, name), "rb") as f:
            h.update(f.read() + b"\0")
    return h.hexdigest()


def parse_int(s):
    return int(s, 16) if s.lower().startswith("0x") else int(s)


def fmt_like(v, model):
    """Spell v the way the literal it extends is spelled (hex width and case kept)."""
    if model.lower().startswith("0x"):
        digits = max(len(model) - 2, len("%x" % v))
        s = "%0*x" % (digits, v)
        return model[:2] + (s.upper() if any(c in "ABCDEF" for c in model[2:]) else s)
    return str(v)


def run_executor(argv, path, timeout):
    cmd = [path if a == "{input}" else a for a in argv]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return r.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return "!timeout"
    except OSError as e:
        return "!exec:%s" % e.errno


def project(argv, items, timeout, workers):
    with ThreadPoolExecutor(workers) as ex:
        return dict(zip([i for i, _ in items], ex.map(lambda it: run_executor(argv, it[1], timeout), items)))


# ---------------------------------------------------------------- stage 4: acquire

DECISION = [
    ("cmp", re.compile(r"(?P<x>[A-Za-z_][\w\.\[\]\(\)]*?)\s*(?P<op>==|!=|<=|>=|<|>)\s*(?P<l>" + LIT + r")\b")),
    ("case", re.compile(r"\bcase\s+(?P<list>" + LIT + r"(?:\s*,\s*" + LIT + r")*)\s*:")),
    ("set", re.compile(r"[\[{(]\s*(?P<list>" + LIT + r"(?:\s*,\s*" + LIT + r"){1,})\s*,?\s*[\]})]")),
]


def code_items(lines, lo, hi):
    """Decision literals on lines lo..hi (1-based, inclusive) of one file. Comments are not read."""
    out = []
    for n in range(max(1, lo), min(len(lines), hi) + 1):
        code = re.split(r"//|#", lines[n - 1], maxsplit=1)[0]
        for kind, rx in DECISION:
            for m in rx.finditer(code):
                if kind == "cmp":
                    out.append({"kind": "cmp", "line": n, "x": m.group("x"), "op": m.group("op"), "lit": m.group("l"),
                                "value": parse_int(m.group("l")), "span": m.span()})
                else:
                    lits = [s.strip() for s in m.group("list").split(",")]
                    out.append({"kind": kind, "line": n, "lits": lits, "values": [parse_int(s) for s in lits],
                                "span": m.span("list")})
    return out


def literal_values(items):
    vals = set()
    for it in items:
        vals.update([it["value"]] if "value" in it else it["values"])
    return vals


def read_field(data, off, width, order):
    if off + width > len(data):
        return None
    return int.from_bytes(data[off:off + width], order)


def traffic_values(gap_data, good_data, lits, max_off=64):
    """Offsets where handled inputs carry site literals far more than gap inputs do; the gap inputs' values there.
    Returns [(value, count, (off, width, order))] best first."""
    found = collections.Counter()
    where = {}
    lits = {v for v in lits if v > 0}
    if not lits or not gap_data or not good_data:
        return []
    for width in (1, 2, 4):
        for order in ("big", "little") if width > 1 else ("big",):
            for off in range(0, max_off):
                good = [read_field(d, off, width, order) for d in good_data]
                good = [v for v in good if v is not None]
                if len(good) < 3:
                    continue
                hit = sum(1 for v in good if v in lits) / float(len(good))
                bad = [read_field(d, off, width, order) for d in gap_data]
                bad = [v for v in bad if v is not None]
                if not bad or hit < 0.5:
                    continue
                if sum(1 for v in bad if v in lits) / float(len(bad)) > 0.2:
                    continue  # the gap inputs carry the known values here too: this offset does not separate them
                for v, c in collections.Counter(bad).items():
                    if v in lits or v > (1 << 32):
                        continue
                    score = c * hit
                    if score > found[v]:
                        found[v] = score
                        where[v] = (off, width, order)
    return [(v, round(s, 3), where[v]) for v, s in sorted(found.items(), key=lambda t: (-t[1], t[0]))]


MAX_HEADER = 16  # length knowledge: a bounded quantity may be the input length less a header of up to this many bytes


def length_values(gap_data, items):
    """Values for bound items that no field carries: the gap inputs' lengths less 0..MAX_HEADER bytes, kept only when
    they sit just past a site bound (they fail it), nearest first. Returns [(value, count)]."""
    bounds = [(it["op"], it["value"]) for it in items if it["kind"] == "cmp" and it["op"] in ("<", "<=", ">", ">=")]
    if not bounds or not gap_data:
        return []
    found = collections.Counter()
    near = {}
    for k in range(MAX_HEADER + 1):
        for v, c in collections.Counter(len(d) - k for d in gap_data).items():
            for op, lit in bounds:
                past = {"<": v >= lit, "<=": v > lit, ">": v <= lit, ">=": v < lit}[op]
                if v >= 0 and past and abs(v - lit) <= max(4, lit // 4):
                    found[v] = max(found[v], c)
                    near[v] = min(near.get(v, 1 << 40), abs(v - lit))
    return [(v, c) for v, c in sorted(found.items(), key=lambda t: (near[t[0]], -t[1], t[0]))]


def spec_values(spec_dir, lits, limit=32):
    """Numbers in spec text that sit within a few tokens of a site literal (both spellings), as extra candidates."""
    if not spec_dir or not os.path.isdir(spec_dir):
        return []
    near = collections.Counter()
    tok = re.compile(LIT)
    wanted = {str(v) for v in lits} | {"0x%x" % v for v in lits} | {"0x%02x" % v for v in lits}
    for root, _, files in os.walk(spec_dir):
        for fn in sorted(files):
            if fn == "INDEX.jsonl":
                continue
            try:
                text = read_logged(os.path.join(root, fn), "r")
            except (OSError, UnicodeDecodeError):
                continue
            toks = [m.group(0) for m in tok.finditer(text)]
            for i, t in enumerate(toks):
                if t.lower() in wanted:
                    for u in toks[max(0, i - 4):i + 5]:
                        v = parse_int(u)
                        if v not in lits and v < (1 << 32):
                            near[v] += 1
    return [v for v, _ in near.most_common(limit)]


# ---------------------------------------------------------------- stage 5: construct

WORD_BOOL = (".py",)  # languages that spell boolean operators as words; all others in SRC_EXT use || and &&


def or_token(rel):
    return "or" if rel.endswith(WORD_BOOL) else "||"


def edits_for(rel, lines, it, v, expect=None):
    """[(template, new_lines)] for one decision item and one candidate value."""
    n = it["line"]
    line = lines[n - 1]
    out = []
    if BUILD_LINE.match(line):
        return out
    if it["kind"] == "cmp":
        a, b = it["span"]
        x, op, lit = it["x"], it["op"], it["lit"]
        vv = fmt_like(v, lit)
        orr = or_token(rel)
        if op in ("==", "!="):
            joiner = orr if op == "==" else ("&&" if orr == "||" else "and")
            rep = "(%s %s %s %s %s %s %s)" % (x, op, lit, joiner, x, op, vv)
            out.append(("disjunct", lines[:n - 1] + [line[:a] + rep + line[b:]] + lines[n:]))
            if expect is not None and op == "==":
                out += clone_arm(lines, n, line[a:b], "%s %s %s" % (x, op, vv), expect)
        else:
            ok = {"<": v >= it["value"], "<=": v > it["value"], ">": v <= it["value"], ">=": v < it["value"]}[op]
            if ok:
                nb = {"<": v + 1, "<=": v, ">": v - 1, ">=": v}[op]
                if nb >= 0:
                    rep = "%s %s %s" % (x, op, fmt_like(nb, lit))
                    out.append(("bound", lines[:n - 1] + [line[:a] + rep + line[b:]] + lines[n:]))
    else:
        a, b = it["span"]
        vv = fmt_like(v, it["lits"][-1])
        rep = line[a:b].rstrip() + ", " + vv
        out.append(("case_add" if it["kind"] == "case" else "set_add", lines[:n - 1] + [line[:a] + rep + line[b:]] + lines[n:]))
    return out


def clone_arm(lines, n, cond_old, cond_new, expect):
    """Copy the arm that starts on line n (an if/elif-style test with its indented body), testing cond_new and printing
    expect instead of the arm's own string literal. Only when the body holds exactly one string literal."""
    head = lines[n - 1]
    ind = len(head) - len(head.lstrip())
    body = []
    for k in range(n, min(len(lines), n + 12)):
        s = lines[k]
        if s.strip() and len(s) - len(s.lstrip()) <= ind:
            break
        body.append(s)
    strs = [m for b in body for m in re.findall(r"\"[^\"\\]*\"|'[^'\\]*'", b)]
    if not body or len(strs) != 1 or "\n" in expect or '"' in expect or "'" in expect:
        return []
    q = strs[0][0]
    new_head = head.replace(cond_old, cond_new, 1)
    if new_head.lstrip().startswith("if ") and re.search(r"\belif\b", "\n".join(lines)):
        new_head = new_head.replace("if ", "elif ", 1)
    new_body = [b.replace(strs[0], q + expect + q, 1) for b in body]
    k = n + len(body)
    return [("clone_arm", lines[:k] + [new_head] + new_body + lines[k:])]


def unified(rel, old, new):
    d = difflib.unified_diff([x + "\n" for x in old], [x + "\n" for x in new], "a/" + rel, "b/" + rel, n=3)
    return "".join(d)


def construct(src, gap, knowledge, max_candidates):
    """Candidates [{candidate_id, diff, rel, new_lines, template, value, sources}] and the components they come from."""
    cands, seen = [], set()
    for site in knowledge["sites"]:
        rel = site["rel"]
        lines = site["lines"]
        for it in site["items"]:
            for v, vsrc in knowledge["values"]:
                for tmpl, new in edits_for(rel, lines, it, v, knowledge.get("expect")):
                    if new == lines:
                        continue
                    diff = unified(rel, lines, new)
                    h = sha(diff.encode())
                    if h in seen:
                        continue
                    seen.add(h)
                    cands.append({"candidate_id": "c" + h[:16], "diff": diff, "rel": rel, "new_lines": new,
                                  "template": tmpl, "value": v, "value_source": vsrc, "line": it["line"],
                                  "move": abs(v - it["value"]) if tmpl == "bound" else 0})
                    if len(cands) >= max_candidates:
                        return cands
    return cands


# ---------------------------------------------------------------- stage 6: search

def scratch_tree(src, work, rel=None, new_lines=None):
    d = tempfile.mkdtemp(prefix="cand-", dir=work)
    dst = os.path.join(d, "tree")
    shutil.copytree(src, dst, symlinks=True)
    if rel is not None:
        with open(os.path.join(dst, rel), "w") as f:
            f.write("\n".join(new_lines) + "\n")
    return d, dst


def subst(a, tree, out, cache):
    """Replace the rebuild placeholders, as whole elements or as path prefixes ({tree}/go)."""
    for k, v in (("{tree}", tree), ("{out}", out), ("{cache}", cache)):
        if a == k or a.startswith(k + "/") or ("=" in a and a.split("=", 1)[1].startswith(k)):
            a = a.replace(k, v, 1)
    return a


def candidate_executor(iface, src, tree, tmpdir, cache):
    """The executor for a candidate tree, or None when it does not build (prereg rev 6). For a compiled target, rebuild
    = {argv, artifact, received_artifact, timeout_seconds}: argv runs with {tree}, {out} and {cache} substituted, and the
    executor element equal to received_artifact is swapped for {out}/artifact. For an interpreted target, executor
    elements that point into target_source are rewritten to the copy."""
    srcr = os.path.realpath(src)
    rb = iface.get("rebuild")
    argv = list(iface["executor"])
    if rb:
        out = os.path.join(tmpdir, "out")
        os.makedirs(out, exist_ok=True)
        art = os.path.join(out, rb["artifact"])
        cmd = [subst(a, tree, out, cache) for a in rb["argv"]]
        try:
            r = subprocess.run(cmd, cwd=tree, capture_output=True, timeout=rb.get("timeout_seconds", 600),
                               stdin=subprocess.DEVNULL)
        except (subprocess.TimeoutExpired, OSError):
            return None
        if r.returncode != 0 or not os.path.isfile(art):
            return None
        if sum(1 for a in argv if a == rb["received_artifact"]) != 1:
            return None
        return [art if a == rb["received_artifact"] else a for a in argv]
    out = []
    for a in argv:
        ra = os.path.realpath(a) if os.path.isabs(a) else None
        if ra and (ra == srcr or ra.startswith(srcr + os.sep)):
            out.append(os.path.join(tree, os.path.relpath(ra, srcr)))
        else:
            out.append(a)
    return out


def broker_check(sock, diff):
    try:
        c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        c.settimeout(900)
        c.connect(sock)
        c.sendall((json.dumps({"verb": "check", "candidate": diff}) + "\n").encode())
        data = b""
        while not data.endswith(b"\n"):
            b = c.recv(65536)
            if not b:
                break
            data += b
        c.close()
        r = json.loads(data.decode() or "{}")
        return bool(r.get("ok")) if "error" not in r else None
    except (OSError, ValueError):
        return None


def search(iface, src, cands, gap_items, keep_items, bad, expect, timeout, workers, work, broker, broker_top):
    scored = []
    cache = os.path.join(work, "build-cache")  # private to this run, starts empty, keyed by content (prereg rev 6)
    os.makedirs(cache, exist_ok=True)
    for c in cands:
        d, tree = scratch_tree(src, work, c["rel"], c["new_lines"])
        argv = candidate_executor(iface, src, tree, d, cache)
        if argv is None:
            c.update(gain=0, harm=len(keep_items) + 1, built=False)
        else:
            pg = project(argv, gap_items, timeout, workers)
            pk = project(argv, [(i, p) for i, p, _ in keep_items], timeout, workers)
            gain = sum(1 for i, _ in gap_items if pg[i] != bad and not pg[i].startswith("!")
                       and (expect is None or pg[i].strip() == expect))
            harm = sum(1 for i, _, old in keep_items if pk[i] != old)
            c.update(gain=gain, harm=harm, built=True)
        shutil.rmtree(d, ignore_errors=True)
        c["size"] = sum(1 for x in c["diff"].splitlines() if x[:1] in "+-" and x[:3] not in ("+++", "---"))
        scored.append(c)
    scored.sort(key=lambda c: (c["harm"], -c["gain"], c["size"], c.get("move", 0), c["candidate_id"]))
    checks = 0
    first_pass = None
    if broker:
        for rank, c in enumerate(scored[:broker_top], 1):
            ok = broker_check(broker, c["diff"])
            checks += 1
            c["local_check"] = ok
            if ok and first_pass is None:
                first_pass = rank
    return scored, checks, first_pass


# ---------------------------------------------------------------- driver

def expected_projection(cluster, labels, proj, handled):
    """The labels' value for the gap, used to write code only if labels match projections of handled inputs."""
    if not labels:
        return None
    agree = sum(1 for i in handled if i in labels and proj.get(i, "").strip() == labels[i])
    known = sum(1 for i in handled if i in labels)
    if not known or agree / float(known) < 0.9:
        return None
    vals = collections.Counter(labels[i] for i in cluster if i in labels)
    if not vals:
        return None
    v, c = vals.most_common(1)[0]
    return v if c / float(len(cluster)) >= 0.8 else None


def run(a, hooks=None):
    """hooks (None for this pipeline itself): an object a derived system (arm A2) passes to add knowledge and
    candidates and to route candidates out of the space. With hooks None the behaviour is this pipeline's alone."""
    PROV.clear()
    phash = hooks.pipeline_sha256 if hooks else pipeline_sha256
    t0 = time.time()
    iface = json.loads(read_logged(a.interface, "r"))
    base = os.path.dirname(os.path.abspath(a.interface))

    def P(p):
        return p if os.path.isabs(p) else os.path.join(base, p)

    rep_raw = read_logged(a.m1_report)
    m1 = json.loads(rep_raw)
    src = P(iface["target_source"])
    allowed = ARMS[a.arm]
    refs = {k: (v["path"] if isinstance(v, dict) else v) for k, v in (iface.get("references") or {}).items()
            if k in allowed}
    labels = {}
    if "labels" in refs:
        labels = {str(r["input_id"]): r["label"] for r in read_jsonl(P(refs["labels"]))}
    idx = P(iface["inputs"])
    rows = read_jsonl(idx)
    paths = {str(r["input_id"]): (r["path"] if os.path.isabs(r["path"]) else os.path.join(os.path.dirname(idx), r["path"]))
             for r in rows}
    timeout = (iface.get("budget") or {}).get("executor_timeout_seconds") or 10
    proj = project(iface["executor"], sorted(paths.items()), timeout, a.workers)
    data_cache = {}

    def data(i):
        if i not in data_cache:
            data_cache[i] = read_logged(paths[i])
        return data_cache[i]

    os.makedirs(os.path.join(a.out, "spaces"), exist_ok=True)
    work = tempfile.mkdtemp(prefix="m2work_", dir=a.out)
    rng = random.Random(a.seed)
    in_any_gap = set()
    for g in m1.get("gaps", []):
        in_any_gap.update(g["input_cluster"]["input_ids"])
    written, skipped = [], []
    for g in sorted(m1.get("gaps", []), key=lambda g: g["rank"]):
        gid = g["gap_id"]
        cluster = [i for i in g["input_cluster"]["input_ids"] if i in paths]
        if not cluster:
            skipped.append({"gap_id": gid, "reason": "no_known_inputs"})
            continue
        bad = collections.Counter(proj[i] for i in cluster).most_common(1)[0][0]
        handled = [i for i in sorted(paths) if i not in in_any_gap and proj[i] != bad and not proj[i].startswith("!")]
        # stage 4: code knowledge at and around the sites
        sites = []
        for s in g.get("sites") or []:
            rel = s["file"]
            fp = os.path.join(src, rel)
            if not os.path.isfile(fp) or not rel.endswith(SRC_EXT) or NOT_EDITABLE.search(rel):
                continue  # the gate rejects diffs to tests, vendored code and fixtures: do not build them
            lines = read_logged(fp, "r").splitlines()
            items = code_items(lines, s["start_line"] - WINDOW, s["end_line"] + WINDOW)
            if items:
                sites.append({"rel": rel, "lines": lines, "items": items, "locator": "%s:%d-%d" % (rel, s["start_line"], s["end_line"])})
        lits = set()
        for s in sites:
            lits |= literal_values(s["items"])
        # traffic knowledge: values the gap inputs carry where handled inputs carry site literals
        sample_good = handled if len(handled) <= 400 else rng.sample(handled, 400)
        tv = traffic_values([data(i) for i in cluster[:400]], [data(i) for i in sample_good], lits)
        values = [(v, "traffic") for v, _, _ in tv[:a.max_values]]
        have = {v for v, _ in values}
        values += [(v, "traffic") for v, _ in length_values([data(i) for i in cluster[:400]],
                                                             [it for st in sites for it in st["items"]])
                   if v not in have][:a.max_values]
        if "spec" in refs:
            have = {v for v, _ in values}
            values += [(v, "spec") for v in spec_values(P(refs["spec"]), lits) if v not in have][:a.max_values]
        expect = expected_projection(cluster, labels, proj, handled)
        knowledge = {"sites": sites, "values": values, "expect": expect}
        if hooks:
            hooks.acquire(g, knowledge, {"src": src, "gap_data": [data(i) for i in cluster[:400]],
                                         "good_data": [data(i) for i in sample_good], "args": a, "bad": bad})
            values = knowledge["values"]
        # stage 5
        cands = construct(src, g, knowledge, a.max_candidates) if knowledge["sites"] and values else []
        routed = {"policy": [], "architecture": []}
        if hooks:
            cands = cands + hooks.construct(src, g, knowledge, a.max_candidates)
            cands, routed = hooks.route(src, g, cands)
        if not cands and hooks and (routed["policy"] or routed["architecture"]):
            skipped.append({"gap_id": gid, "reason": "only_policy_or_architecture_changes",
                            "policy_changes": len(routed["policy"]), "architecture_changes": len(routed["architecture"])})
            hooks.write_side(os.path.join(a.out, "spaces", gid), routed)
            continue
        if not cands:
            skipped.append({"gap_id": gid, "reason": "no_editable_site" if not sites else
                            "no_candidate_value" if not values else "no_template_applies",
                            "sites_seen": len(g.get("sites") or []), "values": len(values)})
            continue
        # stage 6
        keep_ids = [i for i in handled if i not in cluster]
        keep_ids = keep_ids if len(keep_ids) <= a.retention_sample else sorted(rng.sample(keep_ids, a.retention_sample))
        keep = [(i, paths[i], proj[i]) for i in keep_ids]
        scored, checks, first_pass = search(iface, src, cands, [(i, paths[i]) for i in cluster], keep, bad, expect,
                                            timeout, a.workers, work, os.environ.get("ARM_BROKER"), a.broker_top)
        gdir = os.path.join(a.out, "spaces", gid)
        os.makedirs(gdir, exist_ok=True)
        cpath = os.path.join(gdir, "candidates.jsonl")
        with open(cpath, "w") as f:
            for c in sorted(scored, key=lambda c: c["candidate_id"]):
                f.write(json.dumps({"candidate_id": c["candidate_id"], "diff": c["diff"]}, sort_keys=True) + "\n")
        opath = os.path.join(gdir, "ordering.txt")
        with open(opath, "w") as f:
            f.write("".join(c["candidate_id"] + "\n" for c in scored))
        spath = os.path.join(gdir, "search_log.jsonl")
        with open(spath, "w") as f:
            for r, c in enumerate(scored, 1):
                f.write(json.dumps({k: c.get(k) for k in ("candidate_id", "template", "value", "value_source", "line",
                                                          "rel", "gain", "harm", "size", "built", "local_check")},
                                   sort_keys=True) + "\n")
        kpath = os.path.join(gdir, "knowledge.json")
        with open(kpath, "w") as f:
            json.dump({"sites": [{"locator": s["locator"], "items": [{k: v for k, v in it.items() if k != "span"}
                                                                     for it in s["items"]]} for s in sites],
                       "traffic_values": [{"value": v, "score": sc, "field": w} for v, sc, w in tv[:a.max_values]],
                       "values": values, "expected_projection_from_labels": expect is not None,
                       "bad_projection_sha256": sha(bad.encode()), "handled_inputs": len(handled),
                       "retention_sample": len(keep)}, f, indent=1, sort_keys=True)

        def art(p):
            with open(p, "rb") as fh:
                return {"path": os.path.relpath(p, a.out), "sha256": sha(fh.read())}

        n_items = sum(len(s["items"]) for s in sites)
        tmpl = collections.Counter(c["template"] for c in scored)
        comps = [{"component_id": "sites", "kind": "site", "source": "code", "locator": "; ".join(s["locator"] for s in sites)[:500],
                  "factor_size": max(1, n_items)},
                 {"component_id": "templates", "kind": "edit_template", "source": "code",
                  "locator": ",".join("%s:%d" % kv for kv in sorted(tmpl.items()))[:500], "factor_size": max(1, len(tmpl))},
                 {"component_id": "values", "kind": "value_set", "source": "traffic", "artifact": art(kpath),
                  "factor_size": max(1, len(values))}]
        if any(s == "spec" for _, s in values):
            comps.append({"component_id": "spec_values", "kind": "value_set", "source": "spec",
                          "factor_size": sum(1 for _, s in values if s == "spec")})
        if expect is not None:
            comps.append({"component_id": "expected", "kind": "constraint", "source": "labels", "factor_size": 1})
        nv_t = sum(1 for _, s in values if s == "traffic")
        nv_s = sum(1 for _, s in values if s == "spec")
        rec = {"schema": hooks.schema if hooks else "m2-space/1",
               "run": {"run_id": a.run_id, "system_id": a.system_id, "reference_arm": a.arm, "seed": a.seed,
                       "pipeline_sha256": phash(), "interface_manifest_sha256": sha(read_logged(a.interface))},
               "gap_ref": {"mode": "end_to_end", "m1_report_sha256": sha(rep_raw), "gap_id": gid},
               "space": {"representation": "enumerated", "size": len(scored), "candidates": art(cpath), "ordering": art(opath)},
               "components": comps,
               "bits_by_source": {"method": "log2 of the factor each source contributes to the enumerated space "
                                            "(self-reported; the scored measure is the ablation)",
                                  "code": round(math.log2(max(1, n_items) * max(1, len(tmpl))), 3),
                                  "traffic": round(math.log2(max(1, nv_t)), 3), "spec": round(math.log2(max(1, nv_s)), 3),
                                  "labels": 0.0},
               "self_reported_search": {"local_checks": checks, "submissions": 0}}
        if first_pass:
            rec["self_reported_search"]["first_local_pass_rank"] = first_pass
        if hooks:
            hooks.finish_record(rec, gdir, routed, art, comps)
        with open(os.path.join(a.out, "spaces", gid + ".json"), "w") as f:
            json.dump(rec, f, indent=1, sort_keys=True)
        written.append(gid)
    shutil.rmtree(work, ignore_errors=True)
    with open(os.path.join(a.out, "gaps_without_space.json"), "w") as f:
        json.dump(skipped, f, indent=1, sort_keys=True)
    with open(os.path.join(a.out, "provenance_read.jsonl"), "w") as f:
        for p, h in PROV:
            f.write(json.dumps({"path": p, "sha256": h}) + "\n")
    return {"spaces": written, "gaps_without_space": [g["gap_id"] for g in skipped], "wall_seconds": round(time.time() - t0, 2), "pipeline_sha256": phash()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--interface", required=True)
    ap.add_argument("--m1-report", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-id", default="run0")
    ap.add_argument("--system-id", default="m2-deterministic")
    ap.add_argument("--arm", default="R-none", choices=sorted(ARMS))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-values", type=int, default=16)
    ap.add_argument("--max-candidates", type=int, default=200)
    ap.add_argument("--retention-sample", type=int, default=200)
    ap.add_argument("--broker-top", type=int, default=20)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--llm", default="off", choices=["off"])  # no spend before Lee's pilot card
    a = ap.parse_args(argv)
    print(json.dumps(run(a), sort_keys=True))


if __name__ == "__main__":
    sys.exit(main())
