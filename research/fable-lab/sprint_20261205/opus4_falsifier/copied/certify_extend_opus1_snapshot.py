"""CERTIFY-EXTEND on an exhaustive toy domain (deterministic, stdlib only).

X = {0,1}^4 (16 lawful inputs; functions are 16-bit ints). Base language L = decision
tables over base features (x0, x1) (feature-complete over its features). Pool PI of
candidate new features = every function depending on exactly 1 or 2 input variables
(deduplicated up to complement). Level-k hypotheses = decision tables over (x0, x1, k pool
features). FAMILY ASSUMPTION (supplied, named): target in Sem(L + 1 pool feature) = H.
Dev evidence E0 = the 8 inputs with x3 = 0 (supplied labels). Further labels only through
CHARGED membership queries (counted). The learner never sees the target except through
E0 and charged queries.

Outputs per target: EXTEND (certified unique behaviour in H, minimal level, witness feature),
NONID (budget exhausted: two behaviours + distinguishing input), INSUFF (VS(H,E) empty:
certificate = minimal inconsistent core found by deletion). Baseline DEV-OCCAM = smallest-
level hypothesis consistent with E0 only, no queries (the EDv0 'tight bound' behaviour).
"""
import itertools, json, math, sys

n = 4
X = list(itertools.product((0, 1), repeat=n))
M = len(X)
FULL = (1 << M) - 1

def fn(pred):
    return sum((pred(x) & 1) << k for k, x in enumerate(X))

base = [fn(lambda x, i=i: x[i]) for i in (0, 1)]

def tables(feats):
    """all functions g(feats(x)) for g arbitrary."""
    out = set()
    q = len(feats)
    keys = [tuple((f >> k) & 1 for f in feats) for k in range(M)]
    for g in range(1 << (1 << q)):
        h = 0
        for k in range(M):
            idx = 0
            for b in keys[k]:
                idx = idx * 2 + b
            h |= ((g >> idx) & 1) << k
        out.add(h)
    return out

pool = {}
for i in range(n):
    f = fn(lambda x, i=i: x[i]); pool.setdefault(min(f, FULL ^ f), ('var', i))
for i, j in itertools.combinations(range(n), 2):
    for g in range(16):
        G = lambda a, b, g=g: (g >> (2 * a + b)) & 1
        if all(G(0, b) == G(1, b) for b in (0, 1)) or all(G(a, 0) == G(a, 1) for a in (0, 1)):
            continue
        f = fn(lambda x, i=i, j=j, G=G: G(x[i], x[j])); pool.setdefault(min(f, FULL ^ f), ('pair', i, j, g))
pool_items = sorted(pool.items())

level = {}
evals = 0
for h in tables(base):
    level[h] = (0, None)
for fi, (f, desc) in enumerate(pool_items):
    for h in tables(base + [f]):
        evals += 256
        if h not in level:
            level[h] = (1, desc)
H = sorted(level)
dev = [k for k, x in enumerate(X) if x[3] == 0]
devmask = sum(1 << k for k in dev)

def run(target, Q):
    vs = [h for h in H if (h ^ target) & devmask == 0]
    asked = devmask
    queries = 0
    occam = min(vs, key=lambda h: (level[h][0], h)) if vs else None
    while len(vs) > 1 and queries < Q:
        best, bx = -1, None
        for k in range(M):
            if asked >> k & 1:
                continue
            c1 = sum(1 for h in vs if h >> k & 1)
            s = min(c1, len(vs) - c1)
            if s > best:
                best, bx = s, k
        if best <= 0:
            break
        asked |= 1 << bx; queries += 1
        y = target >> bx & 1
        vs = [h for h in vs if (h >> bx & 1) == y]
    if not vs:
        # deletion-based minimal inconsistent core over asked points
        core = asked
        for k in range(M):
            if core >> k & 1:
                c2 = core & ~(1 << k)
                if not any((h ^ target) & c2 == 0 for h in H):
                    core = c2
        return 'INSUFF', queries, None, occam, bin(core).count('1')
    if len(vs) == 1:
        return 'EXTEND', queries, vs[0], occam, None
    return 'NONID', queries, None, occam, None

if __name__ == '__main__':
    Q = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    stats = {'X': M, 'pool_size': len(pool_items), 'H_size': len(H),
             'H_level0': sum(1 for h in H if level[h][0] == 0), 'H_level1': sum(1 for h in H if level[h][0] == 1),
             'hypothesis_construction_evals': evals, 'query_budget': Q, 'dev_inputs': len(dev)}
    vs0 = {}
    for t in H:
        key = t & devmask
        vs0[key] = vs0.get(key, 0) + 1
    stats['max_VS_after_dev'] = max(vs0.values())
    stats['log2_lower_bound_queries_after_dev'] = math.ceil(math.log2(max(vs0.values())))
    def tally(targets, infam):
        r = {'n': 0, 'EXTEND_correct': 0, 'EXTEND_wrong': 0, 'NONID': 0, 'INSUFF': 0,
             'occam_correct': 0, 'occam_wrong': 0, 'occam_none': 0, 'queries_total': 0, 'queries_max': 0,
             'LT_distinguishable': 0, 'LT_falsified_by_1_query': 0, 'core_sizes': {}}
        for t in targets:
            st, q, h, occ, core = run(t, Q)
            r['n'] += 1; r['queries_total'] += q; r['queries_max'] = max(r['queries_max'], q)
            if st == 'EXTEND':
                r['EXTEND_correct' if h == t else 'EXTEND_wrong'] += 1
                # lookup table control: occam/base fit on dev patched at dev residual; default elsewhere = level-0 fit on dev
                lt = None
                for b in H:
                    if level[b][0] == 0:
                        cand = (b & ~devmask) | (t & devmask)
                        lt = cand if lt is None else lt
                        break
                if lt != h:
                    r['LT_distinguishable'] += 1
                    d = (lt ^ h) & ~devmask
                    if d and ((lt ^ t) >> (d & -d).bit_length() - 1) & 1:
                        r['LT_falsified_by_1_query'] += 1
            else:
                r[st] += 1
            if core is not None:
                r['core_sizes'][core] = r['core_sizes'].get(core, 0) + 1
            if occ is None:
                r['occam_none'] += 1
            elif occ == t:
                r['occam_correct'] += 1
            else:
                r['occam_wrong'] += 1
        return r
    stats['in_family'] = tally(H, True)
    Hs = set(H)
    outs = [t for t in range(0, 1 << M, 97) if t not in Hs]
    stats['out_of_family_sample_every_97th'] = tally(outs, False)
    json.dump(stats, open('certify_extend_Q%d.json' % Q, 'w'), indent=1)
    print(json.dumps(stats, indent=1))
