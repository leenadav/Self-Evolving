#!/usr/bin/env python3
"""Placebo for host-typed refit with a mask (math lane, M12): the control of Amendment D.

host_refit_mask.py with one change: the constants and the mask are read from the training probes with their LABELS
PERMUTED (a seeded shuffle of the label list over the same messages; seed "20261130:<task id>"). Locating the
blocking atom (the missed probes), the cleanliness check, the composition and the scoring keep the true labels,
exactly as in host_refit.py. So the placebo keeps the host's form and the operator's search, and removes only the
evidence the constants are read from. If it covers as much as the real operator, the form alone does the work.

  python3 -B host_refit_placebo.py run --pool DIR --anatomy ANATOMY.json --out OUT
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import host_refit as H  # noqa: E402
import host_refit_mask as HM  # noqa: E402  (installs the mask refit as H.refit)

SEED = 20261130
_mask_refit = H.refit
_run_task = H.run_task
_current = {"tid": ""}


def shuffled(probes, tid):
    labs = [y for _, y in probes]
    random.Random("%d:%s" % (SEED, tid)).shuffle(labs)
    return [(m, y) for (m, _), y in zip(probes, labs)]


def refit(src, probes, lab, missed):
    return _mask_refit(src, shuffled(probes, _current["tid"]), lab, missed)


def run_task(d, labs_hint=None):
    _current["tid"] = os.path.basename(os.path.normpath(d))
    return _run_task(d, labs_hint)


H.refit = refit
H.run_task = run_task


def self_test():
    pr = [(bytes([i]), "a" if i < 3 else "b") for i in range(6)]
    s = shuffled(pr, "t1")
    assert s == shuffled(pr, "t1") and sorted(y for _, y in s) == sorted(y for _, y in pr)
    assert [m for m, _ in s] == [m for m, _ in pr] and HM.KMIN == 4
    print("host_refit_placebo self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    sys.exit(H.main())
