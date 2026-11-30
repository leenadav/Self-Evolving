#!/usr/bin/env python3
"""Carry-over of promoted host-refit atoms across cycles on the public demo pool (math lane; Theorist's design
research/theory/CARRYOVER_DESIGN_PUBLIC_POOL.md). Prereg: PREREG_CARRYOVER.md.

Cycles: the 40 demo chains sorted by id, in 4 consecutive blocks of ceil(40/4) = 10; a task belongs to its chain's
block. Open set O: the tasks the frozen demo ladder leaves uncovered (all false in results/lib_replace_t.json).
The base arm is that ladder, so the extra atoms of an arm are tried LAST, only on O: a task the base ladder covers is
unchanged in every arm.

For cycle k = 1..4 and each arm, on the tasks of O in block k:
  USE step: label-decomposed clean search (lib_replace_d.py's rule: labels most errors first, a fix must remove the
  label's errors and add none) over the arm's extra atoms (promotion order) x the sites of the label's rule. A task is
  covered when every label is fixed; a cover is a USE; a WRONG cover passes training and fails the holdout.
  PROMOTE step (Carry, Unguarded only): run the host refit on the block's false-negative tasks (anatomy rows of
  results/open_anatomy.json): E3 = host_refit_guard2 logic, E2 = host_refit_ext logic. Each fix atom of a task with
  `all` true is promoted (with the helper definitions of its source engine): E3's into Carry, E2's into Unguarded.
  Placebo-size: before cycle k, as many atoms as Carry holds, made from Carry's atoms by a seeded permutation of their
  integer literals across atoms (seed 20261130); E4 admits none on demo (RESULTS_HOST_REFIT_GUARD2.md).
Base: no extra atoms (0 uses by construction). Holdout probes only score, except that promotion requires the
source task's holdout pass, as the design says.

  python3 -B carryover.py --pool DIR --out OUT
"""
import argparse
import ast
import json
import math
import os
import random
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cross_donor as CD  # noqa: E402
import lib_replace as LR  # noqa: E402
import lib_replace_d as LD  # noqa: E402
import library as L  # noqa: E402
import two_edit as TE  # noqa: E402

TA = L.TA
SEED = 20261130


def use_step(d, extras):
    t = TA.task(d)
    src = t.src
    E = LD.errors(src, t.probes)
    labs = sorted(set(E.values()), key=lambda x: (-sum(v == x for v in E.values()), x))
    fixes, cand = [], 0
    for lab in labs:
        rl = LD.rule_labels(src)
        st = [(ri, ai) for ri, ai in LR.sites(src) if rl[ri] == lab]
        rest = {i for i, v in E.items() if v != lab}
        done = False
        for at, dh in extras:
            for ri, ai in st:
                new = LR.replaced(src, ri, ai, at, dh)
                if new is None:
                    continue
                cand += 1
                try:
                    e2 = LD.errors(new, t.probes)
                except Exception:
                    continue
                if set(e2) <= rest:
                    src, E, done = new, e2, True
                    fixes.append("%s: r%d.a%d := %s" % (lab, ri, ai, at))
                    break
            if done:
                break
        if not done:
            return {"cover": False, "wrong": False, "candidates": cand, "fixes": fixes}
    ok = not E
    hold = ok and TE.holdout_ok(d, src)
    return {"cover": bool(hold), "wrong": ok and not hold, "candidates": cand, "fixes": fixes}


