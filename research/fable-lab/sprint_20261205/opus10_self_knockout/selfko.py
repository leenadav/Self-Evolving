#!/usr/bin/env python3
"""Self-knockout verification on a mini guard/parse/dispatch language.
Stdlib only, deterministic (all randomness from random.Random(seed) in the *world generator*;
the engine itself uses no randomness). Usage: python3 selfko.py [nprog] > results.json
"""
import json, random, sys, time
from collections import Counter

EV = Counter()  # cost accounting: keys 'eval' (program runs), etc.

# ---------------- mini-language ----------------
# guards: ('lenge', n) | ('le', off, n) | ('eq', off, c) | ('set', off, frozenset) ; dispatch: key -> [parser names]
def gok(g, x):
    k = g[0]
    if k == 'lenge':
        return len(x) >= g[1]
    off = g[1]
    if off >= len(x):
        return False
    v = x[off]
    if k == 'le': return v <= g[2]
    if k == 'eq': return v == g[2]
    if k == 'set': return v in g[2]
    raise ValueError(k)

def run(P, x, force=None):
    """force=(name, j, bool) overrides one guard (used for trace-based localization)."""
    EV['eval'] += 1
    if not x:
        return None
    for name in P['dispatch'].get(x[0], ()):
        ok = True
        for j, g in enumerate(P['parsers'][name]):
            r = force[2] if (force and force[0] == name and force[1] == j) else gok(g, x)
            if not r:
                ok = False; break
        if ok:
            return name
    return None

def copyP(P):
    return {'parsers': {k: list(v) for k, v in P['parsers'].items()},
            'dispatch': {k: list(v) for k, v in P['dispatch'].items()}}

def same(P, Q):
    return P['parsers'] == Q['parsers'] and {k: v for k, v in P['dispatch'].items() if v} == {k: v for k, v in Q['dispatch'].items() if v}

# ---------------- world generator (hidden from engine except via inputs+labels) ----------------
NICE = [7, 15, 31, 63, 127]
def gen_program(rng, nproto=6):
    parsers, dispatch = {}, {}
    keys = rng.sample(range(1, 250), nproto - 1)
    for i in range(nproto):
        name = 'P%d' % i
        nf = rng.randint(4, 7)
        guards = [('lenge', nf + 1 + rng.randint(0, 6))]
        for off in range(1, nf + 1):
            r = rng.random()
            if r < 0.45:
                c = rng.choice(NICE) if rng.random() < 0.5 else rng.randint(10, 240)
                guards.append(('le', off, c))
            elif r < 0.6:
                guards.append(('eq', off, rng.randint(0, 255)))
            elif r < 0.8:
                guards.append(('set', off, frozenset(rng.sample(range(256), rng.randint(2, 5)))))
        parsers[name] = guards
        dispatch.setdefault(keys[min(i, nproto - 2)], []).append(name)  # last two share a key
    return {'parsers': parsers, 'dispatch': dispatch}

def gen_inputs(rng, P, npos=5, nneg=5, nnoise=10):
    X = []
    for name in sorted(P['parsers']):
        guards = P['parsers'][name]
        key = [k for k, l in P['dispatch'].items() if name in l][0]
        lmin = guards[0][1]
        pos = []
        for _ in range(npos):
            x = [rng.randrange(256) for _ in range(rng.randint(lmin, lmin + 8))]
            x[0] = key
            for g in guards[1:]:
                if g[0] == 'le': x[g[1]] = rng.randint(0, g[2])
                elif g[0] == 'eq': x[g[1]] = g[2]
                elif g[0] == 'set': x[g[1]] = rng.choice(sorted(g[2]))
            pos.append(tuple(x))
        X += pos
        for _ in range(nneg):
            x = list(rng.choice(pos)); g = rng.choice(guards)
            if g[0] == 'lenge': x = x[:rng.randint(1, g[1] - 1)]
            elif g[0] == 'le' and g[2] < 255: x[g[1]] = rng.randint(g[2] + 1, 255)
            elif g[0] == 'eq': x[g[1]] = (g[2] + rng.randint(1, 255)) % 256
            elif g[0] == 'set': x[g[1]] = rng.choice([v for v in range(256) if v not in g[2]])
            X.append(tuple(x))
    for _ in range(nnoise):
        X.append(tuple(rng.randrange(256) for _ in range(rng.randint(1, 16))))
    seen, out = set(), []
    for x in X:
        if x not in seen:
            seen.add(x); out.append(x)
    return out

