#!/usr/bin/env python3
"""Opus2: autonomous executable repair synthesis. Deterministic, Python stdlib only.
Reproduce: python3 rsynth.py   -> results.json + printed summary.
Supplied (L0): AST grammar + sorts, interpreter semantics, int/offset domains, label set from examples,
examples (supplied labels), query channel (charged), gate (charged accept bit).
Acquired: localization, concrete edits, repair schemas (anti-unified edit scripts), library retention.
"""
import json, time, random, itertools, sys
from collections import Counter

REFUSED = 'REFUSED'
OPS = ('lt', 'le', 'gt', 'ge', 'eq', 'ne')
OPF = {'lt': lambda a, b: a < b, 'le': lambda a, b: a <= b, 'gt': lambda a, b: a > b,
       'ge': lambda a, b: a >= b, 'eq': lambda a, b: a == b, 'ne': lambda a, b: a != b}
INT_DOM = list(range(0, 301))
OFF_DOM = list(range(0, 8))
MAXLEN = 48

class Meter:
    def __init__(s): s.cands = 0; s.evals = 0; s.queries = 0; s.submits = 0; s.refused = 0; s.t0 = time.time()
    def d(s): return dict(cands=s.cands, evals=s.evals, queries=s.queries, submits=s.submits,
                         refused=s.refused, charged=s.queries + s.submits, wall=round(time.time() - s.t0, 4))

def ev(e, x):
    h = e[0]
    if h == 'byte':
        k = e[1][1]; return x[k] if k < len(x) else 0
    if h == 'len': return len(x)
    if h == 'int': return e[1]
    if h == 'band': return ev(e[1], x) & ev(e[2], x)
    if h == 'add': return ev(e[1], x) + ev(e[2], x)
    if h == 'sub': return ev(e[1], x) - ev(e[2], x)
    if h == 'cmp': return OPF[e[1][1]](ev(e[2], x), ev(e[3], x))
    if h == 'and': return ev(e[1], x) and ev(e[2], x)
    if h == 'or': return ev(e[1], x) or ev(e[2], x)
    if h == 'not': return not ev(e[1], x)
    if h == 'true': return True
    if h == 'false': return False
    raise ValueError(h)

def run(p, x, m=None):
    if m is not None: m.evals += 1
    for s in p[1:-1]:
        if ev(s[1], x): return s[2][1]
    return p[-1][1]

def fire_index(p, x):
    for i, s in enumerate(p[1:-1]):
        if ev(s[1], x): return i
    return len(p) - 2

def get(t, path):
    for i in path: t = t[i]
    return t

def put(t, path, new):
    if not path: return new
    i = path[0]
    return t[:i] + (put(t[i], path[1:], new),) + t[i + 1:]

def nodes(t, path=()):
    out = [(path, t)]
    for i in range(1, len(t)):
        if isinstance(t[i], tuple): out += nodes(t[i], path + (i,))
    return out

def size(t):
    if not isinstance(t, tuple): return 1
    return 1 + sum(size(c) for c in t[1:])

COND_H = {'cmp', 'and', 'or', 'not', 'true', 'false'}
EXPR_H = {'byte', 'len', 'int', 'band', 'add', 'sub'}
LEAF_H = {'int', 'off', 'op', 'lab'}

# helpers to build programs
def B(k): return ('byte', ('off', k))
def I(c): return ('int', c)
def C(op, a, b): return ('cmp', ('op', op), a, b)
def IF(c, L): return ('if', c, ('lab', L))
L_ = ('len',)

