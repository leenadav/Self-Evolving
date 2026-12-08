import json, collections, pathlib
R = pathlib.Path(__file__).resolve().parents[2] / "results"
fams = collections.Counter(); fx = collections.defaultdict(set); bad = 0; n = 0; offs = collections.Counter(); st = collections.Counter()
def bits(bm): return {v for v in range(256) if (int(bm[v // 64]) >> (v % 64)) & 1}
for l in open(R / 'e1_probe.jsonl'):
    r = json.loads(l); s, p = r['base'].split('|')[:2]; st[s] += 1
    if s != 'identified': continue
    acc = set()
    for k, bm in r['outcomes'].items():
        a, b, _ = k.split('|', 2)
        if a == 'identified' and b == p: acc |= bits(bm)
    n += 1
    if r['orig'] not in acc: bad += 1
    fx[r['family']].add(r['id'])
    if r['off'] >= r['len']: offs['beyond'] += 1
print(st, n, bad, offs, len(fx)); print(sorted((f, len(v)) for f, v in fx.items()))
