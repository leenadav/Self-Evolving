#!/usr/bin/env python3
"""Cross-split leakage audit for the transfer track. Python 3.9+, stdlib only.

Manifest: JSON lines, one record per sample:
 {"id","split":"train|heldout|dev|negative","family","implementation","session","source","license",
  "sha256" (of payload), "sketch": [bottom-k hashes of 4-byte shingles]}   # payload bytes never required
`sketch` lets the falsifier publish held-out sketches without the payloads.
Commands: sketch <hexfile> | audit <manifest.jsonl> | --self-test
Exit code 1 if any BLOCKING finding.  Captures are untrusted input: only hashes and hex are read, nothing is executed.
"""
import sys, json, hashlib, itertools, collections
K = 64
def sketch(b, k=K):
    hs = {int.from_bytes(hashlib.sha256(b[i:i+4]).digest()[:8], 'big') for i in range(max(1, len(b)-3))}
    return sorted(hs)[:k]
def jac(a, b, k=K):
    # bottom-k estimate: compare within the k smallest of the union
    u = sorted(set(a) | set(b))[:k]
    if not u: return 0.0
    sa, sb = set(a), set(b)
    return sum(1 for x in u if x in sa and x in sb) / len(u)
def audit(recs, near=0.8, prefix_n=8):
    F = []
    def f(sev, code, msg): F.append((sev, code, msg))
    for r in recs:
        for k in ('split','family','implementation','session','source','license','sha256','sketch'):
            if not r.get(k): f('BLOCK', 'MISSING_PROVENANCE', f"{r.get('id')}: {k}")
    held = [r for r in recs if r.get('split') == 'heldout']
    other = [r for r in recs if r.get('split') in ('train', 'dev', 'negative')]
    byhash = collections.defaultdict(list)
    for r in recs: byhash[r.get('sha256')].append(r)
    for h, rs in byhash.items():
        sp = {r['split'] for r in rs if 'split' in r}
        if len(sp) > 1: f('BLOCK', 'EXACT_DUPLICATE_ACROSS_SPLITS', f"{h[:12]} in {sorted(sp)}")
    for dim in ('family', 'implementation', 'session', 'source'):
        vals = collections.defaultdict(set)
        for r in recs: vals[r.get(dim)].add(r.get('split'))
        for v, sp in vals.items():
            if 'heldout' in sp and len(sp) > 1 and v:
                f('BLOCK', f'{dim.upper()}_SHARED_WITH_HELDOUT', f"{v!r} in {sorted(sp)}")
    for a, b in itertools.product(held, other):
        if a.get('sketch') and b.get('sketch'):
            j = jac(a['sketch'], b['sketch'])
            if j >= near: f('BLOCK', 'NEAR_DUPLICATE', f"{a['id']} ~ {b['id']} jaccard~{j:.2f}")
    return F
def selftest():
    mk = lambda i, sp, fam, imp, ses, src, pay: {'id': i, 'split': sp, 'family': fam, 'implementation': imp, 'session': ses,
        'source': src, 'license': 'MIT', 'sha256': hashlib.sha256(pay).hexdigest(), 'sketch': sketch(pay)}
    base = bytes(range(60))
    ok = [mk('t1','train','a','x','s1','loop',base), mk('h1','heldout','b','y','s9','loop2',bytes(range(100,170)))]
    assert not audit(ok), audit(ok)
    dup = ok + [mk('t2','train','a','x','s1','loop',bytes(range(100,170)))]
    c = {x[1] for x in audit(dup)}; assert 'EXACT_DUPLICATE_ACROSS_SPLITS' in c, c
    near = ok + [mk('t3','train','c','z','s2','loop',bytes(range(100,169))+b'Z')]
    assert 'NEAR_DUPLICATE' in {x[1] for x in audit(near)}
    shared = ok + [mk('t4','train','b','q','s3','loop3',bytes(range(200,255)))]
    assert 'FAMILY_SHARED_WITH_HELDOUT' in {x[1] for x in audit(shared)}
    miss = [dict(ok[0], license='')]
    assert 'MISSING_PROVENANCE' in {x[1] for x in audit(miss)}
    print('self-test ok')
def main(a):
    if a[:1] == ['--self-test']: return selftest()
    if a[:1] == ['sketch']:
        b = bytes.fromhex(open(a[1]).read().strip()); print(json.dumps({'sha256': hashlib.sha256(b).hexdigest(), 'sketch': sketch(b)})); return
    if a[:1] == ['audit']:
        recs = [json.loads(l) for l in open(a[1]) if l.strip()]
        F = audit(recs)
        for s, c, m in F: print(s, c, m)
        print(f"audit: {len(recs)} records, {len(F)} findings"); sys.exit(1 if F else 0)
    print(__doc__)
if __name__ == '__main__': main(sys.argv[1:])