SEEDS = [
    ('prog', IF(C('lt', L_, I(5)), 'short'),
     IF(('and', ('and', C('eq', B(0), I(22)), C('eq', B(1), I(3))), C('le', ('add', B(3), I(5)), L_)), 'tls'),
     IF(('and', C('eq', ('band', B(0), I(240)), I(64)), C('ge', L_, I(20))), 'ipv4'),
     IF(('or', C('eq', B(0), I(71)), C('eq', B(0), I(72))), 'ts'), ('lab', 'unknown')),
    ('prog', IF(C('lt', L_, I(4)), 'short'),
     IF(('and', C('eq', B(0), I(1)), C('eq', ('add', B(2), I(4)), L_)), 'rec'),
     IF(('and', C('eq', ('band', B(1), I(15)), I(8)), C('ne', B(0), I(0))), 'frame'),
     IF(('or', C('eq', B(0), I(9)), C('eq', B(0), I(10))), 'ctl'), ('lab', 'unknown')),
    ('prog', IF(('and', C('eq', B(0), I(128)), C('ge', L_, I(12))), 'rtp'),
     IF(C('eq', ('band', B(0), I(192)), I(128)), 'rtcp'),
     IF(C('gt', B(1), I(200)), 'hi'),
     IF(C('lt', L_, I(3)), 'short'), ('lab', 'unknown')),
    ('prog', IF(C('lt', L_, I(6)), 'short'),
     IF(('and', C('eq', B(4), I(0)), C('ge', B(5), I(16))), 'v2'),
     IF(('and', C('eq', B(4), I(1)), C('eq', ('band', B(5), I(3)), I(3))), 'v3'),
     IF(('or', C('eq', B(0), I(33)), C('eq', B(0), I(34))), 'alt'),
     IF(C('gt', ('add', B(0), B(1)), I(300)), 'big'), ('lab', 'unknown')),
]

# ---------------- environment (hidden from learner) ----------------
def plants(p):
    out = []
    for path, t in nodes(p):
        if t[0] == 'cmp':
            a, b = t[2], t[3]
            if b[0] == 'int':
                if a[0] == 'byte': out.append(('b', a[1][1], b[1]))
                elif a[0] == 'len': out.append(('l', b[1]))
                elif a[0] == 'band' and a[1][0] == 'byte': out.append(('m', a[1][1][1], a[2][1], b[1]))
            if b[0] == 'len' and a[0] == 'add' and a[1][0] == 'byte' and a[2][0] == 'int':
                out.append(('a', a[1][1][1], a[2][1]))
    return out

def gen_inputs(p, seed, n):
    r = random.Random(seed); pl = plants(p); out = []
    for _ in range(n):
        L = r.choice([r.randint(0, 8), r.randint(0, 40), r.randint(10, 30)])
        x = [r.randint(0, 255) for _ in range(L)]
        if pl and r.random() < 0.8:
            for q in r.sample(pl, min(len(pl), r.randint(1, 3))):
                if q[0] == 'l':
                    L2 = max(0, min(MAXLEN, q[1] + r.randint(-2, 3)))
                    x = (x + [r.randint(0, 255) for _ in range(L2)])[:L2]
                elif q[0] == 'b' and q[1] < len(x): x[q[1]] = min(255, max(0, q[2] + r.choice([0, 0, 0, 1, -1])))
                elif q[0] == 'm' and q[1] < len(x): x[q[1]] = (q[3] & q[2]) | (r.randint(0, 255) & ~q[2] & 255)
                elif q[0] == 'a' and q[1] < len(x): x[q[1]] = max(0, min(255, len(x) - q[2] + r.choice([0, 0, 1, -1])))
        out.append(tuple(x))
    return out

def heldout(target, cand, seed):
    base = gen_inputs(target, seed, 400)
    consts = sorted({t[1] for _, t in nodes(target) + nodes(cand) if t[0] == 'int'})
    xs = list(base)
    for x0 in base[:30]:
        for c in consts:
            for v in (c - 1, c, c + 1):
                if 0 <= v <= MAXLEN: xs.append((tuple(x0) + tuple(range(v)))[:v] if v > len(x0) else x0[:v])
                if 0 <= v <= 255:
                    for k in range(min(8, len(x0))): xs.append(x0[:k] + (v,) + x0[k + 1:])
    return xs

