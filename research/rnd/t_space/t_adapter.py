"""T-native inputs for the T-space builder (t_space.py), read only from T's public interface and a task's public
files: engine.py and probes_train.jsonl. It never reads oracle.py, claims.json or anything sealed. probes_holdout.jsonl
is read only by the coverage report, never by the space.

T's engines (INTERFACE_PUBLIC.md) are a chain of rules, `try: if (atom and atom and ...): return LABEL`, each atom a
comparison over byte fields of the message. A **site** is one atom, id `r<rule>.a<atom>`. Its **key** is the
atom's form with constants abstracted (for example `u8@C==C`, `C<=u8@C<=C`, `u8@C in T`). The **edit kinds** a form
admits act on its constants:
- set-const: replace the compared constant (`== C`);
- set-lo, set-hi: replace a range bound (`C <= x <= C`);
- add-literal: add a value to a membership tuple (`in (...)`);
- set-field: move the field's byte offset (the first constant argument of the field reader);
- drop-atom: delete the atom (value-free);
- relate-field: replace a compared constant (`F == C`) by a byte field of the message (`F == _u8(m, j)`). Its value
  rule v-symptom ranks the offsets j by how many symptom probes have byte j equal to the field, and the offset picks
  the rank;
- mask-both: replace a field-to-field equality (`A == B`) by a masked one (`(A & C) == (B & C)`). Its value rule
  v-sibling ranks the language's masks from the public demo pool (DEMO_MASKS), then the other masks
  the engine uses by frequency, and the offset picks the rank;
- add-atom, on a rule site `r<rule>.new` (key `rule`): append to the rule an atom that other rules use and this one
  lacks (an L2 "missing instance of a relation the engine already uses elsewhere"). Its value rule `v-common` ranks
  the donor atoms by how many other rules hold them, and the offset (0, 1, 2, ...) picks the donor by rank.
The **value rules** give the base value of an edit, before the offset is added:
- v-symptom: the field's most common value on the training probes where T's label differs from the probe's label;
- v-next: the slot's current constant;
- v-sibling: the most common other constant in the same slot of the same form in another rule;
- v-mode: the field's most common value on the training probes whose label is this rule's label.
A value rule with no value for a site yields no candidate (the materialiser refuses it)."""
import ast
import collections
import json
import os

OFFSETS = (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6)
VRULES = ("v-symptom", "v-next", "v-sibling", "v-mode")
RULE_VRULES = ("v-common",)
# Masks that T's language uses in masked field-to-field equalities, counted once over the public demo pool's engines
# (223: 22, 15: 20, 127: 10). Language data from the public seed, not from any sealed pool.
DEMO_MASKS = (223, 15, 127)
PARITY_KINDS = ("to-parity-k2", "to-parity-k3")
PARITY_ENABLED = False   # tier S only (taskgen/2): set by enable_parity(True); off, every existing table and candidate is byte-identical
PARITY_START = 8         # the public layout's body starts at byte 8; bytes 0..6 are the header common to every task
PARITY_MIN = 10


def enable_parity(on=True):
    global PARITY_ENABLED
    PARITY_ENABLED = bool(on)
    _CACHE.clear()


READERS = ("_u8", "_sl", "_u16le", "_u16be", "_csum16", "_xor8", "_tlvcount")


def _norm(n):
    if isinstance(n, ast.Constant):
        return "C"
    if isinstance(n, ast.Tuple):
        return "T"
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
        if n.func.id == "len":
            return "len"
        args = [_norm(a) for a in n.args[1:]]
        return "%s@%s" % (n.func.id.lstrip("_"), ",".join(args))
    if isinstance(n, ast.BinOp):
        op = {"Sub": "-", "Add": "+", "BitAnd": "&", "RShift": ">>", "BitXor": "^"}.get(type(n.op).__name__, "?")
        l, r = _norm(n.left), _norm(n.right)
        if l == "len" and r == "C" and op == "-":
            return "E"
        return "(%s%s%s)" % (l, op, r)
    return type(n).__name__


