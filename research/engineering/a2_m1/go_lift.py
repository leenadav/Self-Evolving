"""[GO ADAPTER] Lifts a Go source tree into the typed host graph (A2_SPEC section 3), from the files of `target_source` only.

Static only: a small Go lexer, function and block extraction, and path enumeration per outcome (the enclosing if-conditions and the early-exit chain). No Go
toolchain runs. The adapter knows Go syntax and one naming convention for outcomes: a call whose callee ends in `Unsupported`, `Malformed`, `Budget` or
`Ambiguous` (case-insensitive) emits that outcome class, and a package-level variable whose name contains `nodispatch` holds the no-dispatch reason strings.
It names no family, port, constant or site. Every file it reads goes through the provenance log."""
import json, os, re

import a2_common as A
from host_graph import Graph

CLASS_CALLS = {"unsupported": "Unsupported", "malformed": "Malformed", "budget": "Budget", "ambiguous": "Ambiguous"}
MAX_FILE_BYTES = 2 * 1024 * 1024
SKIP_DIRS = ("vendor", "testdata", "node_modules")
CKSUM = re.compile(r"(checksum|crc|csum|digest)", re.I)
HINT_FLAG = "requires_hint"
FORMAT_VERB = re.compile(r"%[-+# 0-9.]*[a-zA-Z]")


# ------------------------------------------------------------------ lexer
def lex(text):
    """Tokens (kind, text, line). kind in id, num, str, rune, op. Comments are dropped."""
    toks, i, n, line = [], 0, len(text), 1
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1; i += 1
        elif c in " \t\r":
            i += 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            line += text.count("\n", i, j); i = j
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"' and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            raw = text[i + 1:j]
            toks.append(("str", _unescape(raw), line)); i = j + 1
        elif c == "`":
            j = text.find("`", i + 1)
            j = n if j < 0 else j
            toks.append(("str", text[i + 1:j], line)); line += text.count("\n", i, j + 1); i = j + 1
        elif c == "'":
            j = i + 1
            while j < n and text[j] != "'" and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            toks.append(("rune", text[i:j + 1], line)); i = j + 1
        elif c.isalpha() or c == "_":
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            toks.append(("id", text[i:j], line)); i = j
        elif c.isdigit():
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] in "._"):
                j += 1
            toks.append(("num", text[i:j], line)); i = j
        else:
            three = text[i:i + 3]; two = text[i:i + 2]
            if three in ("<<=", ">>=", "&^=", "..."):
                toks.append(("op", three, line)); i += 3
            elif two in ("==", "!=", "<=", ">=", "&&", "||", ":=", "<<", ">>", "&^", "+=", "-=", "|=", "&=", "^=", "++", "--", "<-"):
                toks.append(("op", two, line)); i += 2
            else:
                toks.append(("op", c, line)); i += 1
    return toks


def _unescape(s):
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t", "\\": "\\", '"': '"'}.get(m.group(1), m.group(1)), s)


def _match(toks, i, open_, close):
    """Index of the token closing the bracket opened at toks[i]."""
    d = 0
    for j in range(i, len(toks)):
        t = toks[j][1]
        if toks[j][0] == "op" and t == open_:
            d += 1
        elif toks[j][0] == "op" and t == close:
            d -= 1
            if d == 0:
                return j
    return len(toks) - 1


def _intval(tok):
    try:
        return int(tok[1].replace("_", ""), 0)
    except ValueError:
        return None


# ------------------------------------------------------------------ functions
def functions(toks):
    """[(name, open_brace_index, close_brace_index, start_line, pointer_receiver)] for the top-level functions and methods."""
    out, i, n = [], 0, len(toks)
    while i < n:
        if toks[i][0] == "id" and toks[i][1] == "func":
            j = i + 1
            ptr = False
            if j < n and toks[j][1] == "(":
                r = _match(toks, j, "(", ")")
                ptr = any(t[1] == "*" for t in toks[j:r])
                j = r + 1
            name = toks[j][1] if j < n and toks[j][0] == "id" else "_"
            k = j
            depth = 0
            while k < n:
                t = toks[k]
                if t[0] == "op" and t[1] in "([":
                    depth += 1
                elif t[0] == "op" and t[1] in ")]":
                    depth -= 1
                elif t[0] == "op" and t[1] == "{" and depth == 0 and not (toks[k - 1][0] == "id" and toks[k - 1][1] in ("struct", "interface")):
                    break
                elif t[0] == "id" and t[1] == "func" and depth == 0 and k > j + 1:
                    k = n
                    break
                k += 1
            if k < n:
                e = _match(toks, k, "{", "}")
                out.append((name, k, e, toks[i][2], ptr))
                i = e + 1
                continue
        i += 1
    return out


