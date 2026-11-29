#!/usr/bin/env python3
"""Analysis for relation experiment 2, as pre-registered (PREREG_RELATION_EXPERIMENT2.md). Standard library only.
  analyse2.py results/rows.json > results/analysis.txt | analyse2.py --self-test"""
import json, math, random, statistics as st, sys

BOOT, SEED = 10000, 20261129
ARMS = ("C0", "A", "B", "BS", "P")


def key(c, np_):
    return "np0" if c == "C0" else "np%d" % np_


def task_mean(r, c, np_, f):
    v = [f(x) for x in r["cond"][c][key(c, np_)]]
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def ci(d):
    rng = random.Random(SEED); n = len(d)
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(BOOT))
    return ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT)]


LOG = lambda x: math.log2(x["total_evals"])
COV = lambda x: 1.0 if x["covered"] and x["check_calls"] <= 100 else 0.0
HARM = lambda x: x["harm"] if x["harm"] is not None else 0.0


def paired(rows, c1, c2, np_, f=LOG):
    d = [task_mean(r, c1, np_, f) - task_mean(r, c2, np_, f) for r in rows]
    m = sum(d) / len(d); lo, hi = ci(d)
    return m, lo, hi


def block(rows, label, np_):
    out = ["## %s, probe budget NP=%d x N (%d tasks)" % (label, np_, len(rows))]
    for c in ARMS:
        out.append("%s: mean log2 total engine evals %.3f, median check calls %.1f, mean probe evals %d, coverage(<=100 checks) %.3f, mean harm %.5f, median true-fix position %.1f" % (
            c, st.mean(task_mean(r, c, np_, LOG) for r in rows), st.median(task_mean(r, c, np_, lambda x: x["check_calls"]) for r in rows),
            st.mean(task_mean(r, c, np_, lambda x: x["probe_evals"]) for r in rows), st.mean(task_mean(r, c, np_, COV) for r in rows),
            st.mean(task_mean(r, c, np_, HARM) for r in rows), st.median(task_mean(r, c, np_, lambda x: x["true_fix_position"] or float("nan")) for r in rows)))
    res = {}
    for a, b in (("A", "B"), ("P", "B"), ("B", "BS"), ("A", "BS"), ("C0", "A")):
        m, lo, hi = paired(rows, a, b, np_); res[a + b] = (m, lo, hi)
        out.append("paired log2(evals %s) - log2(evals %s) = %.3f bits, 95%% CI [%.3f, %.3f] (positive: %s is cheaper)" % (a, b, m, lo, hi, b))
    cA, cB = st.mean(task_mean(r, "A", np_, COV) for r in rows), st.mean(task_mean(r, "B", np_, COV) for r in rows)
    hA, hB = st.mean(task_mean(r, "A", np_, HARM) for r in rows), st.mean(task_mean(r, "B", np_, HARM) for r in rows)
    ab, pb = res["AB"], res["PB"]
    if ab[0] >= 0.5 and ab[1] > 0 and pb[1] > 0 and cB >= cA and hB <= hA + 0.001:
        v = "RELATIONS HELP"
    elif ab[2] < 0:
        v = "RELATIONS HURT"
    else:
        v = "NO DETECTABLE EFFECT"
    mde = 2.8 * (ab[2] - ab[1]) / 3.92
    out.append("verdict (%s, NP=%d): %s; smallest effect detectable about %.3f bits" % (label, np_, v, mde))
    return "\n".join(out), v


def main(path):
    doc = json.load(open(path)); rows = doc["rows"]
    mal = {c: st.mean(st.mean(r["malformed"][c]) for r in rows) for c in ("A", "B", "BS", "P")}
    share = sum(1 for r in rows if st.mean(r["malformed"]["A"]) > 0.5) / float(len(rows))
    ident = st.mean(r["oracle_identity"] for r in rows)
    print("## Room and integrity")
    print("tasks %d (failed builds %d); mean share of probes left malformed: raw A %.3f, after learned relations B %.3f, oracle BS %.3f, shuffled P %.3f; tasks with more than half of raw probes malformed: %.3f" % (len(rows), doc["failed_builds"], mal["A"], mal["B"], mal["BS"], mal["P"], share))
    for k in ("K1", "K2", "K3", "K4"):
        rk = [r for r in rows if r["kind"] == k]
        print("  %s: %d tasks, raw malformed %.3f, B %.3f, BS %.3f; learned relations in %d tasks; unsupported admitted %d" % (k, len(rk), st.mean(st.mean(r["malformed"]["A"]) for r in rk), st.mean(st.mean(r["malformed"]["B"]) for r in rk), st.mean(st.mean(r["malformed"]["BS"]) for r in rk), sum(1 for r in rk if r["learned"]), sum(r["unsupported_admitted"] for r in rk)))
    print("oracle relations leave ordinary wire messages unchanged in %.4f of messages (must be at least 0.99)" % ident)
    room = mal["A"] >= 0.30 and ident >= 0.99
    print("room gate (raw malformed >= 0.30 and oracle identity >= 0.99): %s" % ("PASSED" if room else "FAILED: ROOM NOT ESTABLISHED, no comparison is claimed"))
    print()
    prim, v = block(rows, "PRIMARY all tasks", 12)
    print(prim)
    for k in ("K1", "K2", "K3", "K4"):
        print(); print(block([r for r in rows if r["kind"] == k], "kind " + k + " (descriptive)", 12)[0])
    for n in (6, 24):
        print(); print(block(rows, "sensitivity all tasks", n)[0])
    print("\nprimary verdict: " + (v if room else "ROOM NOT ESTABLISHED"))


def self_test():
    def row(a, b, p, mal=0.8):
        def e(v):
            return [{"check_calls": v, "submits": 1, "covered": True, "true_fix_position": v, "harm": None, "probe_evals": 0, "total_evals": v * 540}]
        cond = {c: {"np%d" % n: e(v) for n in (6, 12, 24)} for c, v in (("A", a), ("B", b), ("BS", b), ("P", p))}
        cond["C0"] = {"np0": e(500)}
        return {"cond": cond}
    rows = [row(100, 2, 100) for _ in range(20)]
    assert block(rows, "t", 12)[1] == "RELATIONS HELP"
    rows = [row(2, 2, 2) for _ in range(20)]
    assert block(rows, "t", 12)[1] == "NO DETECTABLE EFFECT"
    rows = [row(2, 100, 100) for _ in range(20)]
    assert block(rows, "t", 12)[1] == "RELATIONS HURT"
    print("self-test ok")


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main(sys.argv[1])
