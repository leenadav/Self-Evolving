#!/usr/bin/env python3
"""Carry-over for a fresh pool (Amendment F, math lane): carryover.py's design with explicit inputs, temporary files
outside the script directory, and both use rules in one run.

Same blocks (chains sorted by id, 4 blocks of ceil(n/4)), same open set (tasks with `all` false in --open-from), same
promotion (host_refit_guard2.py on each block's false-negative tasks of --anatomy, after that block's USE step), same
placebo (carryover.placebo, seed 20261130). Arms: carry (no use-time guard), carry_g (use-time guard of
carryover_usetime.py: |C_t| >= 4 and at most 1/16 of C_t accepted), placebo, placebo_g, base. carry and carry_g share
one promoted list, so they differ only in the use rule. Every guard evaluation is logged with |C_t|.

  python3 -B carryover_f.py --pool P --open-from lib_replace_t_P.json --anatomy anatomy_e_P.json --out OUT
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import carryover as CO  # noqa: E402
import carryover_usetime as CU  # noqa: E402

ARMS = ("carry", "carry_g", "placebo", "placebo_g", "base")


def promote(pool, tids, anatomy):
    sub = {t: anatomy[t] for t in tids if anatomy[t]["fn"]}
    if not sub:
        return []
    with tempfile.TemporaryDirectory() as td:
        ti, to = os.path.join(td, "anat.json"), os.path.join(td, "out.json")
        json.dump(sub, open(ti, "w"))
        subprocess.run([sys.executable, "-B", os.path.join(HERE, "host_refit_guard2.py"), "run", "--pool", pool,
                        "--anatomy", ti, "--out", to], check=True, stdout=subprocess.DEVNULL)
        rows = json.load(open(to))["tasks"]
    out = []
    for tid in sorted(rows):
        if rows[tid].get("all"):
            _, dh, _ = CO.CD.module_parts(CO.TA.task(os.path.join(pool, tid)).src)
            for f in rows[tid]["fixes"]:
                at = f.split(":= ", 1)[1]
                if at not in [a for a, _ in out]:
                    out.append((at, dh))
    return out


def summary(rows, glog):
    s = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm and r["cycle"] >= 2]
        s[arm] = {"tasks_c2_4": len(rs), "correct_uses": sum(r["cover"] for r in rs),
                  "wrong_uses": sum(r["wrong"] for r in rs), "candidates": sum(r["candidates"] for r in rs)}
    for arm in ("carry_g", "placebo_g"):
        g = [x for x in glog if x["arm"] == arm and x["cycle"] >= 2]
        s[arm].update({"guard_evals": len(g), "admitted": sum(x["admit"] for x in g),
                       "rejected_size": sum(x["C"] < CU.CMIN for x in g),
                       "rejected_rate": sum(x["C"] >= CU.CMIN and not x["admit"] for x in g),
                       "C_admitted": sorted(x["C"] for x in g if x["admit"])})
    a, b = [r for r in rows if r["arm"] == "carry" and r["cycle"] >= 2], \
        {(r["task"]): r for r in rows if r["arm"] == "carry_g" and r["cycle"] >= 2}
    s["paired"] = {"wrong_removed": sum(r["wrong"] and not b[r["task"]]["wrong"] for r in a),
                   "correct_lost": sum(r["cover"] and not b[r["task"]]["cover"] for r in a),
                   "wrong_added": sum(b[r["task"]]["wrong"] and not r["wrong"] for r in a)}
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--anatomy")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        rows = [dict(arm=x, cycle=2, task="t", cover=x == "carry", wrong=False, candidates=1) for x in ARMS]
        s = summary(rows, [{"arm": "carry_g", "cycle": 2, "C": 0, "admit": False}])
        assert s["paired"] == {"wrong_removed": 0, "correct_lost": 1, "wrong_added": 0}
        assert s["carry_g"]["rejected_size"] == 1 and s["carry_g"]["rejected_rate"] == 0
        print("carryover_f self-test: ok")
        return 0
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    eng = CO.L.engines(a.pool)
    chain = {t: c for t, c, _ in eng}
    chains = sorted(set(chain.values()))
    size = math.ceil(len(chains) / 4)
    block = {c: i // size + 1 for i, c in enumerate(chains)}
    O = sorted(t for t, v in json.load(open(a.open_from))["tasks"].items() if not v["all"])
    anatomy = json.load(open(a.anatomy))
    carry, rows, glog = [], [], []
    for k in range(1, 5):
        tids = [t for t in O if block[chain[t]] == k]
        plac = CO.placebo(carry, k)
        ext = {"carry": carry, "carry_g": carry, "placebo": plac, "placebo_g": plac, "base": []}
        for arm in ARMS:
            for t in tids:
                n0 = len(CU.GLOG)
                if not ext[arm]:
                    r = {"cover": False, "wrong": False, "candidates": 0, "fixes": []}
                elif arm.endswith("_g"):
                    r = CU.use_step(os.path.join(a.pool, t), ext[arm])
                else:
                    r = CO.use_step(os.path.join(a.pool, t), ext[arm])
                for x in CU.GLOG[n0:]:
                    glog.append(dict(x, arm=arm, cycle=k, task=t))
                rows.append(dict(r, cycle=k, arm=arm, task=t, extras=len(ext[arm])))
        carry = carry + [x for x in promote(a.pool, tids, anatomy) if x[0] not in [y for y, _ in carry]]
    json.dump({"summary": summary(rows, glog), "rows": rows, "guard_log": glog,
               "blocks": {t: block[chain[t]] for t in O}}, open(a.out, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
