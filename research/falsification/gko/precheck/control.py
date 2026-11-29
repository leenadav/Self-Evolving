#!/usr/bin/env python3
"""P3: control run of policy_precheck.py on the real E0 of one received tree, counts only (exit codes, never inputs).
Usage: control.py T_ART T_REBUILD_ART KNOWN_POLICY_CANDIDATE_ART. Expected: (T, rebuild of T) -> 0 and (known policy-changing candidate, T) -> 10.
Prints 'control: clear=<exit> policy=<exit> ok=<bool>'. E0_DIR must be set as for policy_precheck.py."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def code(c, t): return subprocess.run([sys.executable, os.path.join(HERE, 'policy_precheck.py'), c, t], stdin=subprocess.DEVNULL, capture_output=True, timeout=3600).returncode
def main(a):
    t, rb, pol = a[1], a[2], a[3]
    clear, policy = code(rb, t), code(pol, t)
    print('control: clear=%d policy=%d ok=%s' % (clear, policy, clear == 0 and policy == 10)); return 0 if clear == 0 and policy == 10 else 1
if __name__ == '__main__': sys.exit(main(sys.argv))
