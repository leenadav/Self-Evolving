"""Exact minimax membership-query count to identify the target within H (certify_extend toy)
after the dev evidence, per dev labelling; compared with the greedy max-min-split rule."""
import json, certify_extend as ce
from functools import lru_cache
groups = {}
for h in ce.H: groups.setdefault(h & ce.devmask, []).append(h)
free = [k for k in range(ce.M) if not ce.devmask >> k & 1]
def minimax(V):
    @lru_cache(maxsize=None)
    def f(vs):
        if len(vs) <= 1: return 0
        best = 99
        for k in free:
            a = tuple(h for h in vs if h >> k & 1); b = tuple(h for h in vs if not h >> k & 1)
            if a and b: best = min(best, 1 + max(f(a), f(b)))
        return best
    return f(tuple(V))
def greedy_worst(V):
    def g(vs):
        if len(vs) <= 1: return 0
        best, bx = -1, None
        for k in range(ce.M):
            if ce.devmask >> k & 1: continue
            c1 = sum(1 for h in vs if h >> k & 1); s = min(c1, len(vs) - c1)
            if s > best: best, bx = s, k
        a = [h for h in vs if h >> bx & 1]; b = [h for h in vs if not h >> bx & 1]
        return 1 + max(g(a), g(b))
    return g(list(V))
res = {'groups': len(groups), 'opt_max': 0, 'greedy_max': 0, 'greedy_suboptimal_groups': 0, 'hist_opt': {}}
for key, V in groups.items():
    o = minimax(V); gq = greedy_worst(V)
    res['opt_max'] = max(res['opt_max'], o); res['greedy_max'] = max(res['greedy_max'], gq)
    res['greedy_suboptimal_groups'] += gq > o
    res['hist_opt'][o] = res['hist_opt'].get(o, 0) + 1
json.dump(res, open('verify_minimax_H.json', 'w'), indent=1); print(res)
