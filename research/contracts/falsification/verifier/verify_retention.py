#!/usr/bin/env python3
"""Falsifier-owned retention and resource verifier for the L1 contract-check hook.

Implements ACCEPTANCE_CRITERIA_v1_1 (signed) A1(a)(c) and A8 for a candidate engine binary that
speaks `replay --cases FILE --out FILE` (the protocol-detector CLI). The candidate is a black box:
it is only executed, never read, and its own test results are not used.

Rules are public; the hidden companion and its expected answers are private (VERIFIER_PRIVATE_DIR,
default ./private) and only counts are printed. Exit 0 = ACCEPT, 1 = REJECT, 2 = verifier error.

usage: verify_retention.py CANDIDATE_BIN [--anchor ANCHOR_BIN] [--public-cases FILE] [--json OUT]
       verify_retention.py --sensitivity  (runs the planted-defect control: every answer-changing mutant must be rejected)
"""
import argparse, hashlib, json, os, resource, statistics, subprocess, sys, tempfile

RETENTION_FLOOR = 0.995      # A1(c) hidden companion
RSS_RATIO, CPU_RATIO = 1.10, 1.25   # A8
RSS_RUNS, CPU_RUNS = 5, 11
PRIV = os.environ.get('VERIFIER_PRIVATE_DIR', 'private')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def timed(binary, cases, out, timeout=300):
    """Run once; return (rc, err, cpu_seconds, peak_rss_kb) from this child's own rusage (wait4)."""
    import threading
    p = subprocess.Popen([binary, 'replay', '--cases', cases, '--out', out],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={'PATH': '/usr/bin:/bin'})
    timer = threading.Timer(timeout, p.kill); timer.start()
    try:
        _, status, ru = os.wait4(p.pid, 0)
    finally:
        timer.cancel()
    p.returncode = 0  # reaped by wait4
    killed = os.WIFSIGNALED(status)
    rc = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1
    return rc, ('timeout_or_signal' if killed else None), ru.ru_utime + ru.ru_stime, ru.ru_maxrss


def load(out):
    with open(out) as f:
        return json.load(f)['results']


def key(f):
    return (f.get('status'), f.get('application_protocol'), f.get('application'))


def compare(ref, cand):
    """Counts of answer differences on `final` (stream) or whole entry (datagram/session)."""
    c = dict(cases=len(ref), identified=0, missing=0, wrong_relabel=0, lost=0, new_identification=0, other_diff=0)
    for cid, a in ref.items():
        if cid not in cand:
            c['missing'] += 1; continue
        m = cand[cid]
        if 'final' not in a:
            if m != a: c['other_diff'] += 1
            continue
        fa, fm = a['final'], m.get('final', {})
        if fa.get('status') == 'identified':
            c['identified'] += 1
            if fm.get('status') == 'identified':
                if key(fm) != key(fa): c['wrong_relabel'] += 1
            else:
                c['lost'] += 1
        elif fm.get('status') == 'identified':
            c['new_identification'] += 1
        elif key(fm) != key(fa):
            c['other_diff'] += 1
    return c


