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

if __name__ == '__main__':
    test_go_int(); test_ext_numbers_do_not_raise(); test_run_infra(); print('gko selftest ok')