# ------------------------------------------------------------------ analysis of one function body
class Lifter:
    def __init__(self, g, rel):
        self.g, self.rel = g, rel
        self.field_ids = {}
        self.n_out = 0
        self.vf = {}

    def site(self, line):
        return "%s:%d" % (self.rel, line)

    # fields -------------------------------------------------------
    def field(self, fn, base, off, width, endian, dynamic, line, name=None, bounds=()):
        key = (fn, base, off, width, endian, dynamic, name, tuple(bounds))
        if key not in self.field_ids:
            fname = name or ("%s[%s]" % (base, off if off is not None else "?"))
            attrs = {"bounds_from": sorted(set(bounds))} if bounds else {}
            self.field_ids[key] = self.g.add("Field", family=os.path.dirname(self.rel), name=fname, offset=off, width=width, endianness=endian,
                                             dynamic=dynamic, sites=[self.site(line)], function=fn, site=self.site(line), **attrs)
        return self.field_ids[key]

    def bounds_of(self, inner):
        """Fields (already read into local variables) whose value offsets or sizes this index expression: its identifiers that name a field."""
        return [self.vf[t[1]] for t in inner if t[0] == "id" and t[1] in self.vf]

    def reads(self, fn, toks, lo, hi):
        """Field ids for the byte reads in toks[lo:hi]: x[3], x[2:4], and binary.BigEndian.Uint16(x[2:]) style calls."""
        out, i = [], lo
        while i < hi:
            t = toks[i]
            if t[0] == "id" and t[1] in ("BigEndian", "LittleEndian") and i + 3 < hi and toks[i + 1][1] == "." and toks[i + 2][0] == "id" and toks[i + 2][1].startswith("Uint"):
                w = re.sub(r"\D", "", toks[i + 2][1])
                width = int(w) // 8 if w.isdigit() and w else None
                endian = "big" if t[1] == "BigEndian" else "little"
                if i + 4 < hi and toks[i + 3][1] == "(":
                    e = _match(toks, i + 3, "(", ")")
                    base, off, _ = self._index(toks, i + 4, e)
                    out.append(self.field(fn, base or "?", off, width, endian, off is None, t[2], bounds=self.bounds_of(toks[i + 4:e]) if off is None else ()))
                    i = e + 1
                    continue
            if t[0] == "id" and i + 1 < hi and toks[i + 1][1] == "[" and toks[i + 1][0] == "op":
                e = _match(toks, i + 1, "[", "]")
                inner = toks[i + 2:e]
                off, width = self._bounds(inner)
                out.append(self.field(fn, t[1], off, width, "byte", off is None or width is None, t[2], bounds=self.bounds_of(inner) if (off is None or width is None) else ()))
                i = e + 1
                continue
            i += 1
        return out

    def _index(self, toks, lo, hi):
        for i in range(lo, hi):
            if toks[i][0] == "id" and i + 1 < hi and toks[i + 1][1] == "[":
                e = _match(toks, i + 1, "[", "]")
                off, w = self._bounds(toks[i + 2:e])
                return toks[i][1], off, w
        return None, None, None

    @staticmethod
    def _bounds(inner):
        """Offset and width of an index or slice expression, constant parts only."""
        parts, cur = [], []
        for t in inner:
            if t[0] == "op" and t[1] == ":":
                parts.append(cur); cur = []
            else:
                cur.append(t)
        parts.append(cur)

        def const(p):
            return _intval(p[0]) if len(p) == 1 and p[0][0] == "num" else None
        if len(parts) == 1:
            return const(parts[0]), 1
        lo = const(parts[0]) if parts[0] else 0
        hi = const(parts[1]) if len(parts) > 1 and parts[1] else None
        return lo, (hi - lo if lo is not None and hi is not None else None)

    # predicates ---------------------------------------------------
    def atoms(self, cond):
        """Split a condition into atoms at top-level && and ||."""
        atoms, cur, d = [], [], 0
        for t in cond:
            if t[0] == "op" and t[1] in "([":
                d += 1
            elif t[0] == "op" and t[1] in ")]":
                d -= 1
            if d == 0 and t[0] == "op" and t[1] in ("&&", "||"):
                atoms.append(cur); cur = []
            else:
                cur.append(t)
        atoms.append(cur)
        out = []
        for a in atoms:
            while a and a[0][1] in ("!", "(") and a[0][0] == "op":
                if a[0][1] == "(" and a[-1][1] == ")" and _match(a, 0, "(", ")") == len(a) - 1:
                    a = a[1:-1]
                else:
                    a = a[1:]
            if a:
                out.append(a)
        return out

    def predicate(self, fn, atom, varfields):
        """Classify one atom. Returns a Predicate node id or None."""
        ops = [t[1] for t in atom if t[0] == "op" and t[1] in ("==", "!=", "<", ">", "<=", ">=")]
        text = " ".join(t[1] for t in atom)
        if not ops and not any(t[0] == "id" and CKSUM.search(t[1]) for t in atom):
            return None
        fields = self.reads(fn, atom, 0, len(atom))
        for t in atom:
            if t[0] == "id" and t[1] in varfields:
                fields.append(varfields[t[1]])
        fields = sorted(set(fields))
        lits = [t[1] for t in atom if t[0] in ("num", "rune", "str")]
        has_len = any(t[0] == "id" and t[1] == "len" for t in atom)
        line = atom[0][2]
        if any(t[0] == "id" and CKSUM.search(t[1]) for t in atom):
            kind = "Checksum"
        elif has_len and ops:
            kind = "LenRel"
        elif ops and all(o in ("==", "!=") for o in ops) and len(fields) >= 2 and not lits:
            kind = "Echo"
        elif ops and any(o in ("<", ">", "<=", ">=") for o in ops):
            kind = "Range"
        elif ops and lits:
            kind = "Const"
        elif ops and len(fields) >= 2:
            kind = "Echo"
        else:
            return None
        pid = self.g.add("Predicate", kind=kind, op=ops[0] if ops else "", args={"fields": fields, "literal": lits, "text": text[:160]}, site=self.site(line), function=fn)
        if kind in ("Echo", "Checksum") or len(fields) >= 2:
            self.g.add("Relation", tier="single", fields=fields, predicates=[pid], state=None, function=fn, site=self.site(line))
        return pid

    def case_predicates(self, fn, tag, vals, varfields):
        """Predicates of one `case` clause. A value switch gives one Const predicate over the tag's fields and the clause's literals (`case 0x01, 0x02:`);
        a tagless switch gives the clause expressions as conditions, exactly as an `if` does."""
        if not tag:
            out = []
            for a in self.atoms(vals):
                p = self.predicate(fn, a, varfields)
                if p:
                    out.append(p)
            return out
        fields = self.reads(fn, tag, 0, len(tag))
        for t in tag:
            if t[0] == "id" and t[1] in varfields:
                fields.append(varfields[t[1]])
        fields = sorted(set(fields))
        lits = [t[1] for t in vals if t[0] in ("num", "rune", "str")]
        names = [t[1] for t in vals if t[0] == "id" and t[1] not in ("true", "false", "nil")]
        if not fields or not (lits or names):
            return []
        text = ("%s == %s" % (" ".join(t[1] for t in tag), " | ".join(t[1] for t in vals)))[:160]
        line = vals[0][2] if vals else tag[0][2]
        pid = self.g.add("Predicate", kind="Const", op="==", args={"fields": fields, "literal": lits, "text": text}, site=self.site(line), function=fn)
        return [pid]

    # one function -------------------------------------------------
    def analyse(self, fn, toks, lo, hi, with_grammar, with_precedence, start_line=None, ptr_recv=False):
        """Walk the body toks[lo+1:hi]. Emits Outcome, Validator, Probe, Predicate, Field nodes and their edges."""
        g = self.g
        self.vf = {}
        fspan = [start_line if start_line is not None else toks[lo][2], toks[hi][2]]
        n_out0 = self.n_out
        stack = []         # open blocks: {"cond": tokens or None, "pred": [ids], "depth_if": int or None}
        varfields = self.vf  # local identifier -> field id (assigned from a byte read)
        top_if = 0         # precedence counter of the early-exit chain at body depth 1
        probes = []
        i = lo + 1
        while i < hi:
            t = toks[i]
            if t[0] == "id" and t[1] in ("if", "for", "switch") and (i == 0 or toks[i - 1][1] != "."):
                # condition tokens run to the `{` that opens the block at bracket depth 0
                j, d = i + 1, 0
                while j < hi:
                    tj = toks[j]
                    if tj[0] == "op" and tj[1] in "([":
                        d += 1
                    elif tj[0] == "op" and tj[1] in ")]":
                        d -= 1
                    elif tj[0] == "op" and tj[1] == "{" and d == 0:
                        break
                    j += 1
                cond = toks[i + 1:j]
                semi = [k for k, c in enumerate(cond) if c[0] == "op" and c[1] == ";"]
                if semi:
                    self._assign_scan(fn, cond[:semi[-1]], varfields)
                    cond = cond[semi[-1] + 1:]
                is_if = t[1] == "if"
                pids = []
                if is_if and with_grammar:
                    for a in self.atoms(cond):
                        p = self.predicate(fn, a, varfields)
                        if p:
                            pids.append(p)
                depth1 = len(stack) == 0
                bspan = [t[2], toks[_match(toks, j, "{", "}")][2]] if j < hi else [t[2], t[2]]
                for p in pids:
                    g.nodes[p]["stmt_span"] = bspan
                blk = {"cond": cond if is_if else None, "pred": pids, "probe": None, "span": bspan}
                if t[1] == "switch":
                    # a value switch (the tag is any expression but a type assertion) or a tagless switch; its `case` clauses become predicates below
                    blk["sw"] = {"tag": cond, "typed": any(c[1] == "type" for c in cond), "depth1": depth1}
                if is_if and depth1:
                    top_if += 1
                    blk["probe"] = top_if
                    if with_grammar and pids:
                        for p in pids:
                            pr = g.add("Probe", predicate=p, precedence=top_if if with_precedence else None, function=fn, site=g.nodes[p]["site"], function_span=fspan, stmt_span=bspan)
                            if probes and with_precedence:
                                g.edge("shadows", probes[-1], pr)
                            probes.append(pr)
                stack.append(blk)
                i = j + 1
                continue
            if t[0] == "id" and t[1] in ("case", "default") and stack and (stack[-1].get("sw") or stack[-1].get("clause")) and (i == 0 or toks[i - 1][1] != "."):
                if stack[-1].get("clause"):
                    stack.pop()
                sw = stack[-1]["sw"]
                pids, j = [], i + 1
                if t[1] == "case":
                    j, d = i + 1, 0
                    while j < hi:
                        tj = toks[j]
                        if tj[0] == "op" and tj[1] in "([{":
                            d += 1
                        elif tj[0] == "op" and tj[1] in ")]}":
                            d -= 1
                        elif tj[0] == "op" and tj[1] == ":" and d == 0:
                            break
                        j += 1
                    if with_grammar and not sw["typed"]:
                        pids = self.case_predicates(fn, sw["tag"], toks[i + 1:j], varfields)
                else:
                    j = i + 1 if toks[i + 1][1] != ":" else i + 1
                clause = {"cond": None, "pred": pids, "probe": None, "clause": True}
                if sw["depth1"] and t[1] == "case":
                    top_if += 1
                    clause["probe"] = top_if
                    if with_grammar and pids:
                        for p in pids:
                            pr = g.add("Probe", predicate=p, precedence=top_if if with_precedence else None, function=fn, site=g.nodes[p]["site"], function_span=fspan, stmt_span=[t[2], toks[j][2] if j < hi else t[2]])
                            if probes and with_precedence:
                                g.edge("shadows", probes[-1], pr)
                            probes.append(pr)
                stack.append(clause)
                i = j + 1
                continue
            if t[0] == "op" and t[1] == "{":
                stack.append({"cond": None, "pred": [], "probe": None})
            elif t[0] == "op" and t[1] == "}":
                if stack:
                    if stack[-1].get("clause"):
                        stack.pop()           # the clause ends with the switch it belongs to
                    if stack:
                        stack.pop()
            elif t[0] == "id" and i + 1 < hi and toks[i + 1][1] in (":=", "=") and (i == 0 or toks[i - 1][1] in (";", "{", "}") or toks[i - 1][2] != t[2]):
                e = self._stmt_end(toks, i, hi)
                self._assign_scan(fn, toks[i:e], varfields)
            elif t[0] == "id" and t[1].lower() in CLASS_CALLS and i + 1 < hi and toks[i + 1][1] == "(":
                e = _match(toks, i + 1, "(", ")")
                if e == i + 2:      # a typed refusal carries a reason argument; a zero-argument helper of the same name is not one
                    i = e
                    continue
                reason = next((x[1] for x in toks[i + 2:e] if x[0] == "str"), None)
                k0 = i
                while k0 > lo + 1 and toks[k0 - 1][2] == toks[k0][2] and toks[k0 - 1][1] not in ("{", "}", ";"):
                    k0 -= 1
                sspan = [toks[k0][2], toks[e][2]]
                oid = g.add("Outcome", **{"class": CLASS_CALLS[t[1].lower()], "reason": reason, "site": self.site(t[2]), "function": fn, "function_span": fspan, "stmt_span": sspan, "family": None})
                self.n_out += 1
                preds = [p for b in stack for p in b["pred"]]
                prec = next((b["probe"] for b in stack if b["probe"]), None)
                vid = g.add("Validator", predicates=preds, outcome=oid, function=fn, site=self.site(t[2]), precedence=prec if with_precedence else None, function_span=fspan, stmt_span=sspan)
                for p in preds:
                    g.edge("checks", vid, p)
                g.edge("emits", vid, oid)
                i = e
            i += 1
        if self.n_out > n_out0:
            g.add("Relation", tier="correlated", fields=[], predicates=[], state=self._flow_state(toks, lo, hi, ptr_recv), function=fn, site=self.site(fspan[0]), function_span=fspan,
                  basis="static: pointer receiver, or a write through a selector, in the function body")

    @staticmethod
    def _flow_state(toks, lo, hi, ptr_recv):
        """"present" when the function can reach per-flow state: a pointer receiver, or a write through a selector (x.f = ..., x.f[k] = ..., x.f++). Else "absent"."""
        if ptr_recv:
            return "present"
        for i in range(lo, hi - 3):
            if toks[i][0] == "id" and toks[i + 1][1] == "." and toks[i + 2][0] == "id":
                j = i + 3
                if j < hi and toks[j][1] == "[":
                    j = _match(toks, j, "[", "]") + 1
                if j < hi and toks[j][0] == "op" and toks[j][1] in ("=", "+=", "-=", "|=", "&=", "++", "--") and (i == lo or toks[i - 1][1] != "."):
                    return "present"
        return "absent"

    @staticmethod
    def _stmt_end(toks, i, hi):
        line = toks[i][2]
        d, j = 0, i
        while j < hi:
            t = toks[j]
            if t[0] == "op" and t[1] in "([{":
                d += 1
            elif t[0] == "op" and t[1] in ")]}":
                d -= 1
            elif d <= 0 and (t[1] == ";" or (t[2] != line and j > i + 2)):
                break
            j += 1
        return j

    def _assign_scan(self, fn, toks, varfields):
        for k, t in enumerate(toks):
            if t[0] == "op" and t[1] in (":=", "="):
                lhs = [x[1] for x in toks[:k] if x[0] == "id" and x[1] != "_"]
                rhs = toks[k + 1:]
                fids = self.reads(fn, rhs, 0, len(rhs))
                if fids and lhs:
                    # name the field after the variable that receives it (the first one)
                    node = self.g.nodes[fids[0]]
                    if node["name"].endswith("]"):
                        node["name"] = lhs[0]
                    varfields[lhs[0]] = fids[0]
                return


