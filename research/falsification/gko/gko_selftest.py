#!/usr/bin/env python3
"""Regression tests for the detector (follow-up to the contract falsifier's two residual issues on #189). Run: python3 -B gko_selftest.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gko_tools as G

def test_go_int():
    for lit, want in (('0755', 493), ('0x05', 5), ('0X1F', 31), ('0b101', 5), ('0o17', 15), ('1_000', 1000), ('42', 42), ('0', 0), ('09', None), ('0xZZ', None)):
        assert G.go_int(lit) == want, (lit, G.go_int(lit), want)

def test_ext_numbers_do_not_raise():
    import re
    for lit in re.findall(G.GO_NUM, 'perm := 0755; x := 0x05 + 0b11 + 0o7 + 1_000 + 09'):
        G.go_int(lit)       # must never raise

def test_run_infra():
    import subprocess
    ok = G.run(['bash', '-c', 'echo "out of memory" ; echo "signal: killed"'], '/tmp')           # stdout only: a test log, not a fault
    assert ok.returncode == 0
    for cmd in ('echo "out of memory" >&2', 'echo "signal: killed" >&2', 'kill -9 $$'):
        try: G.run(['bash', '-c', cmd], '/tmp'); raise SystemExit('Infra not raised for: ' + cmd)
        except G.Infra: pass

def test_subtest_failure_is_infeasible():
    import json
    ev = lambda **k: json.dumps(k)
    out = '\n'.join([ev(Action='fail', Package='m/a', Test='TestTable/case_2'), ev(Action='fail', Package='m/a', Test='TestTable'), ev(Action='fail', Package='m/a')])
    bad, sub = G.parse_test_json(out)
    assert sub is True                                   # one failing case of a table test: the whole function must NOT be deleted
    out2 = '\n'.join([ev(Action='fail', Package='m/a', Test='TestWhole'), ev(Action='fail', Package='m/a')])
    bad2, sub2 = G.parse_test_json(out2)
    assert sub2 is False and bad2 == {'m/a': {'TestWhole'}}

def test_pkg_dir_exact():
    assert G.pkg_dir('m', '/t', 'm') == '/t' and G.pkg_dir('m', '/t', 'm/internal/serve') == '/t/internal/serve'
    assert G.pkg_dir('m', '/t', 'other/serve') is None and G.pkg_dir('m', '/t', 'mx/serve') is None     # suffix matches must not pick a directory

def test_hang_rules():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        def fake(name, body):
            p = os.path.join(td, name); open(p, 'w').write('#!/bin/bash\n' + body + '\n'); os.chmod(p, 0o755); return p
        hang, ok = fake('hang', 'sleep 5'), fake('ok', 'echo "{\\"results\\":{}}" > "$5"')
        G.LAB = td; open(os.path.join(td, 'x'), 'w').write('x'); cases = os.path.join(td, 'cases.json'); open(cases, 'w').write('[]')
        # rule 1: a hanging replay with a fine control is a hang; with a hanging control it is Infra
        assert G.replay_ko(ok, hang, cases, td, timeout=1) == (None, True)
        try: G.replay_ko(hang, hang, cases, td, timeout=1); raise SystemExit('control that also hangs must be Infra')
        except G.Infra: pass
        # rule 2: a hanging analyze with a fine control fails the site (SiteHang); with a hanging control it is Infra
        old = G.subprocess.run
        def quick(*a, **k):
            k['timeout'] = 1; return old(*a, **k)
        G.subprocess.run = quick
        try:
            try: G.pcap_answer_ctl(hang, ok, 'x'); raise SystemExit('SiteHang expected')
            except G.SiteHang: pass
            try: G.pcap_answer_ctl(hang, hang, 'x'); raise SystemExit('Infra expected')
            except G.Infra: pass
        finally: G.subprocess.run = old
        # a hang can never produce a pass, whatever the row held before
        row = G.fail_hang({'checks': {'T0_build': True, 'T0_replay_ok': True, 'T3_vet': True, 'T1_observable': True, 'T7_cluster_cap': True, 'T_scrub_feasible': True}, 'pass': True, 'flips': 9, 'n_abstain': 9})
        assert row['pass'] is False and row['hang'] is True and row['flips'] == 0 and row['n_abstain'] == 0 and not row['checks']['T1_observable']

if __name__ == '__main__':
    test_go_int(); test_ext_numbers_do_not_raise(); test_run_infra(); test_subtest_failure_is_infeasible(); test_pkg_dir_exact(); test_hang_rules(); print('gko selftest ok')
