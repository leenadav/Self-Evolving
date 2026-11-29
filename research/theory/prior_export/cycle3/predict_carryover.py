#!/usr/bin/env python3
"""Pre-registered carry-over prediction for the cycle-3 K bundle (theorist). Mechanical: reads two FROZEN space files and nothing else;
no cycle-2 arm result is read. For every possible accepted cycle-2 candidate (each candidate of the source space) and every possible
true cycle-3 candidate (each candidate of the target space), K's weights come from the converter's shrunk lift (c = 2, ONE accepted
candidate, base rates from the source space, clamp [1/16,16]); the proposer mixes lambda = 0.5 with the uniform initial prior;
cost = rank of the true candidate in the Gumbel order; the ratio is E[rank under K] / E[rank under arm 0] (exact expectation, no sampling).
  python3 -B -I predict_carryover.py --source space_c2.json --target space_c3.json     |   --self-test
"""
import argparse, itertools, json, math, sys
LAM, C2, CL = 0.5, 2.0, 16.0

def tags_of(space):
    """{candidate text: sorted tags} (the converter's rule: a candidate carries the tags of its chosen slot values)."""
    out = {}
    for t in space["templates"]:
        names = sorted(t.get("slots", {}))
        doms = [[(v, []) if isinstance(v, str) else (v["v"], ["tag:" + x for x in v.get("tags", [])]) for v in t["slots"][n]] for n in names]
        for combo in itertools.product(*doms):
            text, tg = t["text"], []
            for n, (v, g) in zip(names, combo):
                text = text.replace("{%s}" % n, v); tg += g
            out.setdefault(text, sorted(set(tg)))
    return out

def exp_rank(p, true):
    """exact E[rank of item `true`] under Gumbel-top-k sampling without replacement with probabilities p:
    rank = 1 + sum_j P(j before true); for a Plackett-Luce order P(j before i) = p_j/(p_i+p_j)."""
    pi = p[true]
    return 1.0 + sum(pj / (pi + pj) for j, pj in enumerate(p) if j != true)

def predict(source, target):
    src, tgt = tags_of(source), tags_of(target)
    n_src = len(src); ts = list(tgt); tag_sets = [set(v) for v in tgt.values()]
    base = {}
    for v in src.values():
        for g in v: base[g] = base.get(g, 0) + 1
    base = {g: c / n_src for g, c in base.items()}                 # base rate among the source candidates (all evaluated alike)
    res, mult = {}, {}
    for acc_text, acc_tags in src.items():
        mult[tuple(acc_tags)] = mult.get(tuple(acc_tags), 0) + 1
    for acc_text, acc_tags in src.items():
        a = set(acc_tags)
        w = {g: min(CL, max(1 / CL, (((1.0 if g in a else 0.0) + C2 * b) / (1 + C2)) / b)) for g, b in base.items()}
        res.setdefault(tuple(acc_tags), w)                          # one weight vector per distinct accepted tag set
    table, dist = {}, []
    for acc, w in res.items():
        wt = [math.prod(w.get(g, 1.0) for g in t) for t in tag_sets]
        s = sum(wt); p = [LAM * x / s + (1 - LAM) / len(wt) for x in wt]; p0 = [1.0 / len(wt)] * len(wt)
        ratios = [exp_rank(p, i) / exp_rank(p0, i) for i in range(len(wt))]
        table[acc] = (min(ratios), sum(ratios) / len(ratios), max(ratios))
        dist += [(r, mult[acc] / n_src / len(ratios)) for r in ratios]   # accepted candidate uniform over the source space, true uniform over the target
    return table, len(src), len(tgt), dist

def self_test():
    sp = lambda tags, n: {"templates": [{"id": "T", "text": "c{x}", "slots": {"x": [{"v": str(i), "tags": tags(i)} for i in range(n)]}}]}
    # a target whose tags are all absent from the source: K must equal arm 0 exactly
    t, _, _, _ = predict(sp(lambda i: ["kind=a"], 4), sp(lambda i: ["kind=z"], 5))
    assert all(abs(lo - 1) < 1e-12 and abs(hi - 1) < 1e-12 for lo, _, hi in t.values()), t
    # a source accepting kind=a (half the candidates) and a target where kind=a candidates are the true one: ratio below 1
    t, _, _, _ = predict(sp(lambda i: ["kind=a"] if i % 2 else ["kind=b"], 6), sp(lambda i: ["kind=a"] if i % 2 else ["kind=b"], 6))
    assert min(lo for lo, _, _ in t.values()) < 1 < max(hi for _, _, hi in t.values()), t
    print("predict_carryover self-test: ok")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--source"); ap.add_argument("--target"); ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test: self_test(); sys.exit(0)
    table, ns, nt, dist = predict(json.load(open(a.source)), json.load(open(a.target)))
    print("source candidates %d, target candidates %d; K/0 expected-rank ratio over every possible true target candidate" % (ns, nt))
    print("accepted cycle-2 candidate's tags -> min / mean / max")
    for acc, (lo, mean, hi) in sorted(table.items()):
        print("  %-60s %.3f / %.3f / %.3f" % (",".join(acc), lo, mean, hi))
    allr = [x for v in table.values() for x in v]
    print("overall min %.3f, max %.3f" % (min(allr), max(allr)))
    for lab, f in (("ratio <= 0.70", lambda r: r <= 0.70), ("ratio <= 0.90", lambda r: r <= 0.90), ("ratio within 0.98..1.02", lambda r: 0.98 <= r <= 1.02), ("ratio >= 1.05", lambda r: r >= 1.05)):
        print("P(%s) = %.3f   [accepted candidate uniform over the source space, true candidate uniform over the target]" % (lab, sum(w for r, w in dist if f(r))))
    print("mean ratio = %.3f" % sum(r * w for r, w in dist))
