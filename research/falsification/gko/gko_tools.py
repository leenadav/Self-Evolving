#!/usr/bin/env python3
"""G-KO tools (protocol falsifier, key holder). Python 3.9, stdlib only. No key is written to a committed location.
  detect   --sites SITES.jsonl --tree D0_TREE(go parent dir) --cases PUBLIC_CASES.json --out PRIVATE.jsonl   run the trace detector on every site
  draw     --detected A.jsonl [B.jsonl] --pipeline-sha256 HEX --salt-hex HEX --out PRIVATE_KEY.json                           seeded draw (needs the frozen M1 pipeline hash)
  counts   --detected PRIVATE.jsonl                                                                         counts only (safe to report)
Trace detector tests (PREREG_GKO_V1 T1..T6) as implemented here:
  T0 build: the edited tree builds. T3 vet clean. T1 observable: at least one public case flips from identified under D0 to another answer.
  T2 leftover: after the scrub, no removed token (a string literal or identifier of 3+ chars in the removed text) remains in a comment of the same package.
  T4 minimal diff: the edit touches exactly the site's byte range. T5 restore resistance: no removed string literal occurs elsewhere in the same package's non-test source.
  T6 distinct clusters: no two selected knockouts flip the same set of cases.
Scrub: comment lines of the same package that contain a removed token are deleted; a test is deletable only if a whole top-level Test function fails (see 'tests'); a site whose
failing tests are not whole top-level functions is rejected as scrub-infeasible, not repaired.
"""
import argparse, hashlib, json, os, random, re, shutil, subprocess, sys

GOBIN = os.environ.get('GOBIN_DIR', '/root/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin')
class Infra(Exception):
    """an infrastructure fault (killed process, timeout, missing baseline): the walk stops; it is never cached as a site failure."""

class InfraTimeout(Infra):
    """a timeout. It is a site result (a hang) only when the D0 control run on the same input finishes in time; otherwise it stays an infrastructure fault."""

def env():
    """rev 6 build recipe (env -i): only PATH, HOME, GOCACHE and GOPATH survive from the caller; CGO off, offline, vendored, no VCS stamping."""
    home = '/tmp/gko_home'; os.makedirs(home, exist_ok=True)
    return {'PATH': GOBIN + ':/usr/local/bin:/usr/bin:/bin', 'HOME': home, 'GOCACHE': home + '/cache', 'GOPATH': home + '/gopath', 'GOENV': 'off', 'GOWORK': 'off',
            'CGO_ENABLED': '0', 'GOFLAGS': '-mod=vendor -buildvcs=false -trimpath', 'GOPROXY': 'off', 'GOTOOLCHAIN': 'local', 'GOROOT': os.path.dirname(GOBIN)}
def run(cmd, cwd, timeout=900):
    p = subprocess.run(cmd, cwd=cwd, env=env(), capture_output=True, text=True, timeout=timeout)
    if p.returncode < 0 or 'signal: killed' in p.stderr or 'out of memory' in p.stderr.lower():      # stderr and the exit only: test logs on stdout (-json) may say anything
        raise Infra('%s killed or out of memory' % cmd[1])      # R1: never cached as a site failure
    return p
def cls(r):
    o = r.get('observation') or r.get('final') or {}
    return (o.get('status'), o.get('application_protocol'), o.get('reason'))
def tokens(orig):
    t = set(re.findall(r'"([^"\n]{3,})"', orig)) | set(re.findall(r'\b[A-Za-z_][A-Za-z0-9_]{2,}\b', orig))
    return {x for x in t if x not in ('var', 'func', 'nil', 'return', 'case', 'len', 'int', 'uint16', 'uint32', 'byte')}

def apply_edit(path, s):
    b = open(path, 'rb').read(); nb = b[:s['start']] + s['repl'].encode() + b[s['end']:]
    open(path, 'wb').write(nb); return b