def form(atom):
    if isinstance(atom, ast.Compare):
        ops = {"Eq": "==", "LtE": "<=", "In": " in ", "Lt": "<", "NotEq": "!="}
        parts = [_norm(atom.left)]
        for o, c in zip(atom.ops, atom.comparators):
            parts.append(ops.get(type(o).__name__, "?"))
            parts.append(_norm(c))
        return "".join(parts)
    return _norm(atom)


def rules(src):
    """[(label, [atom AST, ...])] in engine order."""
    tree = ast.parse(src)
    fn = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "classify")
    out = []
    for st in fn.body:
        if isinstance(st, ast.Try) and st.body and isinstance(st.body[0], ast.If):
            iff = st.body[0]
            ret = iff.body[0]
            label = ret.value.value if isinstance(ret, ast.Return) and isinstance(ret.value, ast.Constant) else None
            atoms = iff.test.values if isinstance(iff.test, ast.BoolOp) else [iff.test]
            out.append((label, list(atoms)))
    return tree, out


def slots(atom):
    """The editable constant slots of an atom: kind -> AST path accessor (getter, setter)."""
    s = {}
    if isinstance(atom, ast.Compare):
        if len(atom.ops) == 1 and isinstance(atom.ops[0], ast.Eq) and isinstance(atom.comparators[0], ast.Constant):
            s["set-const"] = (lambda a: a.comparators[0].value, lambda a, v: setattr(a.comparators[0], "value", v))
        if len(atom.ops) == 1 and isinstance(atom.ops[0], ast.In) and isinstance(atom.comparators[0], ast.Tuple):
            s["add-literal"] = (lambda a: None, lambda a, v: a.comparators[0].elts.append(ast.Constant(v)))
        if (len(atom.ops) == 2 and all(isinstance(o, ast.LtE) for o in atom.ops)
                and isinstance(atom.left, ast.Constant) and isinstance(atom.comparators[1], ast.Constant)):
            s["set-lo"] = (lambda a: a.left.value, lambda a, v: setattr(a.left, "value", v))
            s["set-hi"] = (lambda a: a.comparators[1].value, lambda a, v: setattr(a.comparators[1], "value", v))
    f = field_call(atom)
    if f is not None and len(f.args) > 1 and isinstance(f.args[1], ast.Constant):
        s["set-field"] = (lambda a: field_call(a).args[1].value, lambda a, v: setattr(field_call(a).args[1], "value", v))
    if (isinstance(atom, ast.Compare) and len(atom.ops) == 1 and isinstance(atom.ops[0], ast.Eq)
            and isinstance(atom.comparators[0], ast.Constant) and isinstance(atom.comparators[0].value, int)):
        s["relate-field"] = (lambda a: None, _relate)
        if PARITY_ENABLED and isinstance(atom.left, ast.Call) and isinstance(atom.left.func, ast.Name) and atom.left.func.id == "_u8":
            for kk in PARITY_KINDS:
                s[kk] = (lambda a: None, _to_parity)
    if (isinstance(atom, ast.Compare) and len(atom.ops) == 1 and isinstance(atom.ops[0], ast.Eq)
            and isinstance(atom.left, ast.Call) and isinstance(atom.comparators[0], ast.Call)):
        s["mask-both"] = (lambda a: None, _mask)
    s["drop-atom"] = (lambda a: None, None)
    return s


def _u8call(j):
    return ast.Call(func=ast.Name(id="_u8", ctx=ast.Load()), args=[ast.Name(id="m", ctx=ast.Load()), ast.Constant(j)],
                    keywords=[])


def _relate(a, j):
    a.comparators[0] = _u8call(j)


