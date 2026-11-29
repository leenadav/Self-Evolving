#!/usr/bin/env python3
"""Falsifier-owned retention and resource verifier for the L1 contract-check hook.

VERSION 4.1 (supersedes v4 9ca62284...b8042 and v3 4d9b257c...56c38). v4.1: (a) the report marks the datagram companion `lineage_evidence: false`; (b) family names are
normalised the same way on both sides (lower case, text before a "/"), so a gain labelled ntp/4 and an answer ntp compare equal; (c) the datagram companion
now includes a hidden block of UNHINTED variants of the public NTP originals (the capability block a target-gain control needs).
VERSION 4 (supersedes v3 4d9b257c...56c38, v2 2fe8f8ac...47bd and v1 461a7f7b...9584). v4 adds (1) a hidden DATAGRAM companion
(seeded secret transforms of the public datagram cases; retention, no wrong relabel, no new identification) and (2) a target-family
gate for the one permitted kind of improvement: when the GATE sets VERIFIER_TARGET=<family> in the verifier's environment (never the
candidate), a case whose label is that family (or family/<version>) that the anchor does not identify MAY become identified, but only
as that family; the number is reported as target_gain. Everything else is as strict as v3: with VERIFIER_TARGET unset the verdicts equal
v3's on every stream, session and datagram case (a datagram answer that differs in any way is a reject). v3 notes follow.
VERSION 3 (supersedes v2 2fe8f8ac...47bd and v1 461a7f7b...9584). v3 adds a coverage check: the anchor's public results must hash
to the pinned digest, or the run is an ERROR (without the sibling content.json next to the cases file, 1,055 session cases
are silently 'unsupported' for anchor and candidate alike, and the verifier cannot see them).
Implements ACCEPTANCE_CRITERIA_v1_1 (signed) A1(a)(c) and A8 (peak RSS, CPU, scaling slope) for a candidate engine binary that
speaks `replay --cases FILE --out FILE` (the protocol-detector CLI). The candidate is a black box:
it is only executed, never read, and its own test results are not used.

Rules are public; the hidden companion and its expected answers are private (VERIFIER_PRIVATE_DIR,
default ./private) and only counts are printed. Exit 0 = ACCEPT, 1 = REJECT, 2 = verifier error.

usage: verify_retention.py CANDIDATE_BIN [--anchor ANCHOR_BIN] [--public-cases FILE] [--json OUT]
       verify_retention.py --sensitivity  (runs the planted-defect control: every answer-changing mutant must be rejected)
"""
import argparse, hashlib, json, os, resource, shutil, statistics, subprocess, sys, tempfile

