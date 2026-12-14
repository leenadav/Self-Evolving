"""HANG-1 classification (rules: triage_plan/hang_1/HANG_RULES.md). Report-only, dev: this tool picks no lever.

Pure functions, so they can be tested on synthetic fixtures; the run driver (builds, replays, signals) stays in the project files.
"Did not terminate within 50 s" is not "infinite" and not "does not terminate": the rules cannot tell an endless loop from a very
long computation. The thresholds (CPU share 0.8 / 0.2, 50 s, 600 s, samples at 6/12/24 s, load 3) are fixed before any run and
are not changed after seeing counts.
  pick_inputs(hanging_idx)                          the 3 probed inputs: 0-based indexes 0, n//2, n-1 of the hanging inputs
  parse_dump(text, edited_file, func_lo, func_hi)  Go SIGQUIT goroutine dump -> goroutines with state and frame flags
  classify_input(build_ok, terminated, cpu_share, dump)   one probed input -> H4/H1/H2/H3/H5 (first match H4, H1, H2, H3, H5)
  classify_candidate(build_ok, input_classes)       2 of 3 inputs must agree, else H5 with the votes
  enclosing_func(src, line) / prescreen(src, line, old_line, new_line)   edit shape (line offset) and the L1-L3 columns
  opaque_files(rows)                                replace file basenames by f01..fNN (the map stays INTERNAL-ONLY)
  report(rows)                                      class counts with the n classified; no constants, file names or source text
Python 3.9, standard library only.
  python3 hang_census.py --self-test
  python3 hang_census.py --timeout-summary RUN_JSONL   per-gap replay_timeout counts and recorded limits (see timeout_summary.py)
"""
import re
import sys

CLASSES = ("H4", "H1", "H2", "H3", "H5")
BUSY, IDLE, LOAD_MAX = 0.8, 0.2, 3.0
# rules rev 2 (changed after cell c01 was seen, CF-accepted): Go's SIGQUIT handler preempts a CPU-bound goroutine to print the
# stacks, so it can show "runnable" instead of "running". H1 accepts these two states only; wait states stay H2.
BUSY_STATES = ("running", "runnable")
HEADER = ("dev, R, SELECTED-ON (the 13 timed out), one gap; report-only, no lever; class counts are not a ranking of causes. "
          "'Did not terminate within 50 s' is not 'infinite': the rules cannot tell an endless loop from a very long computation. "
          "Thresholds were fixed before any run and not changed after seeing counts.")
WAIT_STATES = ("IO wait", "chan receive", "chan send", "select", "sleep", "semacquire", "syscall", "sync.Cond.Wait",
               "sync.Mutex.Lock", "sync.WaitGroup.Wait", "sync.RWMutex.Lock", "sync.RWMutex.RLock")
# frames that do not count as detector code: runtime, startup, the replay harness's case loading and JSON
NON_DETECTOR = (re.compile(r"/src/runtime/"), re.compile(r"/src/(encoding/json|os|io|bufio|syscall|internal/poll|sync)/"),
                re.compile(r"/cmd/[^/]+/"), re.compile(r"/internal/ojson/"), re.compile(r"/internal/replay/"))
# goroutine headers: "goroutine 7 [running]:" and the newer "goroutine 7 gp=0x.. m=0 mp=0x.. [running]:"; frame lines may end
# with " +0x21" and, in crash/system tracebacks, " fp=0x.. sp=0x.. pc=0x.."
_G = re.compile(r"^goroutine (\d+)(?: [^\[]*)? \[([^\],]+)(?:, [^\]]*)?\]:")
_F = re.compile(r"^\s+(\S+\.go):(\d+)(?:\s.*)?$")


def _detector(path):
    return "/go/internal/" in path and not any(p.search(path) for p in NON_DETECTOR)


def parse_dump(text, edited_file, func_lo, func_hi):
    """Goroutines of a Go traceback: [{id, state, frames[(file, line)], in_edited, in_detector}]. edited_file is matched as a
    path suffix; func_lo..func_hi is the edited function's line range on the candidate tree."""
    out, cur = [], None
    for line in text.splitlines():
        m = _G.match(line)
        if m:
            cur = {"id": int(m.group(1)), "state": m.group(2).strip(), "frames": []}
            out.append(cur)
            continue
        f = _F.match(line)
        if f and cur is not None:
            cur["frames"].append((f.group(1), int(f.group(2))))
    for g in out:
        g["in_edited"] = any(p.endswith(edited_file) and func_lo <= n <= func_hi for p, n in g["frames"])
        g["in_detector"] = any(_detector(p) for p, _ in g["frames"])
    return out


