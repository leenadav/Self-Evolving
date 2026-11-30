#!/usr/bin/env python3
"""Terms of the external retention rule H(p*s - c - h) > D for the two_edit primitive library, from demo results only.

Reads research/rnd/two_edit/results/library.json (public demo pool). Unit: candidate checks. Prints p, the library's
spend on covered and uncovered tasks, the per-task upkeep c, the cost per solved task, and the effect of a rank cap.
Usage: retention_terms.py [--cap N] | --self-test.  Standard library only, Python 3.9 syntax.
"""
import argparse
import json
import os
import statistics
import sys

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "two_edit", "results", "library.json")
DEMO_TASKS = 160


def terms(tasks, n_all, cap=None):
    cov, unc = [], []
    for t in tasks.values():
        f = t["freq"]
        if f.get("train") and (cap is None or f["rank"] <= cap):
            cov.append((f["rank"], bool(f.get("all"))))
        else:
            spent = t["evaluated"] if cap is None else min(cap, t["n_cand"])
            unc.append(spent)
    spent_cov = sum(r for r, _ in cov)
    spent_unc = sum(unc)
    solved = sum(1 for _, ok in cov if ok)
    return {
        "open": len(tasks), "covered_train": len(cov), "covered_holdout": solved,
        "p_per_task": round(solved / n_all, 4),
        "median_rank_covered": statistics.median([r for r, _ in cov]) if cov else None,
        "checks_on_covered": spent_cov, "checks_on_uncovered": spent_unc,
        "share_on_uncovered": round(spent_unc / (spent_cov + spent_unc), 3),
        "c_per_task": round(spent_unc / n_all, 1),
        "checks_per_solved": round((spent_cov + spent_unc) / solved, 1) if solved else None,
    }


def _self_test():
    toy = {"a": {"freq": {"train": True, "all": True, "rank": 5}, "evaluated": 50, "n_cand": 100},
           "b": {"freq": {"train": False}, "evaluated": 100, "n_cand": 100},
           "c": {"freq": {"train": True, "all": False, "rank": 60}, "evaluated": 60, "n_cand": 100}}
    r = terms(toy, 10)
    assert r["covered_holdout"] == 1 and r["checks_on_uncovered"] == 100 and r["checks_per_solved"] == 165.0, r
    r = terms(toy, 10, cap=10)
    assert r["covered_train"] == 1 and r["checks_on_uncovered"] == 20 and r["checks_per_solved"] == 25.0, r
    print("retention_terms self-test: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cap", type=int)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        _self_test()
        return 0
    with open(LIB) as fh:
        tasks = json.load(fh)["tasks"]
    print(json.dumps(terms(tasks, DEMO_TASKS, a.cap), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
