"""ACQ-1 custody scorer: a pure function of each task's key.json, its visible bundle and the arm reports.

  python3 -B score.py --tasks TASKS.json --out scores.json        (run by the protocol falsifier, the key holder)
  python3 -B score.py --self-test

TASKS.json lists one entry per task:
  {"task": ID, "key": PATH/key.json, "bundle": PATH,
   "reports": {ARM: [{"report": PATH, "log": ORACLE_LOG} | {"report": PATH, "work": PASSIVE_WORK_DIR}, ...]}}

- A planner report is `acq1-report/1`, with its oracle server's call log. The log, not the report, gives the calls.
- A P report is `acq1-passive/1`, with the work directory passive_a0.py built. That record, not the report, gives k.

**The key site.** It is the line of T's decisive comparison on the key's gap inputs (`traffic_gap_indices` of the
traffic). The decisive comparison is the last one evaluated, from the same tracer the planner uses on T, which is not
part of the key. The modal line is the key site. Its share among the gap inputs is reported as `purity`.

**A reported site is correct** when it lies within 3 lines of the key site, the G-KO site rule.

**Calls to the first correct site:**
- a planner: the first logged call where the oracle's label differs from T's answer, when T's decisive comparison
  on that input is near the key site, else censored at the budget. The report's found.call and found.line must equal
  this replay, and found.call may not exceed the logged calls. Otherwise the task is invalid.
- P: the smallest k whose report has the key site among the top-3 sites of a top-10 gap, else censored.

Any arm-side record that is missing, malformed or inconsistent makes the task invalid. It is never skipped and the
scorer does not crash. The released output holds per-task calls and censoring only (S2). `--diagnostics` adds purity,
n_gap and site_found, for development only. No key field is copied out."""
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
SPAN_MAX = 2 * WITHIN  # a reported span may cover at most 2*WITHIN+1 lines, the width of a point's window (H2)
CAP = 64  # frozen prereg constants (H1): the arm does not set its own censoring value or k schedule
KS = (1, 2, 4, 8, 16, 32, 64)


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
    """A line within WITHIN lines of the key site, or a [start, end] span that contains it. A span is not widened:
    its width is capped by _line at the width of a point's window."""
    if line is None or site is None:
        return False
    if isinstance(line, (list, tuple)):
        return line[0] <= int(site) <= line[-1]
    return abs(line - int(site)) <= WITHIN


class Invalid(Exception):
    """An arm-side record that does not check out. The task is marked invalid, never skipped."""


def _int(v, what):
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise Invalid("%s is not a non-negative integer" % what)
    return v


def _line(v, what):
    """A line, or a [start, end] span of two integers."""
    if isinstance(v, list) and len(v) in (1, 2):
        lo, hi = _int(v[0], what), _int(v[-1], what)
        if not 0 <= hi - lo <= SPAN_MAX:
            raise Invalid("%s span wider than %d lines" % (what, SPAN_MAX + 1))
        return [lo, hi]
    return _int(v, what)


def planner_calls(rep, log_path, t, site):
    """Calls to the first correct site, recomputed from the oracle's own log (S1).

    The arm's report only claims a call. The scorer replays the logged calls in order, finds the first one where the
    logged oracle label differs from T's answer, and takes the site as T's decisive comparison on that input. The
    claim must equal the replay, else the task is invalid."""
    if not isinstance(rep, dict) or rep.get("schema") != "acq1-report/1":
        raise Invalid("not an acq1-report/1")
    budget = _int(rep.get("budget"), "budget")
    if budget != CAP:
        raise Invalid("budget is not the prereg cap")
    try:
        log = read_jsonl(log_path)
    except (OSError, ValueError):
        raise Invalid("call log unreadable")
    calls = [e for e in log if isinstance(e, dict) and not e.get("refused")]
    for j, e in enumerate(calls, 1):
        if e.get("n") != j or not isinstance(e.get("hex"), str) or "label" not in e:
            raise Invalid("call log malformed at entry %d" % j)
    if len(calls) > budget:
        raise Invalid("more logged calls than the budget")
    first, line = None, None
    for e in calls:
        try:
            x = bytes.fromhex(e["hex"])
        except ValueError:
            raise Invalid("call log malformed at entry %d" % e["n"])
        out, tr = t.run(x)
        if (e["label"] or None) != (out or None):
            first, line = e["n"], (t.lines[tr[-1][0]] if tr else None)
            break
    f = rep.get("found")
    if f is None:
        if first is not None:
            raise Invalid("report found nothing but the log has a disagreement at call %d" % first)
        return budget, True
    if not isinstance(f, dict):
        raise Invalid("found is not an object")
    claimed = _int(f.get("call"), "found.call")
    if claimed > len(calls):
        raise Invalid("found.call %d exceeds the %d logged calls" % (claimed, len(calls)))
    if claimed != first:
        raise Invalid("found.call %d differs from the first logged disagreement %s" % (claimed, first))
    if _line(f.get("line"), "found.line") != line:
        raise Invalid("found.line differs from T's decisive line on the logged input")
    return (claimed, False) if near(line, site) else (budget, True)