def knockouts(T, dev):
    def obs(P): return any(run(P, x) != y for x, y in dev)
    ks = {}
    stm = T[1:-1]; n = len(stm)
    for path, t in nodes(T):
        par = get(T, path[:-1]) if path else None
        if t[0] == 'int' and par is not None and par[0] == 'cmp':
            for d in (17, -3, 3, 7):
                if 0 <= t[1] + d <= 300: ks.setdefault('const', []).append(put(T, path, I(t[1] + d)))
        if t[0] == 'int' and par is not None and par[0] == 'band':
            ks.setdefault('mask', []).append(put(T, path, I((t[1] << 1) & 255)))
            ks.setdefault('mask', []).append(put(T, path, I(t[1] >> 1)))
        if t[0] == 'op':
            sw = {'lt': 'le', 'le': 'lt', 'gt': 'ge', 'ge': 'gt', 'eq': 'ne', 'ne': 'eq'}[t[1]]
            ks.setdefault('opswap', []).append(put(T, path, ('op', sw)))
        if t[0] == 'off':
            ks.setdefault('offset', []).append(put(T, path, ('off', t[1] + 1)))
        if t[0] == 'or':
            ks.setdefault('disjunct', []).append(put(T, path, t[1]))
        if t[0] in ('add', 'sub'):
            ks.setdefault('arith', []).append(put(T, path, ({'add': 'sub', 'sub': 'add'}[t[0]],) + t[1:]))
        if t[0] == 'lab' and len(path) == 2:
            labs = sorted({s[2][1] for s in stm} | {T[-1][1]})
            for L in labs:
                if L != t[1]: ks.setdefault('label', []).append(put(T, path, ('lab', L))); break
    for i in range(n):
        ks.setdefault('delstmt', []).append(T[:1 + i] + T[2 + i:])
    for i in range(n - 1):
        ks.setdefault('swap', []).append(T[:1 + i] + (T[2 + i], T[1 + i]) + T[3 + i:])
    out = {}
    for k, lst in ks.items():
        out[k] = [P for P in lst if obs(P) and P != T][:3]
    two = []
    for a in out.get('const', [])[:2]:
        for b_cls in ('swap', 'label'):
            for b in out.get(b_cls, []):
                # compose: apply b's edit to a (recompute by diffing T->b on a)
                P = compose(T, a, b)
                if P is not None and obs(P) and P != a and P != b: two.append(P); break
    out['two_edit'] = two[:3]
    return out

def compose(T, a, b):
    # b differs from T by statement swap or label; transplant onto a
    if len(b) != len(T): return None
    ia = [i for i in range(len(T)) if T[i] != a[i]]
    ib = [i for i in range(len(T)) if T[i] != b[i]]
    if set(ia) & set(ib): return None
    P = list(a)
    for i in ib: P[i] = b[i]
    return tuple(P)

# ---------------- learner: generic repair constructor ----------------
def labels_of(p, ex):
    return sorted({s[2][1] for s in p[1:-1]} | {p[-1][1]} | {y for _, y in ex})

def consistent(P, ex, m, fail_first):
    m.cands += 1
    for x, y in fail_first:
        if run(P, x, m) != y: return False
    for x, y in ex:
        if run(P, x, m) != y: return False
    return True

def angelic(P, ex, m):
    """cond paths whose boolean value, chosen per example, can make every example pass."""
    feas = {}
    for path, t in nodes(P):
        if t[0] in COND_H:
            spec = []
            ok = True
            for x, y in ex:
                s = set()
                for v, h in ((True, ('true',)), (False, ('false',))):
                    if run(put(P, path, h), x, m) == y: s.add(v)
                if not s: ok = False; break
                spec.append(s)
            if ok: feas[path] = spec
    return feas

def enclosing_cond(P, path):
    q = path
    while q:
        if get(P, q)[0] in COND_H: return q
        q = q[:-1]
    return None

def cond_pool(P, ex, m):
    atoms = [L_] + [B(k) for k in OFF_DOM]
    for _, t in nodes(P):
        if t[0] in ('band', 'add', 'sub') and t not in atoms: atoms.append(t)
    pool = []
    for a in atoms:
        vals = sorted({ev(a, x) for x, _ in ex}); m.evals += len(ex)
        cs = sorted({v for v in vals} | {v + 1 for v in vals})
        for op in OPS:
            for c in cs:
                if 0 <= c <= 300:
                    cnd = C(op, a, I(c)); pool.append((cnd, tuple(ev(cnd, x) for x, _ in ex)))
    seen = {}; out = []
    for cnd, vec in pool:
        if vec not in seen: seen[vec] = cnd; out.append((cnd, vec))
    return out

