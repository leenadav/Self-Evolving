"""The small expression language in which a writer (a local LLM, or the random control) states a rule about an item's bytes. Target-free.

A rule is one plain Python expression over `b` (the item as a list of ints) that must be true for every valid item. Unknown numbers may be left as holes,
and the ENGINE, not the writer, finds their values from the example files:
  P, Q, R   a position (0..23, or -8..-1 from the end)      K   a small number 1..8      A, C   any byte value 0..255
SUPPLIED by us: the hole ranges, the allowed Python subset, and one helper xor(seq). Nothing is executed that is not on the node/name allowlist below."""
import ast
import re
import signal
import warnings
from contextlib import contextmanager, nullcontext
from itertools import product

try:
    import numpy as np
except ImportError:      # numpy only makes the search for constants fast; without it every constant is tried in turn (slower; for tests, not for runs)
    np = None

POS = list(range(24)) + list(range(-8, 0))
SMALL = list(range(1, 9))
SCALAR = {"P": POS, "Q": POS, "R": POS, "K": SMALL}
VECTOR = ("A", "C")
FUNCS = {"len": len, "sum": sum, "min": min, "max": max, "sorted": sorted, "abs": abs, "list": list, "set": set, "any": any, "all": all, "range": range, "zip": zip, "reversed": reversed}
METHODS = {"count", "index"}
NODES = (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.USub, ast.Invert, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Mod, ast.FloorDiv, ast.BitXor,
         ast.BitAnd, ast.BitOr, ast.RShift, ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Call, ast.Name, ast.Load, ast.Store,
         ast.Constant, ast.Subscript, ast.Slice, ast.GeneratorExp, ast.ListComp, ast.comprehension, ast.Attribute, ast.Tuple, ast.List)


def _xor(s):
    c = 0
    for x in s:
        c ^= x
    return c


FUNCS["xor"] = _xor
ENV = dict(FUNCS, __builtins__={}, _and=np.logical_and if np else lambda x, y: x and y, _or=np.logical_or if np else lambda x, y: x or y)
BOOLS = (bool, np.bool_) if np else (bool,)
QUIET = (lambda: np.errstate(all="ignore")) if np else nullcontext


class Refused(Exception):
    pass


class TimeUp(Exception):
    pass


@contextmanager
def limit(seconds):
    def stop(*a):
        raise TimeUp()
    old = signal.signal(signal.SIGALRM, stop); signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0); signal.signal(signal.SIGALRM, old)


class _Bool(ast.NodeTransformer):
    """and/or on arrays of candidate constants"""
    def visit_BoolOp(self, n):
        self.generic_visit(n); f = "_and" if isinstance(n.op, ast.And) else "_or"; out = n.values[0]
        for v in n.values[1:]:
            out = ast.Call(ast.Name(f, ast.Load()), [out, v], [])
        return out


