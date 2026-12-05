#!/usr/bin/env python3
"""W3: generic INSTRUMENT (one probe build: site values + angelic/forced outcomes) + generic DECODER
(consistency of every single edit of B2's generic grammar decided from readings, no build) + typed admission.
EDv0 accounting: probe=1, each candidate build+dev check=1, each pool label lookup=1, gate submit=1. Budget 64.
Deterministic, stdlib only. Reproduce: python3 instrument.py  (uses rsynth.py copy in this dir; writes results_w3.json)"""
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsynth as R
from collections import Counter, defaultdict

BUDGET = 64

class Probe:
    """One instrumented build of P replaying dev (labelled) + pool (unlabelled). Records every site value and,
    for boolean sites, the outcome when the site is forced to the opposite value."""
    def __init__(s, P, dev, pool):
        s.P = P; s.dev = dev; s.xs = [x for x, _ in dev] + list(pool); s.nd = len(dev)
        s.sites = [(p, t) for p, t in R.nodes(P) if p and t[0] in (R.COND_H | R.EXPR_H)]
        s.rec = {}
        for p, t in s.sites:
            if t not in s.rec: s.rec[t] = tuple(R.ev(t, x) for x in s.xs)
        s.base = tuple(R.run(P, x) for x in s.xs)
        s.forced = {}; s.nforced = 0
        for p, t in s.sites:
            if t[0] in R.COND_H:
                PT = R.put(P, p, ('true',)); PF = R.put(P, p, ('false',)); v = s.rec[t]
                s.forced[p] = tuple(R.run(PF if v[j] else PT, x) for j, x in enumerate(s.xs)); s.nforced += len(s.xs)
        s.ys = [y for _, y in dev]
        s.ok = [s.base[j] == s.ys[j] for j in range(s.nd)]
        # angelic allowed sets on dev
        s.A = {}
        for p, t in s.sites:
            if t[0] in R.COND_H:
                v = s.rec[t]; A = []
                for j in range(s.nd):
                    a = set()
                    if s.ok[j]: a.add(v[j])
                    if s.forced[p][j] == s.ys[j]: a.add(not v[j])
                    A.append(a)
                s.A[p] = A
        s.nvalues = sum(len(v) for v in s.rec.values()) + len(s.forced) * len(s.xs)
        s.fresh = 0

    def evm(s, t, j):
        v = s.rec.get(t)
        if v is not None: return v[j]
        s.fresh += 1; h = t[0]; x = s.xs[j]
        if h == 'byte': k = t[1][1]; return x[k] if k < len(x) else 0
        if h == 'len': return len(x)
        if h == 'int': return t[1]
        if h == 'band': return s.evm(t[1], j) & s.evm(t[2], j)
        if h == 'add': return s.evm(t[1], j) + s.evm(t[2], j)
        if h == 'sub': return s.evm(t[1], j) - s.evm(t[2], j)
        if h == 'cmp': return R.OPF[t[1][1]](s.evm(t[2], j), s.evm(t[3], j))
        if h == 'and': return s.evm(t[1], j) and s.evm(t[2], j)
        if h == 'or': return s.evm(t[1], j) or s.evm(t[2], j)
        if h == 'not': return not s.evm(t[1], j)
        if h == 'true': return True
        if h == 'false': return False
        raise ValueError(h)

def nearest_bool(P, ps):
    q = ps
    while len(q) >= 2:
        if R.get(P, q)[0] in R.COND_H: return q
        q = q[:-1]
    return None

