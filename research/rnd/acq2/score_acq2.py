"""ACQ-2 scorer: the audited ACQ-1 scorer (acq1/score.py, sha256 checked at import) with the ACQ-2 constants.

  python3 -B score_acq2.py --tasks TASKS.json --k-table k_table.json --out scores.json   (the key holder)
  python3 -B score_acq2.py --self-test

What differs from ACQ-1, and nothing else does:
- CAP = 128: every planner report must carry budget 128. Censored calls are 128.
- The frozen L5 arms (names starting "L5-") keep their cap of 64 (#254): their reports must carry budget 64 and are
  censored at 64. Comparisons with them use min(calls, 64) on both sides (PREREG_ACQ2 §4).
- P's k schedule per task is GRID ∪ {k_t}, with GRID = (1, 2, 4, ..., 128) and k_t from the k-table. P's calls are
  the smallest k of that schedule whose run found the site, exactly as in ACQ-1.
- The k-table is a harness record. Each task's entry must equal H_t recomputed from the bundle (h_table.h_of), and
  every planner report (one with a "unit" field) must state the same H. Otherwise the task is invalid, released as
  the arm name only (H3). The released row adds k_t, which is label-free.
The primary sign test and the secondaries are computed from the released calls by PREREG_ACQ2 §4. This file only
produces the per-task calls."""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ACQ1 = os.path.join(HERE, "..", "acq1")
sys.path.insert(0, ACQ1)
sys.path.insert(0, HERE)
ACQ1_SCORE_SHA256 = "7a1c3301dd8f68ea6f506ff4acd5912fec3c90ae7b7744ab3d9f630539aa5e7d"
with open(os.path.join(ACQ1, "score.py"), "rb") as _f:
    if hashlib.sha256(_f.read()).hexdigest() != ACQ1_SCORE_SHA256:
        raise SystemExit("acq1/score.py is not the audited scorer")
import score as S1  # noqa: E402
import h_table  # noqa: E402

CAP = 128
GRID = (1, 2, 4, 8, 16, 32, 64, 128)
L5_PREFIX = "L5-"  # the frozen L5 arms (#254) keep their own cap of 64
L5_CAP = 64


def score(tasks, ktable, diagnostics=False):
    out = []
    for t in tasks:
        entry = ktable.get(t["task"])
        kt = entry["k"] if isinstance(entry, dict) else None
        S1.KS = tuple(sorted(set(GRID) | ({kt} if isinstance(kt, int) else set())))
        main = {a: r for a, r in t["reports"].items() if not a.startswith(L5_PREFIX)}
        l5 = {a: r for a, r in t["reports"].items() if a.startswith(L5_PREFIX)}
        S1.CAP = CAP
        row = S1.score([dict(t, reports=main)], diagnostics)[0]
        if l5 and row["valid"]:
            S1.CAP = L5_CAP  # the L5 arm stays frozen at its own cap (#254)
            r5 = S1.score([dict(t, reports=l5)], diagnostics)[0]
            S1.CAP = CAP
            row = r5 if not r5["valid"] else dict(row, arms=dict(row["arms"], **r5["arms"]))
        why = None
        h = h_table.h_of(t["bundle"])
        if not isinstance(entry, dict) or entry.get("H") != h or kt != h_table.k_of(h):
            why, arm = "k-table entry differs from the bundle's H", "k-table"
        elif row["valid"]:
            for arm, runs in sorted(t["reports"].items()):
                for r in runs:
                    with open(r["report"]) as f:
                        rep = json.load(f)
                    if isinstance(rep, dict) and "unit" in rep and rep.get("H") != h:
                        why = "a planner report's H differs from the bundle's"
                        break
                if why:
                    break
        if why:
            row = {"task": t["task"], "valid": False, "invalid_arm": arm, "arms": {}}
            if diagnostics:
                row["reason"] = why
        elif row["valid"]:
            row["k_t"] = kt
        out.append(row)
    return out


