"""EDv0 accounting for opus2's B2 and B1 rows (results.json): charged = candidate dev checks + queries + gate submits."""
import json
from collections import Counter, defaultdict
d = json.load(open('results.json'))
out = {}
for meth in ('B2', 'B1'):
    rows = d['rows'][meth + '_construction'] + d['rows'][meth + '_later']
    ch = [r['cands'] + r['queries'] + r['submits'] for r in rows]
    solved = [r for r, c in zip(rows, ch) if r['verdict'] in ('exact', 'behavioural') and c <= 64]
    v = Counter(r['verdict'] for r in rows)
    per = defaultdict(Counter)
    for r, c in zip(rows, ch):
        per[r['cls']][r['verdict'] + ('' if c <= 64 else '>64')] += 1
    out[meth] = dict(n=len(rows), verdicts=dict(v), solved_within_64=len(solved), mean_charged=round(sum(ch) / len(ch), 1),
                     max_charged=max(ch), min_charged=min(ch), n_le64=sum(c <= 64 for c in ch), per_class={k: dict(x) for k, x in per.items()})
    print(meth, {k: v for k, v in out[meth].items() if k != 'per_class'})
    for k in sorted(per): print('  ', k, dict(per[k]))
json.dump(out, open('results_edv0_baselines.json', 'w'), indent=1)
