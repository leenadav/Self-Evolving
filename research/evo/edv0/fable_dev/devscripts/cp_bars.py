"""POST-HOC (after the outer pass): per family, bars of the counted-test form applied to the DEV outer numbers of result.json,
for orientation only. One-sided 95% Clopper-Pearson bounds: recall LCB >= 0.80, precision LCB >= 0.85, "!" FP UCB <= 0.02,
no other-label false positive.     python3 devscripts/cp_bars.py result.json"""
import json, math, sys
D = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "result.json"))
def cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))
def lcb(x, n, a=0.05):          # largest p with P(X >= x | p) <= a
    if n == 0 or x == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if 1 - cdf(x - 1, n, mid) > a:
            hi = mid
        else:
            lo = mid
    return lo
def ucb(x, n, a=0.05):          # smallest p with P(X <= x | p) <= a
    if n == 0:
        return 1.0
    if x == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if cdf(x, n, mid) > a:
            lo = mid
        else:
            hi = mid
    return hi
assert abs(lcb(28, 30) - 0.805) < 0.003, lcb(28, 30)
for menu in D:
    res = D[menu]["result"]
    for series in ("outer", "outer_clean"):
        for p in res["points"]:
            ok, near = [], []
            for fo, r in sorted(res[series][p].items()):
                fp = r["fpb"] + r["fpo"]
                a = lcb(r["tp"], r["n"])
                b = lcb(r["tp"], r["tp"] + fp) if r["tp"] + fp else 0.0
                c = ucb(r["fpb"], r["nb"])
                if a >= 0.80 and b >= 0.85 and c <= 0.02 and r["fpo"] == 0:
                    ok.append(fo)
                near.append((a, fo, r["tp"], r["n"], r["fpb"], r["fpo"], round(b, 3), round(c, 4)))
            near.sort(reverse=True)
            a, f, t, n, fb, fo_, b, c = near[0]
            print("%-12s %-11s %-9s families passing all four bars: %d %s | best recall LCB: %s %d/%d LCB %.3f, \"!\" FP %d, other FP %d, precision LCB %s, \"!\" UCB %s" % (
                menu, "registered" if series == "outer" else "fold-clean", p, len(ok), ok, f, t, n, a, fb, fo_, b, c))
print("n needed: smallest n with LCB(n, n) >= 0.80:", next(n for n in range(1, 60) if lcb(n, n) >= 0.80), "| LCB(36,37)=%.3f LCB(32,37)=%.3f LCB(37,37)=%.3f UCB(0,451)=%.4f UCB(9,451)=%.4f UCB(3,451)=%.4f UCB(4,451)=%.4f" % (lcb(36, 37), lcb(32, 37), lcb(37, 37), ucb(0, 451), ucb(9, 451), ucb(3, 451), ucb(4, 451)))
