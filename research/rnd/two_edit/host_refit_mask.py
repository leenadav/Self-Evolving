#!/usr/bin/env python3
"""Host-typed refit with a low-bit mask (math lane, M12). Prereg: PREREG_HOST_REFIT_MASK.md.

host_refit.py (imported; its run, cleanliness check and composition are unchanged) abstains when the blocking atom's
difference takes more than 3 values on the label's training probes. RESULTS_HOST_REFIT.md, reading 3: a masked field
gives differences that are flags times a power of two, so they agree in their low k bits. This script changes one
thing: for a blocking atom `A == B` with B not a constant, when the difference D = (A) - (B) takes more than 3 values,
let v0 be its smallest value and k the smallest number of trailing zero bits of (v - v0) over the other values v.
If k >= 4, the atom becomes `((A) - (B)) & (2**k - 1) == (v0 & (2**k - 1))`; otherwise the task abstains as before.
Everything is read from the host atom and the training probes; no library is read. Holdout probes only score.

  python3 -B host_refit_mask.py run --pool DIR --anatomy results/open_anatomy.json --out OUT
"""
import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import host_refit as H  # noqa: E402

_orig = H.refit
KMIN = 4


def tz(x):
    return (x & -x).bit_length() - 1


def refit(src, probes, lab, missed):
    fx, why = _orig(src, probes, lab, missed)
    if fx is not None or not (why or "").startswith("values ") or why == "values unreadable":
        return fx, why
    ns = H.helper_ns(src)
    st = H.rule_sites(src, lab)
    for ri, ai, v in st:
        if not (isinstance(v, ast.Compare) and len(v.ops) == 1 and isinstance(v.ops[0], ast.Eq)):
            continue
        if isinstance(v.comparators[0], ast.Constant):
            continue
        txt = ast.unparse(v)
        if not all(H.ev(txt, ns, m) in (False, None) for m in missed):
            continue
        expr = "(%s) - (%s)" % (ast.unparse(v.left), ast.unparse(v.comparators[0]))
        vals = sorted({H.ev(expr, ns, m) for m, y in probes if y == lab})
        if None in vals:
            return None, why
        v0 = vals[0]
        k = min(tz(x - v0) for x in vals[1:])
        if k < KMIN:
            return None, "%s; mask k=%d" % (why, k)
        mask = (1 << k) - 1
        return (ri, ai, "%s & %d == %d" % (expr, mask, v0 & mask)), None
    return None, why


H.refit = refit


def self_test():
    assert tz(256) == 8 and tz(48) == 4
    src = ("LABELS = ('a', 'unknown')\n\ndef _u8(m, o):\n    if o >= len(m):\n        raise IndexError(o)\n"
           "    return m[o]\n\ndef classify(m):\n    try:\n        if _u8(m, 0) == 1 and _u8(m, 1) == len(m):\n"
           "            return 'a'\n    except IndexError:\n        pass\n    return 'unknown'\n")
    pr = [(bytes([1, 3 + 16 * f, 0]), "a") for f in range(5)]
    fx, why = refit(src, pr, "a", [p[0] for p in pr[1:]])
    assert fx == (0, 1, "(_u8(m, 1)) - (len(m)) & 15 == 0"), (fx, why)
    print("host_refit_mask self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    sys.exit(H.main())
