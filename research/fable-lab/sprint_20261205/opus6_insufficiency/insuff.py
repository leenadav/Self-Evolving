"""Opus6: insufficiency classifier + conflict-guided feature invention + baselines. stdlib only, deterministic (seeded task generation only)."""
import random, json, itertools, sys, time
from collections import Counter

# ---------------- substrate meta-grammar (SUPPLIED) ----------------
def ev(f, x):
    t = f[0]; n = len(x)
    g = lambda o: x[o] if 0 <= o < n else 0
    if t == 'len': return n
    if t == 'at': return g(f[1])
    if t == 'last': return x[n-1]
    if t == 'be16': return g(f[1]) * 256 + g(f[1]+1)
    if t == 'mask': return g(f[1]) & f[2]
    if t == 'shr': return g(f[1]) >> f[2]
    if t == 'xor': return g(f[1]) ^ g(f[2])
    if t == 'add': return g(f[1]) + g(f[2])
    if t == 'sub': return g(f[1]) - g(f[2])
    if t == 'lt': return int(g(f[1]) < g(f[2]))
    if t == 'eq': return int(g(f[1]) == g(f[2]))
    if t == 'fsum': return sum(x) % 256
    if t == 'fxor':
        r = 0
        for b in x: r ^= b
        return r
    if t == 'wsum': return sum((i+1)*b for i, b in enumerate(x)) % f[1]   # NOT in substrate (trap)
    if t == 'prodmix': return (g(f[1])*g(f[2]) + g(f[3])) % f[4]          # NOT in substrate (trap)
    raise ValueError(f)
SIZE = {'len':1,'at':1,'last':1,'be16':2,'mask':2,'shr':2,'fsum':2,'fxor':2,'xor':3,'add':3,'sub':3,'lt':3,'eq':3}
def canon(f):
    if f[0] in ('xor','add','eq') and f[1] > f[2]: return (f[0], f[2], f[1])
    return f

