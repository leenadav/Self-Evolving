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
the output file and writes counts.

  python3 -B carryover_f_split.py --in carry_f_P.json --out carry_f_split_P.json
"""
import argparse
import json
import sys


def reason(g):
    if g["admit"]:
        return None
    if g["C"] < 4:
        return "size"
    if g["C"] <= 15:
        return "zero_accept"
    return "rate"


def split(d):
    out = {}
    for arm in ("carry_g", "placebo_g"):
        g = [x for x in d["guard_log"] if x["arm"] == arm and x["cycle"] >= 2]
        rs = [reason(x) for x in g]
        out[arm] = {"rejected_size": rs.count("size"), "rejected_zero_accept": rs.count("zero_accept"),
                    "rejected_rate": rs.count("rate"), "admitted": rs.count(None)}
    carry = {r["task"]: r for r in d["rows"] if r["arm"] == "carry" and r["cycle"] >= 2}
    gd = {r["task"]: r for r in d["rows"] if r["arm"] == "carry_g" and r["cycle"] >= 2}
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
        assert [reason({"admit": False, "C": c}) for c in (0, 4, 15, 16)] == ["size", "zero_accept", "zero_accept",
                                                                              "rate"]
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
