"""Exact deterministic query complexity, teaching dimension (TD), extended teaching
dimension (XTD, Hegedus 1995) and Helly number h (max size of a minimal inconsistent
evidence set) for small concept classes over X = {0,1}^n. Exhaustive; no randomness.

MQ(C): worst-case number of membership queries for the best deterministic adaptive
strategy to identify the target up to behavioural equivalence (minimax over the version
space; memo on the version-space bitmask). Lower bound ceil(log2 |C|) for binary labels.
Classes:
  PAIR   = functions depending on exactly two variables (the "missing pair concept" family)
  PAIR+P = PAIR closed under single-point patches (c xor delta_x): lookup-table extensions
  ALL    = all Boolean functions on X
  THR_N  = thresholds f_t(x) = [x < t], x in {0..N-1}, t in {0..N}  (EDv0 tight-bound analogue)
"""
import itertools, json, math, sys
from functools import lru_cache

def funcs_pair(n):
    X = list(itertools.product((0, 1), repeat=n))
    out = set()
    for i, j in itertools.combinations(range(n), 2):
        for g in range(16):
            G = lambda a, b: (g >> (2 * a + b)) & 1
            dep_a = any(G(0, b) != G(1, b) for b in (0, 1))
            dep_b = any(G(a, 0) != G(a, 1) for a in (0, 1))
            if not (dep_a and dep_b):
                continue
            f = 0
            for k, x in enumerate(X):
                f |= G(x[i], x[j]) << k
            out.add(f)
    return sorted(out), len(X)

def patch_closure(C, m):
    s = set(C)
    for c in C:
        for k in range(m):
            s.add(c ^ (1 << k))
    return sorted(s)

def mq(C, m):
    C = list(C)
    full = (1 << len(C)) - 1
    @lru_cache(maxsize=None)
    def V(mask):
        idx = [i for i in range(len(C)) if mask >> i & 1]
        if len(idx) <= 1:
            return 0
        best = 10 ** 9
        for k in range(m):
            m0 = m1 = 0
            for i in idx:
                if C[i] >> k & 1:
                    m1 |= 1 << i
                else:
                    m0 |= 1 << i
            if m0 == 0 or m1 == 0:
                continue
            v = 1 + max(V(m0), V(m1))
            if v < best:
                best = v
        return best
    r = V(full)
    V.cache_clear()
    return r

def spec_set_size(h, C, m, require_member):
    """min |S| s.t. the concepts of C agreeing with h on S number <= 1 (XTD) or ==1 (TD)."""
    for size in range(m + 1):
        for S in itertools.combinations(range(m), size):
            mask = sum(1 << k for k in S)
            agree = [c for c in C if (c ^ h) & mask == 0]
            if (require_member and len(agree) == 1) or (not require_member and len(agree) <= 1):
                return size
    return m

def td(C, m):
    return max(spec_set_size(c, C, m, True) for c in C)

def xtd(C, m):
    return max(spec_set_size(h, C, m, False) for h in range(1 << m))

def helly(C, m):
    """max size of a minimal inconsistent partial labelling (all 3^m partial labellings)."""
    Cs = list(C)
    def consistent(dmask, lab):
        return any((c ^ lab) & dmask == 0 for c in Cs)
    best = 0
    for assign in itertools.product((None, 0, 1), repeat=m):
        dmask = sum(1 << k for k in range(m) if assign[k] is not None)
        lab = sum(1 << k for k in range(m) if assign[k] == 1)
        if consistent(dmask, lab):
            continue
        if all(consistent(dmask & ~(1 << k), lab & ~(1 << k)) for k in range(m) if dmask >> k & 1):
            best = max(best, bin(dmask).count('1'))
    return best

def thr(N):
    return [sum(1 << x for x in range(N) if x < t) for t in range(N + 1)], N

if __name__ == '__main__':
    res = {}
    P3, m3 = funcs_pair(3)
    res['n3_PAIR'] = dict(size=len(P3), MQ=mq(P3, m3), log2_lb=math.ceil(math.log2(len(P3))),
                         TD=td(P3, m3), XTD=xtd(P3, m3), helly=helly(P3, m3))
    PP3 = patch_closure(P3, m3)
    res['n3_PAIR+patches'] = dict(size=len(PP3), MQ=mq(PP3, m3), log2_lb=math.ceil(math.log2(len(PP3))),
                                  TD=td(PP3, m3), XTD=xtd(PP3, m3))
    res['n3_ALL'] = dict(size=256, MQ=8, TD=8, XTD=8, note='MQ=TD=XTD=|X| by adversary (proved); not searched')
    # feature-complete over (x0,x1): helly should be 2
    X3 = list(itertools.product((0, 1), repeat=3))
    FC = sorted({sum(((g >> (2 * x[0] + x[1])) & 1) << k for k, x in enumerate(X3)) for g in range(16)})
    res['n3_featurecomplete_x0x1'] = dict(size=len(FC), helly=helly(FC, 8), MQ=mq(FC, 8))
    # linear threshold functions over 3 bits (w in {-2..2}^3, theta in -6..6)
    LTF = set()
    for w in itertools.product(range(-2, 3), repeat=3):
        for th in range(-6, 7):
            LTF.add(sum((1 if sum(wi * xi for wi, xi in zip(w, x)) >= th else 0) << k for k, x in enumerate(X3)))
    LTF = sorted(LTF)
    res['n3_LTF'] = dict(size=len(LTF), helly=helly(LTF, 8))
    for N in (8, 16, 64):
        T, mN = thr(N)
        res['THR_%d' % N] = dict(size=len(T), MQ=mq(T, mN) if N <= 16 else 'binary search (proved) = %d' % math.ceil(math.log2(N + 1)),
                                 log2_lb=math.ceil(math.log2(len(T))))
        if N <= 8:
            res['THR_%d' % N]['helly'] = helly(T, mN); res['THR_%d' % N]['TD'] = td(T, mN)
    P4, m4 = funcs_pair(4)
    res['n4_PAIR'] = dict(size=len(P4), MQ=mq(P4, m4), log2_lb=math.ceil(math.log2(len(P4))))
    json.dump(res, open(sys.argv[1] if len(sys.argv) > 1 else 'verify_queries.json', 'w'), indent=1)
    print(json.dumps(res, indent=1))