def generic_edits(P, ex, m, localize=True):
    """yield (cost, kind, newP, edit) from grammar-level tree edits; no mechanism templates."""
    feas = angelic(P, ex, m) if localize else None
    fails = [(x, y) for x, y in ex if run(P, x, m) != y]
    labs = labels_of(P, ex)
    pool = None
    def allowed(path):
        if feas is None: return True
        q = enclosing_cond(P, path)
        return q is None or q in feas
    for path, t in nodes(P):
        h = t[0]
        if not path: continue
        if h in LEAF_H:
            parpath = path[:-1]
            if not allowed(path) and h != 'lab': continue
            if h == 'int': dom = [I(c) for c in INT_DOM]
            elif h == 'off': dom = [('off', k) for k in OFF_DOM]
            elif h == 'op': dom = [('op', o) for o in OPS]
            else:
                if feas is not None and len(path) == 2 and path[0] < len(P) - 1:
                    i = path[0] - 1
                    if any(fire_index(P, x) != i for x, _ in fails): continue
                dom = [('lab', L) for L in labs]
            for v in dom:
                if v != t: yield (1, 'R', put(P, path, v), (parpath, get(P, parpath), get(put(P, path, v), parpath)))
        elif h in ('add', 'sub', 'band') and allowed(path):
            for h2 in ('add', 'sub', 'band'):
                if h2 != h:
                    nt = (h2,) + t[1:]; yield (1, 'R', put(P, path, nt), (path, t, nt))
        elif h in ('and', 'or') and allowed(path):
            nt = ({'and': 'or', 'or': 'and'}[h],) + t[1:]; yield (1, 'R', put(P, path, nt), (path, t, nt))
            for ch in (t[1], t[2]): yield (1, 'R', put(P, path, ch), (path, t, ch))
        if h in COND_H and (feas is None or path in feas):
            if pool is None: pool = cond_pool(P, ex, m)
            spec = feas[path] if feas is not None else None
            cv = [ev(t, x) for x, _ in ex]
            for cnd, vec in pool:
                for w in ('or', 'and'):
                    if spec is not None:
                        ok = all(((a or b) if w == 'or' else (a and b)) in s for a, b, s in zip(cv, vec, spec))
                        if not ok: continue
                    nt = (w, t, cnd); yield (1 + size(cnd), 'R', put(P, path, nt), (path, t, nt))
    st = P[1:-1]; n = len(st)
    for i in range(n):
        NP = P[:1 + i] + P[2 + i:]; yield (1, 'D', NP, ('D', st[i]))
    for i in range(n - 1):
        NP = P[:1 + i] + (P[2 + i], P[1 + i]) + P[3 + i:]; yield (1, 'S', NP, ('S', ('pair', st[i], st[i + 1]), ('pair', st[i + 1], st[i])))
    if pool is None: pool = cond_pool(P, ex, m)
    fi = [fire_index(P, x) for x, _ in ex]
    for i in range(n + 1):
        for L in labs:
            if any(fi[j] < i or y != L for j, (x, y) in enumerate(ex) if run(P, x) != y): continue
            for cnd, vec in pool:
                ok = True
                for j, (x, y) in enumerate(ex):
                    cur_ok = run(P, x) == y
                    if vec[j] and fi[j] >= i and L != y: ok = False; break
                    if not vec[j] and not cur_ok: ok = False; break
                if ok:
                    s = IF(cnd, L); NP = P[:1 + i] + (s,) + P[1 + i:]
                    yield (1 + size(s), 'I', NP, ('I', s))

