"""EDv0 vacuous-guard check (gate-owned text, frozen by hash; reject-only, it never authorizes anything).

It flags a diff whose NET effect turns a previously non-constant `if` guard into a constant one: in one hunk a removed
`if` (or `else if`) condition is not constant and an added `if` condition is. Constant, by these rules only (RULESET):
  - the literals `true` / `false`;
  - `len(e)` or `cap(e)` compared with 0 so that the answer never depends on e: `< 0`, `>= 0`, and the mirrored `0 > `, `0 <= `;
  - `e op e` with the same text on both sides, op in == != < <= > >=;
  - `a || b` where either side is constant true, `a && b` where either side is constant false (top-level split, parentheses
    stripped), and `!c` for a constant c.
Nothing here reads candidate output; it is a pure function of the request diff text. Usable as a module (check(diff) -> list
of findings) or as a script (`python3 vacuous_guard.py --self-test`).
"""
import re
import sys

RULESET = "vacuous-guard/v1"
_IF = re.compile(r"^\s*(?:\}\s*else\s+)?if\s+(.*?)\s*\{\s*(?://.*)?$")
_LEN0 = re.compile(r"^(?:len|cap)\(.+\)\s*(<|>=)\s*0$")
_0LEN = re.compile(r"^0\s*(>|<=)\s*(?:len|cap)\(.+\)$")
_CMP = ("==", "!=", "<=", ">=", "<", ">")


def _strip(c):
    c = c.strip()
    while c.startswith("(") and c.endswith(")") and _balanced(c[1:-1]):
        c = c[1:-1].strip()
    return c


def _balanced(s):
    d = 0
    for ch in s:
        d += ch in "([{"
        d -= ch in ")]}"
        if d < 0:
            return False
    return d == 0


def _split(c, op):
    """Split at top-level occurrences of op (outside brackets and string literals)."""
    parts, d, i, start, q = [], 0, 0, 0, None
    while i < len(c):
        ch = c[i]
        if q:
            if ch == "\\":
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'`":
            q = ch
        elif ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        elif d == 0 and c.startswith(op, i):
            parts.append(c[start:i])
            i += len(op)
            start = i
            continue
        i += 1
    parts.append(c[start:])
    return [p.strip() for p in parts]


def value(c):
    """True / False when the condition is constant under RULESET, else None."""
    c = _strip(c)
    for op, absorb in (("||", True), ("&&", False)):
        parts = _split(c, op)
        if len(parts) > 1:
            vals = [value(p) for p in parts]
            if absorb in vals:
                return absorb
            return (not absorb) if all(v is (not absorb) for v in vals) else None
    if c.startswith("!") and not c.startswith("!="):
        v = value(c[1:])
        return None if v is None else not v
    if c in ("true", "false"):
        return c == "true"
    m = _LEN0.match(c) or _0LEN.match(c)
    if m:
        return m.group(1) in (">=", "<=")
    for op in _CMP:
        parts = _split(c, op)
        if len(parts) == 2 and parts[0] and parts[1] and parts[0] == parts[1]:
            return op in ("==", "<=", ">=")
    return None


def _cond(line):
    m = _IF.match(line)
    if not m:
        return None
    c = m.group(1)
    semi = _split(c, ";")
    return semi[-1] if semi[-1] else None


def check(diff):
    """Findings [{"file", "removed", "added"}] for each hunk where a non-constant guard became a constant one."""
    findings, path, rem, add = [], None, [], []

    def flush():
        if any(value(c) is None for c in rem):
            for c in add:
                if value(c) is not None:
                    findings.append({"file": path, "removed": [x for x in rem if value(x) is None][0], "added": c})
        rem.clear()
        add.clear()

    for line in diff.splitlines():
        if line.startswith("+++ "):
            flush()
            path = line[4:].strip()
            path = path[2:] if path.startswith("b/") else path
        elif line.startswith("--- ") or line.startswith("diff "):
            flush()
        elif line.startswith("@@"):
            flush()
        elif line.startswith("-"):
            c = _cond(line[1:])
            if c is not None:
                rem.append(c)
        elif line.startswith("+"):
            c = _cond(line[1:])
            if c is not None:
                add.append(c)
    flush()
    return findings


def _self_test():
    for c, v in (("len(data) < 0", False), ("len(data) >= 0", True), ("0 > len(b)", False), ("x == x", True),
                 ("n < 37 || true", True), ("ok && false", False), ("!(len(b) < 0)", True), ("len(data) < 37", None),
                 ("a == b", None), ("x != nil && len(x) > 0", None), ("s == \"a||b\"", None)):
        assert value(c) is v, (c, value(c), v)
    bad = ("--- a/x.go\n+++ b/x.go\n@@ -1,3 +1,3 @@\n-\tif len(data) < 37 {\n+\tif len(data) < 0 {\n \t\treturn\n")
    good = ("--- a/x.go\n+++ b/x.go\n@@ -1,3 +1,3 @@\n-\tif len(data) < 0 {\n+\tif len(data) < 37 {\n \t\treturn\n")
    assert check(bad) == [{"file": "x.go", "removed": "len(data) < 37", "added": "len(data) < 0"}], check(bad)
    assert check(good) == [], check(good)
    assert check("+++ b/y.go\n@@ -1 +1,2 @@\n+\tif v, ok := m[k]; ok {\n") == []
    print("vacuous_guard self-test: ok (%s)" % RULESET)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        _self_test()
    else:
        with open(sys.argv[1]) as f:
            for x in check(f.read()):
                print("%s: %r -> %r" % (x["file"], x["removed"], x["added"]))
