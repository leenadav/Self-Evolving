"""HANG-1 classification (rules: triage_plan/hang_1/HANG_RULES.md). Report-only, dev: this tool picks no lever.

Pure functions, so they can be tested on synthetic fixtures; the run driver (builds, replays, signals) stays in the project files.
  parse_dump(text, edited_file, func_lo, func_hi)  Go SIGQUIT goroutine dump -> goroutines with state and frame flags
  classify_input(build_ok, terminated, cpu_share, dump)   one probed input -> H4/H1/H2/H3/H5 (first match H4, H1, H2, H3, H5)
  classify_candidate(build_ok, input_classes)       2 of 3 inputs must agree, else H5 with the votes
  enclosing_func(src, line) / prescreen(src, line, old_line, new_line)   edit shape (line offset) and the L1-L3 columns
  report(rows)                                      class counts with n; no constants, no source text
Python 3.9, standard library only.
  python3 hang_census.py --self-test
"""
import re
import sys

CLASSES = ("H4", "H1", "H2", "H3", "H5")
BUSY, IDLE = 0.8, 0.2
WAIT_STATES = ("IO wait", "chan receive", "chan send", "select", "sleep", "semacquire", "syscall", "sync.Cond.Wait",
               "sync.Mutex.Lock", "sync.WaitGroup.Wait", "sync.RWMutex.Lock", "sync.RWMutex.RLock")
# frames that do not count as detector code: runtime, startup, the replay harness's case loading and JSON
NON_DETECTOR = (re.compile(r"/src/runtime/"), re.compile(r"/src/(encoding/json|os|io|bufio|syscall|internal/poll|sync)/"),
                re.compile(r"/cmd/[^/]+/"), re.compile(r"/internal/ojson/"), re.compile(r"/internal/replay/"))
_G = re.compile(r"^goroutine (\d+) \[([^\],]+)(?:, [^\]]*)?\]:")
_F = re.compile(r"^\s+(\S+\.go):(\d+)(?: \+0x[0-9a-f]+)?$")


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


def classify_input(build_ok, terminated, cpu_share, dump):
    """One probed input. dump = parse_dump(...) of the P-stack run (empty if the process had already exited)."""
    if not build_ok or (dump and not any(g["in_detector"] for g in dump)):
        return "H4"
    if not terminated:
        det = [g for g in dump if g["in_detector"]]
        if cpu_share is not None and cpu_share >= BUSY and any(g["in_edited"] and g["state"] == "running" for g in det):
            return "H1"
        if cpu_share is not None and cpu_share <= IDLE and det and all(_waiting(g["state"]) for g in det):
            return "H2"
    if terminated:
        return "H3"
    return "H5"


def classify_candidate(build_ok, input_classes):
    """2 of 3 agreement (rules step 4); a failed build is H4 without inputs."""
    if not build_ok:
        return "H4", {}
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


def report(rows):
    """rows: [{id8, operator, offset, class, evidence, L1, L2, L3}] -> counts with n (no constants or source text)."""
    counts = {c: 0 for c in CLASSES}
    for r in rows:
        counts[r["class"]] += 1
    return {"n": len(rows), "labels": "dev, R, SELECTED-ON; report-only, no lever", "class_counts": counts,
            "L1": sum(1 for r in rows if r.get("L1")), "L2": sum(1 for r in rows if r.get("L2")),
            "L3": sum(1 for r in rows if r.get("L3"))}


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
    else:
        print(__doc__)
