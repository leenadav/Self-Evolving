#!/usr/bin/env python3
"""Cross-check: the fable-b0 numbers inside SEL-B's final.json must equal the pinned fable-b0 (PINS.md P1) output.

  python3 -I p1_check.py <final.json> <P1 result_final.json>

Compares TP, n, '!' FP and other FP per SEL-FINAL family and registered point. Exit 0 when all are equal, 1 otherwise
(then P1's numbers are the comparator, RULE.md s5)."""
import json
import sys

POINTS = ("tight", "strict", "mid", "wide", "balanced", "loose")
KEYS = ("tp", "n", "fpb", "fpo")


def main(mine_path, p1_path):
    mine = json.load(open(mine_path))["fable_b0"]["outer"]
    p1 = json.load(open(p1_path))
    p1 = p1[next(iter(p1))]["result"]                      # {menu: {"result": {fam: {...}}, "shuffled": ...}}
    diffs = 0
    for fam in sorted(p1):
        for p in POINTS:
            a = tuple(mine[p][fam][k] for k in KEYS)
            b = tuple(p1[fam]["outer"][p][fam][k] for k in KEYS)
            if a != b:
                diffs += 1
                print("DIFF %s %s SEL-B-run %s P1 %s" % (fam, p, a, b))
    print("p1_check: %d families x %d points, %d differences" % (len(p1), len(POINTS), diffs))
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