# ---------------- fault operators (inverse schemas) ----------------
def sites(P, cls):
    S = []
    for name in sorted(P['parsers']):
        for j, g in enumerate(P['parsers'][name]):
            if cls == 'tighten_le' and g[0] == 'le' and g[2] >= 1: S.append((name, j))
            if cls == 'tighten_len' and g[0] == 'lenge': S.append((name, j))
            if cls == 'const' and g[0] == 'eq': S.append((name, j))
            if cls == 'set_remove' and g[0] == 'set' and len(g[2]) >= 2: S.append((name, j))
    if cls == 'unregister':
        for k in sorted(P['dispatch']):
            for n in P['dispatch'][k]: S.append(('dispatch', k, n))
    return S

def plant(P, cls, site, d):
    Q = copyP(P)
    if cls == 'unregister':
        Q['dispatch'][site[1]].remove(site[2]); return Q
    name, j = site; g = Q['parsers'][name][j]
    if cls == 'tighten_le': Q['parsers'][name][j] = ('le', g[1], max(0, g[2] - d))
    elif cls == 'tighten_len': Q['parsers'][name][j] = ('lenge', g[1] + d)
    elif cls == 'const': Q['parsers'][name][j] = ('eq', g[1], (g[2] + d) % 256)
    elif cls == 'set_remove':
        s = sorted(g[2]); Q['parsers'][name][j] = ('set', g[1], frozenset(s[:d % len(s)] + s[d % len(s) + 1:]))
    return Q

# ---------------- engine: observe, localize, interval, propose ----------------
def gap(P, X, Y):
    return [i for i, x in enumerate(X) if run(P, x) != Y[i]]

def localize(P, X, Y, G):
    votes = Counter()
    for i in G:
        x, e = X[i], Y[i]
        if e is not None:
            if e not in P['dispatch'].get(x[0], []):
                votes[('dispatch', x[0], e)] += 1; continue
            for j, g in enumerate(P['parsers'][e]):
                if not gok(g, x):
                    votes[(e, j)] += 1; break
    return [s for s, _ in sorted(votes.items(), key=lambda t: (-t[1], str(t[0])))]

def constraints(P, X, Y, site):
    """Trace-based consistent set for the constant at site, other sites fixed (2 evals/relevant input)."""
    name, j = site; g = P['parsers'][name][j]
    keys = [k for k, l in P['dispatch'].items() if name in l]
    lo_need, hi_need, inset, outset, bad = [], [], set(), set(), 0
    for i, x in enumerate(X):
        if not x or x[0] not in keys: continue
        oT, oF = run(P, x, (name, j, True)), run(P, x, (name, j, False))
        if oT == oF:
            if oT != Y[i]: bad += 1
            continue
        if Y[i] == oT: need = True
        elif Y[i] == oF: need = False
        else: bad += 1; continue
        if g[0] == 'lenge':
            (hi_need if need else lo_need).append(len(x) if need else len(x) + 1)
        else:
            if g[1] >= len(x):
                if need: bad += 1
                continue
            v = x[g[1]]
            if g[0] == 'le': (lo_need if need else hi_need).append(v if need else v - 1)
            else: (inset if need else outset).add(v)
    if g[0] in ('le', 'lenge'):
        top = 255 if g[0] == 'le' else 64
        lo = max(lo_need) if lo_need else 0
        hi = min(hi_need) if hi_need else top
        return {'kind': g[0], 'lo': lo, 'hi': hi, 'bad': bad}
    return {'kind': g[0], 'in': sorted(inset), 'out': sorted(outset), 'bad': bad}

def pool(P, kind, excl):
    """Program-internal evidence: constants of same-kind guards elsewhere + field width."""
    c = set()
    for name, gs in P['parsers'].items():
        for j, g in enumerate(gs):
            if (name, j) != excl and g[0] == kind: c.add(g[-1])
    return sorted(c | ({255} if kind == 'le' else set()))