# ------------------------------------------------------------------ tree
def _walk(root):
    for dp, dirs, fns in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(fns):
            yield os.path.join(dp, fn)


def _reason_pattern(lit):
    """Regex for a reason string that may be a format string."""
    parts = FORMAT_VERB.split(lit)
    return ".+?".join(re.escape(p) for p in parts)


def lift(root, read_logged, switches):
    """Lift `root`. switches: dict with booleans grammar, precedence, tests, ledger (docs and catalog are the ledger's)."""
    g = Graph(root=os.path.basename(os.path.abspath(root)))
    g.switches = dict(switches)
    go_files, json_files, md_files = [], [], []
    for p in _walk(root):
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        if p.endswith(".go"):
            if p.endswith("_test.go") and not switches.get("tests", True):
                continue
            go_files.append((p, rel))
        elif p.endswith(".json") and switches.get("ledger", True):
            json_files.append((p, rel))
        elif p.endswith(".md") and switches.get("ledger", True):
            md_files.append((p, rel))
    texts = {}
    for p, rel in go_files + json_files + md_files:
        if os.path.getsize(p) > MAX_FILE_BYTES:
            continue
        try:
            texts[rel] = read_logged(p, "r")
        except (OSError, UnicodeDecodeError):
            continue
        g.files.append({"path": rel, "sha256": A.sha256_bytes(texts[rel].encode())})
    # Go sources
    for p, rel in go_files:
        if rel not in texts:
            continue
        toks = lex(texts[rel])
        is_test = rel.endswith("_test.go")
        lf = Lifter(g, rel)
        if not is_test:
            for name, lo, hi, sl, ptr in functions(toks):
                lf.analyse(name, toks, lo, hi, switches.get("grammar", True), switches.get("precedence", True), sl, ptr)
            _no_dispatch_vars(g, rel, toks)
    # declarations: typed refusals in code
    for o in g.of("Outcome"):
        if o["class"] == "Unsupported":
            d = g.add("Declaration", source="code", site=o["site"], family=None, text=o["reason"], flag=None, attached_to=o["id"])
            g.edge("declares", d, o["id"])
    if switches.get("ledger", True):
        _catalog(g, json_files, texts)
        _docs(g, md_files, texts)
        fams = {d["family"].lower() for d in g.of("Declaration") if d.get("source") == "catalog" and d.get("family")}
        for o in g.of("Outcome"):          # a family is named only where the file's path names one of the catalog's families
            parts = re.split(r"[/._]", o["site"].rsplit(":", 1)[0].lower())
            hit = [p for p in parts if p in fams]
            if hit:
                o["family"] = hit[-1]
    if switches.get("tests", True):
        _examples(g, [(p, r) for p, r in go_files if r.endswith("_test.go")], texts)
    return g