def _to_parity(a, v):
    """Replace `_u8(m, F) == C` by `((_u8(m, F) ^ _u8(m, j1) [^ _u8(m, j2)]) & 1) == c`; v = ((j1, ...), c)."""
    js, c = v
    x = a.left
    for j in js:
        x = ast.BinOp(left=x, op=ast.BitXor(), right=_u8call(j))
    a.left = ast.BinOp(left=x, op=ast.BitAnd(), right=ast.Constant(1))
    a.comparators[0] = ast.Constant(c)


def _mask(a, c):
    a.left = ast.BinOp(left=a.left, op=ast.BitAnd(), right=ast.Constant(c))
    a.comparators[0] = ast.BinOp(left=a.comparators[0], op=ast.BitAnd(), right=ast.Constant(c))


def field_call(atom):
    """The first field reader call in the atom (the field the atom tests)."""
    for n in ast.walk(atom):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in READERS:
            return n
    return None


def field_expr(atom):
    """The non-constant side of a comparison: the field value the atom tests."""
    if isinstance(atom, ast.Compare):
        if isinstance(atom.left, ast.Constant) and atom.comparators:
            return atom.comparators[0]
        return atom.left
    return atom


def _ns(tree):
    ns = {}
    helpers = ast.Module(body=[f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name != "classify"]
                         + [s for s in tree.body if isinstance(s, ast.Assign)], type_ignores=[])
    exec(compile(helpers, "<T-helpers>", "exec"), ns)
    return ns


def _eval(expr, ns, m):
    try:
        return eval(compile(ast.Expression(expr), "<f>", "eval"), dict(ns, m=m))
    except Exception:
        return None


def _classify(src):
    ns = {}
    exec(compile(src, "<T>", "exec"), ns)
    return ns["classify"]


def read_probes(task_dir, name="probes_train.jsonl"):
    with open(os.path.join(task_dir, name)) as f:
        return [(bytes.fromhex(r["hex"]), r["label"]) for r in (json.loads(x) for x in f if x.strip())]