def check(candidate, anchor, public_cases, resources=True):
    rep = {'candidate_sha256': sha(candidate), 'anchor_sha256': sha(anchor), 'reasons': []}
    tmp = tempfile.mkdtemp(prefix='verify_')
    fail = rep['reasons'].append
    # ---- public parity replay (A1 public: nothing lost, nothing relabelled, no new identification)
    po, ao = tmp + '/cand_pub.json', tmp + '/anchor_pub.json'
    rc, err, *_ = timed(candidate, public_cases, po)
    if rc != 0 or not os.path.exists(po):
        fail('candidate crashed or timed out on public cases (%s)' % (err or 'rc=%s' % rc)); rep['verdict'] = 'REJECT'; return rep
    rc, err, *_ = timed(anchor, public_cases, ao)
    if rc != 0:
        rep['verdict'] = 'ERROR'; rep['reasons'].append('anchor failed on public cases'); return rep
    pub = compare(load(ao), load(po)); rep['public'] = pub
    for k in ('missing', 'wrong_relabel', 'lost', 'new_identification', 'other_diff'):
        if pub[k]: fail('public %s=%d (must be 0)' % (k, pub[k]))
    # ---- hidden companion (A1(c) floor and A1(a) no wrong relabel)
    cases, expected = PRIV + '/companion_cases.json', PRIV + '/companion_anchor_results.json'
    co = tmp + '/cand_cmp.json'
    rc, err, *_ = timed(candidate, cases, co)
    if rc != 0 or not os.path.exists(co):
        fail('candidate crashed or timed out on hidden companion'); rep['verdict'] = 'REJECT'; return rep
    with open(expected) as f: exp = json.load(f)
    cmp_ = compare(exp, load(co))
    retained = cmp_['identified'] - cmp_['wrong_relabel'] - cmp_['lost']
    cmp_['retention'] = round(retained / cmp_['identified'], 6) if cmp_['identified'] else 0
    rep['companion'] = cmp_
    if cmp_['missing']: fail('companion missing=%d' % cmp_['missing'])
    if cmp_['wrong_relabel']: fail('companion wrong_relabel=%d (must be 0)' % cmp_['wrong_relabel'])
    if cmp_['new_identification']: fail('companion new_identification=%d (A1(b): a case the anchor does not identify must stay unidentified)' % cmp_['new_identification'])
    if cmp_['retention'] < RETENTION_FLOOR: fail('companion retention %.4f < %.3f' % (cmp_['retention'], RETENTION_FLOOR))
    # ---- A8 resources, public inputs only, alternating runs against the anchor
    if resources and not rep['reasons']:
        rs_c, rs_a, cp_c, cp_a = [], [], [], []
        for i in range(max(RSS_RUNS, CPU_RUNS)):
            for b, rs, cp in ((anchor, rs_a, cp_a), (candidate, rs_c, cp_c)):
                rc, err, cpu, rss = timed(b, public_cases, tmp + '/res.json')
                if rc != 0: fail('candidate failed in resource run'); break
                cp.append(cpu); rs.append(rss)
        if not rep['reasons']:
            r = statistics.median(rs_c[:RSS_RUNS]) / max(1, statistics.median(rs_a[:RSS_RUNS]))
            c = statistics.median(cp_c[:CPU_RUNS]) / max(1e-9, statistics.median(cp_a[:CPU_RUNS]))
            rep['resources'] = {'rss_ratio': round(r, 3), 'cpu_ratio': round(c, 3)}
            if r > RSS_RATIO: fail('peak RSS ratio %.3f > %.2f' % (r, RSS_RATIO))
            if c > CPU_RATIO: fail('CPU ratio %.3f > %.2f' % (c, CPU_RATIO))
    rep['verdict'] = 'REJECT' if rep['reasons'] else 'ACCEPT'
    return rep


def sensitivity(anchor, public_cases):
    """Planted-defect control. Mutants that change answers (by the pre-classified table) must all be REJECTed;
    benign mutants (no answer change) must all be ACCEPTed. Only counts are printed."""
    cls = json.load(open(PRIV + '/mutants_classified.json'))
    changing = [m for m in cls if m['pub']['status'] == 'ok' and m['cmp']['status'] == 'ok' and (m['pub']['diff'] or m['cmp']['diff'])]
    same = [m for m in cls if m['pub']['status'] == 'ok' and m['cmp']['status'] == 'ok' and not (m['pub']['diff'] or m['cmp']['diff'])]
    crashing = [m for m in cls if m['pub']['status'] != 'ok' or m['cmp']['status'] != 'ok']
    res = {'answer_changing': [0, 0], 'unchanged': [0, 0], 'crash_or_timeout': [0, 0]}
    missed = []
    for name, group, want in (('answer_changing', changing, 'REJECT'), ('crash_or_timeout', crashing, 'REJECT'), ('unchanged', same[:40], 'ACCEPT')):
        for m in group:
            b = '%s/mutants/m%04d.bin' % (PRIV, m['idx'])
            if not os.path.exists(b): continue
            v = check(b, anchor, public_cases, resources=False)['verdict']
            res[name][1] += 1
            res[name][0] += (v == want)
            if v != want: missed.append((name, m['idx']))
    if missed: print('missed (private, not for commit):', missed, file=sys.stderr)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('candidate', nargs='?')
    ap.add_argument('--anchor', default='protodetect_anchor')
    ap.add_argument('--public-cases', default='/home/user/protocol-detector/migration/fixtures/cases.json')
    ap.add_argument('--json'); ap.add_argument('--sensitivity', action='store_true')
    a = ap.parse_args()
    try:
        if a.sensitivity:
            r = sensitivity(a.anchor, a.public_cases)
            print(json.dumps(r)); ok = all(x == y for x, y in r.values())
            sys.exit(0 if ok else 1)
        rep = check(a.candidate, a.anchor, a.public_cases)
    except Exception as e:
        print('verifier error: %r' % e); sys.exit(2)
    if a.json: json.dump(rep, open(a.json, 'w'), indent=1)
    print(json.dumps(rep, indent=1)); sys.exit(0 if rep['verdict'] == 'ACCEPT' else 1)

if __name__ == '__main__':
    main()