def space(P, ex, pool, labs):
    """B2's generic single-edit grammar, unfiltered: yields (cost, kind, data). R: (ps, newsub)."""
    for path, t in R.nodes(P):
        h = t[0]
        if not path: continue
        if h in R.LEAF_H:
            par = path[:-1]
            if h == 'int': dom = [R.I(c) for c in R.INT_DOM]
            elif h == 'off': dom = [('off', k) for k in R.OFF_DOM]
            elif h == 'op': dom = [('op', o) for o in R.OPS]
            else: dom = [('lab', L) for L in labs]
            for v in dom:
                if v != t: yield (1, 'R', (par, R.get(R.put(P, path, v), par)))
        elif h in ('add', 'sub', 'band'):
            for h2 in ('add', 'sub', 'band'):
                if h2 != h: yield (1, 'R', (path, (h2,) + t[1:]))
        elif h in ('and', 'or'):
            yield (1, 'R', (path, ({'and': 'or', 'or': 'and'}[h],) + t[1:]))
            for ch in (t[1], t[2]): yield (1, 'R', (path, ch))
        if h in R.COND_H:
            for cnd, vec in pool:
                for w in ('or', 'and'): yield (1 + R.size(cnd), 'R', (path, (w, t, cnd)))
    n = len(P) - 2
    for i in range(n): yield (1, 'D', i)
    for i in range(n - 1): yield (1, 'S', i)
    for i in range(n + 1):
        for L in labs:
            for cnd, vec in pool: yield (1 + R.size(R.IF(cnd, L)), 'I', (i, L, cnd))

def apply_edit(P, kind, d):
    if kind == 'R':
        ps, ns = d; return R.put(P, ps, ns)
    if kind == 'D': return P[:1 + d] + P[2 + d:]
    if kind == 'S': return P[:1 + d] + (P[2 + d], P[1 + d]) + P[3 + d:]
    i, L, cnd = d; return P[:1 + i] + (R.IF(cnd, L),) + P[1 + i:]

def outcome_fn(pr, kind, d):
    """returns f(j) -> predicted output of the edited program on input j, from readings only (None = not decodable)."""
    P = pr.P
    if kind == 'R' and len(d[0]) >= 2:
        ps, ns = d; b = nearest_bool(P, ps)
        newb = R.put(R.get(P, b), ps[len(b):], ns); old = pr.rec[R.get(P, b)]; fz = pr.forced[b]
        def f(j):
            nv = pr.evm(newb, j); return pr.base[j] if nv == old[j] else fz[j]
        return f, b, newb
    # statement-level: route readings (guard values of all statements) + labels
    st = list(P[1:-1]); default = P[-1][1]
    gv = [pr.rec[s[1]] for s in st]; guards = [('rec', g) for g in gv]; labs_ = [s[2][1] for s in st]
    if kind == 'R':
        ps, ns = d
        if ps == (): default = ns[-1][1]
        else: labs_[ps[0] - 1] = ns[2][1]
    elif kind == 'D': del guards[d]; del labs_[d]
    elif kind == 'S': guards[d], guards[d + 1] = guards[d + 1], guards[d]; labs_[d], labs_[d + 1] = labs_[d + 1], labs_[d]
    else:
        i, L, cnd = d; guards.insert(i, ('new', cnd)); labs_.insert(i, L)
    def f(j):
        for g, L in zip(guards, labs_):
            v = g[1][j] if g[0] == 'rec' else pr.evm(g[1], j)
            if v: return L
        return default
    return f, None, None

def decode(pr, P, dev, pool_conds, labs, want_partial=False):
    nd = pr.nd; fails = [j for j in range(nd) if not pr.ok[j]]; passing = [j for j in range(nd) if pr.ok[j]]
    feasible = {b: all(A) for b, A in pr.A.items()}
    N0 = 0; cons = []; partial = []; pruned = 0; checked = 0
    for idx, (cost, kind, d) in enumerate(space(P, dev, pool_conds, labs)):
        N0 += 1
        if kind == 'R' and len(d[0]) >= 2:
            b = nearest_bool(P, d[0])
            if not feasible[b] and not want_partial: pruned += 1; continue
            ps, ns = d; newb = R.put(R.get(P, b), ps[len(b):], ns); A = pr.A[b]; checked += 1
            okall = True
            for j in fails + passing:
                if pr.evm(newb, j) not in A[j]: okall = False; break
            if okall: cons.append((cost, idx, kind, d)); continue
            if want_partial:
                if all(pr.evm(newb, j) in A[j] for j in passing):
                    nf = sum(pr.evm(newb, j) not in A[j] for j in fails)
                    if nf < len(fails): partial.append((nf, cost, idx, kind, d))
            continue
        checked += 1
        f, _, _ = outcome_fn(pr, kind, d)
        if all(f(j) == pr.ys[j] for j in fails + passing): cons.append((cost, idx, kind, d)); continue
        if want_partial and all(f(j) == pr.ys[j] for j in passing):
            nf = sum(f(j) != pr.ys[j] for j in fails)
            if nf < len(fails): partial.append((nf, cost, idx, kind, d))
    return dict(N0=N0, cons=cons, partial=partial, pruned=pruned, checked=checked)

