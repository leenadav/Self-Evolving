"""(e) Exact worst-case adaptive lawful-query complexity, by exhaustive minimax game-tree search.
Inputs x in {0,1}^n; L sees the k low bits (v); hidden bits h (m=n-k).
Promise class OUT(kind): f(x)=g(v, z(h)) with g essential in z, z = h_j ('bit') or h_i^h_j ('par').
L-class: all functions of v only (tracked so 'certify' = data inconsistent with every L function).
Goals: certify = queried data contains a conflict (no L function consistent);
       identify = all consistent OUT hypotheses share one hidden component (j or {i,j});
       both = certify and identify.
Adversary must answer consistently with at least one OUT hypothesis. Deterministic, stdlib only."""
import itertools, json, sys, time

def build(n, k, kind):
    m = n - k; N = 1 << n; vm = (1 << k) - 1
    hyps = []
    for g in range(1 << (1 << k)):
        tt = 0
        for x in range(N):
            if (g >> (x & vm)) & 1: tt |= 1 << x
        hyps.append((tt, -1))
    nL = len(hyps)
    groups = list(range(m)) if kind == 'bit' else list(itertools.combinations(range(m), 2))
    seen = set()
    for gi, grp in enumerate(groups):
        for g in range(1 << (1 << (k + 1))):
            if not any(((g >> v) & 1) != ((g >> (v | (1 << k))) & 1) for v in range(1 << k)):
                continue
            tt = 0
            for x in range(N):
                v = x & vm; h = x >> k
                z = ((h >> grp) & 1) if kind == 'bit' else (((h >> grp[0]) ^ (h >> grp[1])) & 1)
                if (g >> (v | (z << k))) & 1: tt |= 1 << x
            if tt not in seen:
                seen.add(tt); hyps.append((tt, gi))
    return hyps, nL, groups

def solve_game(n, k, kind, goal, limit_s=60):
    hyps, nL, groups = build(n, k, kind)
    N = 1 << n; H = len(hyps)
    full = (1 << H) - 1
    Lmask = (1 << nL) - 1; outmask = full ^ Lmask
    M1 = []
    for x in range(N):
        b = 0
        for i, (tt, _) in enumerate(hyps):
            if (tt >> x) & 1: b |= 1 << i
        M1.append(b)
    gmask = {}
    for i, (_, gi) in enumerate(hyps):
        if gi >= 0: gmask[gi] = gmask.get(gi, 0) | (1 << i)
    def terminal(V):
        cert = (V & Lmask) == 0
        o = V & outmask
        ident = sum(1 for gi in gmask if o & gmask[gi]) <= 1
        if goal == 'certify': return cert
        if goal == 'identify': return ident
        return cert and ident
    memo = {}; t0 = time.time(); nodes = [0]
    def solve(V, budget):
        # returns exact value if <= budget else budget+1 (depth-bounded, memoized with bounds)
        if terminal(V): return 0
        if budget <= 0: return 1
        key = V
        if key in memo:
            val, exact = memo[key]
            if exact or val > budget: return min(val, budget + 1) if not exact else val
        nodes[0] += 1
        if time.time() - t0 > limit_s: raise TimeoutError
        best = budget + 1
        for x in range(N):
            V1 = V & M1[x]; V0 = V ^ V1
            if V1 == V or V0 == V: continue
            worst = 0
            for Vb in (V0, V1):
                if (Vb & outmask) == 0: continue
                r = 1 + solve(Vb, best - 2)
                if r > worst: worst = r
                if worst >= best: break
            if worst < best: best = worst
        exact = best <= budget
        prev = memo.get(key)
        memo[key] = (best, exact) if exact else (max(best, prev[0] if prev else 0), False)
        return best
    # iterative deepening for exact value
    d = 0
    while True:
        r = solve(full, d)
        if r <= d: return dict(n=n, k=k, m=n-k, kind=kind, goal=goal, value=r, hypotheses=H,
                               L_hyps=nL, groups=len(groups), states=len(memo), nodes=nodes[0],
                               secs=round(time.time()-t0, 2))
        d += 1

if __name__ == '__main__':
    out = []
    cfgs = [(2,1,'bit'),(3,1,'bit'),(3,2,'bit'),(4,1,'bit'),(4,2,'bit'),(4,3,'bit'),(5,1,'bit'),
            (3,1,'par'),(4,1,'par'),(4,2,'par'),(5,1,'par'),(5,2,'par')]
    for (n,k,kind) in cfgs:
        for goal in ('certify','identify','both'):
            try:
                r = solve_game(n,k,kind,goal, limit_s=float(sys.argv[1]) if len(sys.argv)>1 else 40)
            except TimeoutError:
                r = dict(n=n,k=k,m=n-k,kind=kind,goal=goal,value=None,note='timeout')
            print(json.dumps(r), flush=True); out.append(r)
    json.dump(out, open(__file__.replace('gametree.py','gametree_results.json'),'w'), indent=1)
