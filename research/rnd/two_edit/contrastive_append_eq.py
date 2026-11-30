#!/usr/bin/env python3
"""Contrastive tightening, equality and small-set atoms only (math lane, M12; H-M-20).

contrastive_append.py (imported unchanged for the edit, the run and the summary) with one change: the candidate atoms
are `_u8(m, o) == v` (one value) and `_u8(m, o) in (...)` (2 or 3 values) only. Tightest ranges are dropped, because
a range read off the sample extremes is biased inward (RESULTS_CONTRASTIVE_APPEND.md, reading 2). The abstention rule
is unchanged: exactly one consistent atom per false-positive label, or the task abstains.

  python3 -B contrastive_append_eq.py run --pool DIR --anatomy ANATOMY.json --out OUT
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import contrastive_append as CA  # noqa: E402

_orig = CA.consistent


def consistent(pos, neg):
    return [a for a in _orig(pos, neg) if " <= " not in a]


CA.consistent = consistent


def self_test():
    pos = [bytes([1, 5]), bytes([1, 6])]
    assert consistent(pos, [bytes([2, 5])]) == ["_u8(m, 0) == 1"]
    assert consistent(pos, [bytes([1, 9])]) == ["_u8(m, 1) in (5, 6)"], consistent(pos, [bytes([1, 9])])
    print("contrastive_append_eq self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    sys.exit(CA.main())
