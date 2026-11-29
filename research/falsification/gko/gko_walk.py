#!/usr/bin/env python3
"""G-KO v3 lazy seeded walk (PREREG_GKO_V3 sections 2 and 6). seed = sha256("GKO-v2" + A0 pipeline hash + salt). Sites are tested only when the walk reaches them; the
pass rules are those of PREREG_GKO_V2 plus the amendment checks (T_ext). Everything that decides the walk is in one WALK_CONFIG file whose sha256 is in the freeze list:
the ordered targets (kind, quota), the family cap, both visit caps, the ordered sites files with their sha256, the pipeline hash, the salt hash, the Python major.minor,
and the sha256 of gko_tools.py, gko_walk.py and the received tree. The script refuses to run when any of them differs from the config.
Cache rows are bound to sha256(gko_tools.py + gko_walk.py + tree sha); a row from any other code or tree is re-tested, failures included. An infrastructure fault
(killed process, timeout, baseline replay failure) stops the walk and is never cached. A truncated tail line of the cache is dropped on resume.
If a chosen site is later rejected by the scrub or an audit, the rejection is recorded and the walk continues in the same seeded order, with no replacement by judgement.
Output: counts and the chosen set (private); a short stratum is INCONCLUSIVE (supply), never padded."""
import argparse, hashlib, json, os, random, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gko_tools as G

