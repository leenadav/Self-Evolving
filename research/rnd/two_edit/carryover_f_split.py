#!/usr/bin/env python3
"""Amendment F, addendum F-A1: split carryover_f.py's guard rejections by |C_t| (math lane, after the CF's 30 Nov note).

carryover_f.py counts every rejection with |C_t| >= 4 as `rejected_rate`. For 4 <= |C_t| <= 15 the 1/16 threshold
admits only zero accepted near-misses, so those rejections test zero-accept, not the rate. This post-processing reads
the per-evaluation guard log of carryover_f.py's output and, for carry_g and placebo_g in cycles 2 to 4, counts:
  rejected_size:        |C_t| < 4
  rejected_zero_accept: 4 <= |C_t| <= 15 and hit >= 1
  rejected_rate:        |C_t| >= 16 and hit > |C_t| / 16
and the paired counts of carry's wrong uses removed under carry_g, by the reason of the carry_g rejection on that task
(a task whose carry_g evaluations include several rejections takes the reason of the first one logged). It reads only
the output file and writes counts. Consistency asserts abort the run on any evaluation whose (|C_t|, hit, admit)
contradicts the guard, and on a task id repeated within an arm; `unlogged` is released, and nonzero means the pairing
is not reportable.

  python3 -B carryover_f_split.py --in carry_f_P.json --out carry_f_split_P.json
"""
import argparse
import json
import sys


def reason(g):
    c, h = g["C"], g["hit"]
    if g["admit"]:
        assert c >= 4 and h <= c / 16, g
        return None
    if c < 4:
        return "size"
    if c <= 15:
        assert h >= 1, g
        return "zero_accept"
    assert h > c / 16, g
    return "rate"


def split(d):
    out = {}
    for arm in ("carry_g", "placebo_g"):
        g = [x for x in d["guard_log"] if x["arm"] == arm and x["cycle"] >= 2]
        rs = [reason(x) for x in g]
        out[arm] = {"rejected_size": rs.count("size"), "rejected_zero_accept": rs.count("zero_accept"),
                    "rejected_rate": rs.count("rate"), "admitted": rs.count(None)}
    rc = [r for r in d["rows"] if r["arm"] == "carry" and r["cycle"] >= 2]
    rg = [r for r in d["rows"] if r["arm"] == "carry_g" and r["cycle"] >= 2]
    carry = {r["task"]: r for r in rc}
    gd = {r["task"]: r for r in rg}
    assert len(carry) == len(rc) and len(gd) == len(rg) and set(carry) == set(gd), "task ids not unique per arm"
    first = {}
    for x in d["guard_log"]:
        if x["arm"] == "carry_g" and x["cycle"] >= 2 and not x["admit"]:
            first.setdefault(x["task"], reason(x))
    w = {"size": 0, "zero_accept": 0, "rate": 0, "unlogged": 0}
    for t, r in carry.items():
        if r["wrong"] and not gd[t]["wrong"]:
            w[first.get(t, "unlogged")] += 1
    out["wrong_removed_by_reason"] = w
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        assert [reason({"admit": False, "C": c, "hit": h}) for c, h in ((0, 0), (4, 1), (15, 1), (16, 2))] == [
            "size", "zero_accept", "zero_accept", "rate"]
        for bad in ({"admit": False, "C": 6, "hit": 0}, {"admit": False, "C": 32, "hit": 2},
                    {"admit": True, "C": 3, "hit": 0}, {"admit": True, "C": 8, "hit": 1}):
            try:
                reason(bad)
                raise SystemExit("assert missed %r" % bad)
            except AssertionError:
                pass
        dup = {"guard_log": [], "rows": [{"arm": "carry", "cycle": 2, "task": "t", "wrong": False}] * 2 +
               [{"arm": "carry_g", "cycle": 2, "task": "t", "wrong": False}]}
        try:
            split(dup)
            raise SystemExit("duplicate task not caught")
        except AssertionError:
            pass
        d = {"guard_log": [{"arm": "carry_g", "cycle": 2, "task": "t", "C": 20, "hit": 3, "admit": False}],
             "rows": [{"arm": "carry", "cycle": 2, "task": "t", "wrong": True},
                      {"arm": "carry_g", "cycle": 2, "task": "t", "wrong": False}]}
        s = split(d)
        assert s["wrong_removed_by_reason"]["rate"] == 1 and s["carry_g"]["rejected_rate"] == 1
        print("carryover_f_split self-test: ok")
        return 0
    json.dump(split(json.load(open(a.inp))), open(a.out, "w"), indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
