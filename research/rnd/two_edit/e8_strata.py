#!/usr/bin/env python3
"""Amendment E, addendum E-A1 (E.8): E2's accepted and wrong refits by near-miss stratum (math lane; text from the
Theorist's I3 note, CF ruling of 30 Nov). Reads only E's outputs: refit_ext_P.json (E2) and refit_guard_P.json (E3).

A task counts if E2 accepts a refit on it (not abstained). Its |C| comes from E3's guard log, which evaluates the same
refit atoms (E3 = E2's refit plus the guard): the task's |C| is the MINIMUM |C| over the labels E3 logged. The script
asserts that each logged atom equals E2's fix atom for that label, and aborts otherwise; a task E2 accepts with no E3
guard entry (no C computed) is excluded from both strata and counted as "no_c". Strata: S0 is |C| < 4 (|C| = 0
included), S1 is |C| >= 4. Per stratum:
accepted (E2) and wrong (train true, all false). Several files of one pool may be passed (shards); a pooled run takes
both pools' files. Counts below 2 accepted are shown as "<2" in the release, a rule the release applies over both
pools, not this script.

  python3 -B e8_strata.py --ext refit_ext_P.json [...] --guard refit_guard_P.json [...] --out e8_P.json
"""
import argparse
import json
import sys


def strata(ext, guard):
    out = {"S0": {"accepted": 0, "wrong": 0}, "S1": {"accepted": 0, "wrong": 0}, "no_c": 0}
    for tid, r in sorted(ext.items()):
        if r.get("abstain") or not r.get("fixes"):
            continue
        fx = {f.split(":", 1)[0]: f.split(":= ", 1)[1] for f in r["fixes"]}
        g = guard.get(tid, {}).get("guard") or []
        if not g:
            out["no_c"] += 1
            continue
        for x in g:
            assert x["label"] in fx and fx[x["label"]] == x["atom"], (tid, x, fx)
        s = "S0" if min(x["C"] for x in g) < 4 else "S1"
        out[s]["accepted"] += 1
        out[s]["wrong"] += bool(r.get("train")) and not r.get("all")
    return out


def load(paths):
    d = {}
    for p in paths:
        t = json.load(open(p))["tasks"]
        assert not set(t) & set(d), "task in two shards"
        d.update(t)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext", nargs="+")
    ap.add_argument("--guard", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        ext = {"a": {"train": True, "all": False, "fixes": ["x: r1.a1 := A"]},
               "b": {"train": True, "all": True, "fixes": ["x: r1.a1 := B", "y: r2.a1 := B"]},
               "c": {"abstain": True, "fixes": []}}
        guard = {"a": {"guard": [{"label": "x", "atom": "A", "C": 0, "hit": 0}]},
                 "b": {"guard": [{"label": "x", "atom": "B", "C": 9, "hit": 0}, {"label": "y", "atom": "B", "C": 5,
                                                                                "hit": 0}]}}
        s = strata(ext, guard)
        assert s == {"S0": {"accepted": 1, "wrong": 1}, "S1": {"accepted": 1, "wrong": 0}, "no_c": 0}, s
        guard["b"]["guard"][1]["atom"] = "Z"
        try:
            strata(ext, guard)
            raise SystemExit("atom mismatch not caught")
        except AssertionError:
            pass
        print("e8_strata self-test: ok")
        return 0
    json.dump(strata(load(a.ext), load(a.guard)), open(a.out, "w"), indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