def detect(sites, tree, cases, out):
    gotree = os.path.join(tree, 'go'); d0bin = '/tmp/gko_d0'
    r = run(['go', 'build', '-o', d0bin, './cmd/protodetect'], gotree); assert r.returncode == 0, r.stderr[:300]
    tmp = '/tmp/gko_work'; os.makedirs(tmp, exist_ok=True)
    shutil.copy(os.path.join(os.path.dirname(cases), 'content.json'), os.path.join(tmp, 'content.json'))
    def replay(binary, name):
        o = os.path.join(tmp, name + '.json')
        p = subprocess.run([binary, 'replay', '--cases', cases, '--out', o], capture_output=True, text=True, timeout=900)
        if p.returncode != 0: return None          # a knocked-out engine that crashes on a public case is rejected (T0)
        return json.load(open(o))['results']
    base = replay(d0bin, 'base')
    res = []
    for k, s in enumerate(sites):
        f = os.path.join(tree, s['file']); pkg = os.path.dirname(f)
        row = {'i': k, 'file': s['file'], 'kind': s['kind'], 'family': s['family'], 'checks': {}}
        orig_bytes = apply_edit(f, s)
        try:
            toks = tokens(s['orig']); rel = os.path.relpath(pkg, gotree)
            b = run(['go', 'build', '-o', '/tmp/gko_ko', './cmd/protodetect'], gotree)
            row['checks']['T0_build'] = b.returncode == 0
            if b.returncode == 0:
                v = run(['go', 'vet', './' + rel], gotree); row['checks']['T3_vet'] = v.returncode == 0
                ko = replay('/tmp/gko_ko', 'ko')
                row['checks']['T0_replay_ok'] = ko is not None
                if ko is None: ko = {}
                flips = sorted(c for c in base if cls(base[c])[0] == 'identified' and cls(ko.get(c, {})) != cls(base[c]))
                row['flips'] = len(flips); row['flip_hash'] = hashlib.sha256('\n'.join(flips).encode()).hexdigest()[:16]
                known = {'identified', 'unknown', 'malformed', 'unsupported', 'ambiguous', 'outside_profile', 'budget', 'budget_exhausted'}      # frozen outcome table (M1 prereg rev 3, section 4)
                def klass(r):
                    st, app, _ = cls(r)
                    return ('id', app) if st == 'identified' and app else ('abst', None)
                na = nr = no = 0; unmapped = 0
                for c in flips:
                    d, k = klass(base[c]), klass(ko.get(c, {}))
                    if cls(ko.get(c, {}))[0] not in known: unmapped += 1
                    if k[0] == 'abst': na += 1
                    elif k[1] != d[1]: nr += 1
                    else: no += 1
                row['n_abstain'], row['n_relabel'], row['n_other'], row['n_unmapped'] = na, nr, no, unmapped
                samples = {c.split('/')[1] if c.count('/') >= 2 else c for c in flips}
                row['flip_ids'] = flips; row['flip_samples'] = len(samples)
                row['checks']['T1_observable'] = len(flips) >= 3 and len(samples) >= 2          # PREREG v2 T1 (the interface input set is the public replay cases until the harness fixes its list)
                row['checks']['T7_cluster_cap'] = len(flips) <= 0.10 * len(base)               # contract falsifier #136: a key cluster holds at most 10% of the interface inputs
                t = run(['go', 'test', '-count=1', './' + rel], gotree)
                fails = re.findall(r'^--- FAIL: (Test\w+) ', t.stdout, re.M); subf = re.findall(r'^\s+--- FAIL: ', t.stdout, re.M)
                row['test_failing_top'] = len(set(fails)); row['test_failing_sub'] = len(subf)
                row['checks']['T_scrub_feasible'] = (t.returncode == 0) or (len(subf) == 0 and 'FAIL' in t.stdout and len(fails) > 0 and 'panic' not in t.stdout)
            # T2/T5 on the package sources (non-test)
            comm = leftover_str = False
            for fn in os.listdir(pkg):
                if not fn.endswith('.go') or fn.endswith('_test.go'): continue
                txt = open(os.path.join(pkg, fn), encoding='utf-8', errors='replace').read()
                for line in txt.splitlines():
                    if '//' in line and any(tk in line.split('//', 1)[1] for tk in toks if len(tk) >= 4): comm = True
                for lit in re.findall(r'"([^"\n]{3,})"', s['orig']):
                    if txt.count('"%s"' % lit) > 0: leftover_str = True
            row['checks']['T2_no_comment_leftover'] = not comm      # scrub would remove them; kept as a count of sites that need it
            row['comment_scrub_needed'] = comm
            row['checks']['T5_no_literal_sibling'] = not leftover_str
            core = all(row['checks'].get(c) for c in ('T0_build', 'T0_replay_ok', 'T3_vet', 'T1_observable', 'T7_cluster_cap', 'T_scrub_feasible'))
            if core:
                row['ext'] = ext_checks(tree, s, rel, gotree); row['checks']['T_ext'] = row['ext']['ok']
        finally:
            open(f, 'wb').write(orig_bytes)
        row['pass'] = all(row['checks'].get(c) for c in ('T0_build', 'T0_replay_ok', 'T3_vet', 'T1_observable', 'T7_cluster_cap', 'T_scrub_feasible')) and row['checks'].get('T_ext', True)
        res.append(row)
    with open(out, 'w') as f:
        for r in res: f.write(json.dumps(r, sort_keys=True) + '\n')

