#!/usr/bin/env python3
"""G-KO v3 lazy seeded walk (PREREG_GKO_V3 clause). seed = sha256("GKO-v2" + A0 pipeline hash + salt). Sites are tested only when the walk reaches them;
the pass rules are those of PREREG_GKO_V2 plus the amendment checks (T_ext). Results are cached by site key so a run is resumable.
Phase 1: per kind, walk that kind's seeded order until its quota of passing, family-capped, distinct-cluster sites or its visit cap.
Phase 2: one seeded order over all unvisited sites of all kinds, until abstain>=15, relabel>=15 and total>=30, or the total visit cap is reached or the pool is exhausted.
Output: counts and the chosen set (private); a short stratum is INCONCLUSIVE (supply), never padded."""
import argparse, hashlib, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gko_tools as G

def key(s): return '%s|%d|%d|%s|%s' % (s['file'], s['start'], s['end'], s['kind'], s['repl'])
def effect(r):
    n = max(1, r['n_abstain'] + r['n_relabel'] + r['n_other']); sa, sr = r['n_abstain'] / n, r['n_relabel'] / n; m = max(sa, sr)
    return ('abstain' if sa >= sr else 'relabel') if m >= 0.8 else 'mixed'

def walk(a):
    sites = []
    for p in a.sites: sites += [json.loads(l) for l in open(p)]
    cache = {}
    if os.path.exists(a.cache):
        for l in open(a.cache):
            r = json.loads(l); cache[r['key']] = r
    one, tree = G.detect_setup(a)
    seed_hex = hashlib.sha256(('GKO-v2' + a.pipeline + open(a.salt).read().strip()).encode()).hexdigest(); rng = random.Random(int(seed_hex, 16))
    targets = json.loads(a.targets); EXCL = ('datagram_wire.go',)
    pools = {}
    for kind in targets:
        pool = sorted([s for s in sites if s['kind'] == kind and not s['file'].endswith(EXCL)], key=lambda s: (s['file'], s['start'])); rng.shuffle(pool); pools[kind] = pool
    visits = {'n': 0}
    def test(s):
        k = key(s)
        if k in cache and (not cache[k]['row']['pass'] or 'ext' in cache[k]['row']): return cache[k]['row']
        r = one(0, s); cache[k] = {'key': k, 'row': r}; visits['n'] += 1
        with open(a.cache, 'a') as f: f.write(json.dumps(cache[k], sort_keys=True) + '\n')
        return r
    chosen, seen, fam, visited = [], set(), {}, set()
    def try_add(s, r):
        kf = (s['kind'], s['family'])
        if r['flip_hash'] in seen or fam.get(kf, 0) >= a.fam_cap: return False
        chosen.append((s, r)); seen.add(r['flip_hash']); fam[kf] = fam.get(kf, 0) + 1; return True
    kind_visits = {}
    for kind, q in targets.items():
        n = 0
        for s in pools[kind]:
            if n >= q or kind_visits.get(kind, 0) >= a.kind_visit_cap: break
            kind_visits[kind] = kind_visits.get(kind, 0) + 1; visited.add(key(s)); r = test(s)
            if r['pass'] and try_add(s, r): n += 1
    def counts():
        c = {'abstain': 0, 'relabel': 0, 'mixed': 0}
        for s, r in chosen: c[effect(r)] += 1
        return c
    rest = [s for k in targets for s in pools[k] if key(s) not in visited]; rng.shuffle(rest); p2 = 0
    for s in rest:
        c = counts()
        if (c['abstain'] >= 15 and c['relabel'] >= 15 and len(chosen) >= 30) or p2 >= a.phase2_visit_cap: break
        p2 += 1; r = test(s)
        if r['pass']: try_add(s, r)
    c = counts()
    status = {'total': len(chosen), 'strata': c, 'phase2_visits': p2, 'kind_visits': kind_visits,
              'INCONCLUSIVE_supply': [k for k in ('abstain', 'relabel') if c[k] < 15] + (['total'] if len(chosen) < 30 else []),
              'pool_exhausted': p2 < a.phase2_visit_cap and len(rest) <= p2}
    json.dump({'seed_sha256': seed_hex, 'selected': [dict(s, effect=effect(r), flip_hash=r['flip_hash'], n_abstain=r['n_abstain'], n_relabel=r['n_relabel'], n_other=r['n_other']) for s, r in chosen], 'status': status}, open(a.out, 'w'), indent=1)
    return status

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for n in ('sites', ): ap.add_argument('--' + n, nargs='+')
    for n in ('tree', 'cases', 'inputs', 'cov', 'd0answers', 'cache', 'pipeline', 'salt', 'targets', 'out'): ap.add_argument('--' + n)
    ap.add_argument('--fam-cap', dest='fam_cap', type=int, default=6); ap.add_argument('--kind-visit-cap', dest='kind_visit_cap', type=int, default=30)
    ap.add_argument('--phase2-visit-cap', dest='phase2_visit_cap', type=int, default=150); ap.add_argument('--jobs', type=int, default=4)
    print(json.dumps(walk(ap.parse_args()), indent=1))