def class_desc(P, cands):
    """typed CLASS description: if all candidates are int-constant variants at one site under one op -> interval."""
    sites = Counter(); ints = []
    for cost, idx, kind, d in cands:
        if kind != 'R': return dict(type='set', size=len(cands))
        ps, ns = d; old = R.get(P, ps)
        if ns[0] == 'cmp' and old[0] == 'cmp' and ns[3][0] == 'int' and ns[:3] == old[:3]:
            sites[ps] += 1; ints.append(ns[3][1])
        else: return dict(type='set', size=len(cands))
    if len(sites) == 1: return dict(type='interval', site=list(sites)[0], S=min(ints), G=max(ints), n=len(ints),
                                    contiguous=(max(ints) - min(ints) + 1 == len(ints)))
    return dict(type='set', size=len(cands))

def solve_gap(g, use_queries=True):
    T = g['target']; P = g['prog']; dev = g['dev']
    pool = R.gen_inputs(T, 9000 + g['seed'], 300)          # unlabelled corpus; labels are charged lookups
    poolset = list(dict.fromkeys(pool))
    gate = R.gen_inputs(T, 5000 + g['seed'], 150)
    charged = 0; queries = 0; builds = 0; probes = 0
    labs = R.labels_of(P, dev); mm = R.Meter(); pool_conds = R.cond_pool(P, dev, mm)
    t0 = time.time()
    pr = Probe(P, dev, poolset); charged += 1; probes += 1
    dec = decode(pr, P, dev, pool_conds, labs)
    ledger = dict(sites=len(pr.sites), bool_sites=len(pr.A), forced_reexec=pr.nforced, values_recorded=pr.nvalues,
                  N0=dec['N0'], N_consistent=len(dec['cons']), pruned_by_localisation=dec['pruned'],
                  checked_from_readings=dec['checked'])
    tier = 'single'; base_prog = P; prA = pr; extra = []
    cons = dec['cons']
    if not cons:
        # two-edit: partial fixes decoded from the same readings; each follow-up probe = 1 charged check
        dec2 = decode(pr, P, dev, pool_conds, labs, want_partial=True)
        part = sorted(dec2['partial'], key=lambda r: (r[0], r[1], r[2]))[:8]
        tier = 'none'
        for nf, cost, idx, kind, d in part:
            if charged >= BUDGET - 2: break
            NP = apply_edit(P, kind, d)
            pr2 = Probe(NP, dev, poolset); charged += 1; probes += 1
            pc2 = R.cond_pool(NP, dev, mm); lab2 = R.labels_of(NP, dev)
            d2 = decode(pr2, NP, dev, pc2, lab2)
            extra.append(dict(nf=nf, n2=len(d2['cons'])))
            if d2['cons']:
                cons = d2['cons']; base_prog = NP; prA = pr2; tier = 'double'; break
        ledger['two_edit_probes'] = probes - 1
    if not cons:
        return dict(id=g['id'], cls=g['cls'], seed=g['seed'], verdict='abstain', tier=tier, charged=charged, queries=0,
                    builds=0, probes=probes, ledger=ledger, decoded_min=0, wall=round(time.time() - t0, 3), fresh=pr.fresh)
    mc = min(c[0] for c in cons); D = [c for c in cons if c[0] == mc]
    # predicted pool behaviour of each decoded candidate, from readings
    npool = len(poolset); nd = prA.nd
    preds = []
    for c in D:
        f, _, _ = outcome_fn(prA, c[2], c[3]); preds.append(tuple(f(nd + k) for k in range(npool)))
    groups = defaultdict(list)
    for c, pv in zip(D, preds): groups[pv].append(c)
    live = list(groups.keys())
    lab_of = {}
    while use_queries and len(live) > 1 and charged < BUDGET - 2:
        best = None
        for k in range(npool):
            cnt = Counter(pv[k] for pv in live); sc = max(cnt.values())
            if sc < len(live) and (best is None or sc < best[0]): best = (sc, k)
        if best is None: break
        k = best[1]; y = R.run(T, poolset[k]); charged += 1; queries += 1   # lawful: label lookup of a corpus input
        live = [pv for pv in live if pv[k] == y]
    claim = 'exact'
    if len(live) > 1:
        claim = 'CLASS'
    chosen_pv = live[0]
    Q = apply_edit(base_prog, groups[chosen_pv][0][2], groups[chosen_pv][0][3])
    if tier == 'double':
        pass
    charged += 1; builds += 1
    dev_ok = all(R.run(Q, x) == y for x, y in dev)
    cd = None
    if claim == 'CLASS':
        cls_c = [c for pv in live for c in groups[pv]]
        cd = class_desc(base_prog, cls_c)
        members = [apply_edit(base_prog, c[2], c[3]) for c in cls_c]
        H = R.heldout(T, Q, 7000 + g['seed'])
        inclass = any(M == T for M in members) or any(all(R.run(M, x) == R.run(T, x) for x in H) for M in members[:40])
        verdict = 'class_correct' if inclass else 'class_wrong'
    else:
        acc = all(R.run(Q, x) == R.run(T, x) for x in gate); charged += 1
        if not acc: verdict = 'gate_rejected'
        elif Q == T: verdict = 'exact'
        else:
            H = R.heldout(T, Q, 7000 + g['seed'])
            verdict = 'behavioural' if all(R.run(Q, x) == R.run(T, x) for x in H) else 'wrong_accepted'
    ledger.update(N_min_cost=len(D), pool_behaviours=len(groups))
    return dict(id=g['id'], cls=g['cls'], seed=g['seed'], verdict=verdict, tier=tier, charged=charged, queries=queries,
                builds=builds, probes=probes, ledger=ledger, decoded_min=len(D), dev_ok_of_chosen=dev_ok, claim=claim,
                class_desc=cd, two_edit_trace=extra, wall=round(time.time() - t0, 3), fresh=pr.fresh)