def pick(rule, C, P, site):
    lo, hi = C['lo'], C['hi']
    if lo > hi: return None
    tight = lo if C['kind'] == 'le' else hi   # tightest consistent constant
    loose = hi if C['kind'] == 'le' else lo
    if rule == 'tight': return tight
    if rule == 'loose': return loose
    if rule == 'mid': return (lo + hi) // 2
    if rule == 'nice':  # snap to sibling constant / 2^k-1 inside the interval, nearest to tight end
        cand = [v for v in pool(P, C['kind'], site) + [2 ** k - 1 for k in range(1, 9)] if lo <= v <= hi]
        return min(cand, key=lambda v: (abs(v - tight), v)) if cand else tight
    raise ValueError(rule)

def propose(P, X, Y, site, rule):
    """Return (candidate program, info). Candidate generation uses traces (evals), not charged checks."""
    Q = copyP(P)
    if site[0] == 'dispatch':
        _, k, n = site
        Q['dispatch'].setdefault(k, []).append(n)   # first position tried: append
        return Q, {'kind': 'dispatch', 'width': 0}
    name, j = site; g = P['parsers'][name][j]
    C = constraints(P, X, Y, site)
    if g[0] in ('le', 'lenge'):
        v = pick(rule, C, P, site)
        if v is None: return None, C
        Q['parsers'][name][j] = (g[0], g[1], v) if g[0] == 'le' else ('lenge', v)
        C['width'] = C['hi'] - C['lo']; return Q, C
    if g[0] == 'eq':
        if len(C['in']) != 1: return None, C
        Q['parsers'][name][j] = ('eq', g[1], C['in'][0]); C['width'] = 0; return Q, C
    if g[0] == 'set':
        Q['parsers'][name][j] = ('set', g[1], frozenset(set(g[2]) | set(C['in'])))
        C['width'] = 0; return Q, C   # minimal addition; truth may contain more (see report)

def repair(P, X, Y, rule, budget=64):
    """Schema repair. Charged check = one full dev replay of one candidate."""
    G = gap(P, X, Y); checks = 0
    if not G: return {'status': 'unobserved', 'checks': 0}
    for site in localize(P, X, Y, G)[:8]:
        Q, info = propose(P, X, Y, site, rule)
        if Q is None: continue
        if site[0] == 'dispatch':   # registration: try positions in order, each a charged check
            k, n = site[1], site[2]; ok = []
            for pos in range(len(P['dispatch'].get(k, [])), -1, -1):   # ALL positions charged: identifiability of order
                Q = copyP(P); Q['dispatch'].setdefault(k, []).insert(pos, n); checks += 1
                if not gap(Q, X, Y): ok.append(Q)
            if ok: return {'status': 'pass', 'checks': checks, 'Q': ok[0], 'site': site, 'info': {'kind': 'dispatch', 'width': len(ok) - 1}}
            continue
        checks += 1
        if checks > budget: break
        if not gap(Q, X, Y): return {'status': 'pass', 'checks': checks, 'Q': Q, 'site': site, 'info': info}
    return {'status': 'fail', 'checks': checks}

def generic_repair(P, X, Y, budget=100000):
    """Schema-free baseline: every guard of the localized parser x every value 0..255, plus registrations."""
    G = gap(P, X, Y); checks = 0
    if not G: return {'status': 'unobserved', 'checks': 0}
    loc = localize(P, X, Y, G)
    names = sorted({s[0] if s[0] != 'dispatch' else s[2] for s in loc})
    for name in names:
        for k in sorted(P['dispatch']):
            if name not in P['dispatch'][k] and any(x and x[0] == k for x in X):
                Q = copyP(P); Q['dispatch'][k].append(name); checks += 1
                if not gap(Q, X, Y): return {'status': 'pass', 'checks': checks, 'Q': Q, 'edit': ('dispatch', k, name)}
        for j, g in enumerate(P['parsers'][name]):
            for v in range(256):
                Q = copyP(P); ng = (g[0], v) if g[0] == 'lenge' else ((g[0], g[1], v) if g[0] != 'set' else ('set', g[1], frozenset(g[2] | {v})))
                if ng == g: continue
                Q['parsers'][name][j] = ng; checks += 1
                if not gap(Q, X, Y): return {'status': 'pass', 'checks': checks, 'Q': Q, 'edit': (name, j, g, ng)}
    return {'status': 'fail', 'checks': checks}

