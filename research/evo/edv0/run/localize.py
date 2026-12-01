"""Family-aware localization: ORDER source sites (and the candidates built on them) by whether they belong to the
disagreeing family's registration or validator code. Orders only; M1's own sites are all kept (PI 21:07Z).

Which family:
  labels supplied   the asserted family of the gap's contract disagreements (the supplied reference label; provenance supplied)
  labels withheld   a family the detector itself names in its own answers for the gap's inputs (e.g. "unsupported: ...
                    datagram candidate F"), kept only if F is in the build's introspected catalogue (provenance acquired)
Which code: acquired introspection of the clone's source. In every file that contains the literal "F": the function enclosing
each occurrence, plus the function a registration maps F to ("F": fn or T["F"] = fn) in the same package directory.
Python 3.9, standard library only."""
import collections
import os
import re

FUNC = re.compile(r"^func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*\(")


def go_funcs(text):
    """[(name, start_line, end_line)] of top-level funcs, 1-based, by brace counting (strings and comments are not parsed;
    Go source in this tree is gofmt'd, so a top-level func ends at the first line that is exactly '}')."""
    lines, out = text.splitlines(), []
    for i, ln in enumerate(lines):
        m = FUNC.match(ln)
        if not m:
            continue
        if ln.rstrip().endswith("}"):        # one-line func
            out.append((m.group(1), i + 1, i + 1))
            continue
        for j in range(i + 1, len(lines)):
            if lines[j] == "}":
                out.append((m.group(1), i + 1, j + 1))
                break
    return out


def _enclosing(funcs, line):
    for name, a, b in funcs:
        if a <= line <= b:
            return name, a, b
    return None


def family_sites(files, fam):
    """files: {clone-relative path: text}. Returns ordered sites [{path, start_line, end_line, function, origin}]."""
    lit = '"%s"' % fam
    reg = re.compile(r'(?:"%s"\s*:\s*|\[\s*"%s"\s*\]\s*=\s*)([A-Za-z_]\w*)' % (re.escape(fam), re.escape(fam)))
    funcs = {p: go_funcs(t) for p, t in files.items()}
    out, seen = [], set()

    def add(path, f, why):
        k = (path, f[1], f[2])
        if k not in seen:
            seen.add(k)
            out.append({"path": path, "start_line": f[1], "end_line": f[2], "function": f[0], "origin": "contract_family:" + why})
    for path in sorted(files):
        t = files[path]
        if lit not in t:
            continue
        for i, ln in enumerate(t.splitlines()):
            if lit not in ln:
                continue
            f = _enclosing(funcs[path], i + 1)
            if f:
                add(path, f, "encloses literal")
            for name in reg.findall(ln):
                d = os.path.dirname(path)
                for p2 in sorted(files):
                    if os.path.dirname(p2) == d:
                        for f2 in funcs[p2]:
                            if f2[0] == name:
                                add(p2, f2, "registered to literal")
    # validators a registration names first, then the smaller enclosing functions (a 200-line init table is the least specific)
    out.sort(key=lambda x: (x["origin"] != "contract_family:registered to literal", x["end_line"] - x["start_line"]))
    return out


def gap_family(observations, labels, catalogue=()):
    """(family or None, provenance, basis). Supplied: the majority asserted family among contract disagreements.
    Withheld: a catalogue family named in the detector's own answers for the gap (never the assertion)."""
    if labels == "supplied":
        c = collections.Counter((o.get("assertion") or {}).get("family") for o in observations
                                if (o.get("assertion") or {}).get("family") and (o.get("actual") or {}).get("family") != (o.get("assertion") or {}).get("family"))
        if c:
            return c.most_common(1)[0][0], "supplied", "asserted family of the disagreements"
        return None, "supplied", "no disagreement names a family"
    c = collections.Counter()
    for o in observations:
        a = o.get("actual") or {}
        text = " ".join(str(a.get(k) or "") for k in ("family", "detail", "server_family"))
        for f in catalogue:
            if re.search(r"(?<![a-z0-9-])%s(?![a-z0-9-])" % re.escape(f), text):
                c[f] += 1
    if c:
        return c.most_common(1)[0][0], "acquired", "named in the detector's own answers"
    return None, "acquired", "the detector's answers name no catalogue family"


UNSUPPORTED_RE = re.compile(r"\bcandidate\s+([a-z0-9][a-z0-9._-]*)")


def unsupported_candidate(observations):
    """The family the detector's own answers call an unsupported candidate ("!unsupported datagram candidate X": the
    engine selected X but has no validator registered for it), majority over the gap's observations; None if none.
    Acquired: the detector's own output, never a supplied label."""
    c = collections.Counter()
    for o in observations:
        a = o.get("actual") or {}
        if a.get("outcome") == "unsupported":
            m = UNSUPPORTED_RE.search(str(a.get("detail") or ""))
            if m:
                c[m.group(1)] += 1
    return c.most_common(1)[0][0] if c else None


def order_sites(m1_sites, fam_sites):
    """Family sites first, then every M1 site in M1's order; nothing is dropped (an M1 site equal to a family site keeps
    the family position)."""
    keys = {(s["path"], s["start_line"], s["end_line"]) for s in fam_sites}
    rest = [s for s in m1_sites if (s.get("path") or s.get("file"), s.get("start_line"), s.get("end_line")) not in keys]
    return list(fam_sites) + rest


def touches(diff, paths):
    return any(("/" + p) in diff or (" " + p) in diff for p in paths)


HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? ", re.M)


def site_rank(diff, fam_sites):
    """Rank (0 best) of the first family site whose file the diff edits and whose line span the edit's first hunk
    falls in; a diff in a family file outside every site ranks after all sites; None when it edits no family file."""
    best = None
    for r, st in enumerate(fam_sites):
        if not touches(diff, [st["path"]]):
            continue
        m = HUNK.search(diff)
        if m:
            a = int(m.group(1)) + 3   # unified diff with 3 lines of context
            if st["start_line"] <= a <= st["end_line"]:
                return r
        best = len(fam_sites)
    return best
