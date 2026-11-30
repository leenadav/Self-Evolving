#!/usr/bin/env python3
"""Host-typed refit with the near-miss guard, |C| >= 4 required (math lane, M14 §6). Prereg: PREREG_HOST_REFIT_GUARD2.md.

host_refit_guard.py (imported unchanged) admitted a refit whose near-miss set C was empty; M14 §6 says an empty C is no
evidence. This script changes only the admission rule: a refit is admitted iff |C| >= CMIN (4) and the new atom holds
on at most RATE (1/16) of C. With --placebo, C is replaced by a seeded random sample, of the same size as the true
near-miss set, of ALL training probes not labelled L (seed "20261130:<task id>:<label>"), so the guard keeps its
size and threshold but loses its near-miss specificity. Training probes only; holdout only scores; no library.

  python3 -B host_refit_guard2.py run --pool DIR --anatomy ANATOMY.json --out OUT [--placebo]
"""
import ast
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import host_refit as H  # noqa: E402
import host_refit_guard as HG  # noqa: E402  (installs the guarded refit and run_task)

CMIN, RATE, SEED = 4, 1 / 16, 20261130
PLACEBO = "--placebo" in sys.argv
_ext_refit = HG._ext_refit
_tid = {"t": ""}


def contrast(src, probes, lab, ri, ai, new):
    ns = H.helper_ns(src)
    others = [ast.unparse(w) for r2, a2, w in H.rule_sites(src, lab) if r2 == ri and a2 != ai]
    C = [m for m, y in probes if y != lab and all(H.ev(o, ns, m) is True for o in others)]
    if PLACEBO:
        pool = [m for m, y in probes if y != lab]
        C = random.Random("%d:%s:%s" % (SEED, _tid["t"], lab)).sample(pool, min(len(C), len(pool)))
    return len(C), sum(1 for m in C if H.ev(new, ns, m) is True)


def refit(src, probes, lab, missed):
    fx, why = _ext_refit(src, probes, lab, missed)
    if fx is None:
        return fx, why
    ri, ai, new = fx
    n, hit = contrast(src, probes, lab, ri, ai, new)
    HG.LOG.append({"label": lab, "atom": new, "C": n, "hit": hit})
    if n < CMIN or hit / n > RATE:
        return None, "guard: |C|=%d, %d accepted" % (n, hit)
    return fx, None


H.refit = refit
_run = HG.run_task


def run_task(d, labs_hint=None):
    _tid["t"] = os.path.basename(os.path.normpath(d))
    return _run(d, labs_hint)


H.run_task = run_task


def self_test():
    src = ("LABELS = ('a', 'unknown')\n\ndef _u8(m, o):\n    if o >= len(m):\n        raise IndexError(o)\n"
           "    return m[o]\n\ndef classify(m):\n    try:\n        if _u8(m, 0) == 1 and _u8(m, 1) == 7:\n"
           "            return 'a'\n    except IndexError:\n        pass\n    return 'unknown'\n")
    pr = [(bytes([1, 8]), "a")] + [(bytes([1, 20 + i]), "unknown") for i in range(5)]
    if not PLACEBO:
        assert contrast(src, pr, "a", 0, 1, "_u8(m, 1) == 8") == (5, 0)
        assert contrast(src, pr[:3], "a", 0, 1, "_u8(m, 1) == 8") == (2, 0)
    print("host_refit_guard2 self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    sys.argv = [a for a in sys.argv if a != "--placebo"]
    sys.exit(H.main())
