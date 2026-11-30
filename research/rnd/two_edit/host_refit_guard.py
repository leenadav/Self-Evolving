#!/usr/bin/env python3
"""Host-typed refit with a contrastive guard (math lane, M14 §5). Prereg: PREREG_HOST_REFIT_GUARD.md.

host_refit_ext.py (imported unchanged: constant, mask, offset-shift and enum refits, cleanliness, composition,
scoring) with one admission test added to EVERY refit it proposes. Let the blocking atom sit in rule r of label L.
The contrast set C is the training probes NOT labelled L that satisfy every OTHER atom of rule r (the near-misses that
only the blocking atom could tell apart). The refit is admitted only if the new atom holds on at most 1/16 of C
(|C| = 0 counts as rate 0 and is admitted). Otherwise the task abstains. Agreement with positives is evidence only
in proportion to what the atom excludes (M14 §5). Training probes only; holdout only scores; no library.

  python3 -B host_refit_guard.py run --pool DIR --anatomy results/open_anatomy.json --out OUT
"""
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import host_refit as H  # noqa: E402
import host_refit_ext as HX  # noqa: E402  (installs the extended refit as H.refit)

_ext_refit = H.refit
RATE = 1 / 16
LOG = []


def contrast(src, probes, lab, ri, ai, new):
    ns = H.helper_ns(src)
    others = [ast.unparse(w) for r2, a2, w in H.rule_sites(src, lab) if r2 == ri and a2 != ai]
    C = [m for m, y in probes if y != lab and all(H.ev(o, ns, m) is True for o in others)]
    hit = sum(1 for m in C if H.ev(new, ns, m) is True)
    return len(C), hit


def refit(src, probes, lab, missed):
    fx, why = _ext_refit(src, probes, lab, missed)
    if fx is None:
        return fx, why
    ri, ai, new = fx
    n, hit = contrast(src, probes, lab, ri, ai, new)
    LOG.append({"label": lab, "atom": new, "C": n, "hit": hit})
    if n and hit / n > RATE:
        return None, "guard: %d of %d near-misses accepted" % (hit, n)
    return fx, None


H.refit = refit
_run = H.run_task


def run_task(d, labs_hint=None):
    del LOG[:]
    r = _run(d, labs_hint)
    r["guard"] = list(LOG)
    return r


H.run_task = run_task


def self_test():
    src = ("LABELS = ('a', 'b', 'unknown')\n\ndef _u8(m, o):\n    if o >= len(m):\n        raise IndexError(o)\n"
           "    return m[o]\n\ndef classify(m):\n    try:\n        if _u8(m, 0) == 1 and _u8(m, 1) == 7:\n"
           "            return 'a'\n    except IndexError:\n        pass\n    return 'unknown'\n")
    pr = [(bytes([1, 8]), "a"), (bytes([1, 9]), "unknown"), (bytes([2, 8]), "unknown")]
    assert contrast(src, pr, "a", 0, 1, "_u8(m, 1) == 8") == (1, 0)
    assert contrast(src, pr, "a", 0, 1, "_u8(m, 1) >= 8") == (1, 1)
    print("host_refit_guard self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    sys.exit(H.main())