def passive_calls(rep, work, bundle, site):
    """Calls to site for P. Each run's k is taken from the interface the harness built for it (S1 iii): the number
    of labelled inputs in WORK/k<k>/labels.jsonl, which must be the first k entries of the bundle's labels.json."""
    if not isinstance(rep, dict) or rep.get("schema") != "acq1-passive/1" or not isinstance(rep.get("runs"), list):
        raise Invalid("not an acq1-passive/1")
    with open(os.path.join(bundle, "labels.json")) as f:
        truth = json.load(f)
    runs = []
    for r in rep["runs"]:
        if not isinstance(r, dict):
            raise Invalid("a run is not an object")
        k = _int(r.get("k"), "k")
        w = os.path.join(work, "k%d" % k)
        try:
            lab = [x for x in read_jsonl(os.path.join(w, "labels.jsonl")) if str(x.get("input_id", "")).startswith("l")]
            hexes = []
            for x in lab:
                with open(os.path.join(w, "in", x["input_id"] + ".bin"), "rb") as f:
                    hexes.append(f.read().hex())
        except (OSError, ValueError, AttributeError, KeyError, TypeError):
            raise Invalid("no readable harness record for k=%d" % k)
        if len(lab) != k or hexes != [x["hex"] for x in truth[:k]]:
            raise Invalid("the harness record for k=%d does not hold the first k labels" % k)
        sites = r.get("sites")
        if not isinstance(sites, list) or not all(isinstance(g, list) for g in sites):
            raise Invalid("sites malformed for k=%d" % k)
        runs.append((k, [[_line(ln, "site") for ln in g[:3]] for g in sites[:10]]))
    if sorted(k for k, _ in runs) != list(KS):
        raise Invalid("the runs' k set is not the prereg schedule")
    for k, sites in sorted(runs):
        if any(near(ln, site) for g in sites for ln in g):
            return k, False
    return CAP, True


