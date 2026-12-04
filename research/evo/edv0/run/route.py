"""Route-literal search (dev-only, opt-in): the edit type threshold search cannot express, where a dispatcher returns the
wrong family name for the gap's inputs.

Evidence comes from the threshold probe (run/threshold.py): a SUSPECT guard term rejects a gap input while every
correctly handled same-label input passes it. If that guard sits in a function that names a family literal F_wrong, and
the tree has a route line `return "F_wrong"`, the gap's inputs may be routed to F_wrong. One candidate per such route
line: `return "F_gap"`, where F_gap is the gap's family (localize's family, with its provenance logged). Nothing is
dropped and nothing is admitted here: each candidate is built and checked by the loop like any other.

Registration fixes (a family's parser exists but is not registered) are already proposed by operators.library_register.
"""
import re

RET_RE = re.compile(r'^(\s*)return "([A-Za-z0-9][A-Za-z0-9_.+\-/]*)"\s*(//.*)?$')
LIT_RE = re.compile(r'"([A-Za-z0-9][A-Za-z0-9_.+\-/]*)"')


def enclosing(lines, n):
    """(first, last) 1-based line span of the top-level func containing line n, or None."""
    a = next((i for i in range(n - 1, -1, -1) if lines[i].startswith("func ")), None)
    if a is None:
        return None
    b = next((i for i in range(max(a, n - 1), len(lines)) if lines[i] == "}"), None)
    return (a + 1, b + 1) if b is not None else None


def literals(lines, span):
    out = set()
    for ln in lines[span[0] - 1:span[1]]:
        out.update(LIT_RE.findall(ln.split("//", 1)[0]))
    return out


def route_lines(files):
    """{(path, line): (indent, literal)} of every `return "lit"` line."""
    out = {}
    for path, text in files.items():
        for n, ln in enumerate(text.split("\n"), 1):
            m = RET_RE.match(ln)
            if m:
                out[(path, n)] = (m.group(1), m.group(2))
    return out


def edits(files, suspects, family):
    """Route edits for the gap's family given suspect guard sites [(path, line)]. Returns [edit] in (path, line) order and
    info {wrong: sorted literals, n_route_lines}."""
    info = {"wrong": [], "n_route_lines": 0}
    if not family or not suspects:
        return [], info
    routes = route_lines(files)
    returned = {lit for _, lit in routes.values()}
    wrong = set()
    for path, line in suspects:
        lines = files.get(path, "").split("\n")
        span = enclosing(lines, line)
        if span:
            wrong |= literals(lines, span) & returned
    wrong.discard(family)
    info["wrong"] = sorted(wrong)
    out = []
    for (path, n), (ind, lit) in sorted(routes.items()):
        if lit not in wrong:
            continue
        old = files[path].split("\n")[n - 1]
        new = '%sreturn "%s"' % (ind, family)
        out.append({"path": path, "line": n, "old": old, "new": new, "template": "route_search", "value": "%s->%s" % (lit, family),
                    "value_source": "probe", "lib_freq": 0})
    info["n_route_lines"] = len(out)
    return out, info
