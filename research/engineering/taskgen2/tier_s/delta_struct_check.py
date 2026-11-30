"""Independent second implementation of the exact Δ_struct (tier S). Integer counts only, a different traversal (mixed-radix index decoding, counts by (xi, y) per feature, entropies from integer ratios);
it shares no code with delta_struct.py. Same spec format. DRAFT, hash before use."""
import math

MAX_STATES = 1 << 22


def _y(t, x):
    if t["type"] == "parity":
        s = 0
        for v in x:
            s ^= (v & 1)
        return s ^ (t.get("c", 0) & 1)
    if t["type"] == "single":
        return x[t["i"]] & 1
    if t["type"] == "and":
        for v in x:
            if not (v & 1):
                return 0
        return 1
    raise ValueError(t["type"])


def _ent(counts, total):
    h = 0.0
    for c in counts:
        if c:
            h -= (c / total) * math.log2(c / total)
    return h


def information(spec):
    L = list(spec["levels"]); k = len(L)
    N = 1
    for n in L:
        N *= n
    if N > MAX_STATES:
        raise ValueError("too large")
    cy = [0, 0]
    cnt = [[[0, 0] for _ in range(n)] for n in L]    # cnt[i][xi][y]
    for idx in range(N):
        r = idx; x = []
        for n in L:
            x.append(r % n); r //= n
        y = _y(spec["y"], x)
        cy[y] += 1
        for i in range(k):
            cnt[i][x[i]][y] += 1
    HY = _ent(cy, N)
    singles = []
    for i in range(k):
        hc = 0.0
        for xi in range(L[i]):
            tot = cnt[i][xi][0] + cnt[i][xi][1]
            hc += (tot / N) * _ent(cnt[i][xi], tot)
        singles.append(HY - hc)
    # joint: every full assignment has exactly one y, so the conditional entropy given the joint is 0 (each cell holds one state)
    return {"H_Y": HY, "I_joint": HY, "I_single": singles, "max_I_single": max(singles), "delta_struct": HY - max(singles)}
