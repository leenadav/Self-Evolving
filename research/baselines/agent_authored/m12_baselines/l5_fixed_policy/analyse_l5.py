"""Analysis of the key holder's seed-11 release (acq1-scores/1). Descriptive, no re-selection: A is the registered
primary comparator; L/M and paired differences are labelled sensitivity. Usage: analyse_l5.py scores.json"""
import json, math, random, sys, statistics as st
d = json.load(open(sys.argv[1])); T = [t for t in d["tasks"] if t["valid"]]
arms = ["L5-A", "L5-L", "L5-M"]
c = {a: [t["arms"][a][0]["calls"] for t in T] for a in arms}
cen = {a: [t["arms"][a][0]["censored"] for t in T] for a in arms}
print("N", len(T))
for a in arms:
    print(a, "mean calls %.2f" % st.mean(c[a]), "median", st.median(c[a]), "found", sum(not x for x in cen[a]))
for k in (1, 2, 4, 8, 16, 32, 64):
    print("P(found<=%d)" % k, {a: sum((not z) and y <= k for y, z in zip(c[a], cen[a])) for a in arms})
rng = random.Random(20261129)
def paired(x, y):
    dl = [math.log2(p) - math.log2(q) for p, q in zip(x, y)]
    bs = sorted(st.mean(rng.choice(dl) for _ in dl) for _ in range(10000))
    return st.mean(dl), bs[250], bs[9749]
for x, y in (("L5-A", "L5-L"), ("L5-A", "L5-M"), ("L5-M", "L5-L")):
    m, lo, hi = paired(c[x], c[y]); print("paired log2 %s - %s: %.3f [%.3f, %.3f] (sensitivity)" % (x, y, m, lo, hi))
