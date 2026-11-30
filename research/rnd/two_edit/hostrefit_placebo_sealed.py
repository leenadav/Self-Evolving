#!/usr/bin/env python3
"""Amendment H (draft): the attempt-matched host-refit placebo on a sealed pool, totals only (math lane).

Wraps the baselines lane's `hostrefit_placebo.py` (PR #344): `draw_task` and `cands` are imported UNCHANGED. Only
the inputs and outputs differ. The task set comes from --anatomy (tasks with fn >= 1), D3's rows come from --d3 (the
host_refit_mask.py output of the same pool), and the output holds totals only, with no per-task value. Modes:
'blind' (random training-clean site and width; the primary placebo) and 'siteblind' (random clean site, the
operator's width; descriptive). Seeds as in #344: Random("20261130:<tid>:<draw>:<mode>").

Per mode, over the draws: attempted, covered and wrong (mean and 90% range); the wrong rate, defined as mean wrong /
mean attempted; errored cells (a draw that raises, or a task with no D3 row, counts as not attempted);
and p_le, the share of draws whose wrong count is <= D3's wrong count (descriptive).

  python3 -B hostrefit_placebo_sealed.py --pool P --anatomy anatomy_P.json --d3 host_mask_P.json --out OUT [--draws 300]
  --placebo-dir DIR   the directory holding hostrefit_placebo.py (default: the baselines path in this repository)
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PDIR = os.path.join(HERE, "..", "..", "baselines", "agent_authored", "hostrefit_placebo")


def summarise(rows, d3_wrong):
    n = len(rows)
    q = lambda v, p: sorted(v)[min(n - 1, int(p * n))]  # noqa: E731
    att = [r["correct"] + r["wrong"] for r in rows]
    cov = [r["correct"] for r in rows]
    wr = [r["wrong"] for r in rows]
    m = lambda v: sum(v) / n  # noqa: E731
    return {"draws": n, "attempted_mean": m(att), "attempted_range90": [q(att, .05), q(att, .95)],
            "covered_mean": m(cov), "covered_range90": [q(cov, .05), q(cov, .95)],
            "wrong_mean": m(wr), "wrong_range90": [q(wr, .05), q(wr, .95)],
            "wrong_rate": (m(wr) / m(att)) if m(att) else None,
            "p_le": sum(w <= d3_wrong for w in wr) / n}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool")
    ap.add_argument("--anatomy")
    ap.add_argument("--d3")
    ap.add_argument("--out")
    ap.add_argument("--draws", type=int, default=300)
    ap.add_argument("--placebo-dir", default=DEFAULT_PDIR)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        s = summarise([{"correct": 3, "wrong": 1}, {"correct": 4, "wrong": 0}], 0)
        assert s["attempted_mean"] == 4 and s["wrong_rate"] == 0.125 and s["p_le"] == 0.5, s
        print("hostrefit_placebo_sealed self-test: ok")
        return 0
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    sys.path.insert(0, a.placebo_dir)
    import hostrefit_placebo as P  # noqa: E402  (unchanged #344 code)
    anat = json.load(open(a.anatomy))
    tids = sorted(t for t, r in anat.items() if r["fn"])
    d3 = json.load(open(a.d3))["tasks"]
    missing = [t for t in tids if t not in d3]  # a task with no D3 row counts as errored, not attempted
    d3 = {t: d3.get(t, {"abstain": True, "all": False, "train": False}) for t in tids}
    d3r = {"tasks": len(tids), "errored_cells": len(missing), "attempted": sum(not d3[t]["abstain"] for t in tids),
           "covered": sum(bool(d3[t]["all"]) for t in tids),
           "wrong": sum(bool(d3[t]["train"]) and not d3[t]["all"] for t in tids)}
    res = {"d3": d3r}
    for mode in ("blind", "siteblind"):
        rows, errors = [], 0
        for dr in range(a.draws):
            r = {"correct": 0, "wrong": 0}
            for t in tids:
                try:
                    o = P.draw_task(os.path.join(a.pool, t), mode,
                                    random.Random("%d:%s:%d:%s" % (P.SEED, t, dr, mode)))
                except Exception:
                    errors += 1  # an errored cell counts as not attempted
                    continue
                if o is not None:
                    r[o] += 1
            rows.append(r)
        res[mode] = dict(summarise(rows, d3r["wrong"]), errored_cells=errors)
    json.dump(res, open(a.out, "w"), indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