def b1_edits(P, ex, m):
    """B1: fixed hand templates mimicking EDv0: constant/threshold replacement, value-set widening
    (add an eq-disjunct on the same atom), route swap (adjacent statements) and route label change."""
    labs = labels_of(P, ex)
    for path, t in nodes(P):
        if t[0] == 'int':
            for c in INT_DOM:
                if c != t[1]: yield (1, 'R', put(P, path, I(c)), (path[:-1], None, None))
        if t[0] == 'cmp' and t[1][1] == 'eq' and t[3][0] == 'int':
            for c in range(256):
                nt = ('or', t, C('eq', t[2], I(c))); yield (2, 'R', put(P, path, nt), (path, t, nt))
        if t[0] == 'lab' and len(path) == 2:
            for L in labs:
                if L != t[1]: yield (1, 'R', put(P, path, ('lab', L)), (path, None, None))
    st = P[1:-1]
    for i in range(len(st) - 1):
        yield (1, 'S', P[:1 + i] + (P[2 + i], P[1 + i]) + P[3 + i:], ('S', None, None))

# ---------------- schemas: anti-unification of edit scripts ----------------
def au(a, b, tbl):
    if a == b: return a
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b) and a and b and a[0] == b[0] and a[0] != '?':
        return (a[0],) + tuple(au(x, y, tbl) for x, y in zip(a[1:], b[1:]))
    if (a, b) not in tbl: tbl[(a, b)] = ('?', len(tbl))
    return tbl[(a, b)]

def match(pat, t, b):
    if isinstance(pat, tuple) and pat and pat[0] == '?':
        if pat in b: return b[pat] == t
        b[pat] = t; return True
    if not isinstance(pat, tuple) or not isinstance(t, tuple): return pat == t
    if len(pat) != len(t) or pat[0] != t[0]: return False
    return all(match(p, q, b) for p, q in zip(pat[1:], t[1:]))

def subst(pat, b):
    if isinstance(pat, tuple) and pat and pat[0] == '?': return b[pat]
    if not isinstance(pat, tuple): return pat
    return (pat[0],) + tuple(subst(c, b) for c in pat[1:])

def vars_of(t, ctx=None, out=None):
    if out is None: out = {}
    if isinstance(t, tuple) and t and t[0] == '?': out.setdefault(t, ctx); return out
    if isinstance(t, tuple):
        for i, c in enumerate(t[1:], 1): vars_of(c, (t[0], i), out)
    return out

def var_domain(ctx, labs, P):
    h, i = ctx if ctx else (None, None)
    if h == 'int': return INT_DOM
    if h == 'off': return OFF_DOM
    if h == 'op': return list(OPS)
    if h == 'lab': return labs
    return None  # unbounded sort -> schema not instantiable by enumeration

class Library:
    def __init__(s):
        s.items = []   # dict(kind, before, after, support=[(gap, edit)], status)
        s.log = []
    def schemas(s): return [x for x in s.items if x['status'] == 'kept']
    def learn(s, gap_id, indep_key, edits):
        for kind, before, after in edits:
            placed = False
            for it in s.items:
                if it['kind'] != kind or it['status'] == 'rejected_pair': continue
                tbl = {}
                gb = au(('E', it['before'], it['after']), ('E', before, after), tbl)
                pb, pa = gb[1], gb[2]
                free = [v for v in vars_of(pa) if v not in vars_of(pb)]
                verdict = None
                if isinstance(pb, tuple) and pb and pb[0] == '?': verdict = 'reject:over-general (before-pattern is a bare variable)'
                elif any(var_domain(vars_of(pa)[v], [], None) is None for v in free): verdict = 'reject:free variable of unbounded sort'
                if verdict:
                    s.log.append(dict(gap=gap_id, with_schema=it['id'], kind=kind, result=verdict, pattern=repr(gb)[:200]))
                    continue
                it['before'], it['after'] = pb, pa
                it['support'].append((gap_id, indep_key))
                it['free'] = len(free)
                indep = len({k for _, k in it['support']})
                sup = len(it['support'])
                dl_conc = sum(1 + size(a) for a in it['concrete_after'] + [after])
                it['concrete_after'].append(after)
                dl_sch = size(pb) + size(pa) + sup * (1 + len(free))
                it['mdl_gain'] = dl_conc - dl_sch
                old = it['status']
                it['status'] = 'kept' if (indep >= 2 or it['mdl_gain'] > 0) else 'candidate'
                s.log.append(dict(gap=gap_id, schema=it['id'], kind=kind, result='generalized', status=it['status'],
                                  was=old, indep_support=indep, mdl_gain=it['mdl_gain'], pattern=repr((pb, pa))[:240]))
                placed = True; break
            if not placed:
                sid = 'S%d' % len(s.items)
                s.items.append(dict(id=sid, kind=kind, before=before, after=after, support=[(gap_id, indep_key)],
                                    status='candidate', concrete_after=[after], mdl_gain=0, free=0, uses=0))
                s.log.append(dict(gap=gap_id, schema=sid, kind=kind, result='new_candidate'))

