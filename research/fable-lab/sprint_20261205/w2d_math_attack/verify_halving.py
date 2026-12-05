#!/usr/bin/env python3
"""W2-D task 1: exhaustive game-tree checks of T4a (halving over unions of <=K schemas).
Engines: 'theta' (W = candidates covered by >= a/b of VS), 'top' (q most-covered), 'opt' (exact minimax
with a cheap set of q candidates per task). Adversary picks context and a consistent target each task.
Value = max number of mistakes (target outside cheap set) the adversary can force. Deterministic."""
import itertools, math, random, json

INF = 10 ** 6

def unions(schemas, K):
    m = len(schemas[0]); hyps = []
    for k in range(1, K + 1):
        for combo in itertools.combinations(range(len(schemas)), k):
            hyps.append(tuple(frozenset().union(*[schemas[i][c] for i in combo]) for c in range(m)))
    return hyps

def game(hyps, engine, q=None, theta=None):
    m = len(hyps[0]); memo = {}; maxW = [0]
    def V(vs):
        if vs in memo: return memo[vs]
        best = 0
        for c in range(m):
            cnt = {}
            for i in vs:
                for x in hyps[i][c]: cnt[x] = cnt.get(x, 0) + 1
            cover = sorted(cnt)
            sub = {t: frozenset(i for i in vs if t in hyps[i][c]) for t in cover}
            def val(t, Qs):
                vt = sub[t]
                if t in Qs: return None if vt == vs else V(vt)
                return INF if vt == vs else min(INF, 1 + V(vt))
            if engine == 'opt':
                vc = INF
                for Q in itertools.combinations(cover, min(q, len(cover))):
                    Qs = set(Q); w = 0
                    for t in cover:
                        x = val(t, Qs)
                        if x is not None and x > w: w = x
                        if w >= vc: break
                    vc = min(vc, w)
                    if vc == 0: break
            else:
                if engine == 'theta':
                    W = set(x for x in cover if cnt[x] * theta[1] >= theta[0] * len(vs))
                else:
                    W = set(sorted(cover, key=lambda x: (-cnt[x], x))[:q])
                maxW[0] = max(maxW[0], len(W)); vc = 0
                for t in cover:
                    x = val(t, W)
                    if x is not None and x > vc: vc = x
            best = max(best, vc)
        memo[vs] = best
        return best
    return V(frozenset(range(len(hyps)))), maxW[0]

def rand_class(rng, m, n, ns, r):
    return [tuple(frozenset(rng.sample(range(n), rng.randint(1, r))) for _ in range(m)) for _ in range(ns)]

out = {'random': [], 'product': [], 'tradeoff': []}
rng = random.Random(20261205)
viol = 0
for trial in range(60):
    m = rng.randint(2, 3); n = rng.randint(3, 5); ns = rng.randint(3, 5); r = rng.randint(1, 2); K = rng.randint(1, 2)
    S = rand_class(rng, m, n, ns, r); H = unions(S, K)
    rr = max(len(s[c]) for s in S for c in range(m))
    vh, wh = game(H, 'theta', theta=(1, 2))
    q = 2 * K * rr
    vo, _ = game(H, 'opt', q=min(q, n))
    vo1, _ = game(H, 'opt', q=K * rr)
    vt1, _ = game(H, 'top', q=K * rr)
    lgC = math.log2(len(H))
    ok = (wh <= 2 * K * rr) and (2 ** vh < len(H) or vh == 0) and vh <= K * math.log2(ns + 1)
    viol += (not ok)
    out['random'].append(dict(m=m, n=n, S=ns, r=rr, K=K, C=len(H), halving_mistakes=vh, maxW=wh, bound_2Kr=2 * K * rr,
                              strict_bound_ceil_log2C_minus1=math.ceil(lgC) - 1, claimed_Klog2S1=round(K * math.log2(ns + 1), 2),
                              opt_mistakes_q2Kr=vo, opt_mistakes_qKr=vo1, top_qKr_mistakes=vt1,
                              top_qKr_bound=(None if K * rr >= n else round(lgC / math.log2((K * rr + 1) / (K * rr)), 2)), ok=ok))
out['random_violations'] = viol

# product (lower-bound) classes: all assignments of r-subsets of [n] per context, unions of K
def product_class(m, n, r):
    per = [frozenset(s) for s in itertools.combinations(range(n), r)]
    return [tuple(f) for f in itertools.product(per, repeat=m)]
for (m, n, r, K, q) in [(1, 3, 1, 1, 2), (2, 3, 1, 1, 2), (3, 3, 1, 1, 2), (2, 4, 1, 1, 3), (1, 4, 2, 1, 3), (2, 4, 2, 1, 3), (1, 3, 1, 2, 2), (2, 3, 1, 2, 2), (2, 4, 1, 2, 3)]:
    S = product_class(m, n, r); H = unions(S, K)
    vo, _ = game(H, 'opt', q=q); vtop, _ = game(H, 'top', q=q); vh, wh = game(H, 'theta', theta=(1, 2))
    out['product'].append(dict(m=m, n=n, r=r, K=K, q=q, S=len(S), C=len(H), opt=vo, top_q=vtop, halving=vh, halving_maxW=wh,
                               lower_bound_mKr=m * K * r if n >= q + 1 and q >= K * r else None,
                               upper_top_q=round(math.log2(len(H)) / math.log2((q + 1) / (K * r)), 2)))

# trade-off curve on one fixed random class: cheap-set size vs worst-case mistakes
rng2 = random.Random(7)
S = rand_class(rng2, 3, 6, 6, 2); H = unions(S, 2); rr = max(len(s[c]) for s in S for c in range(3))
for q in range(1, 7):
    vo, _ = game(H, 'opt', q=q); vt, _ = game(H, 'top', q=q)
    out['tradeoff'].append(dict(q=q, opt=vo if vo < INF else 'inf', top=vt if vt < INF else 'inf',
                                bound=(round(math.log2(len(H)) / math.log2((q + 1) / (2 * rr)), 2) if q + 1 > 2 * rr else 'none')))
for (a, b) in [(1, 1), (2, 3), (1, 2), (1, 3), (1, 4), (1, 6)]:
    vh, wh = game(H, 'theta', theta=(a, b))
    out['tradeoff'].append(dict(theta=f'{a}/{b}', mistakes=vh if vh < INF else 'inf', maxW=wh, bound_W=round(2 * rr * b / a, 2),
                                bound_M=(round(math.log2(len(H)) / math.log2(b / a), 2) if b > a else 'none')))
out['tradeoff_class'] = dict(m=3, n=6, S=6, K=2, r=rr, C=len(H))
json.dump(out, open('/home/user/Self-Evolving/research/fable-lab/sprint_20261205/w2d_math_attack/out_halving.json', 'w'), indent=1)
print('random violations:', viol, 'of', len(out['random']))
for d in out['product']: print('product', d)
for d in out['tradeoff']: print('tradeoff', d)
import collections
print('random summary: max halving mistakes / ceil(log2C)-1 ratios:', collections.Counter((d['halving_mistakes'], d['strict_bound_ceil_log2C_minus1'], d['opt_mistakes_q2Kr']) for d in out['random']).most_common(8))