def schema_of(edit):
    if edit[0] == 'dispatch': return 'unregister'
    _, _, g, ng = edit
    if g[0] == 'le': return 'tighten_le' if ng[2] > g[2] else 'loosen_le'
    if g[0] == 'lenge': return 'tighten_len' if ng[1] < g[1] else 'loosen_len'
    if g[0] == 'eq': return 'const'
    if g[0] == 'set': return 'set_remove'

RULES = ['tight', 'loose', 'mid', 'nice']
DELTAS = [1, 4, 16]

def self_knockout(P, X, cls, excl_site):
    """Plant inverse faults of cls at every other site of the engine's own program P.
    Reference = P's own outputs on X (source: engine's pre-mutation program)."""
    R = [run(P, x) for x in X]
    out = {'planted': 0, 'observed': 0, 'unreached_sites': 0, 'checks': 0, 'exact': Counter(),
           'behav_only': Counter(), 'fail': Counter(), 'widths': [], 'tight_end_hits': 0}
    for s in sites(P, cls):
        if s == excl_site or (cls == 'unregister' and excl_site and excl_site[0] == 'dispatch' and s[2] == excl_site[2]): continue
        reached = False
        for d in (DELTAS if cls != 'unregister' else [0]):
            Q = plant(P, cls, s, d)
            if same(Q, P): continue
            out['planted'] += 1
            if not gap(Q, X, R): continue
            reached = True; out['observed'] += 1
            for rule in (RULES if cls in ('tighten_le', 'tighten_len') else ['tight']):
                r = repair(Q, X, R, rule)
                out['checks'] += r['checks']
                if r['status'] != 'pass': out['fail'][rule] += 1
                elif same(r['Q'], P): out['exact'][rule] += 1
                else: out['behav_only'][rule] += 1
                if rule == 'tight' and r['status'] == 'pass' and 'lo' in r.get('info', {}):
                    out['widths'].append(r['info']['hi'] - r['info']['lo'])
        if not reached: out['unreached_sites'] += 1
    return out

CLASSES = ['tighten_le', 'tighten_len', 'const', 'set_remove', 'unregister']