def score(tasks, diagnostics=False):
    """Per-task calls and censoring. With diagnostics (development only, never in a decisive release, S2), also
    purity, n_gap and site_found."""
    out = []
    for t in tasks:
        with open(t["key"]) as f:
            key = json.load(f)
        site, purity, n_gap = key_site(key, t["bundle"])
        with open(os.path.join(t["bundle"], "engine.py")) as f:
            tt = Traced(f.read())
        row = {"task": t["task"], "valid": True, "arms": {}}
        if diagnostics:
            row.update({"purity": round(purity, 4), "n_gap": n_gap, "site_found": site is not None})
        try:
            for arm, runs in sorted(t["reports"].items()):
                res = []
                for r in runs:
                    try:
                        with open(r["report"]) as f:
                            rep = json.load(f)
                    except (OSError, ValueError):
                        raise Invalid("report unreadable")
                    if "log" in r:
                        c, cens = planner_calls(rep, r["log"], tt, site)
                    else:
                        c, cens = passive_calls(rep, r["work"], t["bundle"], site)
                    res.append({"calls": c, "censored": cens})
                row["arms"][arm] = res
        except Exception as e:  # fail closed on any arm-side record (S3): the task is invalid, not skipped
            why = str(e) if isinstance(e, Invalid) else "malformed record (%s)" % type(e).__name__
            row = {"task": t["task"], "valid": False, "invalid_arm": arm, "arms": {}}  # H3: no free text released
            if diagnostics:
                row["reason"] = why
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
        # Planner logs. The engine answers b for [2,5], None for [2,11]; the oracle says b for [2,11] (the gap).
        def log(entries):
            p = os.path.join(d, "log%d.jsonl" % len(os.listdir(d)))
            with open(p, "w") as f:
                f.write("".join(json.dumps(e) + "\n" for e in entries))
            return p
        agree = {"hex": "0205", "label": "b"}
        gap = {"hex": "020b", "label": "b"}
        far = {"hex": "00", "label": "c"}  # a disagreement whose decisive comparison is line 2, 5 lines away
        lg = log([dict(agree, n=1), dict(gap, n=2)])
        lf = log([dict(far, n=1)])
        ln = log([dict(agree, n=1), {"refused": True, "n": 1}])

        def rep(call, line, budget=64):
            return {"schema": "acq1-report/1", "budget": budget,
                    "found": None if call is None else {"call": call, "line": line}}
        cases = {"good": (rep(2, 7), lg), "far": (rep(1, 2), lf), "none": (rep(None, None), ln),
                 "over": (rep(5, 7), lg),            # (i) a claimed call beyond the logged calls
                 "early": (rep(1, 7), lg),           # (ii) a claim that is not the first logged disagreement
                 "hid": (rep(None, None), lg),       # (ii) found nothing, though the log disagrees
                 "liar": (rep(2, 9), lg),            # the line must be T's decisive line on the logged input
                 "badtype": (rep("2", 7), lg),       # (S3) arm-controlled types fail closed
                 "badline": (rep(2, {"x": 1}), lg),
                 "budget": (rep(2, 7, budget=8), lg)}  # (H1) the arm may not set its own censoring value
        P = {"schema": "acq1-passive/1", "runs": [{"k": 1, "sites": [[[1, 2]]]},
                                                   {"k": 4, "sites": [[[1, 1]], [[6, 8]]]},
                                                   {"k": 2, "sites": [[[30, 30], [31, 31], [32, 32], [7, 7]]]}]
             + [{"k": k, "sites": [[[5, 6]]]} for k in KS[3:]]}  # [5,6] is 1 line from 7, but a span is not widened
        P_miss = {"schema": "acq1-passive/1", "runs": [{"k": k, "sites": []} for k in KS[:-1]]}  # (H1) no k=64
        P_wide = {"schema": "acq1-passive/1",
                  "runs": [{"k": k, "sites": [[[1, 20]]]} for k in KS]}  # (H2) a 20-line span is refused
        P_none = {"schema": "acq1-passive/1", "runs": [{"k": k, "sites": [[[5, 6]]]} for k in KS]}
        labels = [{"id": "t%d" % (i % 5), "hex": traffic[i % 5].hex(), "label": None} for i in range(KS[-1])]
        with open(os.path.join(b, "labels.json"), "w") as f:
            json.dump(labels, f)
        work = os.path.join(d, "pw")
        for k in KS:
            os.makedirs(os.path.join(work, "k%d" % k, "in"))
            with open(os.path.join(work, "k%d" % k, "labels.jsonl"), "w") as f:
                for j in range(k):
                    f.write(json.dumps({"input_id": "l%04d" % j, "label": "none"}) + "\n")
                    with open(os.path.join(work, "k%d" % k, "in", "l%04d.bin" % j), "wb") as g:
                        g.write(traffic[j % 5])
                f.write(json.dumps({"input_id": "o1", "label": "a"}) + "\n")

        def task(name, entries):
            out = []
            for i, (r, extra) in enumerate(entries):
                rp = os.path.join(d, "%s%d.json" % (name, i))
                with open(rp, "w") as f:
                    json.dump(r, f)
                out.append(dict(extra, report=rp))
            return {"task": name, "key": kp, "bundle": b, "reports": {"A": out}}
        tasks = [task(n, [(r, {"log": lp})]) for n, (r, lp) in sorted(cases.items())]
        tasks.append(task("P", [(P, {"work": work})]))
        P_bad = dict(P, runs=P["runs"] + [{"k": 128, "sites": []}])  # k=128 has no harness record
        tasks.append(task("Pbad", [(P_bad, {"work": work})]))
        for n, rp in (("Pmiss", P_miss), ("Pwide", P_wide), ("Pnone", P_none)):
            tasks.append(task(n, [(rp, {"work": work})]))
        P_type = {"schema": "acq1-passive/1", "runs": [{"k": 1, "sites": "x"}]}
        tasks.append(task("Ptype", [(P_type, {"work": work})]))
        r = {x["task"]: x for x in score(tasks)}
        assert r["good"]["arms"]["A"] == [{"calls": 2, "censored": False}], r["good"]
        assert r["far"]["arms"]["A"] == [{"calls": 64, "censored": True}], r["far"]
        assert r["none"]["arms"]["A"] == [{"calls": 64, "censored": True}], r["none"]
        assert r["P"]["arms"]["A"] == [{"calls": 4, "censored": False}], r["P"]  # k=2's fourth site is past the top 3
        assert r["Pnone"]["arms"]["A"] == [{"calls": 64, "censored": True}], r["Pnone"]  # censored at the cap
        bad = ("over", "early", "hid", "liar", "badtype", "badline", "budget", "Pbad", "Ptype", "Pmiss", "Pwide")
        for n in bad:  # (H3) the release names the arm only, with no free text
            assert r[n] == {"task": n, "valid": False, "invalid_arm": "A", "arms": {}}, (n, r[n])
        assert set(r["good"]) == {"task", "valid", "arms"}, r["good"]  # S2: nothing but calls and censoring
        rd = {x["task"]: x for x in score([x for x in tasks if x["task"] in bad], diagnostics=True)}
        assert "exceeds" in rd["over"]["reason"] and "first logged" in rd["early"]["reason"], rd
        assert "cap" in rd["budget"]["reason"] and "schedule" in rd["Pmiss"]["reason"], rd
        assert "wider" in rd["Pwide"]["reason"], rd
        assert "purity" in score([x for x in tasks if x["task"] == "good"], diagnostics=True)[0]
        print("score.py self-test: ok")
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--diagnostics", action="store_true", help="adds purity, n_gap, site_found; never in a release")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    with open(a.tasks) as f:
        tasks = json.load(f)
    res = {"schema": "acq1-scores/1", "scorer_sha256": sha256_self(), "tasks": score(tasks, a.diagnostics)}
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