class Task:
    def __init__(self, task_dir):
        self.dir = task_dir
        with open(os.path.join(task_dir, "engine.py")) as f:
            self.src = f.read()
        self.tree, self.rules = rules(self.src)
        self.ns = _ns(self.tree)
        self.probes = read_probes(task_dir)
        fn = _classify(self.src)
        self.symptom = [m for m, lab in self.probes if fn(m) != lab]
        self.sites = []
        for ri, (label, atoms) in enumerate(self.rules):
            for ai, a in enumerate(atoms):
                self.sites.append({"id": "r%d.a%d" % (ri, ai), "key": form(a), "rule": ri, "atom": ai, "label": label})
            self.sites.append({"id": "r%d.new" % ri, "key": "rule", "rule": ri, "atom": None, "label": label})

    def donors(self, ri):
        """Atoms (as source text) that other rules hold and rule ri lacks, most widely held first, ties by text."""
        own = {ast.unparse(a) for a in self.rules[ri][1]}
        c = collections.Counter()
        for rj, (_, atoms) in enumerate(self.rules):
            if rj != ri:
                for t in {ast.unparse(a) for a in atoms} - own:
                    c[t] += 1
        return [t for t, _ in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))]

    def atom(self, site):
        return self.rules[site["rule"]][1][site["atom"]]

    def values(self, site, kind):
        """vrule -> base value for one (site, kind)."""
        if site["key"] == "rule":
            return {"v-common": 0} if kind == "add-atom" else {}
        a = self.atom(site)
        sl = slots(a).get(kind)
        out = {}
        if sl is None:
            return out
        cur = sl[0](a)
        if kind == "drop-atom":
            return {"v-next": 0}
        if kind == "relate-field":
            fe = field_expr(a)
            c = collections.Counter()
            for m in self.symptom:
                v = _eval(fe, self.ns, m)
                for j in range(len(m)):
                    if m[j] == v and _eval(fe, self.ns, m) is not None:
                        c[j] += 1
            return {"v-symptom": [j for j, _ in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))]} if c else {}
        if kind in PARITY_KINDS:
            return {"v-parity": self._parity_ranked(site, int(kind[-1]) - 1)}
        if kind == "mask-both":
            masks = collections.Counter(n.right.value for n in ast.walk(self.tree) if isinstance(n, ast.BinOp)
                                        and isinstance(n.op, ast.BitAnd) and isinstance(n.right, ast.Constant)
                                        and isinstance(n.right.value, int) and n.right.value > 1)
            ranked = [k for k, _ in sorted(masks.items(), key=lambda kv: (-kv[1], kv[0]))]
            return {"v-sibling": list(DEMO_MASKS) + [k for k in ranked if k not in DEMO_MASKS]}
        if cur is not None:
            out["v-next"] = cur
        if kind == "set-field":
            sib = collections.Counter(sl[0](b) for s2 in self.sites if s2["key"] == site["key"] and s2["id"] != site["id"]
                                      for b in [self.atom(s2)] if kind in slots(b) and sl[0](b) != cur)
            if sib:
                out["v-sibling"] = sib.most_common(1)[0][0]
            return out
        fe = field_expr(a)
        sym = collections.Counter(v for v in (_eval(fe, self.ns, m) for m in self.symptom) if isinstance(v, (int, bytes)))
        if sym:
            out["v-symptom"] = _fit(sym.most_common(1)[0][0], cur)
        mode = collections.Counter(v for v in (_eval(fe, self.ns, m) for m, lab in self.probes if lab == site["label"])
                                   if isinstance(v, (int, bytes)))
        if mode:
            out["v-mode"] = _fit(mode.most_common(1)[0][0], cur)
        sib = collections.Counter()
        for s2 in self.sites:
            if s2["key"] == site["key"] and s2["id"] != site["id"]:
                b = self.atom(s2)
                if kind in slots(b) and slots(b)[kind][0](b) is not None and slots(b)[kind][0](b) != cur:
                    sib[slots(b)[kind][0](b)] += 1
        if sib:
            out["v-sibling"] = sib.most_common(1)[0][0]
        return {k: v for k, v in out.items() if v is not None}

    def _parity_ranked(self, site, npart):
        """Ranked [(partners, c)] for a parity over the site's field and `npart` other byte offsets: on the probes whose label is this rule's
        label (the rule's own positives) the parity must be constant; rank the partner sets by |share - 1/2| * sqrt(n), ties by text."""
        import itertools, math
        f = field_call(self.atom(site))
        if f is None or not isinstance(f.args[1], ast.Constant):
            return []
        F = f.args[1].value
        pos = [m for m, lab in self.probes if lab == site["label"]]
        if not pos:
            return []
        L = max(len(m) for m in pos)
        offs = [o for o in range(PARITY_START, L) if o != F]
        col, have = {}, {}
        for o in offs + [F]:
            col[o] = have[o] = 0
        for i, m in enumerate(pos):
            for o in offs + [F]:
                if o < len(m):
                    have[o] |= 1 << i
                    if m[o] & 1:
                        col[o] |= 1 << i
        res = []
        for sub in itertools.combinations(offs, npart):
            h, x = have[F], col[F]
            for o in sub:
                h &= have[o]
                x ^= col[o]
            x &= h
            n = bin(h).count("1")
            if n < PARITY_MIN:
                continue
            sh = bin(x).count("1") / float(n)
            res.append((-abs(sh - 0.5) * math.sqrt(n), repr(sub), sub, 1 if sh > 0.5 else 0))
        res.sort()
        return [(r[2], r[3]) for r in res]

    def materialise(self, text):
        """The edited engine source for a candidate '<site> <kind> <vrule> <off>', or None when the candidate has no
        value (the value rule yields nothing for this site) or does not apply."""
        try:
            sid, kind, vrule, off = text.split()
            off = int(off)
            site = next(s for s in self.sites if s["id"] == sid)
        except (ValueError, StopIteration):
            return None
        vals = self.values(site, kind)
        if vrule not in vals:
            return None
        if kind == "drop-atom" and (vrule != "v-next" or off != 0):
            return None  # value-free: one candidate per site
        if kind == "add-atom":
            dl = self.donors(site["rule"])
            if not 0 <= off < len(dl):
                return None
            tree, rs = rules(self.src)
            iff = self._if(tree, site["rule"])
            new = ast.parse(dl[off], mode="eval").body
            if isinstance(iff.test, ast.BoolOp):
                iff.test.values.append(new)
            else:
                iff.test = ast.BoolOp(op=ast.And(), values=[iff.test, new])
            ast.fix_missing_locations(tree)
            return ast.unparse(tree)
        if isinstance(vals[vrule], list):  # a ranked list: the offset picks the rank
            v = vals[vrule][off] if 0 <= off < len(vals[vrule]) else None
        else:
            v = _shift(vals[vrule], off)
        if v is None:
            return None
        tree, rs = rules(self.src)
        atoms = rs[site["rule"]][1]
        a = atoms[site["atom"]]
        if kind == "drop-atom":
            iff = self._if(tree, site["rule"])
            t = iff.test
            if isinstance(t, ast.BoolOp):
                del t.values[site["atom"]]
                if len(t.values) == 1:
                    iff.test = t.values[0]
            else:
                iff.test = ast.Constant(True)
        else:
            sl = slots(a)
            if kind not in sl:
                return None
            sl[kind][1](a, v)
        ast.fix_missing_locations(tree)
        return ast.unparse(tree)