def schema_edits(P, ex, m, lib):
    labs = labels_of(P, ex)
    feas = angelic(P, ex, m)
    st = P[1:-1]; n = len(st)
    for sc in lib.schemas():
        pb, pa = sc['before'], sc['after']
        bv = vars_of(pb); av = vars_of(pa)
        free = [v for v in av if v not in bv]
        doms = [var_domain(av[v], labs, P) for v in free]
        if any(d is None for d in doms): continue
        if sc['kind'] == 'R':
            for path, t in nodes(P):
                if not path: continue
                q = enclosing_cond(P, path)
                if q is not None and q not in feas and not (len(path) == 2): continue
                b = {}
                if not match(pb, t, b): continue
                for combo in itertools.product(*doms):
                    bb = dict(b); bb.update(zip(free, combo))
                    nt = subst(pa, bb)
                    if nt != t: yield (1, 'R', put(P, path, nt), (path, t, nt), sc['id'])
        elif sc['kind'] == 'S':
            for i in range(n - 1):
                b = {}
                if match(pb, ('pair', st[i], st[i + 1]), b):
                    yield (1, 'S', P[:1 + i] + (P[2 + i], P[1 + i]) + P[3 + i:], ('S', ('pair', st[i], st[i + 1]), ('pair', st[i + 1], st[i])), sc['id'])
        elif sc['kind'] == 'I':
            for i in range(n + 1):
                for combo in itertools.product(*doms):
                    bb = dict(zip(free, combo)); s = subst(pa, bb)
                    yield (1 + size(s), 'I', P[:1 + i] + (s,) + P[1 + i:], ('I', s), sc['id'])
        elif sc['kind'] == 'D':
            for i in range(n):
                b = {}
                if match(pb, st[i], b): yield (1, 'D', P[:1 + i] + P[2 + i:], ('D', st[i]), sc['id'])

def edit_record(kind, e):
    if kind == 'R': return ('R', e[1], e[2])
    if kind == 'S': return ('S', e[1], e[2])
    if kind == 'I': return ('I', ('nil',), e[1])
    if kind == 'D': return ('D', e[1], ('nil',))

# ---------------- search + CEGIS disambiguation ----------------
VS_CAP = 64