def main(nprog=30):
    t0 = time.time()
    res = {'per_gap': [], 'arms': {}, 'self_cost': Counter(), 'library': {}, 'calib': {}}
    arms = {a: Counter() for a in ('A_first_pass', 'B_selfko', 'C_strict_interval')}
    library = {}  # schema -> {'acquired_on', 'retained', 'rule', 'census'}
    for seed in range(nprog):
        rng = random.Random(1000 + seed)
        P0 = gen_program(rng); X = gen_inputs(rng, P0)
        Y = [run(P0, x) for x in X]   # supplied labels (frozen labelled dev corpus)
        held = gen_inputs(random.Random(5000 + seed), P0, npos=40, nneg=40, nnoise=100)  # eval only
        for cls in CLASSES:
            S = sites(P0, cls)
            if not S: continue
            s = S[rng.randrange(len(S))]
            d = {'tighten_le': rng.randint(1, 40), 'tighten_len': rng.randint(1, 4), 'const': rng.randint(1, 255),
                 'set_remove': rng.randint(0, 4), 'unregister': 0}[cls]
            Pb = plant(P0, cls, s, d)
            if same(Pb, P0): continue
            rec = {'seed': seed, 'cls': cls, 'site': str(s)}
            G = gap(Pb, X, Y)
            if not G:
                rec['status'] = 'unobserved'; res['per_gap'].append(rec)
                for a in arms: arms[a]['unobserved'] += 1
                continue
            # acquisition: first gap of a class with no schema -> generic repair -> schema -> self-knockout
            sch = None
            if cls not in library:
                gr = generic_repair(Pb, X, Y)
                rec['generic_checks'] = gr['checks']; res['self_cost']['generic_checks'] += gr['checks']
                if gr['status'] == 'pass':
                    sch = schema_of(gr['edit'])
                    if sch is not None and sch not in library:
                        ev0 = EV['eval']
                        sk = self_knockout(gr['Q'], X, sch, s if sch != 'unregister' else ('dispatch', None, s[2]))
                        res['self_cost']['self_evals'] += EV['eval'] - ev0
                        res['self_cost']['self_planted'] += sk['planted']; res['self_cost']['self_checks'] += sk['checks']
                        best = max(RULES, key=lambda r: (sk['exact'][r], -RULES.index(r))) if sch in ('tighten_le', 'tighten_len') else 'tight'
                        obs = sk['observed']
                        library[sch] = {'acquired_on': (seed, cls), 'generic_checks': gr['checks'], 'census': {
                            'planted': sk['planted'], 'observed': obs, 'unreached_sites': sk['unreached_sites'],
                            'exact': dict(sk['exact']), 'behav_only': dict(sk['behav_only']), 'fail': dict(sk['fail']),
                            'checks': sk['checks'], 'mean_width': (sum(sk['widths']) / len(sk['widths'])) if sk['widths'] else None},
                            'rule': best,
                            'retained': obs > 0 and (sk['exact'][best] + sk['behav_only'][best]) > 0,
                            'exact_claim_ok': obs >= 3 and sk['exact'][best] == obs}
            # repair with each arm (schema library shared; arms differ in point rule + admission claim)
            for a in arms:
                ev0 = EV['eval']
                if cls not in library or not library[cls]['retained']:
                    arms[a]['no_schema'] += 1; continue
                L = library[cls]
                rule = 'tight' if a != 'B_selfko' else L['rule']
                r = repair(Pb, X, Y, rule)
                arms[a]['checks'] += r['checks']; arms[a]['gaps'] += 1
                if r['status'] != 'pass': arms[a]['fail'] += 1; continue
                Q = r['Q']; exact = same(Q, P0)
                hb = all(run(Q, x) == run(P0, x) for x in held)
                width = r['info'].get('width', 0)
                if a == 'A_first_pass': claim_exact = True
                elif a == 'C_strict_interval': claim_exact = (width == 0)
                else:  # B: per-program self-census on the CURRENT program for this class + direct interval
                    if width == 0: claim_exact = True
                    else:
                        sk = self_knockout(Pb, X, cls, r['site'])
                        res['self_cost']['self_evals'] += EV['eval'] - ev0; res['self_cost']['self_planted'] += sk['planted']
                        res['self_cost']['self_checks'] += sk['checks']
                        o = sk['observed']
                        rb = max(RULES, key=lambda q: (sk['exact'][q], -RULES.index(q))) if o else L['rule']
                        if rb != rule:
                            r2 = repair(Pb, X, Y, rb); arms[a]['checks'] += r2['checks']
                            if r2['status'] == 'pass': Q = r2['Q']; exact = same(Q, P0); hb = all(run(Q, x) == run(P0, x) for x in held)
                        claim_exact = o >= 3 and sk['exact'][rb] == o
                arms[a]['pass_dev'] += 1; arms[a]['exact'] += exact; arms[a]['heldout_equal'] += hb
                if claim_exact and not exact: arms[a]['false_exact_admission'] += 1
                if not claim_exact: arms[a]['interval_admission'] += 1
                if not claim_exact and not exact: arms[a]['interval_admission_truth_not_point'] += 1
                rec[a] = {'exact': exact, 'heldout_equal': hb, 'claim_exact': claim_exact, 'checks': r['checks'], 'width': width}
            res['per_gap'].append(rec)
    res['arms'] = {a: dict(c) for a, c in arms.items()}
    res['library'] = {k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()} for k, v in library.items()}
    res['self_cost'] = dict(res['self_cost']); res['total_evals'] = EV['eval']; res['wall_s'] = round(time.time() - t0, 2)
    return res

if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    if 'flat' in sys.argv: NICE[:] = list(range(10, 241))   # world with NO shared constant structure
    print(json.dumps(main(n), indent=1, default=str))
