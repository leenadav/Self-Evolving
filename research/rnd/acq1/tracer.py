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


class _Probe(ast.NodeTransformer):
    def __init__(self):
        self.lines = {}

    def visit_Compare(self, node):
        self.generic_visit(node)
        nid = len(self.lines)
        self.lines[nid] = node.lineno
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
