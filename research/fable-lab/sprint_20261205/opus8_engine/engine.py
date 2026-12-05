"""Domain-agnostic concept-formation engine (Opus 8, sprint 2026-12-05).
The core knows NOTHING about any domain. A domain plug-in supplies: typed base ops (name, argtypes, rtype, fn),
terminals (name, type, getter(input)), a value validity predicate, and a target type.
Programs are trees: (head, child...). Terminals are 1-tuples. Pattern holes are ('#k',).
Cost unit 'ev' = one primitive application over the whole input vector. A learned op costs
(#base nodes in its body) ev per application, so library calls are NOT hidden behind one nominal check.
Abstraction cost unit 'au' = one pattern/tree node comparison; charged 1 au = 1 ev in compute totals.
Deterministic: no randomness anywhere in this file."""
import itertools

class Op:
    __slots__ = ('name', 'argtypes', 'rtype', 'fn', 'cost', 'body')
    def __init__(s, name, argtypes, rtype, fn=None, cost=1, body=None):
        s.name, s.argtypes, s.rtype, s.fn, s.cost, s.body = name, tuple(argtypes), rtype, fn, cost, body

def tsize(t):
    return 1 + sum(tsize(c) for c in t[1:])

def heads(t):
    yield t[0]
    for c in t[1:]:
        yield from heads(c)

def subst(body, args):
    h = body[0]
    if h[0] == '#':
        return args[int(h[1:])]
    return (h,) + tuple(subst(c, args) for c in body[1:])

class Lang:
    """Base ops + terminals + current library; evaluation and typing."""
    def __init__(self, dom, lib):
        self.dom, self.lib = dom, lib
        self.base = {o.name: o for o in dom.ops}
        self.terms = {n: (ty, g) for (n, ty, g) in dom.terminals}
    def inline(self, t):
        if t[0] in self.lib:
            return self.inline(subst(self.lib[t[0]].body, [self.inline(c) for c in t[1:]]))
        return (t[0],) + tuple(self.inline(c) for c in t[1:])
    def type_of(self, t):
        h = t[0]
        if h in self.terms: return self.terms[h][0]
        if h in self.base: return self.base[h].rtype
        return self.lib[h].rtype
    def ev(self, t, inp, holes=None):  # scalar evaluation of a BASE-form tree
        h = t[0]
        if h[0] == '#': return holes[int(h[1:])]
        if len(t) == 1: return self.terms[h][1](inp)
        return self.base[h].fn(*[self.ev(c, inp, holes) for c in t[1:]])

def compositions(n, k):
    if k == 1:
        yield (n,); return
    for i in range(1, n - k + 2):
        for rest in compositions(n - i, k - 1):
            yield (i,) + rest

class Enumerator:
    """Bottom-up typed enumeration, observational-equivalence (OE) pruning over the fixed input vector
    (train inputs + lawful probe inputs; inputs only, never labels). Yields None when budget is hit
    (driver may raise budget_ref[0] and resume = escalation)."""
    def __init__(self, lang, ops, inputs, max_size):
        self.lang, self.ops, self.inputs, self.max_size = lang, ops, inputs, max_size
        self.bank, self.seen, self.spent, self.status, self.generated = {}, {}, 0, None, 0
    def apply(self, op, argvecs):
        out = []
        valid = self.lang.dom.valid
        try:
            if op.body is None:
                f = op.fn
                for i in range(len(self.inputs)):
                    v = f(*[a[i] for a in argvecs])
                    if not valid(v): return None
                    out.append(v)
            else:
                for i, inp in enumerate(self.inputs):
                    v = self.lang.ev(op.body, inp, [a[i] for a in argvecs])
                    if not valid(v): return None
                    out.append(v)
        except Exception:
            return None
        return tuple(out)
    def run(self, budget_ref):
        for size in range(1, self.max_size + 1):
            if size == 1:
                for n, (ty, g) in self.lang.terms.items():
                    while self.spent + 1 > budget_ref[0]: yield None
                    self.spent += 1
                    vec = tuple(g(i) for i in self.inputs)
                    S = self.seen.setdefault(ty, set())
                    if vec in S: continue
                    S.add(vec); self.generated += 1
                    self.bank.setdefault((ty, 1), []).append(((n,), vec))
                    yield 1, ty, (n,), vec
                continue
            for op in self.ops:
                k = len(op.argtypes)
                if k == 0 or k > size - 1: continue
                for split in compositions(size - 1, k):
                    lists = [self.bank.get((op.argtypes[j], split[j])) for j in range(k)]
                    if not all(lists): continue
                    for combo in itertools.product(*lists):
                        while self.spent + op.cost > budget_ref[0]: yield None
                        self.spent += op.cost
                        vec = self.apply(op, [c[1] for c in combo])
                        if vec is None: continue
                        S = self.seen.setdefault(op.rtype, set())
                        if vec in S: continue
                        S.add(vec); self.generated += 1
                        prog = (op.name,) + tuple(c[0] for c in combo)
                        self.bank.setdefault((op.rtype, size), []).append((prog, vec))
                        yield size, op.rtype, prog, vec
        self.status = 'exhausted'

