"""The three supported construction operators, ported to source text of the detector, plus the conditional-frequency order.

Each operator reads only the site lines that M1 localised and the knowledge records from adapter.acquire, and returns
plain edits (path, old_line, new_line). The adapter turns an edit into a unified diff with apply_text_edit.

  one_atom_replace   on a site line, replace ONE compared literal (== != < <= > >=) by a value from knowledge, written
                     in the literal's own style (hex/decimal/quoted). H-M-18 in the M3 work: replace an atom, never append.
  host_mask_refit    on a site line `X & MASK == C` (or `X&MASK != C`), refit MASK and C from the field values of the
                     inputs that should match (handled + gap inputs at one field): keep the bits on which all of them
                     agree inside the old mask, C = their common value on those bits. H-M-21 (host mask refit).
  library            the frequency library: every literal of the tree with the number of distinct files that hold it.
                     It supplies extra values for one_atom_replace (the most frequent first) and a tie-break score.

Ordering (core.observe.order_candidates: orders, never eliminates):
  key 1  conditional frequency P(admitted | evidence kind, template) with Laplace (s+1)/(n+2), from earlier attempts
  key 2  library frequency of the candidate's value (more files first)
Sources (re-implemented for Go source text, not imported: the originals edit M3 Python rule blocks; the frozen files are
untouched; sha256 prefixes at the time of the port): rnd/two_edit/library.py e29a56e69289022f, lib_replace.py
76c300fef6ec87c9, host_refit_mask.py 2e61381f297c81be; M2 templates stay in engineering/m2_pipeline/m2.py 715e7a56cf9ea304
and reach the loop through adapter.candidates. These operators were validated on synthetic pools only: the run logs
per-operator attempts and results (`order` and `attempt` records).
Vacuous comparisons (PI 21:50Z, after a dev ko-lifx false admission under the stub gate: `len(data) < 37` -> `< 0`):
an edit whose new line compares a length (len/cap, never negative) with 0 so that the comparison is constant
(len(x) < 0, len(x) >= 0, 0 > len(x), 0 <= len(x)) is ORDERED LAST: one_atom_replace emits it after the others and marks
it "vacuous"; vacuous_diff() lets any consumer (the driver, every arm) apply the same order to M2 diffs. Nothing is dropped.
Out of v0 by the PI's list: Jaccard ordering, operator routing, rule induction, joint search, LLM."""
import collections
import re

LIT = r"(0[xX][0-9a-fA-F]+|\d+|\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)')"
CMP_RE = re.compile(r"(==|!=|<=|>=|<|>)\s*" + LIT)
MASK_RE = re.compile(r"&\s*(0[xX][0-9a-fA-F]+)\s*\)?\s*(==|!=)\s*(0[xX][0-9a-fA-F]+|\d+)")
TOKEN_RE = re.compile(LIT)
_LENX = r"\b(?:len|cap)\s*\((?:[^()]|\([^()]*\))*\)"
VACUOUS_RE = re.compile(r"%s\s*(?:<|>=)\s*0(?![\dxXbBoO_.])|(?<![\w.])0\s*(?:>|<=)\s*%s" % (_LENX, _LENX))


def vacuous(line):
    """True when the code of a Go line holds a length comparison with 0 that is constant (len/cap are never negative)."""
    return bool(VACUOUS_RE.search(line.split("//", 1)[0]))


