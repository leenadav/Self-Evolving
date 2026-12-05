"""Library break-even for enumerative search (deterministic, exact counts).
Terms = sequences over an alphabet of b primitives, enumerated in length-lexicographic order.
T_b(d) = sum_{i<=d} b^i = worst-case number of terms enumerated before a length-d solution.
Adding a definition D of size s (one new symbol) used m times in a solution shortens it to
d' = d - m(s-1) but enlarges the alphabet to b+1 for EVERY task. Family: K tasks of length d,
k of them use D (m uses each). Break-even k* = least k with k*T_{b+1}(d') + (K-k)*T_{b+1}(d) < K*T_b(d).
Also checks by brute enumeration (small b,d) that T_b(d) is the exact worst-case rank."""
import itertools, json
def T(b, d): return sum(b ** i for i in range(d + 1))
def rank(target, alphabet):
    r = 0
    for L in range(len(target) + 1):
        for t in itertools.product(alphabet, repeat=L):
            r += 1
            if t == target: return r
brute = {}
for b in (2, 3):
    for d in range(1, 6):
        A = list(range(b)); worst = max(rank(t, A) for t in itertools.product(A, repeat=d))
        brute['b%d_d%d' % (b, d)] = dict(worst_rank=worst, formula=T(b, d), equal=worst == T(b, d))
rows = []
for b in (4, 8, 16):
    for d in (6, 10):
        for s in (2, 3, 5):
            for m in (1, 2):
                dp = d - m * (s - 1)
                if dp < 1: continue
                K = 100; kstar = None
                for k in range(K + 1):
                    if k * T(b + 1, dp) + (K - k) * T(b + 1, d) < K * T(b, d): kstar = k; break
                rows.append(dict(b=b, d=d, s=s, m=m, d_new=dp, K=K, k_star=kstar,
                                 harm_factor_unused=round(T(b + 1, d) / T(b, d), 4),
                                 speedup_used=round(T(b, d) / T(b + 1, dp), 2)))
growth = {L: round(T(8 + L, 8) / T(8, 8), 2) for L in (0, 1, 4, 8, 16, 64)}
out = dict(brute_check=brute, breakeven=rows, unused_library_slowdown_b8_d8=growth)
json.dump(out, open('verify_breakeven.json', 'w'), indent=1)
print(all(v['equal'] for v in brute.values())); print(growth)
for r in rows: print(r)
