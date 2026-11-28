"""Merge manifest_*.jsonl into manifest.jsonl (latest row set per (cluster, impl) wins) and print the quality and length-bin summary."""
import json, glob, collections
rows = []
for f in sorted(glob.glob("manifest_[a-z].jsonl")):
    rows += [json.loads(l) for l in open(f)]
# keep the last batch of rows per (cluster, impl): a rerun replaces earlier rows
last = {}
for i, r in enumerate(rows): last[(r["cluster"], r["impl"])] = i
keep = [r for i, r in enumerate(rows) if True]
byk = collections.defaultdict(list)
for r in rows: byk[(r["cluster"], r["impl"])].append(r)
final = []
for k, rs in byk.items():
    # a rerun repeats operation names: keep the rows of the newest t_capture per operation
    d = {}
    for r in rs: d.setdefault(r["operation"], []).append(r)
    for op, v in d.items():
        newest = max(x["t_capture"] for x in v)
        final += [x for x in v if x["t_capture"][:16] == newest[:16] or x["t_capture"] == newest]
final.sort(key=lambda r: (r["cluster"], r["impl"], r["operation"], r["conn"]))
with open("manifest.jsonl", "w") as f:
    for r in final: f.write(json.dumps(r) + "\n")
def answered(r): return r["first_c2s"] > 0 and r["first_s2c"] > 0
print("rows", len(final), "clusters", len({r["cluster"] for r in final}))
bins = lambda x: ">=256" if x >= 256 else ">=128" if x >= 128 else ">=64" if x >= 64 else "<64"
print(f"{'cluster':22} {'impls':>5} {'ops':>4} {'sess':>5} {'both-dir':>8} {'turns>=2':>8} {'maxc2s':>7}")
cl = collections.defaultdict(list)
for r in final: cl[r["cluster"]].append(r)
for c, rs in sorted(cl.items()):
    print(f"{c:22} {len({r['impl'] for r in rs}):5} {len({(r['impl'],r['operation']) for r in rs}):4} {len(rs):5} {sum(map(answered, rs)):8} {sum(r['turns']>=2 for r in rs):8} {max(r['first_c2s'] for r in rs):7}")
# stratum cluster counts by the cluster's maximum first-message length (a cluster counts in a bin if any answered session reaches it)
for tr in ("tcp", "udp"):
    for side in ("first_c2s", "first_s2c"):
        cs = collections.defaultdict(int)
        for c, rs in cl.items():
            m = max((r[side] for r in rs if r["transport"] == tr and answered(r)), default=None)
            if m is not None: cs[c] = m
        print(tr, side, "clusters", len(cs), {b: sum(1 for m in cs.values() if m >= t) for b, t in (("64", 64), ("128", 128), ("256", 256))})