def validate(g, n_sample=150):
    """uncharged offline check of decoder exactness: decoded => passes dev when built; sample of non-decoded => fails."""
    P = g['prog']; dev = g['dev']; mm = R.Meter(); pc = R.cond_pool(P, dev, mm); labs = R.labels_of(P, dev)
    pr = Probe(P, dev, []); dec = decode(pr, P, dev, pc, labs)
    consid = {c[1] for c in dec['cons']}
    bad_pos = sum(1 for c in dec['cons'] if not all(R.run(apply_edit(P, c[2], c[3]), x) == y for x, y in dev))
    bad_neg = 0; k = 0
    allr = list(space(P, dev, pc, labs)); step = max(1, len(allr) // n_sample)
    for idx in range(0, len(allr), step):
        if idx in consid: continue
        cost, kind, d = allr[idx]; k += 1
        if all(R.run(apply_edit(P, kind, d), x) == y for x, y in dev): bad_neg += 1
    return dict(id=g['id'], decoded=len(consid), decoded_failing_dev=bad_pos, sampled_nondecoded=k, nondecoded_passing_dev=bad_neg)

def work(i):
    g = R.build_suite()[i] if SUITE is None else SUITE[i]
    return solve_gap(g, True), solve_gap(g, False), validate(g, 60)

SUITE = None
def main():
    global SUITE
    import multiprocessing as mp
    suite = R.build_suite(); SUITE = suite
    out = {'W3_query': [], 'W3_noquery': [], 'validation': []}
    with mp.Pool(min(16, mp.cpu_count())) as pool:
        res = pool.map(work, range(len(suite)), chunksize=1)
    for g, (a, b, c) in zip(suite, res):
        out['W3_query'].append(a); out['W3_noquery'].append(b); out['validation'].append(c)
        r = out['W3_query'][-1]
        print(g['id'], r['verdict'], r['claim'] if 'claim' in r else '', 'chg', r['charged'], 'N0', r['ledger']['N0'],
              'Ncons', r['ledger']['N_consistent'], 'Nmin', r.get('decoded_min'), 'nq', out['W3_noquery'][-1]['verdict'],
              out['W3_noquery'][-1]['charged'], out['validation'][-1], flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results_w3.json'), 'w'), indent=1, default=str)

if __name__ == '__main__':
    main()