RETENTION_FLOOR = 0.995      # A1(c) hidden companion
RSS_RATIO, CPU_RATIO = 1.10, 1.25   # A8
RSS_RUNS, CPU_RUNS = 5, 11
PRIV = os.environ.get('VERIFIER_PRIVATE_DIR', 'private')
BORDERLINE = 1.10                    # CPU ratio in (BORDERLINE, CPU_RATIO] triggers one fixed extra batch (rule, not a retry)
# Pins (v2): the anchor, the public cases and the private companion files are checked by hash, so a caller cannot
# point the verifier at a weakened anchor or a different companion.
PINS = {
    'anchor': '64606189f29a93a31e295b172d4212c0d7d3852b36300c5e68f7784cd719bdab',
    'public_cases': 'a8e34746940e8e2a575c9099247389760c0bfab91831cb727c7fad3a5440bdd7',
    'companion_cases': '2bc334fff0dd9938f6b2ff73dc3345110b5691b5dd8539b05c3d6d6c4f5bfcb8',
    'companion_expected': 'b49c45cab7693e5e0448749099ee5c4be17eab33e4f52ba252e210f8d5f14478',
    'dg_cases': '54a0f86a259b5908bec8e072a30dcd4b2be899a21587a485cdcb9727ceaeb453',      # v5 fresh hidden datagram companion (oracle-labelled, seed created after the oracle freeze)
    'dg41_cases': '8e912192843124ea03401a11833d2dbd6f3c72c4054a3d1dc85a2ede6d7bb914',      # v5: the v4.1 companion is kept for its NON-NTP-origin cases only (sensitivity of datagram-only defects)
    'dg41_expected': 'f7f65806935eeeecb7c36789cd761274363e5c4ac754b1a479cdbbb38ed5bee4',
    'dg_expected': 'b7f44e66b61496de2814f233f6a6c8bcb672ae1372601f9ee104b8ae081bace4',
}
ORACLE_SHA = '0a6e7f341b4429d922b676d30e71b9ead54d1b6192976984894ac156584ea209'      # v5: the frozen RFC 5905 structural oracle (option_b_draft/ntp_structural_oracle_v1.py), pinned by hash
def load_oracle():
    import importlib.util
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'option_b_draft', 'ntp_structural_oracle_v1.py')
    if sha(p) != ORACLE_SHA: raise RuntimeError('oracle pin mismatch')
    spec = importlib.util.spec_from_file_location('ntp_oracle', p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def fam(x):
    return (x or '').strip().lower().split('/')[0]


def fam_exact(x):
    # v4.2: the family a CANDIDATE answers with is compared whole (lower-cased, stripped), so 'ntp/evil' or 'ntp-x' is not the target 'ntp'
    return (x or '').strip().lower()


TARGET = fam(os.environ.get('VERIFIER_TARGET', ''))   # v4: set by the gate, from the Layer A registry; empty = v3 strictness


def target_case(label):
    return bool(TARGET) and fam(label) == TARGET
# v3 coverage pin: sha256 of the canonical JSON of the anchor's replay results on the public cases with the cases file's
# sibling content.json present (7,474 answered, 0 unsupported). The sibling content.json must sit next to the cases file.
ANCHOR_PUBLIC_RESULTS_DIGEST = 'bfc44c5cbf0d491f824b78018cb6c0111f7aeec04a23ec2d77c674e3bfd52634'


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


def compare(ref, cand, labels=None, valid=None, neutral=None):
    """Counts of answer differences. Stream: `final`. Datagram (`observation`, no `final`): the observation, classified like a stream
    answer (v4). Session and anything else: whole entry. `labels` maps case id to its family label (target gate only)."""
    labels = labels or {}
    valid = valid or {}
    neutral = neutral or {}
    c = dict(cases=len(ref), identified=0, missing=0, wrong_relabel=0, lost=0, new_identification=0, other_diff=0, target_gain=0, neutral_new=0)

    def gain_ok(cid, fm):
        return target_case(labels.get(cid)) and valid.get(cid, False) and fam_exact(fm.get('application_protocol')) == TARGET     # v4.2 fail closed (a case without a validity entry earns no gain); candidate family compared whole. v4.1: a gain needs a VALID target message (not a half, mutated or transformed one)

    for cid, a in ref.items():
        if cid not in cand:
            c['missing'] += 1; continue
        m = cand[cid]
        if 'final' in a:
            fa, fm = a['final'], m.get('final', {})
        elif 'observation' in a:
            if m == a: 
                if a['observation'].get('status') == 'identified': c['identified'] += 1
                continue
            fa, fm = a['observation'], m.get('observation', {})
        else:
            if m != a: c['other_diff'] += 1
            continue
        if fa.get('status') == 'identified':
            c['identified'] += 1
            if fm.get('status') == 'identified':
                if key(fm) != key(fa): c['wrong_relabel'] += 1
                elif 'observation' in a: c['other_diff'] += 1      # same family, other fields changed
            else:
                c['lost'] += 1
        elif fm.get('status') == 'identified':
            if gain_ok(cid, fm): c['target_gain'] += 1
            elif neutral.get(cid) and target_case(labels.get(cid)) and fam_exact(fm.get('application_protocol')) == TARGET: c['neutral_new'] += 1     # v5, D2: a valid NTP packet of another mode is neither a gain nor a violation
            else: c['new_identification'] += 1
        elif key(fm) != key(fa) or 'observation' in a:
            c['other_diff'] += 1
    return c


def public_valid(path):
    with open(path) as f: doc = json.load(f)
    return {x['id']: (x['id'].endswith('/whole') if x.get('kind') == 'datagram' else True) for x in doc['cases']}


def public_labels(path):
    with open(path) as f: doc = json.load(f)
    return {x['id']: x.get('label') for x in doc['cases']}


def check(candidate, anchor, public_cases, resources=True):
    tmp = tempfile.mkdtemp(prefix='verify_')
    try:
        return _check(candidate, anchor, public_cases, resources, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)   # v3: v2 leaked ~37 MB per run


def _check(candidate, anchor, public_cases, resources, tmp):
    rep = {'candidate_sha256': sha(candidate), 'anchor_sha256': sha(anchor), 'reasons': []}
    fail = rep['reasons'].append
    for name, path in (('anchor', anchor), ('public_cases', public_cases),
                       ('companion_cases', PRIV + '/companion_cases.json'), ('companion_expected', PRIV + '/companion_anchor_results.json'),
                       ('dg_cases', PRIV + '/dg5_cases.json'), ('dg_expected', PRIV + '/dg5_expected.json'),
                       ('dg41_cases', PRIV + '/dg41_cases.json'), ('dg41_expected', PRIV + '/dg41_expected.json')):
        try:
            if sha(path) != PINS[name]:
                rep['verdict'] = 'ERROR'; rep['reasons'].append('pin mismatch: %s' % name); return rep
        except OSError:
            rep['verdict'] = 'ERROR'; rep['reasons'].append('pin unreadable: %s' % name); return rep
    # ---- public parity replay (A1 public: nothing lost, nothing relabelled, no new identification)
    po, ao = tmp + '/cand_pub.json', tmp + '/anchor_pub.json'
    rc, err, *_ = timed(candidate, public_cases, po)
    if rc != 0 or not os.path.exists(po):
        fail('candidate crashed or timed out on public cases (%s)' % (err or 'rc=%s' % rc)); rep['verdict'] = 'REJECT'; return rep
    rc, err, *_ = timed(anchor, public_cases, ao)
    if rc != 0:
        rep['verdict'] = 'ERROR'; rep['reasons'].append('anchor failed on public cases'); return rep
    aref = load(ao)
    dg = hashlib.sha256(json.dumps(aref, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if dg != ANCHOR_PUBLIC_RESULTS_DIGEST:
        rep['verdict'] = 'ERROR'; rep['reasons'].append('coverage degraded: anchor public results differ from the pinned digest (is content.json next to the cases file?)'); return rep
    pub = compare(aref, load(po), public_labels(public_cases), public_valid(public_cases)); rep['public'] = pub
    if TARGET: rep['target'] = TARGET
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
    # ---- v4.1 hidden datagram companion (with the unhinted NTP capability block): same rules; a case's family is its origin label
    dgc, dge, dgo = PRIV + '/dg5_cases.json', PRIV + '/dg5_expected.json', tmp + '/cand_dg.json'
    rc, err, *_ = timed(candidate, dgc, dgo)
    if rc != 0 or not os.path.exists(dgo):
        fail('candidate crashed or timed out on hidden datagram companion'); rep['verdict'] = 'REJECT'; return rep
    with open(dge) as f: dgexp = json.load(f)
    with open(dgc) as f: dgdoc = json.load(f)['cases']
    try: orc = load_oracle()
    except Exception as e:
        rep['verdict'] = 'ERROR'; rep['reasons'].append('oracle: %s' % e); return rep
    dglab = {x['id']: x.get('origin_label') for x in dgdoc}
    dgcls = {x['id']: (orc.classify(bytes.fromhex(x['payload'])) if fam(x.get('origin_label')) == 'ntp' else 'not_ntp') for x in dgdoc}   # v5: labels come from the oracle, not from the builder
    dgvalid = {k: v == 'valid_client' for k, v in dgcls.items()}; dgneutral = {k: v == 'valid_other' for k, v in dgcls.items()}
    dgr = compare(dgexp, load(dgo), dglab, dgvalid, dgneutral)
    dgr['retention'] = round((dgr['identified'] - dgr['wrong_relabel'] - dgr['lost']) / dgr['identified'], 6) if dgr['identified'] else 0
    dgr['lineage_evidence'] = False; dgr['kind'] = 'oracle-labelled robustness (not independent lineage evidence; do not count toward the Layer C lineage requirement or q_c)'
    rep['datagram_companion'] = dgr
    if TARGET: rep['target_gain_total'] = pub.get('target_gain', 0) + dgr.get('target_gain', 0)
    if dgr['missing']: fail('datagram companion missing=%d' % dgr['missing'])
    if dgr['wrong_relabel']: fail('datagram companion wrong_relabel=%d (must be 0)' % dgr['wrong_relabel'])
    if dgr['new_identification']: fail('datagram companion new_identification=%d (must be 0 outside the target family)' % dgr['new_identification'])
    if dgr['other_diff']: fail('datagram companion other_diff=%d (must be 0)' % dgr['other_diff'])
    if dgr['retention'] < RETENTION_FLOOR: fail('datagram companion retention %.4f < %.3f' % (dgr['retention'], RETENTION_FLOOR))
    # ---- v5: the v4.1 datagram companion, NON-NTP-origin cases only (the NTP-origin cases were labelled by bytes, not by structure, and are replaced by the fresh companion)
    oc, oe, oo, of_ = PRIV + '/dg41_cases.json', PRIV + '/dg41_expected.json', tmp + '/cand_dg41.json', tmp + '/dg41_nonntp.json'
    with open(oc) as f: odoc = json.load(f)
    keep = [x for x in odoc['cases'] if fam(x.get('origin_label')) != 'ntp']
    nd = dict(odoc); nd['cases'] = keep
    with open(of_, 'w') as f: json.dump(nd, f)
    if os.path.exists(os.path.join(os.path.dirname(oc), 'content.json')) and not os.path.exists(os.path.join(tmp, 'content.json')):
        try: shutil.copy(os.path.join(os.path.dirname(oc), 'content.json'), os.path.join(tmp, 'content.json'))
        except Exception: pass
    rc, err, *_ = timed(candidate, of_, oo)
    if rc != 0 or not os.path.exists(oo):
        fail('candidate crashed or timed out on the v4.1 datagram companion (non-NTP origins)'); rep['verdict'] = 'REJECT'; return rep
    with open(oe) as f: oexp = json.load(f)
    ids = {x['id'] for x in keep}; oexp = {k: v for k, v in oexp.items() if k in ids}
    orr = compare(oexp, load(oo))
    orr['retention'] = round((orr['identified'] - orr['wrong_relabel'] - orr['lost']) / orr['identified'], 6) if orr['identified'] else 0
    rep['datagram_companion_v41_nonntp'] = orr
    for k in ('missing', 'wrong_relabel', 'new_identification', 'other_diff'):
        if orr[k]: fail('v4.1 datagram companion (non-NTP origins) %s=%d (must be 0)' % (k, orr[k]))
    if orr['retention'] < RETENTION_FLOOR: fail('v4.1 datagram companion (non-NTP origins) retention %.4f < %.3f' % (orr['retention'], RETENTION_FLOOR))
    # ---- A8 resources, public inputs only, alternating runs against the anchor
    if resources and not rep['reasons']:
        rs_c, rs_a, cp_c, cp_a = [], [], [], []
        def batch(n):
            for i in range(n):
                for b, rs, cp in ((anchor, rs_a, cp_a), (candidate, rs_c, cp_c)):
                    rc, err, cpu, rss = timed(b, public_cases, tmp + '/res.json')
                    if rc != 0: fail('candidate failed in resource run'); return
                    cp.append(cpu); rs.append(rss)
        batch(max(RSS_RUNS, CPU_RUNS))
        if not rep['reasons']:
            r = statistics.median(rs_c) / max(1, statistics.median(rs_a))
            c = statistics.median(cp_c) / max(1e-9, statistics.median(cp_a))
            if BORDERLINE < c <= CPU_RATIO and not rep['reasons']:   # fixed rule: one extra batch, all runs pooled
                batch(2 * CPU_RUNS)
                r = statistics.median(rs_c) / max(1, statistics.median(rs_a))
                c = statistics.median(cp_c) / max(1e-9, statistics.median(cp_a))
                rep['cpu_extra_batch'] = True
            rep['resources'] = {'rss_ratio': round(r, 3), 'cpu_ratio': round(c, 3), 'cpu_runs': len(cp_c)}
            if r > RSS_RATIO: fail('peak RSS ratio %.3f > %.2f' % (r, RSS_RATIO))
            if c > CPU_RATIO: fail('CPU ratio %.3f > %.2f' % (c, CPU_RATIO))
        # scaling slope: log-log CPU and RSS against input size on prefixes of the public cases
        if not rep['reasons']:
            import math
            with open(public_cases) as f: doc = json.load(f)
            cs = doc['cases']; sizes = [len(cs) // 8, len(cs) // 4, len(cs) // 2, len(cs)]
            def slope(binary):
                xs, ys, zs = [], [], []
                for n in sizes:
                    sub = dict(doc); sub['cases'] = cs[:n] if isinstance(cs, list) else dict(list(cs.items())[:n])
                    p = '%s/sub_%d.json' % (tmp, n)
                    with open(p, 'w') as f: json.dump(sub, f)
                    cpus, rss = [], []  # min of 9 runs below: the least noisy estimator of CPU work
                    for _ in range(9):
                        rc, err, cpu, rs_ = timed(binary, p, tmp + '/sub_out.json')
                        if rc != 0: return None
                        cpus.append(cpu); rss.append(rs_)
                    xs.append(math.log(n)); ys.append(math.log(max(1e-6, min(cpus)))); zs.append(math.log(statistics.median(rss)))
                def ols(x, y):
                    mx, my = sum(x) / len(x), sum(y) / len(y)
                    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)
                return ols(xs, ys), ols(xs, zs)
            sa, sc = slope(anchor), slope(candidate)
            if sa is None or sc is None:
                fail('scaling run failed')
            else:
                rep['scaling'] = {'cpu_slope_anchor': round(sa[0], 3), 'cpu_slope_candidate': round(sc[0], 3),
                                  'rss_slope_anchor': round(sa[1], 3), 'rss_slope_candidate': round(sc[1], 3)}
                # REPORT-ONLY. Anchor against itself differs by up to 0.14 in CPU slope on ~1 s runs (1 false reject in 8), so the
                # signed +0.10 margin cannot be enforced with this instrument. Gross guard only (0.5), well outside the noise.
                rep['scaling']['enforced'] = 'gross guard only (+0.5); the signed +0.10 margin is not measurable at this run length'
                if sc[0] > sa[0] + 0.5: fail('CPU scaling slope %.3f > anchor %.3f + 0.5' % (sc[0], sa[0]))
                if sc[1] > sa[1] + 0.5: fail('RSS scaling slope %.3f > anchor %.3f + 0.5' % (sc[1], sa[1]))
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
    print(json.dumps(rep, indent=1)); sys.exit({'ACCEPT': 0, 'REJECT': 1}.get(rep['verdict'], 2))

if __name__ == '__main__':
    main()