def _no_dispatch_vars(g, rel, toks):
    i, n = 0, len(toks)
    while i < n - 3:
        if toks[i][0] == "id" and toks[i][1] == "var" and toks[i + 1][0] == "id" and re.search(r"no_?dispatch", toks[i + 1][1], re.I):
            j = i + 2
            while j < n and toks[j][1] != "{":
                j += 1
            if j < n:
                e = _match(toks, j, "{", "}")
                for k in range(j, e):
                    if toks[k][0] == "str" and k + 1 < e and toks[k + 1][1] == ":":  # map keys only
                        g.add("Outcome", **{"class": "NoDispatch", "reason": toks[k][1], "site": "%s:%d" % (rel, toks[k][2]), "function": toks[i + 1][1],
                                                         "function_span": [toks[i][2], toks[e][2]], "stmt_span": [toks[k][2], toks[k][2]], "family": None})
                i = e
        i += 1


def _catalog(g, json_files, texts):
    for p, rel in json_files:
        text = texts.get(rel)
        if text is None:
            continue
        try:
            obj = json.loads(text)
        except ValueError:
            continue
        seen = []

        def walk(o):
            if isinstance(o, dict):
                if isinstance(o.get("family"), str):
                    seen.append(o)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(obj)
        for ent in seen:
            fam = ent["family"]
            line = next((k + 1 for k, ln in enumerate(text.splitlines()) if '"%s"' % fam in ln), 1)
            flag = ent.get(HINT_FLAG) if isinstance(ent.get(HINT_FLAG), bool) else None
            g.add("Declaration", source="catalog", site="%s:%d" % (rel, line), family=fam, text=HINT_FLAG, flag=flag, attached_to=None)


