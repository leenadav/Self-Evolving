"""Summarise sweep JSONL files: per variant the best single setting under FP budgets and the hindsight per-family bound."""
import sys, json, collections
rows = [json.loads(x) for f in sys.argv[1:] for x in open(f)]
def knap(opts, fb=5, fo=1):
    best = {(0, 0): 0}
    for o in opts:
        nxt = dict(best)
        for (b, c), tp in best.items():
            for t, x, y in o:
                k = (b + x, c + y)
                if k[0] <= fb and k[1] <= fo and nxt.get(k, -1) < tp + t:
                    nxt[k] = tp + t
        best = nxt
    return max(best.values())
groups = collections.defaultdict(list)
for r in rows:
    groups[(r["pk"], json.dumps(r.get("var", r.get("cfg", [None])[:6])))].append(r)
for g, rs in sorted(groups.items()):
    def best(fb, fo):
        ok = [r for r in rs if r["fpb"] <= fb and r["fpo"] <= fo]
        return max((r["tp"] for r in ok), default=0)
    fams = sorted(rs[0]["fam"])
    hb = knap([[tuple(r["fam"][f][:3]) for r in rs] for f in fams])
    solved = max(sum(1 for f in fams if r["fam"][f][0] >= 0.9 * r["fam"][f][3] and r["fam"][f][1] == 0 and r["fam"][f][2] == 0) for r in rs)
    print("%-10s %-28s n=%3d  bestTP@(5,1) %3d  @(10,1) %3d  @(25,3) %3d  hindsight-per-family %3d  max solved fams %d" % (g[0], g[1], len(rs), best(5, 1), best(10, 1), best(25, 3), hb, solved))