def search(P, ex, m, gen_mode, lib, cand_cap=400000):
    fails = [(x, y) for x, y in ex if run(P, x, m) != y]
    def collect(it, tag):
        vs = []; best = None
        for tup in it:
            cost, kind, NP, e = tup[:4]
            if m.cands > cand_cap: break
            if best is not None and cost > best: continue
            if consistent(NP, ex, m, fails):
                if best is None or cost < best: best = cost; vs = []
                if len(vs) < VS_CAP: vs.append((NP, [edit_record(kind, e)], tup[4] if len(tup) > 4 else tag))
        return vs
    if gen_mode == 'GEN' and lib is not None and lib.schemas():
        vs = collect(schema_edits(P, ex, m, lib), 'schema')
        if vs: return vs, 'schema'
    gen = (lambda Q: b1_edits(Q, ex, m)) if gen_mode == 'B1' else (lambda Q: generic_edits(Q, ex, m))
    vs = collect(gen(P), 'single')
    if vs: return vs, 'single'
    # two-edit: greedy partial fixes (keep passing examples, fix >=1 failing)
    passing = [(x, y) for x, y in ex if run(P, x) == y]
    partial = []
    for cost, kind, NP, e in itertools.islice(gen(P), 0, 200000):
        m.cands += 1
        if all(run(NP, x, m) == y for x, y in passing):
            nf = sum(run(NP, x, m) != y for x, y in fails)
            if nf < len(fails): partial.append((nf, cost, len(partial), NP, edit_record(kind, e)))
    partial.sort(key=lambda r: (r[0], r[1], r[2]))
    vs = []
    for nf, cost, _, NP, rec in partial[:8]:
        sub = collect(gen(NP), 'double')
        for Q, recs, tag in sub:
            if len(vs) < VS_CAP: vs.append((Q, [rec] + recs, 'double'))
        if vs: break
    return vs, 'double' if vs else 'none'

def probes(vs, ex):
    consts = sorted({t[1] for P, _, _ in vs for _, t in nodes(P) if t[0] == 'int'})
    offs = sorted({t[1] for P, _, _ in vs for _, t in nodes(P) if t[0] == 'off'})
    vals = sorted({v for c in consts for v in (c - 1, c, c + 1)})
    out = []
    for x0, _ in ex[:12]:
        for v in vals:
            if 0 <= v <= MAXLEN: out.append(x0[:v] if v <= len(x0) else x0 + tuple([0] * (v - len(x0))))
            if 0 <= v <= 255:
                for k in offs:
                    if k < len(x0): out.append(x0[:k] + (v,) + x0[k + 1:])
    return out

MAX_REFUSALS = None  # None = original behaviour; int k = stop querying after k refusals (closed-channel fix)

def solve_core(P, ex, query, submit, budget, m, gen_mode, lib, use_queries=True):
    ex = list(ex); asked = set()
    for rnd in range(6):
        vs, tier = search(P, ex, m, gen_mode, lib)
        if not vs:
            return dict(kind='ABSTAIN', reason='language_insufficient', program=None, tier=tier)
        while use_queries and len(vs) > 1 and m.queries + m.submits < budget - 1:
            best = None
            for x in probes(vs, ex):
                if x in asked: continue
                outs = Counter(run(Q, x, m) for Q, _, _ in vs)
                sc = max(outs.values())
                if sc < len(vs) and (best is None or sc < best[0]): best = (sc, x)
            if best is None: break
            x = best[1]; asked.add(x); y = query(x); m.queries += 1
            if y == REFUSED:
                m.refused += 1
                if MAX_REFUSALS is not None and m.refused >= MAX_REFUSALS: break
                continue
            ex.append((x, y))
            vs = [r for r in vs if run(r[0], x, m) == y]
            if not vs: break
        if vs: break
    if not vs: return dict(kind='ABSTAIN', reason='insufficient_evidence', program=None, tier=tier)
    Q, recs, tag = vs[0]
    acc = submit(Q); m.submits += 1
    return dict(kind='ADMIT' if acc else 'ABSTAIN', reason=None if acc else 'expansion_rejected', program=Q, edits=recs,
                tier=tier, via=tag, vs_size=len(vs), accepted=acc,
                claim='behavioural_on_channel')

def solve(task):
    """Common task model adapter: task has .program .examples .query .submit .budget (optional .meter)."""
    m = getattr(task, 'meter', None) or Meter()
    lib = getattr(task, 'repair_library', None)
    r = solve_core(task.program, task.examples, task.query, task.submit, getattr(task, 'budget', 64), m, 'GEN', lib)
    return dict(kind=r['kind'], program=r['program'], claim=r.get('claim'), abstain_reason=r.get('reason'),
                new_concepts=[], meter=m.d())