def counts(path):
    rows = [json.loads(l) for l in open(path)]; c = {'sites': len(rows)}
    for chk in ('T0_build', 'T0_replay_ok', 'T3_vet', 'T1_observable', 'T7_cluster_cap', 'T_scrub_feasible', 'T2_no_comment_leftover', 'T5_no_literal_sibling'):
        c[chk] = sum(1 for r in rows if r['checks'].get(chk))
    c['pass_core'] = sum(1 for r in rows if r['pass'])
    by = {}
    for r in rows:
        if r['pass']: by[r['kind']] = by.get(r['kind'], 0) + 1
    c['pass_core_by_kind'] = by
    c['distinct_flip_sets_among_pass'] = len({r['flip_hash'] for r in rows if r['pass']})
    return c

def draw(paths, pipeline, salt_hex, out, targets=(('accept-arm', 8), ('range-relax', 10), ('enum-add', 12), ('k4-arm', 5), ('k5-swap', 8)), fam_cap=6, total=30, stratum_min=15):
    """PREREG v2.1 (M1 prereg rev 3 stopping rule). seed = sha256("GKO-v2" + pipeline + salt_hex).
    Phase 1: kind quotas in seeded order. Phase 2: the walk continues in one seeded order over the remaining passing sites, keeping the per-(kind,family)
    cap and distinct flip sets, never skipping a passing site to choose its stratum, until abstain>=15 and relabel>=15 and total>=30, or the pool is exhausted."""
    EXCL = ('datagram_wire.go',)
    seed_hex = hashlib.sha256(('GKO-v2' + pipeline + salt_hex).encode()).hexdigest(); rng = random.Random(int(seed_hex, 16))
    rows = []
    for p in paths: rows += [json.loads(l) for l in open(p)]
    def effect(r):
        n = max(1, r['n_abstain'] + r['n_relabel'] + r['n_other']); sa, sr = r['n_abstain'] / n, r['n_relabel'] / n; m = max(sa, sr)
        return ('abstain' if sa >= sr else 'relabel') if m >= 0.8 else 'mixed', round(m, 4)
    pools = {}
    for kind, _ in targets:
        pool = sorted([r for r in rows if r['pass'] and r['kind'] == kind and not r['file'].endswith(EXCL)], key=lambda r: (r['file'], r['i'])); rng.shuffle(pool); pools[kind] = pool
    chosen, seen, fam = [], set(), {}
    def try_add(r):
        key = (r['kind'], r['family'])
        if r['flip_hash'] in seen or fam.get(key, 0) >= fam_cap: return False
        chosen.append(r); seen.add(r['flip_hash']); fam[key] = fam.get(key, 0) + 1; return True
    for kind, q in targets:
        n = 0
        for r in pools[kind]:
            if n >= q: break
            if try_add(r): n += 1
    rest = [r for kind, _ in targets for r in pools[kind] if r not in chosen]; rng.shuffle(rest)
    def counts():
        c = {'abstain': 0, 'relabel': 0, 'mixed': 0}
        for r in chosen: c[effect(r)[0]] += 1
        return c
    for r in rest:
        c = counts()
        if c['abstain'] >= stratum_min and c['relabel'] >= stratum_min and len(chosen) >= total: break
        try_add(r)
    c = counts()
    meta = [dict(r, effect=effect(r)[0], majority_share=effect(r)[1]) for r in chosen]
    status = {'total': len(chosen), 'strata': c, 'INCONCLUSIVE_supply': [k for k in ('abstain', 'relabel') if c[k] < stratum_min] + (['total'] if len(chosen) < total else [])}
    json.dump({'seed_sha256': seed_hex, 'selected': meta, 'status': status, 'pool_sizes': {k: len(v) for k, v in pools.items()}}, open(out, 'w'), indent=1)
    return status

# ---------------------------------------------------------------- detect2: the M1 interface input set (PREREG v2.1)
import concurrent.futures, tempfile
LAB = '/mnt/project-files/e1_corpus/traffic_lab'
def _local(binary, dst):
    shutil.copy(binary, dst); os.chmod(dst, 0o755); return dst
HANG_REPLAY_TIMEOUT = 60      # frozen in WALK_CONFIG: the baseline D0 replay takes 0.9 s
ANALYZE_TIMEOUT = 120         # frozen in WALK_CONFIG; the knocked-out engine and its D0 control use the same value on the same capture
class SiteHang(Exception):
    """the knocked-out engine hangs where the unmodified engine finishes: the whole site fails with reason hang; it can never create a pass."""
def pcap_answer_ctl(kb, base_bin, path):
    """the knocked-out engine's analyze answer. A timeout with a healthy D0 control on the same capture fails the whole site (SiteHang); a control that also times out stays an infrastructure fault."""
    try: return pcap_answer(kb, path)
    except InfraTimeout:
        pcap_answer(base_bin, path)              # a control that also times out raises InfraTimeout (an Infra): the walk stops
        raise SiteHang('analyze hang')