def _if_of(tree, ri):
    fn = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "classify")
    tries = [st for st in fn.body if isinstance(st, ast.Try) and st.body and isinstance(st.body[0], ast.If)]
    return tries[ri].body[0]


Task._if = staticmethod(_if_of)


def _fit(v, cur):
    """A field value as a constant of the slot's type (bytes slots keep bytes, int slots keep ints)."""
    if isinstance(cur, bytes) and isinstance(v, int):
        return None
    if isinstance(cur, int) and isinstance(v, bytes):
        return None
    return v


def _shift(v, off):
    if isinstance(v, bytes):
        if off == 0:
            return v
        if not v:
            return None
        last = v[-1] + off
        return v[:-1] + bytes([last]) if 0 <= last <= 255 else None
    if isinstance(v, int):
        return v + off if v + off >= 0 else None
    return None


# ---- the three inputs t_space.build takes
_CACHE = {}


def task(task_dir):
    if task_dir not in _CACHE:
        _CACHE[task_dir] = Task(task_dir)
    return _CACHE[task_dir]


def sites(task_dir):
    return [{"id": s["id"], "key": s["key"]} for s in task(task_dir).sites]


def table_for(keys_atoms):
    """admissible rows per key: the kinds the form's slots admit, crossed with the value rules."""
    adm = {}
    for key, a in keys_atoms:
        if key in adm:
            continue
        if key == "rule":
            adm[key] = [["add-atom", v] for v in RULE_VRULES]
            continue
        kinds = [k for k in ("set-const", "set-lo", "set-hi", "add-literal", "set-field", "relate-field", "mask-both",
                             "drop-atom") + PARITY_KINDS if k in slots(a)]
        adm[key] = [[k, v] for k in kinds for v in (("v-parity",) if k in PARITY_KINDS else VRULES)]
    return adm


def table(task_dir=None):
    t = task(task_dir)
    return {"admissible": table_for([(s["key"], None if s["key"] == "rule" else t.atom(s)) for s in t.sites]),
            "vrule_order": list(VRULES + RULE_VRULES) + (["v-parity"] if PARITY_ENABLED else []),
            "initial_weights": {}}


def offsets():
    return list(OFFSETS)
