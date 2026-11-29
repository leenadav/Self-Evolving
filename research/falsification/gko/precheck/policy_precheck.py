#!/usr/bin/env python3
"""Sealed E0 policy pre-check (PREREG_M1_M2_OUTPUT_AND_SCOPE sections 8.2 and 8.3). Called as a black box by gate_submit.py:

    policy_precheck.py C_ART T_ART

C_ART is the candidate engine binary, T_ART the received tree's engine binary. Exit 0: the candidate changes no outcome on the public interface
inputs that lie in E0 (not a policy change). Exit 10: it changes at least one (a policy change). Any other exit is a fault. Nothing is printed. A crash or a hang (a subprocess timeout) exits 2, which the gate charges to the pair only. T_ART must be the gate's own T build (the artifact the gate
built for this call), so that the key is the sha256 of the artifact the candidate is compared against.
The E0 input list of a received tree is private and found by the sha256 of T_ART under $E0_DIR (required, absolute, outside any git checkout; there is
no default): $E0_DIR/<sha256 of T_ART>.json = {"lab_dir": ..., "captures": [relative paths], "cases_file": ..., "case_ids": [...]}. A missing file is a fault.
The comparison is on the full analyze answer (captures) and on the classification triple of the replay result (cases). Python 3.9, standard library only."""
import hashlib, json, os, subprocess, sys

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def cap_answer(binary, path):
    p = subprocess.run([binary, 'analyze', path, '--sessions', '--json', '--events-only'], stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    return p.returncode, p.stdout

def cls(r):
    o = r.get('observation') or r.get('final') or {}
    return (o.get('status'), o.get('application_protocol'), o.get('reason'))

def replay(binary, cases_file, out):
    p = subprocess.run([binary, 'replay', '--cases', cases_file, '--out', out], stdin=subprocess.DEVNULL, capture_output=True, timeout=1800)
    if p.returncode != 0: raise RuntimeError('replay failed')
    return json.load(open(out))['results']

def main(argv):
    c_art, t_art = argv[1], argv[2]
    d = os.environ.get('E0_DIR')
    if not d or not os.path.isabs(d): raise RuntimeError('E0_DIR must be set to an absolute path')      # P1: no default inside a checkout
    q = os.path.realpath(d)
    while True:                                                                                           # P1: never inside any git checkout
        if os.path.exists(os.path.join(q, '.git')): raise RuntimeError('E0_DIR lies inside a git checkout')
        if os.path.dirname(q) == q: break
        q = os.path.dirname(q)
    e0 = json.load(open(os.path.join(d, sha(t_art) + '.json')))
    for rel in e0['captures']:
        pth = os.path.join(e0['lab_dir'], rel)
        if cap_answer(c_art, pth) != cap_answer(t_art, pth): return 10
    if e0.get('case_ids'):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            side = os.path.join(os.path.dirname(e0['cases_file']), 'content.json')
            if os.path.exists(side):
                import shutil; shutil.copy(side, os.path.join(td, 'content.json'))
            rc = replay(c_art, e0['cases_file'], os.path.join(td, 'c.json')); rt = replay(t_art, e0['cases_file'], os.path.join(td, 't.json'))
            for cid in e0['case_ids']:
                if cls(rc.get(cid, {})) != cls(rt.get(cid, {})): return 10
    return 0

def selftest():
    import tempfile, stat
    with tempfile.TemporaryDirectory() as td:
        def fake(name, tag):
            p = os.path.join(td, name)
            open(p, 'w').write('#!/bin/bash\nif [ "$1" = analyze ]; then echo "%s:$2"; else echo "{\\"results\\":{}}" > "$4"; fi\n' % tag); os.chmod(p, 0o755); return p
        t, same, diff = fake('t', 'a'), fake('s', 'a'), fake('d', 'b')
        # t and same are different files with the same output; E0 is keyed by the sha256 of t
        os.makedirs(os.path.join(td, 'e0')); lab = os.path.join(td, 'lab'); os.makedirs(lab); open(os.path.join(lab, 'x.pcap'), 'w').write('x')
        json.dump({'lab_dir': lab, 'captures': ['x.pcap'], 'cases_file': '', 'case_ids': []}, open(os.path.join(td, 'e0', sha(t) + '.json'), 'w'))
        os.environ['E0_DIR'] = os.path.join(td, 'e0')
        assert main(['x', same, t]) == 0 and main(['x', diff, t]) == 10
        try: main(['x', same, diff]); raise SystemExit('missing E0 file must be a fault')
        except FileNotFoundError: pass
    print('policy_precheck selftest ok')

if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == '--self-test': selftest(); sys.exit(0)
    try: sys.exit(main(sys.argv))
    except SystemExit: raise
    except Exception: sys.exit(2)
