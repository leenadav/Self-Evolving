"""Two domains with supplied languages L0 and hidden FULL languages (L0 + primitives the learner lacks)."""
from .task_api import Prim


def _bool(x):
    return bool(x)


D1_L0 = {
    'lt': Prim('lt', ('int', 'int'), 'bool', lambda x, y: x < y),
    'eq': Prim('eq', ('int', 'int'), 'bool', lambda x, y: x == y),
    'band': Prim('band', ('int', 'int'), 'int', lambda x, y: x & y),
    'inset': Prim('inset', ('int', 'set'), 'bool', lambda x, s: x in s),
    'and_': Prim('and_', ('bool', 'bool'), 'bool', lambda x, y: x and y),
    'or_': Prim('or_', ('bool', 'bool'), 'bool', lambda x, y: x or y),
    'not_': Prim('not_', ('bool',), 'bool', lambda x: not x),
    'ite': Prim('ite', ('bool', 'int', 'int'), 'int', lambda c, x, y: x if c else y),
}
D1_FULL = dict(D1_L0)
D1_FULL.update({
    'add': Prim('add', ('int', 'int'), 'int', lambda x, y: x + y),
    'xor': Prim('xor', ('int', 'int'), 'int', lambda x, y: x ^ y),
})
D1_VARS = [('n', 'int'), ('t', 'int'), ('f', 'int')]
D1_RANGES = {'n': 32, 't': 8, 'f': 16}
D1_SPACE = [(n, t, f) for n in range(32) for t in range(8) for f in range(16)]
D1_POOL = [0, 1, 2, 3, 4, 8, 12, 16, 24]

D2_L0 = {
    'add': Prim('add', ('int', 'int'), 'int', lambda x, y: x + y),
    'sub': Prim('sub', ('int', 'int'), 'int', lambda x, y: x - y),
    'mul': Prim('mul', ('int', 'int'), 'int', lambda x, y: x * y),
    'max_': Prim('max_', ('int', 'int'), 'int', lambda x, y: x if x > y else y),
    'min_': Prim('min_', ('int', 'int'), 'int', lambda x, y: x if x < y else y),
}
D2_FULL = dict(D2_L0)
D2_FULL.update({
    'div': Prim('div', ('int', 'int'), 'int', lambda x, y: x // y if y else 0),
    'mod': Prim('mod', ('int', 'int'), 'int', lambda x, y: x % y if y else 0),
})
D2_VARS = [('a', 'int'), ('b', 'int')]
D2_RANGES = {'a': 16, 'b': 16}
D2_SPACE = [(a, b) for a in range(16) for b in range(16)]
D2_POOL = [0, 1, 2, 3, 4, 5]

DOMAINS = {
    'D1': dict(L0=D1_L0, FULL=D1_FULL, vars=D1_VARS, space=D1_SPACE, pool=D1_POOL, ranges=D1_RANGES),
    'D2': dict(L0=D2_L0, FULL=D2_FULL, vars=D2_VARS, space=D2_SPACE, pool=D2_POOL, ranges=D2_RANGES),
}


def to_json_ast(ast):
    if ast[0] == 'const' and isinstance(ast[1], frozenset):
        return ['cset', sorted(ast[1])]
    if ast[0] in ('var', 'const'):
        return list(ast)
    return [ast[0]] + [to_json_ast(c) for c in ast[1:]]


def from_json_ast(j):
    if j[0] == 'cset':
        return ('const', frozenset(j[1]))
    if j[0] in ('var', 'const'):
        return tuple(j)
    return tuple([j[0]] + [from_json_ast(c) for c in j[1:]])