class Dom:
    def __init__(s, name):
        s.name = name
        if name == 'A': s.L = [('len',), ('at',0), ('at',1)]; s.vmax = 256; s.P = 8
        else: s.L = [('at',0), ('at',1)]; s.vmax = 16; s.P = 6
        s.masks = [0x80, 0x0F, 0x01, 0xF0] if name == 'A' else [8, 1, 3]
    def gen(s, rng):
        if s.name == 'A': return tuple(rng.randrange(256) for _ in range(rng.randint(4, 8)))
        return tuple(rng.randrange(16) for _ in range(6))
    def pert(s, v): return (v + s.vmax // 2) % s.vmax
    def slice_all(s):  # blind size-ordered enumeration of the meta-grammar slice
        P = range(s.P); c = [('at', o) for o in P] + ([('last',)] if s.name == 'A' else [])
        c += [('be16', o) for o in range(s.P-1)] if s.name == 'A' else []
        c += [('mask', o, m) for o in P for m in s.masks] + [('shr', o, 2 if s.name=='B' else 4) for o in P] + [('fsum',), ('fxor',)]
        c += [(op, i, j) for op in ('lt','xor','add','sub','eq') for i in P for j in P if i < j or (op in ('lt','sub') and i != j)]
        return [canon(f) for f in c if f not in s.L]

def lvec(F, x): return tuple(ev(f, x) for f in F)
def pred(rule, x):
    gl, d = rule
    for (f, op, c), lab in gl:
        v = ev(f, x)
        if (v < c) if op == '<' else (v == c): return lab
    return d

# ---------------- bounded rule grammar: decision lists over single-feature guards ----------------
CNT = Counter()
MINIMIZE = '--v2' in sys.argv
REFIT = '--v2' in sys.argv
def guards(F, D):
    gs = []
    for f in F:
        vals = [ev(f, x) for x, _ in D]; lab = {}
        for v, (_, y) in zip(vals, D): lab.setdefault(v, set()).add(y)
        sv = sorted(lab)
        for a, b in zip(sv, sv[1:]):
            if lab[a] != lab[b] or len(lab[a]) > 1: gs.append((f, '<', b))
        for v, c in Counter(vals).items():
            if c >= 2: gs.append((f, '==', v))
    return gs
def masks(gs, D):
    out = []
    for (f, op, c) in gs:
        m = 0
        for i, (x, _) in enumerate(D):
            v = ev(f, x); CNT['feature_evals'] += 1
            if (v < c) if op == '<' else (v == c): m |= 1 << i
        out.append(m)
    return out
def short_rules(F, D, maxlen=2, collect=40):
    """All consistent DLs of minimal length <= maxlen (up to `collect`). Exact for the guard set."""
    gs = guards(F, D); ms = masks(gs, D); N = len(D); ALL = (1 << N) - 1
    Y = 0
    for i, (_, y) in enumerate(D):
        if y: Y |= 1 << i
    for d in (0, 1):
        if (ALL & (Y if d == 0 else ~Y & ALL)) == 0: return [((), d)], len(gs)
    def pure(m, R):
        mm = m & R
        if not mm: return None
        if mm & Y == mm: return 1
        if mm & Y == 0: return 0
        return None
    res = []
    for i, m in enumerate(ms):
        CNT['rule_candidates'] += 1
        l = pure(m, ALL)
        if l is not None and pure(ALL & ~m, ALL) == 1 - l: res.append(([(gs[i], l)], 1 - l))
        if len(res) >= collect: return res, len(gs)
    if res or maxlen < 2: return res, len(gs)
    for i, m in enumerate(ms):
        l1 = pure(m, ALL)
        if l1 is None: continue
        R = ALL & ~m
        for j, m2 in enumerate(ms):
            CNT['rule_candidates'] += 1
            l2 = pure(m2, R)
            if l2 is not None and pure(R & ~m2, R) == 1 - l2:
                res.append(([(gs[i], l1), (gs[j], l2)], 1 - l2))
                if len(res) >= collect: return res, len(gs)
    return res, len(gs)
def greedy_dl(F, D):
    """Rivest greedy: complete decision procedure for existence of a DL (any length) over the guard set."""
    gs = guards(F, D); ms = masks(gs, D); N = len(D); R = (1 << N) - 1; Y = 0
    for i, (_, y) in enumerate(D):
        if y: Y |= 1 << i
    gl = []
    while True:
        if R & Y == R: return (gl, 1)
        if R & Y == 0: return (gl, 0)
        for i, m in enumerate(ms):
            CNT['rule_candidates'] += 1
            mm = m & R
            if mm and (mm & Y == mm or mm & Y == 0):
                gl.append((gs[i], 1 if mm & Y else 0)); R &= ~m; break
        else: return None

# ---------------- tasks ----------------
def make_tasks():
    tasks = []
    for dn in ('A', 'B'):
        dom = Dom(dn); rng = random.Random(1000 + ord(dn)); V = dom.vmax
        T = lambda f, op, c, lab=1: ((f, op, c), lab)
        inl, outl = [], []
        for r in range(4):  # single-guard L rules
            f = dom.L[r % len(dom.L)]
            c = rng.randint(5, 7) if f == ('len',) else rng.randint(V//4, 3*V//4)
            inl.append(('inL_1', ([T(f, '<', c)], 0)))
        for r in range(3):  # two-guard L rules
            a, b = dom.L[-1], dom.L[0]
            inl.append(('inL_2', ([T(a, '<', rng.randint(V//4, V//2), 0), T(b, '<', rng.randint(5,7) if b==('len',) else rng.randint(V//4,3*V//4), 1)], 0)))
        for r in range(3):  # three-guard L rules -> BUDGET truth
            f0, f1 = dom.L[-1], dom.L[-2]
            inl.append(('inL_3budget', ([T(f0, '<', rng.randint(V//8, V//4), 0), T(f1, '<', rng.randint(V//4, V//2), 1),
                                          T(f0, '<', rng.randint(V//2, 3*V//4), 0)], 1)))
        for r in range(2):  # L rule + single intentional exception
            f = dom.L[-1]; inl.append(('inL_exception', ([T(f, '<', rng.randint(V//3, 2*V//3))], 0)))
        hid = [2, 3, 4] if dn == 'A' else [2, 3, 4, 5]
        for r in range(4): outl.append(('out_atom', ([T(('at', hid[r % len(hid)]), '<', rng.randint(V//4, 3*V//4))], 0)))
        if dn == 'A':
            outl.append(('out_lenrel', ([T(('last',), '<', rng.randint(64, 192))], 0)))
            outl.append(('out_be16', ([T(('be16', 2), '<', rng.randint(16000, 48000))], 0)))
        else:
            outl.append(('out_atom', ([T(('at', 5), '==', rng.randint(0, 3))], 0)))
            outl.append(('out_atom', ([T(('at', 4), '<', rng.randint(4, 12))], 0)))
        outl.append(('out_mask', ([T(('mask', 3, dom.masks[0]), '==', 0)], 0)))
        outl.append(('out_relational', ([T(('lt', 2, 3), '==', 1)], 0)))
        outl.append(('out_relational', ([T(('xor', 2, 4) if dn=='A' else ('add', 2, 4), '<', V//4 if dn=='A' else 15)], 0)))
        outl.append(('out_mixed', ([T(('at', 3), '<', V//2, 0), T(dom.L[-1], '<', V//2)], 0)))
        outl.append(('out_trap', ([T(('wsum', 5), '==', 0)], 0) if dn == 'A' else ([T(('prodmix', 2, 3, 5, 7), '<', 3)], 0)))
        outl.append(('out_trap', ([T(('wsum', 3), '<', 1)], 0) if dn == 'A' else ([T(('prodmix', 3, 4, 2, 5), '<', 2)], 0)))
        for kind, rule in inl + outl:
            tasks.append(dict(dom=dn, kind=kind, rule=rule, inL=kind.startswith('inL')))
    return tasks

def truth_class(t):
    if t['kind'] == 'inL_3budget': return 'BUDGET'
    if t['kind'] == 'inL_exception': return 'EXCEPTION'
    if t['inL']: return 'SUFFICIENT/NON_ID'
    return 'EXPRESSIVE'
def hidden_feature(t):
    for (f, op, c), _ in t['rule'][0]:
        if f not in Dom(t['dom']).L: return canon(f)
    return None

# ---------------- the engine ----------------
def run_task(ti, t, QB=64, PROBE=28, VERIFY_PAIRS=3, MAXCAND=6):
    dom = Dom(t['dom']); rng = random.Random(ti * 7919 + 13)
    sample = [dom.gen(rng) for _ in range(64)]
    exc = None
    def oracle_fn(x):
        y = pred(t['rule'], x)
        return 1 - y if (exc is not None and x == exc) else y
    if t['kind'] == 'inL_exception': exc = sample[17]
    D = [(x, oracle_fn(x)) for x in sample]          # SUPPLIED labels
    q = [0]; Q = []                                   # charged oracle queries
    def query(x):
        q[0] += 1; y = oracle_fn(x); Q.append((x, y)); return y
    CNT.clear(); F = list(dom.L); log = {}
    # passive conflicts
    byv = {}
    for x, y in D: byv.setdefault(lvec(F, x), []).append((x, y))
    conflicts = [(a[0], b[0]) for g in byv.values() for a in g for b in g if a[1] < b[1]]
    sr, ng = short_rules(F, D)
    # active conflict probing, targeted at violators of the best short rule first
    order = list(range(len(D)))
    if not sr:
        best = None
        for g, m in zip(guards(F, D), masks(guards(F, D), D)):
            for lab in (0, 1):
                viol = [i for i, (x, y) in enumerate(D) if ((pred(([(g, lab)], 1 - lab), x)) != y)]
                if best is None or len(viol) < len(best): best = viol
        order = (best or []) + [i for i in order if i not in (best or [])]
        log['best_short_rule_violations'] = len(best or [])
    if not sr:
        for i in order:
            x, y = D[i]
            for o in range(len(x)):
                if q[0] >= PROBE or len(conflicts) >= 4: break
                x2 = x[:o] + (dom.pert(x[o]),) + x[o+1:]
                if lvec(F, x2) != lvec(F, x): continue
                if query(x2) != y: conflicts.append((x, x2))
            if q[0] >= PROBE or len(conflicts) >= 4: break
    if MINIMIZE and conflicts:   # v2: delta-debugging minimal pairs (binary search along a monotone path)
        lab = dict(D + Q); newc = []
        for a, b in conflicts:
            S = [o for o in range(len(a)) if len(a) == len(b) and a[o] != b[o]]
            if len(S) <= 1 or q[0] >= QB - 12: newc.append((a, b)); continue
            def path(i, a=a, b=b, S=S):
                z = list(a)
                for o in S[:i]: z[o] = b[o]
                return tuple(z)
            ya = lab[a]; lo, hi = 0, len(S)
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if query(path(mid)) == ya: lo = mid
                else: hi = mid
            newc.append((path(lo), path(hi)))
        conflicts = newc; log['minimize_queries'] = q[0]
    probe_q = q[0]
    allD = D + Q
    # classification
    verdict = None; cert = None
    if conflicts:
        verdict = 'EXPRESSIVE'; cert = 'conflict_set(%d pairs)' % len(conflicts)
    elif sr:
        pool = [dom.gen(random.Random(999 + ti)) for _ in range(1)] + [dom.gen(random.Random(5000 + ti * 101 + k)) for k in range(200)]
        dis = [p for p in pool if len(set(pred(r, p) for r in sr)) > 1]
        verdict = 'NON_IDENTIFICATION' if dis else 'SUFFICIENT'
        # experiment design: resolve non-identification by charged queries on maximally splitting inputs
        live = list(sr); nq = 0
        while dis and nq < 8 and len(live) > 1:
            p = max(dis, key=lambda p: min(sum(pred(r, p) for r in live), len(live) - sum(pred(r, p) for r in live)))
            y = query(p); nq += 1; live = [r for r in live if pred(r, p) == y]
            dis = [p for p in pool if len(set(pred(r, p) for r in live)) > 1]
        log['nonid_rules'] = len(sr); log['nonid_queries'] = nq; log['nonid_resolved'] = (not dis) and bool(live)
        sr = live or sr
    else:
        g = greedy_dl(F, allD)
        if g is not None: verdict = 'BUDGET'; cert = 'greedy DL length %d over L-guards' % len(g[0])
        else: verdict = 'EXPRESSIVE'; cert = 'greedy-UNSAT (no DL of any length over L-guards)'
    # ---------- capability diagnosis + construction + verification ----------
    retained = None; tried = []; diag = {}
    if verdict == 'EXPRESSIVE' and conflicts:
        dsets_abs = [frozenset(o for o in range(max(len(a), len(b))) if (a[o] if o < len(a) else None) != (b[o] if o < len(b) else None)) for a, b in conflicts]
        dsets_rel = [frozenset(o - len(a) for o in s) for (a, b), s in zip(conflicts, dsets_abs)]
        def mhs(sets):
            U = sorted(set().union(*sets))
            for k in range(1, len(U) + 1):
                for H in itertools.combinations(U, k):
                    if all(set(H) & s for s in sets): return list(H)
        Ha, Hr = mhs(dsets_abs), mhs(dsets_rel)
        witness = set.intersection(*[{a, b} for a, b in conflicts]) if len(conflicts) > 1 else set()
        diag = dict(H_abs=Ha, H_rel=Hr, shared_witness=bool(witness), n_conflicts=len(conflicts))
        cands = []
        if dom.name == 'A' and len(Hr) < len(Ha) and Hr == [-1]: cands.append(('last',))
        for o in Ha: cands.append(('at', o))
        for o in Ha: cands += [('mask', o, m) for m in dom.masks] + [('shr', o, 4 if dom.name=='A' else 2)]
        if dom.name == 'A': cands += [('be16', o) for o in Ha] + [('be16', o - 1) for o in Ha if o >= 1]
        for i, j in itertools.combinations(Ha, 2):
            cands += [canon((op, i, j)) for op in ('lt', 'xor', 'add', 'sub', 'eq')] + [('lt', j, i), ('sub', j, i)]
        for i in Ha:   # one new component paired with an un-implicated position
            for j in range(dom.P):
                if j not in Ha: cands += [canon((op, i, j)) for op in ('lt', 'xor', 'add', 'eq')]
        cands += [('fsum',), ('fxor',)]
        seen = set(); cands = [c for c in cands if not (c in seen or seen.add(c)) and c not in dom.L]
        diag['candidates_available'] = len(cands)
        vrng = random.Random(424242 + ti)
        for f in cands:
            if len(tried) >= MAXCAND or q[0] >= QB - 2: break
            F2 = F + [f]; allD = D + Q
            byv2 = {}
            for x, y in allD: byv2.setdefault(lvec(F2, x), set()).add(y)
            CNT['diag_candidates_fitchecked'] += 1
            if any(len(s) > 1 for s in byv2.values()): continue
            rs, _ = short_rules(F2, allD, collect=1)
            if not rs: continue
            rule = rs[0]
            if not any(gg[0][0] == f for gg in rule[0]): continue
            # verification: fresh lawful inputs differing only in positions of f; one failed prediction refutes
            ok = 0; bad = 0; att = 0; refits = 0
            while ok < VERIFY_PAIRS and bad == 0 and att < 40 and q[0] <= QB - 2:
                att += 1; b = dom.gen(vrng)
                pos = [p for p in range(len(b)) if p not in (0, 1)] if f[0] in ('fsum', 'fxor', 'last') else [p for p in f[1:3] if isinstance(p, int) and p < len(b)]
                if f[0] == 'last': pos = [len(b) - 1]
                if f[0] == 'be16': pos = [f[1], f[1] + 1]
                if f[0] == 'mask' or f[0] == 'shr': pos = [f[1]]
                pos = [p for p in pos if p < len(b)]
                vs = []
                for _ in range(12):
                    bb = list(b)
                    for p in pos: bb[p] = vrng.randrange(dom.vmax)
                    vs.append(tuple(bb))
                pr = [pred(rule, v) for v in vs]
                if len(set(pr)) < 2: continue
                b1 = vs[pr.index(0)]; b2 = vs[pr.index(1)]
                if lvec(F, b1) != lvec(F, b2): continue
                y1, y2 = query(b1), query(b2)
                if (y1, y2) == (0, 1): ok += 1
                else:
                    bad += 1
                    if REFIT and refits < 2:   # v2 CEGAR inner loop: counterexample -> refit constant, keep feature
                        refits += 1; aD = D + Q; byv3 = {}
                        for x, y in aD: byv3.setdefault(lvec(F2, x), set()).add(y)
                        if not any(len(s) > 1 for s in byv3.values()):
                            rs3, _ = short_rules(F2, aD, collect=1)
                            if rs3 and any(gg[0][0] == f for gg in rs3[0][0]): rule = rs3[0]; bad = 0; ok = 0
            tried.append(dict(f=f, rule=str(rule), confirmed_pairs=ok, refuted=bad > 0, refits=refits))
            if ok >= VERIFY_PAIRS and bad == 0: retained = (f, rule); break
    # ---------- final model and evaluation (targets used ONLY here) ----------
    final = retained[1] if retained else (sr[0] if sr else (greedy_dl(F, D + Q) or (((), Counter(y for _, y in D).most_common(1)[0][0]))))
    patch = {}
    if MINIMIZE and not retained and not sr and verdict == 'EXPRESSIVE':   # v2 fallback: min-violation short L-rule + exception patch
        aD = D + Q; best = None
        for g in guards(F, aD):
            for lab in (0, 1):
                r1 = ([(g, lab)], 1 - lab); viol = [(x, y) for x, y in aD if pred(r1, x) != y]
                if best is None or len(viol) < len(best[1]): best = (r1, viol)
        if best: final = best[0]; patch = dict(best[1]); log['fallback_violations'] = len(best[1])
    trng = random.Random(77777 + ti); test = [dom.gen(trng) for _ in range(3000)]
    truth = [oracle_fn(x) for x in test]
    acc = sum((patch[x] if x in patch else pred(final, x)) == y for x, y in zip(test, truth)) / len(test)
    look = {x: y for x, y in D}; maj = Counter(y for _, y in D).most_common(1)[0][0]
    accB2 = sum((look.get(x, maj)) == y for x, y in zip(test, truth)) / len(test)
    tree = dtree(F, D, 4); accB3 = sum(tpred(tree, x) == y for x, y in zip(test, truth)) / len(test)
    # B1 blind size-ordered enumeration (passive, sample + same queried data), same candidate budget
    hf = hidden_feature(t); blind = sorted(dom.slice_all(), key=lambda f: SIZE[f[0]])
    rank = blind.index(hf) + 1 if hf in blind else None
    b1_pick = None; b1_checked = 0; budget_b1 = max(len(tried), 1) + int(CNT['diag_candidates_fitchecked'])
    for f in blind:
        if b1_checked >= budget_b1: break
        b1_checked += 1; F2 = F + [f]; byv2 = {}
        for x, y in D: byv2.setdefault(lvec(F2, x), set()).add(y)
        if any(len(s) > 1 for s in byv2.values()): continue
        rs, _ = short_rules(F2, D, collect=1)
        if rs and any(gg[0][0] == f for gg in rs[0][0]): b1_pick = f; break
    b1_unl = None; b1_unl_n = 0
    for f in blind:
        b1_unl_n += 1; F2 = F + [f]
        rs, _ = short_rules(F2, D, collect=1)
        if rs and any(gg[0][0] == f for gg in rs[0][0]): b1_unl = f; break
    rf = canon(retained[0]) if retained else None
    eq_canon = (rf == hf) if hf else None
    beh = None
    if retained and hf:
        beh = all(ev(rf, x) == ev(hf, x) for x in test) if hf[0] not in ('wsum', 'prodmix') else False
    return dict(ti=ti, dom=t['dom'], kind=t['kind'], truth=truth_class(t), verdict=verdict, certificate=cert,
                hidden_feature=str(hf), retained=str(rf), feature_exact_canonical=eq_canon, feature_equal_on_test=beh,
                rule_acc_test=round(acc, 4), B2_lookup_acc=round(accB2, 4), B3_dtreeL_acc=round(accB3, 4),
                B1_pick=str(b1_pick), B1_budget=budget_b1, B1_correct=(canon(b1_pick) == hf) if (b1_pick and hf) else False,
                B1_unlimited_pick=str(b1_unl), B1_unlimited_checked=b1_unl_n, hidden_rank_in_blind=rank, blind_slice=len(blind),
                queries=q[0], probe_queries=probe_q, conflicts=len(conflicts), diag=diag, tried=tried,
                rule_candidates=CNT['rule_candidates'], feature_evals=CNT['feature_evals'],
                diag_fitchecked=CNT['diag_candidates_fitchecked'], **log)

def dtree(F, D, depth):
    ys = [y for _, y in D]
    if depth == 0 or len(set(ys)) <= 1: return Counter(ys).most_common(1)[0][0] if ys else 0
    best = None
    for f in F:
        for v in sorted(set(ev(f, x) for x, _ in D))[1:]:
            L = [(x, y) for x, y in D if ev(f, x) < v]; R = [(x, y) for x, y in D if ev(f, x) >= v]
            err = sum(min(Counter(y for _, y in S).values()) if len(set(y for _, y in S)) > 1 else 0 for S in (L, R))
            if best is None or err < best[0]: best = (err, f, v, L, R)
    if best is None: return Counter(ys).most_common(1)[0][0]
    _, f, v, L, R = best
    return (f, v, dtree(F, L, depth - 1), dtree(F, R, depth - 1))
def tpred(t, x):
    while isinstance(t, tuple): t = t[2] if ev(t[0], x) < t[1] else t[3]
    return t

if __name__ == '__main__':
    tasks = make_tasks(); out = []; t0 = time.time()
    for i, t in enumerate(tasks):
        r = run_task(i, t); out.append(r)
        print(json.dumps({k: r[k] for k in ('ti','dom','kind','truth','verdict','hidden_feature','retained','feature_exact_canonical','rule_acc_test','B1_correct','B2_lookup_acc','B3_dtreeL_acc','queries','conflicts')}), flush=True)
    json.dump(out, open(__file__.replace('insuff.py', 'results_v2.json' if MINIMIZE else 'results.json'), 'w'), indent=1, default=str)
    print('secs', round(time.time() - t0, 1))