def sha256_self():
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def self_test():
    d = tempfile.mkdtemp()
    try:
        b = os.path.join(d, "b")
        h_table.write_bundle(b, h_table.ENGINE, h_table.TRAFFIC)
        H = h_table.h_of(b)  # 3 sites, so k_t = 3, which is off the grid
        kp = os.path.join(d, "key.json")
        with open(kp, "w") as f:
            json.dump({"traffic_gap_indices": [2, 3]}, f)  # the gap sits at line 7
        labels = [{"id": "t%d" % (i % 5), "hex": h_table.TRAFFIC[i % 5].hex(), "label": None} for i in range(CAP)]
        with open(os.path.join(b, "labels.json"), "w") as f:
            json.dump(labels, f)
        work = os.path.join(d, "pw")
        for k in sorted(set(GRID) | {3}):
            os.makedirs(os.path.join(work, "k%d" % k, "in"))
            with open(os.path.join(work, "k%d" % k, "labels.jsonl"), "w") as f:
                for j in range(k):
                    f.write(json.dumps({"input_id": "l%04d" % j, "label": "none"}) + "\n")
                    with open(os.path.join(work, "k%d" % k, "in", "l%04d.bin" % j), "wb") as g:
                        g.write(h_table.TRAFFIC[j % 5])
        lg = os.path.join(d, "log.jsonl")
        with open(lg, "w") as f:
            f.write(json.dumps({"n": 1, "hex": "0205", "label": "b"}) + "\n")
            f.write(json.dumps({"n": 2, "hex": "020b", "label": "b"}) + "\n")

        def rp(name, obj):
            p = os.path.join(d, name + ".json")
            with open(p, "w") as f:
                json.dump(obj, f)
            return p
        planner = {"schema": "acq1-report/1", "unit": "site", "budget": CAP, "H": H, "found": {"call": 2, "line": 7}}
        l5 = {"schema": "acq1-report/1", "budget": L5_CAP, "found": {"call": 2, "line": 7}, "policy": "A"}
        runs = [{"k": k, "sites": [[[7, 7]]] if k >= 3 else []} for k in sorted(set(GRID) | {3})]
        P = {"schema": "acq1-passive/1", "runs": runs}
        P_grid_only = {"schema": "acq1-passive/1", "runs": [r for r in runs if r["k"] != 3]}

        def task(name, reports):
            return {"task": name, "key": kp, "bundle": b, "reports": reports}
        good = {"A-pool": [{"report": rp("ap", planner), "log": lg}], "L5-A": [{"report": rp("l5", l5), "log": lg}],
                "P": [{"report": rp("p", P), "work": work}]}
        old = dict(planner, budget=64)
        tasks = [task("good", good),
                 task("cap64", dict(good, **{"A-pool": [{"report": rp("old", old), "log": lg}]})),
                 task("noKt", dict(good, P=[{"report": rp("pg", P_grid_only), "work": work}])),
                 task("badH", dict(good, **{"A-pool": [{"report": rp("bh", dict(planner, H=H + 1)), "log": lg}]})),
                 task("badTable", good),
                 task("l5at128", dict(good, **{"L5-A": [{"report": rp("l5b", dict(l5, budget=CAP)), "log": lg}]}))]
        kt = {n: {"H": H, "k": h_table.k_of(H)} for n in ("good", "cap64", "noKt", "badH", "l5at128")}
        kt["badTable"] = {"H": H + 5, "k": H + 5}
        r = {x["task"]: x for x in score(tasks, kt)}
        g = r["good"]
        assert g["valid"] and g["k_t"] == 3, g
        assert g["arms"]["A-pool"] == [{"calls": 2, "censored": False}], g
        assert g["arms"]["L5-A"] == [{"calls": 2, "censored": False}], g
        assert g["arms"]["P"] == [{"calls": 3, "censored": False}], g  # found first at the off-grid k_t = 3
        for n, arm in (("cap64", "A-pool"), ("noKt", "P"), ("badH", "A-pool"), ("badTable", "k-table"),
                       ("l5at128", "L5-A")):
            assert r[n] == {"task": n, "valid": False, "invalid_arm": arm, "arms": {}}, (n, r[n])
        assert set(g) == {"task", "valid", "arms", "k_t"}, g
        rd = {x["task"]: x for x in score(tasks, kt, diagnostics=True)}
        assert "cap" in rd["cap64"]["reason"] and "schedule" in rd["noKt"]["reason"], rd
        assert "planner" in rd["badH"]["reason"] and "k-table" in rd["badTable"]["reason"], rd
        cens = {"schema": "acq1-passive/1", "runs": [{"k": k, "sites": []} for k in sorted(set(GRID) | {3})]}
        r2 = score([task("c", {"P": [{"report": rp("pc", cens), "work": work}]})], {"c": kt["good"]})[0]
        assert r2["arms"]["P"] == [{"calls": 128, "censored": True}], r2  # censored at the ACQ-2 cap
        ln = os.path.join(d, "logn.jsonl")
        with open(ln, "w") as f:
            f.write(json.dumps({"n": 1, "hex": "0205", "label": "b"}) + "\n")
        miss = dict(l5, found=None)
        r3 = score([task("l5c", {"L5-A": [{"report": rp("l5n", miss), "log": ln}]})], {"l5c": kt["good"]})[0]
        assert r3["arms"]["L5-A"] == [{"calls": 64, "censored": True}], r3  # L5 is censored at its own cap
        print("score_acq2 self-test: ok")
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks")
    ap.add_argument("--k-table")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--diagnostics", action="store_true", help="adds reasons, purity, n_gap; never in a release")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    with open(a.tasks) as f:
        tasks = json.load(f)
    with open(a.k_table) as f:
        kt = json.load(f)["tasks"]
    res = {"schema": "acq2-scores/1", "scorer_sha256": sha256_self(), "acq1_scorer_sha256": ACQ1_SCORE_SHA256,
           "tasks": score(tasks, kt, a.diagnostics)}
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