def promote(pool, tids, script, anatomy):
    """Run a frozen host-refit script on the false-negative tasks in tids; return [(atom, helpers)] of covered tasks."""
    sub = {t: anatomy[t] for t in tids if anatomy[t]["fn"]}
    if not sub:
        return []
    tmp_in = os.path.join(HERE, "results", "_carry_anat.json")
    tmp_out = os.path.join(HERE, "results", "_carry_out.json")
    json.dump(sub, open(tmp_in, "w"))
    subprocess.run([sys.executable, "-B", os.path.join(HERE, script), "run", "--pool", pool, "--anatomy", tmp_in,
                    "--out", tmp_out], check=True, stdout=subprocess.DEVNULL)
    rows = json.load(open(tmp_out))["tasks"]
    os.remove(tmp_in)
    os.remove(tmp_out)
    out = []
    for tid in sorted(rows):
        if rows[tid].get("all"):
            _, dh, _ = CD.module_parts(TA.task(os.path.join(pool, tid)).src)
            for f in rows[tid]["fixes"]:
                at = f.split(":= ", 1)[1]
                if at not in [a for a, _ in out]:
                    out.append((at, dh))
    return out


def placebo(carry, k):
    if not carry:
        return []
    lits = [re.findall(r"\b\d+\b", a) for a, _ in carry]
    flat = [x for ls in lits for x in ls]
    random.Random("%d:%d" % (SEED, k)).shuffle(flat)
    out, i = [], 0
    for (a, dh), ls in zip(carry, lits):
        parts = re.split(r"\b\d+\b", a)
        new = parts[0]
        for j in range(len(ls)):
            new += flat[i] + parts[j + 1]
            i += 1
        out.append((new, dh))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        p = placebo([("_u8(m, 4) == 7", {}), ("_u8(m, 9) == 3", {})], 1)
        assert sorted(re.findall(r"\b\d+\b", " ".join(x for x, _ in p))) == ["3", "4", "7", "9"]
        print("carryover self-test: ok")
        return 0
    eng = L.engines(a.pool)
    chain = {t: c for t, c, _ in eng}
    chains = sorted(set(chain.values()))
    size = math.ceil(len(chains) / 4)
    block = {c: i // size + 1 for i, c in enumerate(chains)}
    O = sorted(t for t, v in json.load(open(os.path.join(HERE, "results", "lib_replace_t.json")))["tasks"].items()
               if not v["all"])
    anatomy = json.load(open(os.path.join(HERE, "results", "open_anatomy.json")))
    arms = {"carry": [], "unguarded": [], "placebo": [], "base": []}
    rows = []
    for k in range(1, 5):
        tids = [t for t in O if block[chain[t]] == k]
        arms["placebo"] = placebo(arms["carry"], k)
        for arm in ("carry", "unguarded", "placebo", "base"):
            for t in tids:
                r = use_step(os.path.join(a.pool, t), arms[arm]) if arms[arm] else \
                    {"cover": False, "wrong": False, "candidates": 0, "fixes": []}
                rows.append(dict(r, cycle=k, arm=arm, task=t, extras=len(arms[arm])))
                print(json.dumps(rows[-1]), flush=True)
        arms["carry"] += [x for x in promote(a.pool, tids, "host_refit_guard2.py", anatomy) if x[0] not in
                          [y for y, _ in arms["carry"]]]
        arms["unguarded"] += [x for x in promote(a.pool, tids, "host_refit_ext.py", anatomy) if x[0] not in
                              [y for y, _ in arms["unguarded"]]]
        print(json.dumps({"after_cycle": k, "carry": [x for x, _ in arms["carry"]],
                          "unguarded": [x for x, _ in arms["unguarded"]]}), flush=True)
    summ = {}
    for arm in ("carry", "unguarded", "placebo", "base"):
        rs = [r for r in rows if r["arm"] == arm]
        summ[arm] = {"uses_c2_4": sum(r["cover"] for r in rs if r["cycle"] >= 2),
                     "uses_c4": sum(r["cover"] for r in rs if r["cycle"] == 4),
                     "wrong_c2_4": sum(r["wrong"] for r in rs if r["cycle"] >= 2),
                     "candidates_c2_4": sum(r["candidates"] for r in rs if r["cycle"] >= 2)}
    json.dump({"summary": summ, "rows": rows, "blocks": {t: block[chain[t]] for t in O}}, open(a.out, "w"), indent=1)
    print(json.dumps(summ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
