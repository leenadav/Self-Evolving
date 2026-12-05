"""Domain plug-ins (NON-networking). Seeded RNG is used ONLY to generate curricula/inputs, never inside the learner."""
import random
from engine import Op

class Domain:
    def __init__(self, name, ops, terminals, valid, target_type, gen_input):
        self.name, self.ops_objs, self.terminals, self.valid = name, ops, terminals, valid
        self.ops, self.target_type, self.gen_input = ops, target_type, gen_input

# ---- D1: integer arithmetic formulae over x,y ----
def _ivalid(v): return isinstance(v, int) and abs(v) <= 10**6
ARITH = Domain('arith',
    [Op('add', ('i', 'i'), 'i', lambda a, b: a + b), Op('sub', ('i', 'i'), 'i', lambda a, b: a - b),
     Op('mul', ('i', 'i'), 'i', lambda a, b: a * b)],
    [('x', 'i', lambda e: e['x']), ('y', 'i', lambda e: e['y']), ('one', 'i', lambda e: 1)],
    _ivalid, 'i', lambda r: {'x': r.randint(-7, 7), 'y': r.randint(-7, 7)})

# ---- D2: string transformations over s,t ----
def _svalid(v): return isinstance(v, str) and len(v) <= 24
STR = Domain('str',
    [Op('upper', ('s',), 's', str.upper), Op('lower', ('s',), 's', str.lower),
     Op('first', ('s',), 's', lambda a: a[:1]), Op('rest', ('s',), 's', lambda a: a[1:]),
     Op('rev', ('s',), 's', lambda a: a[::-1]), Op('cat', ('s', 's'), 's', lambda a, b: a + b)],
    [('s', 's', lambda e: e['s']), ('t', 's', lambda e: e['t']), ('dot', 's', lambda e: '.'), ('dash', 's', lambda e: '-')],
    _svalid, 's',
    lambda r: {'s': ''.join(r.choice('abcdeXYZQw') for _ in range(r.randint(2, 5))),
               't': ''.join(r.choice('fghijKLMNo') for _ in range(r.randint(2, 5)))})

def A(h, *c): return (h,) + c
X, Y, ONE = ('x',), ('y',), ('one',)
def sq1(a): return A('add', A('mul', a, a), ONE)
def dd(a, b): return A('mul', A('add', a, b), A('sub', a, b))
ARITH_SHARED = [sq1(X), sq1(Y), A('add', sq1(X), Y), A('mul', sq1(Y), X), sq1(A('add', X, Y)), sq1(A('sub', X, Y)),
    A('mul', sq1(X), sq1(Y)), A('add', sq1(X), sq1(Y)), sq1(sq1(X)), sq1(A('mul', X, Y)), A('sub', sq1(X), X),
    A('mul', sq1(X), X), sq1(A('add', X, ONE)), A('add', sq1(Y), A('add', X, X)), dd(X, Y), dd(Y, X),
    A('add', dd(X, Y), ONE), A('mul', dd(X, Y), X), dd(A('add', X, ONE), Y), dd(X, A('add', Y, Y)),
    sq1(dd(X, Y)), A('add', dd(X, Y), sq1(Y)), A('mul', dd(Y, X), Y), dd(sq1(X), Y)]

S, T, DOT, DASH = ('s',), ('t',), ('dot',), ('dash',)
def cap(a): return A('cat', A('upper', A('first', a)), A('lower', A('rest', a)))
def wrap(a): return A('cat', DASH, A('cat', a, DASH))
STR_SHARED = [cap(S), cap(T), A('cat', cap(S), DOT), cap(A('rev', S)), A('rev', cap(S)), A('cat', cap(S), cap(T)),
    cap(A('cat', S, T)), A('cat', cap(T), cap(S)), cap(A('rest', S)), A('cat', DOT, cap(T)), wrap(S), wrap(T),
    wrap(cap(S)), wrap(A('rev', S)), wrap(A('cat', S, T)), A('cat', wrap(S), cap(T)), wrap(A('upper', T)),
    A('cat', cap(S), wrap(T)), wrap(wrap(S)), cap(A('rev', T)), A('cat', cap(A('rest', S)), DOT)]

def random_tree(dom, r, size, ty):
    """seeded random well-typed tree of exactly `size` nodes (control curricula)."""
    if size == 1:
        return (r.choice([n for (n, t, g) in dom.terminals if t == ty]),)
    ops = [o for o in dom.ops if o.rtype == ty and len(o.argtypes) <= size - 1]
    while True:
        o = r.choice(ops); k = len(o.argtypes)
        if k == 1: return (o.name, random_tree(dom, r, size - 1, o.argtypes[0]))
        if size - 1 >= k:
            hu = any(len(q.argtypes) == 1 for q in dom.ops)
            opts = [a for a in range(1, size - 1) if hu or (a % 2 == 1 and (size - 1 - a) % 2 == 1)]
            if not opts: continue
            a = r.choice(opts)
            return (o.name, random_tree(dom, r, a, o.argtypes[0]), random_tree(dom, r, size - 1 - a, o.argtypes[1]))

def tsz(t): return 1 + sum(tsz(c) for c in t[1:])

def control(dom, shared, seed):
    """same size profile as the shared curriculum, random structure (no planted shared concept)."""
    r = random.Random(seed); out = []
    for t in shared:
        out.append(random_tree(dom, r, tsz(t), dom.target_type))
    return out

class Task:
    def __init__(self, dom, target, seed, ntrain=4, nprobe=6, ntest=12):
        from engine import Lang
        r = random.Random(seed)
        lang = Lang(dom, {})
        self.name = repr(target)
        self._target = target                  # HIDDEN: harness only
        mk = lambda n: [dom.gen_input(r) for _ in range(n)]
        self.train = [(i, lang.ev(target, i)) for i in mk(ntrain)]
        self.probe_inputs = mk(nprobe)         # lawful channel: inputs visible, labels only via charged oracle
        self._probe_labels = [lang.ev(target, i) for i in self.probe_inputs]
        self._test = [(i, lang.ev(target, i)) for i in mk(ntest)]   # HIDDEN: harness only
        self.queries = 0
    def oracle(self, j):
        self.queries += 1
        return self._probe_labels[j]
