"""First-failure tracer for a Python engine with a `classify(data)` entry point (target-free: T's source and inputs only).

Every comparison of T is instrumented. For each input, the trace records each comparison evaluated, as
(node id, line, value, result). The value is the comparison's non-constant operand. The decisive comparison is the
last one evaluated, the test that decided the output. This follows the M3 generator's own structural analyser
(m3_generator/m3_analyser.py), with the operand value added. Operands are evaluated a second time to record them; the
engines are pure functions of their input, so this has no side effect."""
import ast


def _operand(node):
    """The first operand of a comparison that is not a constant: the field the test reads."""
    for e in [node.left] + list(node.comparators):
        if not isinstance(e, ast.Constant):
            return e
    return node.left


def shape(node, in_loop):
    """A name-free shape of a comparison: operator(s), the operand's node type, whether a constant is compared,
    whether it sits in a loop."""
    ops = "".join(type(o).__name__ for o in node.ops)
    opnd = _operand(node)
    sub = type(opnd).__name__ + (":" + type(opnd.op).__name__ if isinstance(opnd, ast.BinOp) else "")
    const = any(isinstance(e, ast.Constant) for e in [node.left] + list(node.comparators))
    return "%s|%s|%s|%s" % (ops, sub, "c" if const else "v", "loop" if in_loop else "flat")


class _Probe(ast.NodeTransformer):
    def __init__(self):
        self.lines = {}
        self.shapes = {}
        self._loops = 0

    def visit_For(self, node):
        self._loops += 1
        self.generic_visit(node)
        self._loops -= 1
        return node

    visit_While = visit_For

    def visit_Compare(self, node):
        self.generic_visit(node)
        nid = len(self.lines)
        self.lines[nid] = node.lineno
        self.shapes[nid] = shape(node, self._loops > 0)
        val = _operand(node)
        call = ast.Call(func=ast.Name(id="__p", ctx=ast.Load()),
                        args=[ast.Constant(nid), ast.Lambda(args=ast.arguments(posonlyargs=[], args=[], vararg=None,
                                                                              kwonlyargs=[], kw_defaults=[], kwarg=None,
                                                                              defaults=[]), body=val), node],
                        keywords=[])
        return ast.copy_location(call, node)


def _freeze(v):
    if isinstance(v, (bytes, bytearray)):
        return ("bytes", len(v))
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    try:
        return ("len", len(v))
    except TypeError:
        return repr(type(v).__name__)


class Traced:
    def __init__(self, src):
        tree = ast.parse(src)
        self.probe = _Probe()
        tree = self.probe.visit(tree)
        ast.fix_missing_locations(tree)
        self.trace = []
        ns = {"__p": self._p}
        exec(compile(tree, "<T>", "exec"), ns)
        self.fn = ns["classify"]
        self.lines = self.probe.lines
        self.shapes = self.probe.shapes

    def _p(self, nid, val, res):
        try:
            v = _freeze(val())
        except Exception:
            v = None
        self.trace.append((nid, v, bool(res)))
        return res

    def run(self, data):
        """(output, trace). A crash is output '<error>'."""
        self.trace = []
        try:
            out = self.fn(data)
        except Exception:
            out = "<error>"
        return out, list(self.trace)