HERE = os.path.dirname(os.path.abspath(__file__))
def sha_file(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def site_key(s): return '%s|%d|%d|%s|%s|%s|%d' % (s['file'], s['start'], s['end'], s['kind'], s['family'], s['repl'], s['line'])
def full_order(s): return (s['file'], s['start'], s['end'], s['kind'], s['family'], s['repl'], s['line'])
def effect(r):
    n = max(1, r['n_abstain'] + r['n_relabel'] + r['n_other']); sa, sr = r['n_abstain'] / n, r['n_relabel'] / n; m = max(sa, sr)
    return ('abstain' if sa >= sr else 'relabel') if m >= 0.8 else 'mixed'
def tree_sha(tree):
    r = subprocess.run(['git', '-C', tree, 'rev-parse', 'HEAD^{tree}'], capture_output=True, text=True); assert r.returncode == 0
    d = subprocess.run(['git', '-C', tree, 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
    assert not d, 'the received tree must be clean'
    return r.stdout.strip()

def check_config(cfg, a):
    me = {'gko_tools_sha256': sha_file(os.path.join(HERE, 'gko_tools.py')), 'gko_walk_sha256': sha_file(os.path.join(HERE, 'gko_walk.py')), 'tree_sha': tree_sha(a.tree),
          'python': '%d.%d' % sys.version_info[:2]}
    for k, v in me.items(): assert cfg[k] == v, 'WALK_CONFIG mismatch on %s' % k
    assert cfg['jobs'] == a.jobs, 'worker count differs from WALK_CONFIG'
    assert cfg['replay_timeout'] == G.HANG_REPLAY_TIMEOUT and cfg['analyze_timeout'] == G.ANALYZE_TIMEOUT, 'timeout constants differ from WALK_CONFIG'
    for p, h in cfg['sites']: assert sha_file(p) == h, 'sites file hash mismatch: %s' % p
    assert hashlib.sha256(bytes.fromhex(open(a.salt).read().strip())).hexdigest() == cfg['salt_sha256'], 'salt hash mismatch'      # the committed salt hash is sha256 of the 32 raw bytes
    return me

def walk(a):
    cfg = json.load(open(a.config)); cfg_sha = sha_file(a.config); check_config(cfg, a)
    sites = []
    for p, _ in cfg['sites']: sites += [json.loads(l) for l in open(p)]
    bind = hashlib.sha256((cfg['gko_tools_sha256'] + cfg['gko_walk_sha256'] + cfg['tree_sha']).encode()).hexdigest()
    cache = {}
    if os.path.exists(a.cache):
        good = []
        for l in open(a.cache):
            try: r = json.loads(l)
            except Exception: break                      # a truncated tail line is dropped
            good.append(l)
            if r.get('bind') == bind: cache[r['key']] = r
        open(a.cache, 'w').writelines(good)
    one, tree = G.detect_setup(a)
    seed_hex = hashlib.sha256(('GKO-v2' + cfg['pipeline'] + open(a.salt).read().strip()).encode()).hexdigest(); rng = random.Random(int(seed_hex, 16))
    targets = cfg['targets']; EXCL = ('datagram_wire.go',)
    pools = {}
    for kind, q in targets:
        pool = sorted([s for s in sites if s['kind'] == kind and not s['file'].endswith(EXCL)], key=full_order); rng.shuffle(pool); pools[kind] = pool
    def test(s):
        k = site_key(s)
        kh = hashlib.sha256(k.encode()).hexdigest()[:16]
        if k in rejected:
            vlog.append(kh + ':rejected'); return {'pass': False, 'checks': {'rejected_after_selection': True}, 'flip_hash': '', 'n_abstain': 0, 'n_relabel': 0, 'n_other': 0}
        if k in cache:
            r0 = cache[k]['row']; vlog.append(kh + (':hang' if r0.get('hang') else (':pass' if r0['pass'] else ':fail'))); return r0
        r = one(0, s)                                    # Infra propagates and stops the walk
        cache[k] = {'key': k, 'bind': bind, 'row': r}; vlog.append(kh + (':hang' if r.get('hang') else (':pass' if r['pass'] else ':fail')))      # the hang outcome of each site is in the visit log
        with open(a.cache, 'a') as f: f.write(json.dumps(cache[k], sort_keys=True) + '\n'); f.flush(); os.fsync(f.fileno())
        return r
    chosen, seen, fam, visited, vlog = [], set(), {}, set(), []
    rejected = set(cfg.get('rejected_sites', []))        # R4: sites rejected after selection in an earlier walk; the walk is re-run from scratch with them marked failing
    def try_add(s, r):
        kf = (s['kind'], s['family'])
        if r['flip_hash'] in seen or fam.get(kf, 0) >= cfg['fam_cap']: return False
        chosen.append((s, r)); seen.add(r['flip_hash']); fam[kf] = fam.get(kf, 0) + 1; return True
    kind_visits = {}
    for kind, q in targets:
        n = 0
        for s in pools[kind]:
            if n >= q or kind_visits.get(kind, 0) >= cfg['kind_visit_cap']: break
            kind_visits[kind] = kind_visits.get(kind, 0) + 1; visited.add(site_key(s)); r = test(s)
            if r['pass'] and try_add(s, r): n += 1
    def counts():
        c = {'abstain': 0, 'relabel': 0, 'mixed': 0}
        for s, r in chosen: c[effect(r)] += 1
        return c
    rest = [s for k, _ in targets for s in pools[k] if site_key(s) not in visited]; rng.shuffle(rest); p2 = 0
    for s in rest:
        c = counts()
        if (c['abstain'] >= 15 and c['relabel'] >= 15 and len(chosen) >= 30) or p2 >= cfg['phase2_visit_cap']: break
        p2 += 1; r = test(s)
        if r['pass']: try_add(s, r)
    c = counts()
    passes = {}
    for k_, r_ in [(s_['kind'], r_) for s_, r_ in chosen]: passes[k_] = passes.get(k_, 0) + 1
    exhausted = p2 < cfg['phase2_visit_cap'] and len(rest) <= p2
    short = {k: ('pool exhausted' if exhausted else 'visit cap') for k in ('abstain', 'relabel') if c[k] < 15}
    if len(chosen) < 30: short['total'] = 'pool exhausted' if exhausted else 'visit cap'
    status = {'walk_config_sha256': cfg_sha, 'total': len(chosen), 'strata': c, 'chosen_per_kind': passes, 'phase2_visits': p2, 'kind_visits': kind_visits,
              'INCONCLUSIVE_supply': short, 'pool_exhausted': exhausted, 'caps_final': True,
              'visit_log_sha256': hashlib.sha256('\n'.join(vlog).encode()).hexdigest()}
    json.dump({'seed_sha256': seed_hex, 'selected': [dict(s, effect=effect(r), flip_hash=r['flip_hash'], n_abstain=r['n_abstain'], n_relabel=r['n_relabel'], n_other=r['n_other']) for s, r in chosen], 'status': status}, open(a.out, 'w'), indent=1)
    return status

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for n in ('config', 'tree', 'cases', 'inputs', 'cov', 'd0answers', 'cache', 'salt', 'out'): ap.add_argument('--' + n)
    ap.add_argument('--jobs', type=int, default=4)
    print(json.dumps(walk(ap.parse_args()), indent=1))