def vacuous_diff(diff):
    """True when a unified diff adds a vacuous comparison that the removed lines did not already hold."""
    add = [ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    rem = [ln[1:] for ln in diff.splitlines() if ln.startswith("-") and not ln.startswith("---")]
    return any(vacuous(a) for a in add) and not any(vacuous(r) for r in rem)


def parse_lit(s):
    if s.startswith(("\"", "'")):
        return s
    if len(s) > 1 and s[0] == "0" and s.isdigit():   # Go legacy octal ("02"); a decimal-looking token that is not octal stays decimal
        return int(s, 8) if all(c in "01234567" for c in s) else int(s, 10)
    return int(s, 0)


def fmt_like(v, model):
    """Write v in the style of the literal `model` (hex with the same width and case, decimal, or a Go string)."""
    if model.startswith("\""):
        if isinstance(v, int):
            return None
        return "\"" + str(v).strip("\"").replace("\\", "\\\\").replace("\"", "\\\"") + "\""
    if isinstance(v, str):
        return None
    if model.lower().startswith("0x"):
        w = len(model) - 2
        s = "%0*x" % (w, v)
        if any(c.isupper() for c in model[2:]):
            s = s.upper()
        return model[:2] + s
    return str(v)


def library(files):
    """files: {path: text}. Returns Counter literal-text -> number of distinct files containing it (comments skipped)."""
    c = collections.Counter()
    for _, text in files.items():
        seen = set()
        for ln in text.splitlines():
            code = ln.split("//", 1)[0]
            for m in TOKEN_RE.finditer(code):
                seen.add(m.group(1))
        c.update(sorted(seen))   # sorted: Counter.most_common breaks ties by insertion order, and str set order follows PYTHONHASHSEED
    return c


def knowledge_values(knowledge):
    out = []
    for k in knowledge:
        p = k.get("payload") or {}
        vs = list(p.get("values", [])) if isinstance(p, dict) else []
        if isinstance(p, dict) and k.get("kind") == "candidate_value" and "value" in p:
            vs.append(p["value"])
        for v in vs:
            if isinstance(v, (int, str)) and not isinstance(v, bool) and v not in out:
                out.append(v)
    return out


def one_atom_replace(path, lines, site_lines, values, lib=None, max_values=8):
    """Edits that swap one compared literal on a site line for a knowledge value, then for library values."""
    lib = lib or collections.Counter()
    edits = []
    for n in site_lines:
        if n < 1 or n > len(lines):
            continue
        old = lines[n - 1]
        code = old.split("//", 1)[0]
        for m in CMP_RE.finditer(code):
            lit = m.group(2)
            cur = parse_lit(lit)
            kv = list(values)
            libv = [parse_lit(t) for t, _ in lib.most_common() if t[:1] == lit[:1] or (t[0].isdigit() and lit[0].isdigit())]
            for src, vs in (("knowledge", kv), ("library", libv)):
                k = 0
                for v in vs:
                    if k >= max_values:
                        break
                    if v == cur:
                        continue
                    nv = fmt_like(v, lit)
                    if nv is None:
                        continue
                    new = old[:m.start(2)] + nv + old[m.end(2):]
                    e = {"path": path, "line": n, "old": old, "new": new, "template": "one_atom_replace",
                         "value": v if isinstance(v, int) else str(v), "value_source": src, "lib_freq": lib.get(nv, 0)}
                    if vacuous(new) and not vacuous(old):
                        e["vacuous"] = True
                    edits.append(e)
                    k += 1
    return [e for e in edits if not e.get("vacuous")] + [e for e in edits if e.get("vacuous")]   # order, never drop


EQ_RE = re.compile(r"((?:[A-Za-z_][\w.]*)(?:\[[^\]]*\]|\([^()]*\))*)\s*(==|!=)\s*" + LIT)


def byte_values(knowledge):
    """{offset: [values]} from the shared byte_values record(s) of the per-gap knowledge list."""
    out = {}
    for k in knowledge:
        p = k.get("payload") or {}
        if k.get("kind") == "byte_values" and isinstance(p, dict):
            for off, vs in (p.get("by_offset") or {}).items():
                out.setdefault(int(off), [])
                out[int(off)] += [v for v in vs if v not in out[int(off)]]
    return out


IDX_RE = re.compile(r"\[(\d+)\]$")


def value_set_extend(path, lines, site_lines, values, by_offset=None, max_values=8):
    """Shared construction template (a), value-set extension (PI 22:25Z, CF 22:26Z): on a site line, a comparison of an
    operand with ONE literal accepts or excludes exactly one value; extend it by one more value B from the per-gap
    knowledge list (equal across arms):  X != A  ->  X != A && X != B   and   X == A  ->  (X == A || X == B).
    Generic justification (gap taxonomy): a dispatch, version or type check that names a fixed value set misses a gap
    whenever a legitimate value is absent from the set; the repair keeps every accepted value and adds one, where
    one_atom_replace would trade the old value for the new one. Proposed after two dev construct-stage failures; it
    relaxes H-M-18 ("replace an atom, never append") inside EDv0's shared templates only. Its outputs are exactly the
    widened conditions the gate's vacuous/tautology flag (G3) and boundary probe (G1) must judge.
    Bounds (<, <=, >, >=) are left to one_atom_replace. A comparison already chained with the same operand is skipped."""
    edits = []
    for n in site_lines:
        if n < 1 or n > len(lines):
            continue
        old = lines[n - 1]
        code = old.split("//", 1)[0]
        for m in EQ_RE.finditer(code):
            x, op, lit = m.group(1), m.group(2), m.group(3)
            if re.search(r"(&&|\|\|)\s*%s\s*%s" % (re.escape(x), re.escape(op)), code):
                continue
            cur = parse_lit(lit)
            im = IDX_RE.search(x)
            own = list((by_offset or {}).get(int(im.group(1)), [])) if im else []
            k = 0
            for v in own + [u for u in values if u not in own]:
                if k >= max_values:
                    break
                if v == cur:
                    continue
                nv = fmt_like(v, lit)
                if nv is None:
                    continue
                if op == "!=":
                    rep = "%s != %s && %s != %s" % (x, lit, x, nv)
                else:
                    rep = "(%s == %s || %s == %s)" % (x, lit, x, nv)
                new = old[:m.start()] + rep + old[m.end():]
                edits.append({"path": path, "line": n, "old": old, "new": new, "template": "value_set_extend",
                              "value": v if isinstance(v, int) else str(v), "value_source": "byte_values" if v in own else "knowledge",
                              "lib_freq": 0})
                k += 1
    return edits


def refit_mask(old_mask, values):
    """Bits of old_mask on which every value agrees; the common value on them. None if nothing is left."""
    if not values:
        return None
    agree = old_mask
    for v in values[1:]:
        agree &= ~(v ^ values[0])
    if agree == 0:
        return None
    return agree, values[0] & agree


def host_mask_refit(path, lines, site_lines, field_knowledge):
    """field_knowledge: [{"values": [ints of the inputs that should match]}]. One edit per (site mask, field)."""
    edits = []
    for n in site_lines:
        if n < 1 or n > len(lines):
            continue
        old = lines[n - 1]
        for m in MASK_RE.finditer(old.split("//", 1)[0]):
            mask_s, op, c_s = m.group(1), m.group(2), m.group(3)
            if op != "==":
                continue
            for fk in field_knowledge:
                vals = [v for v in fk.get("values", []) if isinstance(v, int)]
                r = refit_mask(int(mask_s, 0), vals)
                if r is None:
                    continue
                mask, c = r
                if mask == int(mask_s, 0) and c == int(c_s, 0):
                    continue
                new = old[:m.start(1)] + fmt_like(mask, mask_s) + old[m.end(1):m.start(3)] + fmt_like(c, c_s if c_s.lower().startswith("0x") else mask_s) + old[m.end(3):]
                edits.append({"path": path, "line": n, "old": old, "new": new, "template": "host_mask_refit",
                              "value": [mask, c], "value_source": "traffic", "lib_freq": 0})
    return edits


def cond_rate(history, ev_kind, template):
    """P(admitted | evidence kind, template) with Laplace (s+1)/(n+2); history: [{ev_kind, template, admitted}]."""
    n = s = 0
    for h in history:
        if h.get("ev_kind") == ev_kind and h.get("template") == template:
            n += 1
            s += 1 if h.get("admitted") else 0
    return (s + 1.0) / (n + 2.0)


def order_score(history, ev_kind):
    """A score for core.observe.order_candidates: conditional rate first, library frequency as the tie-break."""
    def score(c):
        return cond_rate(history, ev_kind, c.get("template")) * 1e6 + min(int(c.get("lib_freq") or 0), 999999)
    return score


REG_RE = re.compile(r"\b(\w+)\[\"([^\"]+)\"\]\s*=\s*(\w+)\s*\}?\s*$")
FUNC_RE = re.compile(r"^func (\w+)(\(.*)$")


NAME_RE = re.compile(r'"([a-z][a-z0-9.+-]{2,40})"')


def body_of(text, n):
    """Lines of the top-level function that starts at line n (1-based), up to its closing brace at column 0."""
    lines = text.splitlines()
    out = []
    for ln in lines[n - 1:]:
        out.append(ln)
        if ln.startswith("}"):
            break
    return "\n".join(out)


def introspected_labels(files, path, n):
    """Family-name-like string literals in the orphan's own body that the tree also uses in another file
    (acquired by introspection of the detector, never from a supplied label)."""
    own = NAME_RE.findall(body_of(files[path], n))
    out = []
    for lab in own:
        if lab in out:
            continue
        if any('"%s"' % lab in t for p, t in files.items() if p != path):
            out.append(lab)
    return out


def library_register(files, labels):
    """Frequency library, construct level: the tree's most frequent registration statement `TABLE["name"] = fn`
    instantiated for a family the supplied reference names (labels), or, with labels=None (labels withheld), for the
    family-name literals of the orphan's own body that the tree also uses elsewhere (introspection, acquired) and a function that has the signature of that
    table's registered functions but is referenced nowhere (an orphan). One edit per (table, orphan, label),
    tables in descending frequency. Inserted as `func init() { TABLE["label"] = fn }` just above the orphan."""
    regs = collections.Counter()
    members = collections.defaultdict(set)
    for _, text in files.items():
        for ln in text.splitlines():
            m = REG_RE.search(ln.split("//", 1)[0])
            if m:
                regs[m.group(1)] += 1
                members[m.group(1)].add(m.group(3))
    defs = {}
    for path, text in files.items():
        for n, ln in enumerate(text.splitlines(), 1):
            m = FUNC_RE.match(ln)
            if m:
                defs[m.group(1)] = (path, n, ln, m.group(2).split("{")[0].strip())
    alltext = "\n".join(files.values())
    edits = []
    for table, count in regs.most_common():
        sigs = {defs[f][3] for f in members[table] if f in defs}
        for name, (path, n, ln, sig) in sorted(defs.items()):
            if sig not in sigs or name in members[table]:
                continue
            if len(re.findall(r"\b%s\b" % re.escape(name), alltext)) != 1:
                continue
            labs, src = (labels, "supplied") if labels is not None else (introspected_labels(files, path, n), "acquired")
            for lab in labs:
                if lab in {m for t in files.values() for m in re.findall(r"%s\[\"([^\"]+)\"\]" % re.escape(table), t)}:
                    continue
                new = "func init() { %s[\"%s\"] = %s }\n\n%s" % (table, lab, name, ln)
                edits.append({"path": path, "line": n, "old": ln, "new": new, "template": "library_register",
                              "value": "%s[%s]=%s" % (table, lab, name), "value_source": "library", "lib_freq": count,
                              "inputs": {"label": src, "construct": "acquired"}})
    return edits
