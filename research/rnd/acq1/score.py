"""ACQ-1 custody scorer: a pure function of each task's key.json, its visible bundle and the arm reports.

  python3 -B score.py --tasks TASKS.json --out scores.json        (run by the protocol falsifier, the key holder)
  python3 -B score.py --self-test

TASKS.json lists one entry per task:
  {"task": ID, "key": PATH/key.json, "bundle": PATH, "reports": {ARM: [REPORT, ...]}}

- A planner report is `acq1-report/1`. Its `found.call` is the call at which it reported its site.
- A P report is `acq1-passive/1`, a list of {"k": n_L, "sites": [[line, ...] per gap, rank order]}.

**The key site.** It is the line of T's decisive comparison on the key's gap inputs (`traffic_gap_indices` of the
traffic). The decisive comparison is the last one evaluated, from the same tracer the planner uses on T, which is not
part of the key. The modal line is the key site. Its share among the gap inputs is reported as `purity`.

**A reported site is correct** when it lies within 3 lines of the key site, the G-KO site rule.

**Calls to the first correct site:**
- a planner: `found.call` if its site is correct, else censored;
- P: the smallest k whose report has the key site among the top-3 sites of a top-10 gap, else censored.

The output holds per-task numbers only: calls, censoring, purity, n_gap. No key field is copied out."""
import argparse
import collections
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tracer import Traced  # noqa: E402

WITHIN = 3


def read_jsonl(p):
    with open(p) as f:
        return [json.loads(x) for x in f if x.strip()]


def key_site(key, bundle):
    with open(os.path.join(bundle, "engine.py")) as f:
        t = Traced(f.read())
    traffic = read_jsonl(os.path.join(bundle, "inputs", "traffic.jsonl"))
    lines = collections.Counter()
    for i in key.get("traffic_gap_indices") or []:
        _, tr = t.run(bytes.fromhex(traffic[i]["hex"]))
        if tr:
            lines[t.lines[tr[-1][0]]] += 1
    if not lines:
        return None, 0.0, 0
    line, n = sorted(lines.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    return line, n / float(sum(lines.values())), sum(lines.values())


def near(line, site):
    """A line, or a [start, end] span, within WITHIN lines of the key site."""
    if line is None or site is None:
        return False
    lo, hi = (line[0], line[-1]) if isinstance(line, (list, tuple)) else (line, line)
    return lo - WITHIN <= int(site) <= hi + WITHIN


def calls_to_site(rep, site):
    if rep.get("schema") == "acq1-report/1":
        f = rep.get("found")
        return (f["call"], False) if f and near(f.get("line"), site) else (rep.get("budget"), True)
    if rep.get("schema") == "acq1-passive/1":
        for row in sorted(rep["runs"], key=lambda r: r["k"]):
            if any(near(ln, site) for gap in row["sites"][:10] for ln in gap[:3]):
                return row["k"], False
        return max([r["k"] for r in rep["runs"]] or [0]), True
    raise ValueError("unknown report schema %r" % rep.get("schema"))


def score(tasks):
    out = []
    for t in tasks:
        with open(t["key"]) as f:
            key = json.load(f)
        site, purity, n_gap = key_site(key, t["bundle"])
        row = {"task": t["task"], "purity": round(purity, 4), "n_gap": n_gap, "site_found": site is not None,
               "arms": {}}
        for arm, paths in sorted(t["reports"].items()):
            res = []
            for p in paths:
                with open(p) as f:
                    c, cens = calls_to_site(json.load(f), site)
                res.append({"calls": c, "censored": cens})
            row["arms"][arm] = res
        out.append(row)
    return out


def sha256_self():
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def self_test():
    """Synthetic keys only: a tiny engine, traffic and a key written here, never a generator key."""
    d = tempfile.mkdtemp()
    try:
        b = os.path.join(d, "b")
        os.makedirs(os.path.join(b, "inputs"))
        with open(os.path.join(b, "engine.py"), "w") as f:
            f.write("def classify(d):\n"
                    "    if len(d) < 2:\n"
                    "        return None\n"
                    "    if d[0] == 1:\n"
                    "        return 'a'\n"
                    "    if d[0] == 2:\n"
                    "        if d[1] <= 10:\n"
                    "            return 'b'\n"
                    "        return None\n"
                    "    return None\n")
        traffic = [bytes([1, 0]), bytes([2, 5]), bytes([2, 11]), bytes([2, 12]), bytes([3, 0])]
        with open(os.path.join(b, "inputs", "traffic.jsonl"), "w") as f:
            f.write("".join(json.dumps({"id": "t%d" % i, "hex": x.hex()}) + "\n" for i, x in enumerate(traffic)))
        kp = os.path.join(d, "key.json")
        with open(kp, "w") as f:
            json.dump({"traffic_gap_indices": [2, 3]}, f)  # the gap: d[1] just past the bound at line 7
        site, purity, n = key_site({"traffic_gap_indices": [2, 3]}, b)
        assert (site, purity, n) == (7, 1.0, 2), (site, purity, n)
        reps = {"good": {"schema": "acq1-report/1", "budget": 64, "found": {"call": 5, "line": 8}},
                "far": {"schema": "acq1-report/1", "budget": 64, "found": {"call": 2, "line": 2}},
                "none": {"schema": "acq1-report/1", "budget": 64, "found": None},
                "P": {"schema": "acq1-passive/1", "runs": [{"k": 1, "sites": [[[1, 2]]]},
                                                            {"k": 4, "sites": [[[1, 1]], [[5, 6]]]},
                                                            {"k": 2, "sites": [[[30, 30], [31, 31], [32, 32], [9, 9]]]}]}}
        paths = {}
        for k, v in reps.items():
            paths[k] = [os.path.join(d, k + ".json")]
            with open(paths[k][0], "w") as f:
                json.dump(v, f)
        r = score([{"task": "x", "key": kp, "bundle": b, "reports": paths}])[0]["arms"]
        assert r["good"] == [{"calls": 5, "censored": False}], r
        assert r["far"] == [{"calls": 64, "censored": True}], r
        assert r["none"] == [{"calls": 64, "censored": True}], r
        assert r["P"] == [{"calls": 4, "censored": False}], r  # k=2's fourth site is past the top 3
        print("score.py self-test: ok")
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    with open(a.tasks) as f:
        tasks = json.load(f)
    res = {"schema": "acq1-scores/1", "scorer_sha256": sha256_self(), "tasks": score(tasks)}
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