class Template:
    """A parsed, allowed expression, with its holes."""
    def __init__(self, text):
        self.text = text.strip()
        if len(self.text) > 160:
            raise Refused("too long")
        try:
            tree = ast.parse(self.text, mode="eval")
        except (SyntaxError, ValueError, MemoryError, RecursionError):
            raise Refused("not an expression")
        bound = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        for n in ast.walk(tree):
            if not isinstance(n, NODES):
                raise Refused("not allowed: %s" % type(n).__name__)
            if isinstance(n, ast.Name) and n.id not in ENV and n.id not in ("b",) + tuple(SCALAR) + VECTOR and n.id not in bound:
                raise Refused("unknown name %s" % n.id)
            if isinstance(n, ast.Name) and n.id.startswith("_"):
                raise Refused("name")
            if isinstance(n, ast.Attribute) and n.attr not in METHODS:
                raise Refused("attribute %s" % n.attr)
            if isinstance(n, ast.Constant) and not (isinstance(n.value, int) and abs(n.value) <= 65536):
                raise Refused("constant")
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        if "b" not in names or bound & (set(SCALAR) | set(VECTOR) | {"b"} | set(ENV)):
            raise Refused("does not speak about b")
        self.text = ast.unparse(tree)
        self.scalars = [h for h in SCALAR if h in names]; self.vectors = [h for h in VECTOR if h in names]; self.tree = tree
        self.code = compile(ast.fix_missing_locations(_Bool().visit(ast.parse(self.text, mode="eval"))), "<rule>", "eval")

    def variants(self):
        """The writer's own shape first, then what the engine makes of it: literal positions and odd literal numbers become holes (a writer that wrote b[5] may have
        the right idea at the wrong place), and an equality without an unknown constant is also tried with one added and one xor-ed. Generic; the same for every writer."""
        out = [self]; m, c = {}, {}; free, nums = [h for h in "PQR" if h not in self.scalars], [h for h in "CA" if h not in self.vectors]

        class L(ast.NodeTransformer):
            def visit_Subscript(s, n):
                if isinstance(n.slice, ast.Slice):
                    s.generic_visit(n); return n
                if isinstance(n.slice, ast.Constant) or isinstance(n.slice, ast.UnaryOp) and isinstance(n.slice.operand, ast.Constant):
                    k = ast.unparse(n.slice)
                    if k not in m and free:
                        m[k] = free.pop(0)
                    if k in m:
                        n.slice = ast.Name(m[k], ast.Load())
                    return n
                s.generic_visit(n); return n

            def visit_Slice(s, n): return n

            def visit_Constant(s, n):
                if n.value in (0, 1, 2, 255, 256):
                    return n
                if n.value not in c and nums:
                    c[n.value] = nums.pop(0)
                return ast.Name(c[n.value], ast.Load()) if n.value in c else n
        t = ast.unparse(L().visit(ast.parse(self.text, mode="eval")))
        if m or c:
            out.append(Template(t))
        e = out[-1].tree.body
        if isinstance(e, ast.Compare) and len(e.ops) == 1 and isinstance(e.ops[0], ast.Eq) and "C" not in out[-1].vectors:
            x, y = ast.unparse(e.left), ast.unparse(e.comparators[0])
            if re.fullmatch(r"b\[[^\[\]:]*\]", y):
                x, y = y, x
            out += [Template("%s == (%s + C) %% 256" % (x, y)), Template("%s == (%s) %% 256 ^ C" % (x, y))]
        return out

    def bind(self, values):
        class B(ast.NodeTransformer):
            def visit_Name(s, n):
                return ast.copy_location(ast.parse(str(int(values[n.id])), mode="eval").body, n) if n.id in values else n
        return ast.unparse(B().visit(ast.parse(self.text, mode="eval")))

    def fits(self, items, seconds=4.0, most=400):
        """Every way to fill the holes that is true on all items. Returns (list of value dicts, number of fillings tried)."""
        env = dict(ENV); shape = (); loop = list(self.scalars)
        if np is None:
            loop += self.vectors
        else:
            A = np.arange(256, dtype=np.int64)
        if np is None:
            pass
        elif self.vectors == ["A", "C"]:
            env["A"], env["C"], shape = A[:, None], A[None, :], (256, 256)
        elif self.vectors:
            env[self.vectors[0]], shape = A, (256,)
        out, tried = [], 0; size = 256 ** len(shape); L = [list(x) for x in items]
        with limit(seconds), warnings.catch_warnings(), QUIET():
            warnings.simplefilter("ignore")
            for vals in product(*[SCALAR.get(h, range(256)) for h in loop]):
                tried += size; env.update(zip(loop, vals)); good = None
                for x in L:
                    env["b"] = x
                    try:
                        r = eval(self.code, env)
                    except TimeUp:
                        raise
                    except Exception:
                        good = None; break
                    if shape:
                        r = np.broadcast_to(np.asarray(r, bool), shape); good = r if good is None else good & r
                        if not good.any():
                            good = None; break
                    else:
                        good = True if isinstance(r, BOOLS) and bool(r) else None
                        if good is None:
                            break
                if good is None:
                    continue
                base = dict(zip(loop, vals))
                if shape:
                    for ix in np.argwhere(good)[:4]:
                        out.append(dict(base, **{h: int(v) for h, v in zip(self.vectors, ix)}))
                else:
                    out.append(base)
                if len(out) >= most:
                    break
        return out, tried


class Bound:
    """A rule with all numbers known. holds(item) -> bool; an error (a missing position) counts as broken."""
    def __init__(self, text):
        self.text = text; self.code = Template(text).code

    def holds(self, x):
        env = dict(ENV); env["b"] = list(x)
        try:
            with QUIET():
                return bool(eval(self.code, env))
        except TimeUp:
            raise
        except Exception:
            return False