def replay_ko(base_bin, ko_bin, cases, tmp, timeout=None):
    """replay of the knocked-out engine with the hang rule: returns (results, hang). A timeout with a D0 control that finishes in time is a hang (None, True); a control that also fails is Infra."""
    timeout = timeout or HANG_REPLAY_TIMEOUT; o = os.path.join(tmp, 'ko.json')
    try:
        p = subprocess.run([ko_bin, 'replay', '--cases', cases, '--out', o], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            c = subprocess.run([base_bin, 'replay', '--cases', cases, '--out', os.path.join(tmp, 'ctl.json')], capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise Infra('replay timeout (control also timed out)')
        if c.returncode != 0: raise Infra('control replay exit %d' % c.returncode)
        return None, True
    if p.returncode < 0: raise Infra('replay killed by signal %d' % -p.returncode)
    if p.returncode != 0:
        if not (b'panic:' in p.stderr or b'fatal error' in p.stderr or b'FAIL' in p.stderr or b'error' in p.stderr.lower()): raise Infra('replay exit %d' % p.returncode)
        return None, False
    return json.load(open(o))['results'], False
def fail_hang(row):
    """a hang fails the whole site: every check that could admit it is false."""
    row['hang'] = True; row['flips'] = 0; row['flip_ids'] = []; row['n_abstain'] = row['n_relabel'] = row['n_other'] = 0; row['flip_samples'] = 0; row['flip_hash'] = ''
    row['checks'].update(T1_observable=False, T7_cluster_cap=False, T_scrub_feasible=False, T0_hang_free=False); row['pass'] = False
    return row
def pcap_answer(binary, path, extra_env=None):
    e = dict(os.environ); e.update(extra_env or {})
    try:
        p = subprocess.run([binary, 'analyze', os.path.join(LAB, path), '--sessions', '--json', '--events-only'], stdin=subprocess.DEVNULL, capture_output=True, env=e, timeout=ANALYZE_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise InfraTimeout('analyze timeout')
    if p.returncode < 0: raise Infra('analyze killed by signal %d' % -p.returncode)
    return p.returncode, p.stdout.decode('utf-8', 'replace')
def frames(ans):
    out = []
    for ln in ans.splitlines():
        try: d = json.loads(ln)
        except Exception: continue
        c = d.get('classification') or {}
        out.append((c.get('status'), c.get('application_protocol') or ''))
    return out
def pcap_effect(a0, a1):
    """per-capture class change over frames (frozen outcome table of the M1 prereg rev 3, section 4)."""
    f0, f1 = frames(a0), frames(a1); na = nr = 0
    for i, (s0, p0) in enumerate(f0):
        if s0 != 'identified' or not p0: continue
        s1, p1 = f1[i] if i < len(f1) else (None, '')
        if s1 != 'identified' or not p1: na += 1
        elif p1 != p0: nr += 1
    return na, nr
def covmap(args):
    """coverage of each capture: input_id -> {file: [(startline, endline)]} for the files under go/internal and go/detector."""
    cov = '/tmp/gko_cov'; gotree = os.path.join(args.tree, 'go')
    r = run(['go', 'build', '-cover', '-coverpkg=./...', '-o', cov, './cmd/protodetect'], gotree); assert r.returncode == 0, r.stderr[:300]
    rows = [json.loads(l) for l in open(args.inputs)]; pc = [r for r in rows if r['kind'] == 'pcap']
    def one(r):
        d = tempfile.mkdtemp(prefix='cov_'); pf = d + '/prof.txt'
        pcap_answer(cov, r['path'], {'GOCOVERDIR': d})
        t = subprocess.run(['go', 'tool', 'covdata', 'textfmt', '-i=' + d, '-o=' + pf], env=env(), capture_output=True)
        res = {}
        if t.returncode == 0:
            for ln in open(pf):
                m = re.match(r'(.+):(\d+)\.\d+,(\d+)\.\d+ \d+ (\d+)$', ln.strip())
                if m and int(m.group(4)) > 0:
                    f = m.group(1); f = f[f.index('/go/') + 1:] if '/go/' in f else f
                    res.setdefault(f, []).append((int(m.group(2)), int(m.group(3))))
        shutil.rmtree(d, ignore_errors=True); return r['input_id'], res
    out = {}
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as ex:
        for k, v in ex.map(one, pc): out[k] = v
    json.dump(out, open(args.out, 'w'))
def d0answers(args):
    rows = [json.loads(l) for l in open(args.inputs)]; pc = [r for r in rows if r['kind'] == 'pcap']
    b = _local(args.binary, '/tmp/gko_d0b'); out = {}
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as ex:
        for r, a in zip(pc, ex.map(lambda r: pcap_answer(b, r['path']), pc)): out[r['input_id']] = a[1]
    json.dump(out, open(args.out, 'w'))
def site_lines(tree, s):
    b = open(os.path.join(tree, s['file']), 'rb').read()
    return b[:s['start']].count(b'\n') + 1, b[:s['end']].count(b'\n') + 1
def ref_lines(tree, s):
    """lines whose coverage decides whether a capture can reach the site: the edit lines, plus, for a package-level table, every line naming the table."""
    l1, l2 = site_lines(tree, s); res = {s['file']: [(l1, l2)]}
    if s['func'].startswith('var ') or s['kind'] == 'k5-swap':
        name = s['func'].replace('var ', ''); pkg = os.path.dirname(os.path.join(tree, s['file']))
        for fn in os.listdir(pkg):
            if fn.endswith('.go') and not fn.endswith('_test.go'):
                for i, ln in enumerate(open(os.path.join(pkg, fn), encoding='utf-8', errors='replace'), 1):
                    if re.search(r'\b%s\b' % re.escape(name), ln): res.setdefault(os.path.relpath(os.path.join(pkg, fn), tree), []).append((i, i))
    return res
def hit(covered, refs):
    for f, ivs in refs.items():
        for (a, b) in covered.get(f, ()):
            if any(a <= l2 and b >= l1 for (l1, l2) in ivs): return True
    return False
DOC_FILES = ('PROTOCOLS.md', 'ARCHITECTURE.md', 'README.md', 'APPID.md', 'FINGERPRINTS.md', 'OUTPUT.md', 'POLICY.md', 'SIGNATURES.md', 'START-HERE.md')
CATALOG_FILES = ('go/internal/serve/catalog.json', 'go/internal/content/pack.json', 'go/internal/content/history.json')
def _top_func_ranges(txt):
    """top-level func ranges of a gofmt'd Go file: name -> (start, end) offsets, a func ending at the first line that is exactly '}' after its header."""
    out = {}
    for m in re.finditer(r'^func (Test\w+)\(', txt, re.M):
        e = txt.find('\n}\n', m.start())
        if e >= 0: out[m.group(1)] = (m.start(), e + 3)
    return out
GO_NUM = r'(?<![\w.])(0[xX][0-9a-fA-F_]+|0[oO][0-7_]+|0[bB][01_]+|\d[\d_]*)(?![\w.])'
def go_int(x):
    """Go integer literal forms (decimal, 0x, 0o, 0b, a leading-0 octal, underscores) -> int, or None when the text does not parse (no hit)."""
    t = x.replace('_', '')
    try:
        if re.fullmatch(r'0[0-7]+', t): return int(t, 8)
        return int(t, 0)
    except ValueError:
        return None

def parse_test_json(stdout):
    """`go test -json` output -> (failing top-level tests per package, whether any subtest failed). A failing subtest makes the site scrub-infeasible (PREREG_GKO_V2)."""
    bad, sub = {}, False
    for ln in stdout.splitlines():
        try: ev = json.loads(ln)
        except Exception: continue
        if ev.get('Action') == 'fail' and ev.get('Test') and '/' in ev['Test']: sub = True
        elif ev.get('Action') == 'fail' and ev.get('Test'): bad.setdefault(ev['Package'], set()).add(ev['Test'])
        elif ev.get('Action') == 'fail' and not ev.get('Test'): bad.setdefault(ev['Package'], set())
    return bad, sub
def pkg_dir(modpath, gotree, pk):
    """exact directory of an import path: module path + "/" + module-relative directory; None outside the module."""
    if pk == modpath: return gotree
    if not pk.startswith(modpath + '/'): return None
    return os.path.join(gotree, pk[len(modpath) + 1:])

def ext_checks(tree, s, rel, gotree):
    """A2 amendment checks (PREREG_GKO_V2 'Declarations and docs per knockout', 'Build recipe and absence check'): counts only.
    ok = no catalog/content-pack hole, no gap in a numbered list, and the package tests pass after the whole-function test scrub."""
    res = {'doc_files_naming_token': 0, 'catalog_hole': False, 'numbered_gap': False, 'post_scrub_tests_ok': None, 'tests_deleted': 0}
    lits = set(re.findall(r'"([^"\n]{3,})"', s['orig']))
    for fn in DOC_FILES:
        p = os.path.join(tree, fn)
        if os.path.exists(p):
            t = open(p, encoding='utf-8', errors='replace').read()
            if any(l in t for l in lits): res['doc_files_naming_token'] += 1
    for fn in CATALOG_FILES:
        p = os.path.join(tree, fn)
        if os.path.exists(p):
            t = open(p, encoding='utf-8', errors='replace').read()
            if any('"%s"' % l in t for l in lits): res['catalog_hole'] = True
    # S2 (contract falsifier's read of #189): numeric and int-key edits, count statements in docs, reason strings tied to the removed token. Counts only; a scrub edit
    # handles docs and reason strings (not rejecting), a catalog hole rejects. These checks are limited to what text matching can see; the pre-freeze audit covers the rest.
    nums = {go_int(x) for x in re.findall(GO_NUM, s['orig'])}; unparsed = sum(1 for x in re.findall(GO_NUM, s['orig']) if go_int(x) is None); nums = {n for n in nums if n is not None and n >= 100}
    res['catalog_numeric_hits'] = 0; res['unparsed_numbers'] = unparsed
    for fn in CATALOG_FILES:
        p = os.path.join(tree, fn)
        if os.path.exists(p) and nums:
            t = open(p, encoding='utf-8', errors='replace').read(); have = set()
            for x in re.findall(GO_NUM, t):
                v = go_int(x)
                if v is None: res['unparsed_numbers'] += 1
                else: have.add(v)
            res['catalog_numeric_hits'] += len(nums & have)
    try:
        b0 = open(os.path.join(tree, s['file']), encoding='utf-8', errors='replace').read()
        cnt = len(re.findall(r'^\s*(?:"[^"\n]+"|\w+)\s*:', b0, re.M))
    except Exception: cnt = 0
    res['doc_count_statements'] = 0
    if cnt > 3:
        for fn in DOC_FILES:
            p = os.path.join(tree, fn)
            if os.path.exists(p):
                t = open(p, encoding='utf-8', errors='replace').read()
                res['doc_count_statements'] += len(re.findall(r'\b%d\s+(?:entries|families|values|types|arms|protocols|modes|cases|codes|names|labels)\b' % cnt, t))
    res['reason_string_hits'] = 0
    for fn in os.listdir(os.path.join(tree, os.path.dirname(s['file']))):
        if fn.endswith('.go') and not fn.endswith('_test.go'):
            t = open(os.path.join(tree, os.path.dirname(s['file']), fn), encoding='utf-8', errors='replace').read()
            for m2 in re.finditer(r'(?:Unsupported|Malformed|Budget|Ambiguous)\([^\n]*"([^"\n]{3,})"', t):
                if any(l in m2.group(1) for l in lits): res['reason_string_hits'] += 1
    # numbered list: a removed integer-keyed or integer element whose both neighbours remain in the same table
    m = re.match(r'\s*(\d+)\s*:', s['orig'])
    if m and s['func'].startswith('var '):
        n = int(m.group(1)); b = open(os.path.join(tree, s['file']), encoding='utf-8', errors='replace').read()
        if re.search(r'\b%d\s*:' % (n - 1), b) and re.search(r'\b%d\s*:' % (n + 1), b): res['numbered_gap'] = True
    # post-scrub test run over the whole module (a dependent package must not fail either)
    def mod_tests():
        t = run(['go', 'test', '-count=1', '-json', './...'], gotree, timeout=3000)
        bad, sub = parse_test_json(t.stdout)
        return t.returncode == 0, bad, t.stdout, sub
    ok, bad, _, sub = mod_tests()
    if ok: res['post_scrub_tests_ok'] = True
    elif sub: res['post_scrub_tests_ok'] = False; res['subtest_failure'] = True       # scrub-infeasible: PREREG_GKO_V2 allows only whole failing top-level functions
    else:
        saved = {}
        try:
            # map a package import path to its directory exactly: module path + "/" + module-relative directory
            modpath = re.match(r'module\s+(\S+)', open(os.path.join(gotree, 'go.mod')).read()).group(1)
            for pk, names in bad.items():
                dp = pkg_dir(modpath, gotree, pk)
                if dp is None or not os.path.isdir(dp): continue
                for fn in os.listdir(dp):
                    if not fn.endswith('_test.go'): continue
                    p = os.path.join(dp, fn); txt = open(p, encoding='utf-8', errors='replace').read(); rg = _top_func_ranges(txt); new = txt
                    for nm in sorted(names):
                        if nm in rg: new = new.replace(txt[rg[nm][0]:rg[nm][1]], '', 1); res['tests_deleted'] += 1
                    if new != txt: saved[p] = txt.encode(); open(p, 'w', encoding='utf-8').write(new)
            ok2, _, out, sub2 = mod_tests()
            if sub2: ok2 = False; res['subtest_failure'] = True
            for _i in range(4):                      # deleting a test function can leave an import unused: remove that import line (scrub by edit) and re-run
                if ok2: break
                hits = set()
                for ln in out.splitlines():
                    try: ev = json.loads(ln)
                    except Exception: continue
                    for m3 in re.finditer(r'(\S+_test\.go):(\d+):\d+: "[^"]+" imported and not used', ev.get('Output', '')): hits.add((m3.group(1), int(m3.group(2))))
                if not hits: break
                for (rp, lineno) in sorted(hits, key=lambda x: (x[0], -x[1])):
                    pth = rp if os.path.isabs(rp) else os.path.join(gotree, rp)
                    if not os.path.exists(pth): continue
                    raw = open(pth, 'rb').read(); saved.setdefault(pth, raw); ls = raw.decode('utf-8', 'replace').split('\n'); del ls[lineno - 1]; open(pth, 'w', encoding='utf-8').write('\n'.join(ls))
                ok2, _, out, sub2 = mod_tests()
            if sub2: ok2 = False; res['subtest_failure'] = True
            res['post_scrub_tests_ok'] = ok2
        finally:
            for p, b in saved.items(): open(p, 'wb').write(b)
    res['ok'] = (not res['catalog_hole']) and (not res['numbered_gap']) and bool(res['post_scrub_tests_ok'])
    return res


def detect_setup(args):
    tree = args.tree; gotree = os.path.join(tree, 'go'); cases = args.cases
    rows = [json.loads(l) for l in open(args.inputs)]; pc = [r for r in rows if r['kind'] == 'pcap']; path_of = {r['input_id']: r['path'] for r in pc}
    cov = json.load(open(args.cov)); d0a = json.load(open(args.d0answers))
    base_bin = '/tmp/gko_d0'; r = run(['go', 'build', '-o', base_bin, './cmd/protodetect'], gotree); assert r.returncode == 0
    tmp = '/tmp/gko_work'; os.makedirs(tmp, exist_ok=True); shutil.copy(os.path.join(os.path.dirname(cases), 'content.json'), os.path.join(tmp, 'content.json'))
    def replay(binary, name):
        o = os.path.join(tmp, name + '.json')
        try:
            p = subprocess.run([binary, 'replay', '--cases', cases, '--out', o], capture_output=True, timeout=900)
        except subprocess.TimeoutExpired:
            raise Infra('replay timeout')
        if p.returncode < 0: raise Infra('replay killed by signal %d' % -p.returncode)
        if p.returncode != 0:
            if name == 'base' or not (b'panic:' in p.stderr or b'fatal error' in p.stderr or b'FAIL' in p.stderr or b'error' in p.stderr.lower()): raise Infra('replay exit %d' % p.returncode)
            return None            # a knocked-out engine that fails on a public case: T0_replay_ok false (a result, not a fault)
        return json.load(open(o))['results']
    for i in range(3):                     # R2: the unmodified tree's module tests must pass three times, else the walk stops (residual flakiness: section 7)
        t0 = run(['go', 'test', '-count=1', './...'], gotree, timeout=3000)
        if t0.returncode != 0: raise Infra('unmodified tree fails go test ./... (run %d)' % (i + 1))
    base = replay(base_bin, 'base'); ninputs = len(pc) + len(base); res = []
    def one(k, s):
        f = os.path.join(tree, s['file']); pkg = os.path.dirname(f); row = {'i': k, 'file': s['file'], 'kind': s['kind'], 'family': s['family'], 'checks': {}}
        orig_bytes = apply_edit(f, s)
        try:
            toks = tokens(s['orig']); rel = os.path.relpath(pkg, gotree)
            b = run(['go', 'build', '-o', '/tmp/gko_ko', './cmd/protodetect'], gotree); row['checks']['T0_build'] = b.returncode == 0
            if b.returncode == 0:
                row['checks']['T3_vet'] = run(['go', 'vet', './' + rel], gotree).returncode == 0
                ko, hang = replay_ko(base_bin, '/tmp/gko_ko', cases, tmp); row['checks']['T0_replay_ok'] = ko is not None; row['hang'] = hang
                if hang: return fail_hang(row)                                # rule 1: a hang fails the site (the finally below restores the tree)
                flips, na, nr, no = [], 0, 0, 0
                if ko is not None:
                    for c in base:
                        if cls(base[c])[0] == 'identified' and cls(ko.get(c, {})) != cls(base[c]):
                            flips.append('case/' + c); d, kk = cls(base[c]), cls(ko.get(c, {}))
                            if kk[0] != 'identified' or not kk[1]: na += 1
                            elif kk[1] != d[1]: nr += 1
                            else: no += 1
                    refs = ref_lines(tree, s); cand = [r for r in pc if hit(cov.get(r['input_id'], {}), refs)]; row['lab_candidates'] = len(cand)
                    kb = _local('/tmp/gko_ko', '/tmp/gko_ko_x')
                    try:
                        with concurrent.futures.ThreadPoolExecutor(args.jobs) as ex:
                            for r, a in zip(cand, ex.map(lambda r: pcap_answer_ctl(kb, base_bin, r['path']), cand)):
                                if a[1] != d0a[r['input_id']]:
                                    x, y = pcap_effect(d0a[r['input_id']], a[1]); flips.append(r['input_id'])
                                    if x > y: na += 1
                                    elif y > x: nr += 1
                                    else: no += 1
                    except SiteHang:
                        return fail_hang(row)                                      # rule 2: a hang never counts as a flip or an abstention; the whole site fails
                samples = {c.split('/')[1] if c.startswith('case/') else os.path.dirname(c) for c in flips}
                row.update(n_abstain=na, n_relabel=nr, n_other=no, flips=len(flips), flip_samples=len(samples), flip_ids=flips)
                row['flip_hash'] = hashlib.sha256('\n'.join(sorted(flips)).encode()).hexdigest()[:16]
                row['checks']['T1_observable'] = len(flips) >= 3 and len(samples) >= 2
                row['checks']['T7_cluster_cap'] = len(flips) <= 0.10 * ninputs
                t = run(['go', 'test', '-count=1', './' + rel], gotree)
                fails = re.findall(r'^--- FAIL: (Test\w+) ', t.stdout, re.M); subf = re.findall(r'^\s+--- FAIL: ', t.stdout, re.M)
                row['test_failing_top'] = len(set(fails)); row['test_failing_sub'] = len(subf)
                row['checks']['T_scrub_feasible'] = (t.returncode == 0) or (len(subf) == 0 and 'FAIL' in t.stdout and len(fails) > 0 and 'panic' not in t.stdout)
            comm = leftover = False
            for fn in os.listdir(pkg):
                if not fn.endswith('.go') or fn.endswith('_test.go'): continue
                txt = open(os.path.join(pkg, fn), encoding='utf-8', errors='replace').read()
                for line in txt.splitlines():
                    if '//' in line and any(tk in line.split('//', 1)[1] for tk in toks if len(tk) >= 4): comm = True
                for lit in re.findall(r'"([^"\n]{3,})"', s['orig']):
                    if txt.count('"%s"' % lit) > 0: leftover = True
            row['checks']['T2_no_comment_leftover'] = not comm; row['comment_scrub_needed'] = comm; row['checks']['T5_no_literal_sibling'] = not leftover
            core = all(row['checks'].get(c) for c in ('T0_build', 'T0_replay_ok', 'T3_vet', 'T1_observable', 'T7_cluster_cap', 'T_scrub_feasible'))
            if core:
                row['ext'] = ext_checks(tree, s, rel, gotree); row['checks']['T_ext'] = row['ext']['ok']
        finally:
            open(f, 'wb').write(orig_bytes)
        row['pass'] = all(row['checks'].get(c) for c in ('T0_build', 'T0_replay_ok', 'T3_vet', 'T1_observable', 'T7_cluster_cap', 'T_scrub_feasible')) and row['checks'].get('T_ext', True)
        return row
    return one, tree

def detect2(args):
    sites = [json.loads(l) for l in open(args.sites)]
    if args.limit: sites = sites[:args.limit]
    one, _ = detect_setup(args)
    with open(args.out, 'w') as fo:
        for k, s in enumerate(sites):
            fo.write(json.dumps(one(k, s), sort_keys=True) + '\n'); fo.flush()


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    d = sp.add_parser('detect'); d.add_argument('--sites'); d.add_argument('--tree'); d.add_argument('--cases'); d.add_argument('--out'); d.add_argument('--limit', type=int)
    w = sp.add_parser('draw'); w.add_argument('--detected', nargs='+'); w.add_argument('--pipeline-sha256'); w.add_argument('--salt-hex'); w.add_argument('--out')
    c = sp.add_parser('counts'); c.add_argument('--detected')
    cv = sp.add_parser('cover'); cv.add_argument('--tree'); cv.add_argument('--inputs'); cv.add_argument('--out'); cv.add_argument('--jobs', type=int, default=4)
    da = sp.add_parser('d0answers'); da.add_argument('--binary'); da.add_argument('--inputs'); da.add_argument('--out'); da.add_argument('--jobs', type=int, default=4)
    d2 = sp.add_parser('detect2'); d2.add_argument('--sites'); d2.add_argument('--tree'); d2.add_argument('--cases'); d2.add_argument('--inputs'); d2.add_argument('--cov'); d2.add_argument('--d0answers'); d2.add_argument('--out'); d2.add_argument('--limit', type=int); d2.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    if a.cmd == 'cover': return covmap(a)
    if a.cmd == 'd0answers': return d0answers(a)
    if a.cmd == 'detect2': return detect2(a)
    if a.cmd == 'detect':
        sites = [json.loads(l) for l in open(a.sites)]
        if a.limit: sites = sites[:a.limit]
        detect(sites, a.tree, a.cases, a.out)
    elif a.cmd == 'draw': print(json.dumps(draw(a.detected, a.pipeline_sha256, a.salt_hex, a.out)))
    elif a.cmd == 'counts': print(json.dumps(counts(a.detected), sort_keys=True))
if __name__ == '__main__': main()
