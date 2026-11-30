"""M3 generator: the generic structural analyser (spec 4.1 and V6). analyse(T_source, symptom_inputs, ordinary_inputs) -> key.
First-failure tracing: every comparison of T is instrumented; on each symptom input the last comparison evaluated is the test that decided the wrong
output; the most suspicious (comparison, result) pair, by Ochiai against the ordinary inputs T recognises, is classified by the shape of its
syntax tree. It sees T and inputs only: never E*, labels, the tables or the recipe. Names do not matter; only operators, operand shapes and ancestors."""
import ast, math, collections


class _Probe(ast.NodeTransformer):
    def __init__(self):
        self.nodes = {}
        self.parents = {}

    def visit_Compare(self, node):
        self.generic_visit(node)
        nid = len(self.nodes)
        self.nodes[nid] = node
        call = ast.Call(func=ast.Name(id="__p", ctx=ast.Load()), args=[ast.Constant(nid), node], keywords=[])
        return ast.copy_location(call, node)


def _parents(tree):
    par = {}
    for p in ast.walk(tree):
        for c in ast.iter_child_nodes(p):
            par[c] = p
    return par


def _in_loop(node, par):
    while node in par:
        node = par[node]
        if isinstance(node, (ast.For, ast.While)):
            return True
        if isinstance(node, ast.FunctionDef):
            return False
    return False


def classify_node(cmp_node, par):
    ops = cmp_node.ops
    left = cmp_node.left
    comp = cmp_node.comparators[0]
    if len(ops) == 2 and isinstance(ops[0], ast.LtE) and isinstance(ops[1], ast.LtE):
        return 3
    op = ops[0]
    if isinstance(op, (ast.In, ast.NotIn)):
        if isinstance(left, ast.BinOp):
            if isinstance(left.op, ast.Mod):
                return 9
            if isinstance(left.op, ast.Add):
                return 10
        if isinstance(left, ast.Subscript):
            return 11
        return 1
    if isinstance(op, ast.Is) and isinstance(comp, ast.Constant) and comp.value is None:
        return 6
    if isinstance(op, ast.Eq):
        if isinstance(left, ast.BinOp) and isinstance(left.op, ast.BitAnd):
            if isinstance(left.right, ast.Constant) and left.right.value == 1:   # tier S: bit 0 of a field (15) or of an XOR of 2 (13) or 3 (14) fields; no legacy mask is 1
                k, x = 1, left.left
                while isinstance(x, ast.BinOp) and isinstance(x.op, ast.BitXor):
                    k, x = k + 1, x.left
                return {1: 15, 2: 13, 3: 14}.get(k, 4)
            return 4
        if isinstance(comp, ast.Name) and _in_loop(cmp_node, par):
            return 6
        return 2
    if isinstance(op, ast.GtE):
        return 8 if _in_loop(cmp_node, par) else 7
    if isinstance(op, ast.LtE):
        if isinstance(left, ast.Call):
            return 5
        if isinstance(left, ast.BinOp) and isinstance(left.op, ast.Mod):
            return 12
    return 0


def analyse(src, symptom, ordinary):
    tree = ast.parse(src)
    probe = _Probe()
    tree2 = probe.visit(tree)
    ast.fix_missing_locations(tree2)
    trace = []

    def p(i, val):
        trace.append((i, bool(val)))
        return val

    ns = {"__p": p}
    exec(compile(tree2, "<T>", "exec"), ns)
    fn = ns["classify"]
    par = _parents(ast.parse(src))
    # the node ids refer to the transformed tree; classify on the transformed node's original comparison
    last_f = collections.Counter()
    for x in symptom:
        trace.clear()
        fn(x)
        if trace:
            last_f[trace[-1]] += 1
    last_p = collections.Counter()
    npass = 0
    for x in ordinary:
        trace.clear()
        r = fn(x)
        if r is not None:
            npass += 1
            if trace:
                last_p[trace[-1]] += 1
    F = float(len(symptom)) or 1.0
    best, bs = None, -1.0
    for pair, ef in last_f.items():
        ep = last_p.get(pair, 0)
        s = ef / math.sqrt(F * (ef + ep))
        if s > bs or (s == bs and best is not None and pair < best):
            best, bs = pair, s
    if best is None:
        return {"key": 0, "score": 0.0}
    node = probe.nodes[best[0]]
    par2 = {}
    for pn in ast.walk(tree2):
        for c in ast.iter_child_nodes(pn):
            par2[c] = pn
    # node sits inside the probe call in the transformed tree; its ancestors are the same constructs
    return {"key": classify_node(node, par2), "score": round(bs, 4), "node_line": getattr(node, "lineno", 0), "result": best[1]}