# ---------------- experiment ----------------
def build_suite():
    suite = []
    for si, T in enumerate(SEEDS):
        dev = [(x, run(T, x)) for x in gen_inputs(T, 1000 + si, 40)]
        ks = knockouts(T, dev)
        for cls in sorted(ks):
            for j, P in enumerate(ks[cls]):
                suite.append(dict(id='s%d_%s_%d' % (si, cls, j), seed=si, cls=cls, target=T, prog=P, dev=dev))
    return suite

def evaluate(g, r):
    T = g['target']
    if r['kind'] != 'ADMIT': return 'abstain' if r['program'] is None else 'gate_rejected'
    Q = r['program']
    if Q == T: return 'exact'
    H = heldout(T, Q, 7000 + g['seed'])
    return 'behavioural' if all(run(Q, x) == run(T, x) for x in H) else 'wrong_accepted'

def run_method(suite, mode, lib=None, use_queries=True, channel='open'):
    rows = []
    for g in suite:
        T = g['target']; m = Meter()
        gate = gen_inputs(T, 5000 + g['seed'], 150)
        pool = set(gen_inputs(T, 9000 + g['seed'], 300))
        def query(x):
            if channel == 'closed' and tuple(x) not in pool: return REFUSED
            return run(T, x)
        def submit(Q): return all(run(Q, x) == run(T, x) for x in gate)
        r = solve_core(g['prog'], g['dev'], query, submit, 64, m, mode, lib, use_queries)
        verdict = evaluate(g, r)
        if lib is not None and r['kind'] == 'ADMIT':
            lib.learn(g['id'], (g['seed'], g['cls']), r['edits'])
            if r.get('via') not in (None, 'single', 'double', 'schema'):
                for it in lib.items:
                    if it['id'] == r['via']: it['uses'] += 1
        rows.append(dict(id=g['id'], cls=g['cls'], seed=g['seed'], verdict=verdict, tier=r.get('tier'),
                         via=r.get('via'), vs=r.get('vs_size'), **m.d()))
    return rows

def summarize(rows):
    c = Counter(r['verdict'] for r in rows)
    tot = lambda k: sum(r[k] for r in rows)
    return dict(n=len(rows), verdicts=dict(c), cands=tot('cands'), evals=tot('evals'), charged=tot('charged'),
                queries=tot('queries'), submits=tot('submits'), wall=round(tot('wall'), 2),
                max_charged=max(r['charged'] for r in rows) if rows else 0)

def main():
    suite = build_suite()
    cons = [g for g in suite if g['seed'] in (0, 1)]
    later = [g for g in suite if g['seed'] in (2, 3)]
    res = dict(suite=dict(n=len(suite), construction=len(cons), later=len(later),
                          classes=dict(Counter(g['cls'] for g in suite))))
    print('suite', res['suite'], flush=True)
    out = {}
    lib = Library()
    out['GEN_construction'] = run_method(cons, 'GEN', lib)
    out['GEN_later'] = run_method(later, 'GEN', lib)
    out['B2_construction'] = run_method(cons, 'B2')
    out['B2_later'] = run_method(later, 'B2')
    out['B1_construction'] = run_method(cons, 'B1')
    out['B1_later'] = run_method(later, 'B1')
    out['B2_noquery_all'] = run_method(suite, 'B2', None, use_queries=False)
    out['B1_noquery_all'] = run_method(suite, 'B1', None, use_queries=False)
    res['summary'] = {k: summarize(v) for k, v in out.items()}
    res['rows'] = out
    res['library'] = [dict(id=i['id'], kind=i['kind'], status=i['status'], before=repr(i['before'])[:200],
                           after=repr(i['after'])[:200], support=i['support'], mdl_gain=i['mdl_gain'], uses=i['uses'])
                      for i in lib.items]
    res['library_log'] = lib.log
    for k, v in res['summary'].items(): print(k, v, flush=True)
    for i in res['library']:
        print(i['id'], i['kind'], i['status'], 'gain', i['mdl_gain'], 'uses', i['uses'], 'sup', len(i['support']), i['before'][:90], '->', i['after'][:90])
    json.dump(res, open(__file__.rsplit('/', 1)[0] + '/results.json', 'w'), indent=1, default=str)

if __name__ == '__main__':
    main()