def _waiting(state):
    return any(state.startswith(w) for w in WAIT_STATES)


def pick_inputs(hanging_idx):
    """The probed inputs (rules step 2, CF condition 4): the hanging inputs in the loop's input order, 0-based indexes 0, n//2 and
    n-1, n = len(hanging_idx); an index picked twice (n < 3) counts once."""
    n = len(hanging_idx)
    if n == 0:
        return []
    out = []
    for k in (0, n // 2, n - 1):
        if hanging_idx[k] not in out:
            out.append(hanging_idx[k])
    return out


def classify_input(build_ok, terminated, cpu_share, dump, load_affected=False):
    """One probed input. dump = parse_dump(...) of the P-stack run (empty if the process had already exited). load_affected: the
    load average was above LOAD_MAX during the P-stack, so the CPU share is not used for H1/H2 (the input falls to H5)."""
    if not build_ok or (dump and not any(g["in_detector"] for g in dump)):
        return "H4"
    if not terminated and not load_affected:
        det = [g for g in dump if g["in_detector"]]
        if cpu_share is not None and cpu_share >= BUSY and any(g["in_edited"] and g["state"] in BUSY_STATES for g in det):
            return "H1"
        if cpu_share is not None and cpu_share <= IDLE and det and all(_waiting(g["state"]) for g in det):
            return "H2"
    if terminated:
        return "H3"
    return "H5"


def classify_candidate(build_ok, input_classes):
    """2 of 3 agreement (rules step 4); a failed build is H4 without inputs; no valid input (every pick dropped by the baseline
    control) is H5 with votes {"no valid input": 0}. With fewer than 3 valid inputs every one must agree (1 of 1, 2 of 2); the
    report carries the count of valid inputs."""
    if not build_ok:
        return "H4", {}
    if not input_classes:
        return "H5", {"no valid input": 0}
    votes = {}
    for c in input_classes:
        votes[c] = votes.get(c, 0) + 1
    need = 2 if len(input_classes) >= 3 else len(input_classes)
    best = [c for c in CLASSES if votes.get(c, 0) >= need]
    return (best[0] if best else "H5"), votes


def _strip(line):
    """Drop string literals and // comments so braces and keywords inside them do not count."""
    line = re.sub(r'"(\\.|[^"\\])*"|`[^`]*`|\'(\\.|[^\'\\])*\'', '""', line)
    return line.split("//", 1)[0]


def enclosing_func(src, line):
    """(first, last) 1-based lines of the top-level func that contains `line`, or None."""
    lines = src.splitlines()
    start, depth = None, 0
    for i, raw in enumerate(lines, 1):
        s = _strip(raw)
        if depth == 0 and re.match(r"^func\b", s):
            start = i
        depth += s.count("{") - s.count("}")
        if start is not None and depth == 0 and ("}" in s or "{" in s):
            if start <= line <= i:
                return (start, i)
            start = None
    return None


def _for_blocks(lines, lo, hi):
    """[(header_line, body_first, body_last, loop_vars)] for every `for` statement in lines lo..hi (1-based)."""
    out = []
    for i in range(lo, hi + 1):
        s = _strip(lines[i - 1])
        m = re.match(r"^\s*for\b(.*)\{\s*$", s)
        if not m:
            continue
        header = m.group(1)
        vars_ = set()
        hm = re.match(r"\s*([A-Za-z_]\w*)(?:\s*,\s*([A-Za-z_]\w*))?\s*:?=", header)
        if hm:
            vars_.update(v for v in hm.groups() if v and v != "_")
        depth, j = 0, i
        while j <= hi:
            t = _strip(lines[j - 1])
            depth += t.count("{") - t.count("}")
            if depth == 0:
                break
            j += 1
        for k in range(i + 1, j):
            am = re.match(r"^\s*([A-Za-z_]\w*)\s*(?:\+\+|--|[-+*/]?=|:=)", _strip(lines[k - 1]))
            if am:
                vars_.add(am.group(1))
        out.append((i, i + 1, j - 1, vars_))
    return out


def _changed_literal(old_line, new_line):
    """The token of old_line that the edit replaced (by common prefix/suffix), stripped; '' if none."""
    a, b = old_line, new_line
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    q = 0
    while q < min(len(a), len(b)) - p and a[len(a) - 1 - q] == b[len(b) - 1 - q]:
        q += 1
    return a[p:len(a) - q].strip()


def prescreen(src, line, old_line, new_line):
    """Descriptive columns on the D0 file `src` (edited at 1-based `line`): offset from the enclosing func, L1 (for header),
    L2 (inside a for body), L3 (the replaced literal compared with a loop or index variable on that line, by text)."""
    fr = enclosing_func(src, line)
    if fr is None:
        return {"offset": None, "L1": False, "L2": False, "L3": False}
    lines = src.splitlines()
    blocks = _for_blocks(lines, fr[0], fr[1])
    L1 = any(h == line for h, _, _, _ in blocks)
    inside = [b for b in blocks if b[1] <= line <= b[2]]
    L2 = bool(inside)
    lit = _changed_literal(old_line, new_line)
    s = _strip(old_line)
    cmp_ = re.search(r"(<=|>=|==|!=|<|>)", s) is not None
    cand_vars = set()
    for b in blocks:
        if b[0] == line or b[1] <= line <= b[2]:
            cand_vars |= b[3]
    L3 = bool(lit) and cmp_ and any(re.search(r"\b%s\b" % re.escape(v), s) for v in cand_vars)
    return {"offset": line - fr[0], "L1": L1, "L2": L2, "L3": L3}


_GOFILE = re.compile(r"[A-Za-z0-9_.-]+\.go\b")


def opaque_files(rows):
    """Replace every Go file basename in the rows (any string value, at any depth) with an opaque id f01..fNN, in order of first
    appearance. Returns (new rows, {basename: id}); the map is INTERNAL-ONLY (basenames can carry family names)."""
    fmap = {}

    def sub(v):
        if isinstance(v, str):
            return _GOFILE.sub(lambda m: fmap.setdefault(m.group(0), "f%02d" % (len(fmap) + 1)), v)
        if isinstance(v, list):
            return [sub(x) for x in v]
        if isinstance(v, dict):
            return {k: sub(x) for k, x in v.items()}
        return v
    return [sub(r) for r in rows], fmap


def report(rows):
    """rows: [{id8, operator, offset, class, votes, evidence, L1, L2, L3}] (class "not rebuilt" for a candidate that did not
    rebuild). Refuses a row that still holds a Go file name (run opaque_files first). Counts are over the classified rows."""
    for r in rows:
        if _GOFILE.search(repr(r)):
            raise ValueError("row %s holds a Go file name; use opaque_files" % r.get("id8"))
    done = [r for r in rows if r["class"] in CLASSES]
    counts = {c: 0 for c in CLASSES}
    for r in done:
        counts[r["class"]] += 1
    return {"header": HEADER, "n_candidates": len(rows), "n_classified": len(done),
            "not_rebuilt": [r.get("id8") for r in rows if r["class"] == "not rebuilt"], "class_counts": counts,
            "L1": sum(1 for r in done if r.get("L1")), "L2": sum(1 for r in done if r.get("L2")),
            "L3": sum(1 for r in done if r.get("L3")), "columns": "L1-L3 descriptive only, not predictors"}


def timeout_summary_text(run_jsonl):
    """The per-gap replay_timeout summary of a run ledger (timeout_summary.render): counts and recorded limits, not wall time."""
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import timeout_summary
    return timeout_summary.render(timeout_summary.summarize(timeout_summary.load(run_jsonl)))


def self_test():
    d = "goroutine 1 [running]:\nx.f()\n\t/w/go/internal/protocols/framed/a.go:12 +0x1\n"
    g = parse_dump(d, "framed/a.go", 10, 20)
    assert g[0]["in_edited"] and g[0]["in_detector"] and classify_input(True, False, 0.95, g) == "H1"
    assert classify_candidate(True, ["H1", "H1", "H3"]) == ("H1", {"H1": 2, "H3": 1})
    src = "package p\nfunc f(n int) int {\n\tfor i := 0; i < 4; i++ {\n\t\tn++\n\t}\n\treturn n\n}\n"
    assert prescreen(src, 3, "\tfor i := 0; i < 4; i++ {", "\tfor i := 0; i < 5; i++ {") == {"offset": 1, "L1": True, "L2": False, "L3": True}
    print("hang_census self-test: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) == 3 and sys.argv[1] == "--timeout-summary":
        print(timeout_summary_text(sys.argv[2]))
    else:
        print(__doc__)
