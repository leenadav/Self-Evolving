"""Tier S extension of the T adapter (grammar rev 1 files t_adapter.py and t_space.py are NOT changed, their hashes in GRAMMAR.sha256 stay valid).
Adds two edit kinds, `to-parity-k2` and `to-parity-k3`, with one value rule `v-parity`, on a field-equality atom `_u8(m, F) == C`:
it replaces the atom by `((_u8(m, F) ^ _u8(m, j1) [^ _u8(m, j2)]) & 1) == c`. v-parity ranks the partner offsets (j1[, j2]), j >= 8, by how constant bit 0 of the XOR is on the training probes
labelled with the rule's own label (|share - 1/2| * sqrt(n), n >= 10, ties by text); c is the constant parity; the offset picks the rank. Same API as t_adapter: task, sites, table, offsets."""
import ast
import itertools
import math

import t_adapter as A

PARITY_KINDS = ("to-parity-k2", "to-parity-k3")
START = 8
MIN_N = 10


class Task(A.Task):
    def _eligible(self, site):
        if site["key"] == "rule":
            return False
        a = self.atom(site)
        return (isinstance(a, ast.Compare) and len(a.ops) == 1 and isinstance(a.ops[0], ast.Eq) and isinstance(a.left, ast.Call)
                and isinstance(a.left.func, ast.Name) and a.left.func.id == "_u8" and isinstance(a.comparators[0], ast.Constant)
                and isinstance(a.left.args[1], ast.Constant))

    def values(self, site, kind):
        if kind in PARITY_KINDS:
            return {"v-parity": self._ranked(site, int(kind[-1]) - 1)} if self._eligible(site) else {}
        return A.Task.values(self, site, kind)

    def _ranked(self, site, npart):
        F = self.atom(site).left.args[1].value
        pos = [m for m, lab in self.probes if lab == site["label"]]
        if not pos:
            return []
        L = max(len(m) for m in pos)
        offs = [o for o in range(START, L) if o != F]
        col = {o: 0 for o in offs + [F]}
        have = dict(col)
        for i, m in enumerate(pos):
            for o in col:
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
            if n < MIN_N:
                continue
            sh = bin(x).count("1") / float(n)
            res.append((-abs(sh - 0.5) * math.sqrt(n), repr(sub), sub, 1 if sh > 0.5 else 0))
        res.sort()
        return [(r[2], r[3]) for r in res]

    def materialise(self, text):
        try:
            sid, kind, vrule, off = text.split()
            off = int(off)
            site = next(s for s in self.sites if s["id"] == sid)
        except (ValueError, StopIteration):
            return A.Task.materialise(self, text)
        if kind not in PARITY_KINDS:
            return A.Task.materialise(self, text)
        ranked = self.values(site, kind).get(vrule)
        if not ranked or not 0 <= off < len(ranked):
            return None
        js, c = ranked[off]
        tree, rs = A.rules(self.src)
        a = rs[site["rule"]][1][site["atom"]]
        x = a.left
        for j in js:
            x = ast.BinOp(left=x, op=ast.BitXor(), right=A._u8call(j))
        a.left = ast.BinOp(left=x, op=ast.BitAnd(), right=ast.Constant(1))
        a.comparators[0] = ast.Constant(c)
        ast.fix_missing_locations(tree)
        return ast.unparse(tree)


_CACHE = {}


def task(task_dir):
    if task_dir not in _CACHE:
        _CACHE[task_dir] = Task(task_dir)
    return _CACHE[task_dir]


def sites(task_dir):
    return [{"id": s["id"], "key": s["key"]} for s in task(task_dir).sites]


def table(task_dir=None):
    t = task(task_dir)
    base = A.table_for([(s["key"], None if s["key"] == "rule" else t.atom(s)) for s in t.sites])
    for s in t.sites:
        if t._eligible(s) and not any(k in PARITY_KINDS for k, _ in base[s["key"]]):
            base[s["key"]] = base[s["key"]] + [[k, "v-parity"] for k in PARITY_KINDS]
    return {"admissible": base, "vrule_order": list(A.VRULES + A.RULE_VRULES) + ["v-parity"], "initial_weights": {}}


def offsets():
    return A.offsets()