def solve(lang, train, probe_inputs, oracle, B, E, Q, delta, use_queries, max_size=15):
    """One task. Phase 1 budget B over current library; on failure escalate to B+E (generic: same search, more
    budget) and emit an explicit verdict. Candidates = all OE-distinct programs consistent with known labels
    at sizes s_first..s_first+delta; distinguishing queries on probe inputs (oracle = lawful channel, charged),
    abstain if still inseparable when Q queries are spent."""
    ops = list(lang.dom.ops_objs) + [lang.lib[k].op for k in sorted(lang.lib)]
    inputs = [i for i, _ in train] + list(probe_inputs)
    ntr = len(train)
    spec = {j: o for j, (_, o) in enumerate(train)}
    en = Enumerator(lang, ops, inputs, max_size)
    budget = [B]; phase = 1; verdicts = []; queries = 0; cands = []; s_first = None
    tt = lang.dom.target_type
    it = en.run(budget)
    def resolve(cs):
        nonlocal queries
        alive = cs
        while True:
            dis = [j for j in range(ntr, len(inputs)) if j not in spec and len({c[1][j] for c in alive}) > 1]
            if not dis or not use_queries:
                return ('admit', alive[0][0])
            if queries >= Q:
                return ('abstain', None)
            j = min(dis, key=lambda j: (max(sum(1 for c in alive if c[1][j] == v) for v in {c[1][j] for c in alive}), j))
            y = oracle(j - ntr); queries += 1; spec[j] = y
            alive = [c for c in alive if c[1][j] == y]
            if not alive:
                return ('refuted', None)
    pending = None
    while True:
        item = pending if pending is not None else next(it, 'END')
        pending = None
        if item == 'END':
            break
        if item is None:
            if phase == 1:
                verdicts.append('P1:BUDGET-LIMITED(inconclusive, spent=%d)' % en.spent)
                phase = 2; budget[0] = B + E
                continue
            verdicts.append('P2:BUDGET-LIMITED(spent=%d)' % en.spent)
            break
        size, ty, prog, vec = item
        if s_first is not None and size > s_first + delta:
            r = resolve(cands)
            if r[0] != 'refuted':
                return dict(status=r[0], prog=r[1], spent=en.spent, queries=queries, verdicts=verdicts,
                            phase=phase, ncands=len(cands), generated=en.generated)
            cands, s_first = [], None
            pending = item
            continue
        if ty == tt and all(vec[j] == o for j, o in spec.items()):
            cands.append((prog, vec))
            if s_first is None: s_first = size
    if cands:
        r = resolve(cands)
        if r[0] != 'refuted':
            return dict(status=r[0], prog=r[1], spent=en.spent, queries=queries, verdicts=verdicts,
                        phase=phase, ncands=len(cands), generated=en.generated)
    if en.status == 'exhausted':
        verdicts.append('INSUFFICIENT: no consistent program of size<=%d over current library (PROVED by exhaustion)' % max_size)
    return dict(status='fail', prog=None, spent=en.spent, queries=queries, verdicts=verdicts, phase=phase,
                ncands=0, generated=en.generated)

# ---------------- abstraction (deterministic anti-unification + DL-reduction utility) ----------------
class Counter:
    def __init__(self): self.n = 0

def subtrees(t):
    yield t
    for c in t[1:]:
        yield from subtrees(c)

def antiunify(a, b, lang, sub):
    if a == b: return a
    if a[0] == b[0] and len(a) == len(b) and len(a) > 1:
        kids = [antiunify(x, y, lang, sub) for x, y in zip(a[1:], b[1:])]
        if any(k is None for k in kids): return None
        return (a[0],) + tuple(kids)
    ta, tb = lang.type_of(a), lang.type_of(b)
    if ta != tb: return None
    if (a, b) not in sub: sub[(a, b)] = (len(sub), ta)
    return ('#%d' % sub[(a, b)][0],)

def match(p, t, bind, ptypes, lang, cnt):
    cnt.n += 1
    h = p[0]
    if h[0] == '#':
        if h in bind: return bind[h] == t
        if lang.type_of(t) != ptypes[int(h[1:])]: return False
        bind[h] = t; return True
    if h != t[0] or len(p) != len(t): return False
    return all(match(x, y, bind, ptypes, lang, cnt) for x, y in zip(p[1:], t[1:]))

def rewrite(t, pat, ptypes, name, lang, cnt):
    """greedy top-down non-overlapping rewrite; returns (tree, nmatches)"""
    bind = {}
    if match(pat, t, bind, ptypes, lang, cnt):
        args = [bind['#%d' % i] for i in range(len(ptypes))]
        res = [rewrite(a, pat, ptypes, name, lang, cnt) for a in args]
        return (name,) + tuple(r[0] for r in res), 1 + sum(r[1] for r in res)
    if len(t) == 1: return t, 0
    res = [rewrite(c, pat, ptypes, name, lang, cnt) for c in t[1:]]
    return (t[0],) + tuple(r[0] for r in res), sum(r[1] for r in res)

def body_nodes(p):
    return sum(1 for h in heads(p) if h[0] != '#')

def propose(lang, corpus, newest_idx, max_holes=2, cnt=None, min_body=3):
    """candidate patterns = anti-unifications of subtrees of the newest solution with subtrees of earlier
    solutions of OTHER tasks (corpus already rewritten with current library)."""
    new = [t for (i, t) in corpus if i == newest_idx]
    old = [t for (i, t) in corpus if i != newest_idx]
    pats = {}
    for nt in new:
        for a in subtrees(nt):
            if len(a) == 1: continue
            for ot in old:
                for b in subtrees(ot):
                    if b[0] != a[0]: continue
                    cnt.n += 1
                    sub = {}
                    p = antiunify(a, b, lang, sub)
                    if p is None or p[0][0] == '#' or len(sub) > max_holes or body_nodes(p) < min_body: continue
                    ptypes = tuple(ty for (_, (k, ty)) in sorted(sub.items(), key=lambda kv: kv[1][0]))
                    pats[p] = ptypes
    return pats

def score(pat, ptypes, lang, corpus, cnt):
    P = body_nodes(pat)
    saved, tasks = 0, set()
    for (i, t) in corpus:
        _, m = rewrite(t, pat, ptypes, '__probe__', lang, cnt)
        if m: tasks.add(i); saved += m * (P - 1)
    return saved - P, len(tasks)
