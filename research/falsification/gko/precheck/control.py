#!/usr/bin/env python3
"""P3: control run of policy_precheck.py on the real E0 of one received tree, counts only (exit codes, never inputs).
Usage: control.py T_ART T_REBUILD_ART KNOWN_POLICY_CANDIDATE_ART NEUTRAL_CANDIDATE_ART. Expected: (rebuild of T, T) -> 0, (known policy-changing candidate, T) -> 10, and (a byte-different, E0-neutral candidate, T) -> 0.
Prints 'control: clear=<exit> policy=<exit> neutral=<exit> ok=<bool>'. E0_DIR must be set as for policy_precheck.py."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def code(c, t): return subprocess.run([sys.executable, os.path.join(HERE, 'policy_precheck.py'), c, t], stdin=subprocess.DEVNULL, capture_output=True, timeout=3600).returncode
def main(a):
    t, rb, pol, neu = a[1], a[2], a[3], a[4]
    clear, policy, neutral = code(rb, t), code(pol, t), code(neu, t); ok = clear == 0 and policy == 10 and neutral == 0
    print('control: clear=%d policy=%d neutral=%d ok=%s' % (clear, policy, neutral, ok)); return 0 if ok else 1
if __name__ == '__main__': sys.exit(main(sys.argv))