def _docs(g, md_files, texts):
    lits = {}
    for o in g.of("Outcome"):
        if o["class"] in ("Unsupported", "NoDispatch") and o.get("reason") and len(o["reason"]) >= 12 and not FORMAT_VERB.search(o["reason"]):
            lits.setdefault(o["reason"], []).append(o["id"])
    for p, rel in md_files:
        for k, line in enumerate(texts.get(rel, "").splitlines(), 1):
            for lit, ids in lits.items():
                if lit in line:
                    d = g.add("Declaration", source="doc", site="%s:%d" % (rel, k), family=None, text=lit, flag=None, attached_to=ids[0])
                    for oid in ids:
                        g.edge("declares", d, oid)


def _examples(g, test_files, texts):
    lits = {}
    for o in g.of("Outcome"):
        if o.get("reason") and len(o["reason"]) >= 12 and not FORMAT_VERB.search(o["reason"]):
            lits.setdefault(o["reason"], []).append(o["id"])
    for p, rel in test_files:
        for t in lex(texts.get(rel, "")):
            if t[0] == "str" and t[1] in lits:
                e = g.add("Example", site="%s:%d" % (rel, t[2]), outcome=g.nodes[lits[t[1]][0]]["class"], text=t[1])
                for oid in lits[t[1]]:
                    g.edge("exemplifies", e, oid)
