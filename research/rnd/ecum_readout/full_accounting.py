"""E-CUM full-accounting readout: checks per solved task and solved-at-common-budget, per arm, from harness rows.

Descriptive support for the E-CUM readouts (SELF, FRESH, DEV-STORE and the other arms). It adds no hypothesis, no
line and no verdict, and it never changes the H-CUM, H-CUM-2 or DEV-STORE readings.

  python3 -B full_accounting.py --rows RUN/rows.jsonl [--run-log RUN/run_log.jsonl --tau T] [--cap Q]
                                [--late 3,4] [--acq DEVSTORE=CHECKS ...] [--json OUT]
  python3 -B full_accounting.py --self-test

Inputs. `rows.jsonl` is the harness output, one line per (arm, cycle, task) with `cost` (queries to the first accept,
censored at Q) and `censored`. Rows with post_stop true are left out of every window, as in rev 5 §5. The file order
inside a cycle is the spec's task order, and the cumulative readout walks tasks in that order.

Charge (rev 5 §4, MF5). With --run-log and --tau, each store arm's task cost becomes
min(Q, queries + kbuilder_cpu_s(arm, cycle) / (n_cycle * tau)), with kbuilder_cpu_s from the run log's hand-over
records. FRESH and A0 are never charged. Without --tau the readout is UNCHARGED and says so; the charge is then the
separate K-builder CPU figure, as for S4 and the harm stop.

Definitions, per arm a and task window W (the late cycles, and the whole chain):
- solved_a = number of tasks in W with censored false (a dev-gate accept).
- valid_a = solved tasks whose `validity` bit (the generator's sealed gate, computed by the harness after the arm
  returned, never seen by any arm) is true. A dev accept can be invalid, so CPV_a = total_a / valid_a (checks per
  valid fix) is the primary rate, as in #367. Validity is in the rows only; it is not part of rev 5's cost.
- total_a = sum over W of cost_a,t, a censored task counting Q, plus A_a, the acquisition cost charged to the arm
  (0 unless given with --acq; DEV-STORE's is its dev log's search cost plus its builder charge, spent before W).
- CPS_a = total_a / solved_a (checks per dev-accepted task; infinite when solved_a = 0), reported beside CPV.
- Per-task budget b: S_a(b) = number of tasks in W with censored false and cost <= b, for b = Q/64, Q/16, Q/4, Q.
- Common cumulative budget B: walk W in chain order, spending A_a first and then cost_a,t per task; S_a(B) = number of
  solved tasks whose running total is <= B. B is a fraction (1/4, 1/2, 1) of FRESH's own total on W, so all arms
  get the same absolute budget.
SELF's store is a by-product of work it does on the chain anyway, so its acquisition is in the whole-chain window, not
an extra term (M17 §1: D ~ 0 for by-product knowledge). DEV-STORE's is not a by-product of the decisive chain, so it
must be given with --acq, or the readout states that it was left out.
"""
import argparse
import json
import math
import sys

STORE_ARMS = {"SELF", "SHUFFLED", "IRRELEVANT", "ORACLE", "DEVSTORE", "DEV-STORE", "DEVMARG", "DEV-MARG"}
UNCHARGED_ARMS = {"FRESH", "A0"}
BUDGET_DIVISORS = (64, 16, 4, 1)
CUM_FRACTIONS = (0.25, 0.5, 1.0)


def load_rows(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


def kbuilder_cpu(run_log_path):
    """{(arm, cycle): K-builder CPU seconds} from the run log's hand-over records."""
    out = {}
    with open(run_log_path) as f:
        for line in f:
            if not line.strip():
                continue
            e = json.loads(line)
            if e.get("kind") == "hand-over" and "kbuilder_cpu_s" in e:
                out[(e["arm"], int(e["cycle"]))] = float(e["kbuilder_cpu_s"])
    return out


def charged(rows, cap, cpu=None, tau=None):
    """Rows with a `charged` cost (rev 5 §4) when cpu and tau are given, else the query cost."""
    n_cycle = {}
    for r in rows:
        if r["arm"] == "FRESH":
            n_cycle[r["cycle"]] = n_cycle.get(r["cycle"], 0) + 1
    out = []
    for r in rows:
        c = r["cost"]
        if cpu is not None and tau and r["arm"] not in UNCHARGED_ARMS:
            if r["arm"] not in STORE_ARMS:
                raise ValueError("unknown arm {!r}: is it charged?".format(r["arm"]))
            c = min(cap, c + cpu.get((r["arm"], r["cycle"]), 0.0) / (n_cycle[r["cycle"]] * tau))
        out.append(dict(r, charged=c))
    return out


def arm_window(rows, arm, cycles):
    return [r for r in rows if r["arm"] == arm and r["cycle"] in cycles and not r.get("post_stop", False)]


def readout(rows, cap, cycles, acq=None, fresh_arm="FRESH"):
    acq = acq or {}
    arms = sorted({r["arm"] for r in rows})
    win = {a: arm_window(rows, a, cycles) for a in arms}
    tasks = {a: sorted((r["cycle"], r["task"]) for r in win[a]) for a in arms}
    if fresh_arm not in win or not win[fresh_arm]:
        raise ValueError(f"no {fresh_arm} rows in the window")
    for a in arms:
        if tasks[a] != tasks[fresh_arm]:
            raise ValueError(f"arm {a} is not paired with {fresh_arm} on the window")
    fresh_total = sum(r["charged"] for r in win[fresh_arm]) + acq.get(fresh_arm, 0.0)
    res = {"window_cycles": sorted(cycles), "n_tasks": len(win[fresh_arm]), "cap": cap,
           "fresh_total": fresh_total, "arms": {}}
    for a in arms:
        w = win[a]
        A = float(acq.get(a, 0.0))
        solved = sum(1 for r in w if not r["censored"])
        total = sum(r["charged"] for r in w) + A
        per_task = {f"Q/{d}": sum(1 for r in w if not r["censored"] and r["charged"] <= cap / d)
                    for d in BUDGET_DIVISORS}
        cum = {}
        for fr in CUM_FRACTIONS:
            B, spent, k = fr * fresh_total, A, 0
            for r in w:  # file order = chain order
                spent += r["charged"]
                if spent > B:
                    break
                k += not r["censored"]
            cum[f"{fr:g}*FRESH_total"] = k
        valid = sum(1 for r in w if not r["censored"] and r.get("validity") is True)
        unknown = sum(1 for r in w if not r["censored"] and r.get("validity") is None)
        res["arms"][a] = {"solved": solved, "censored": len(w) - solved, "acquisition": A, "total": total,
                          "checks_per_solved": (total / solved) if solved else math.inf,
                          "valid": valid, "validity_unknown": unknown,
                          "checks_per_valid": (total / valid) if valid else math.inf,
                          "valid_at_per_task_budget": {f"Q/{d}": sum(
                              1 for r in w if not r["censored"] and r.get("validity") is True
                              and r["charged"] <= cap / d) for d in BUDGET_DIVISORS},
                          "mean_log2_cost": sum(math.log2(max(r["charged"], 1)) for r in w) / len(w),
                          "solved_at_per_task_budget": per_task, "solved_at_cumulative_budget": cum}
    return res


def fmt(res):
    lines = ["window cycles {}, {} tasks, cap {}, FRESH total {:.0f}".format(
        res["window_cycles"], res["n_tasks"], res["cap"], res["fresh_total"])]
    hdr = "arm solved valid total acq CPS CPV meanlog2 | per-task Q/64 Q/16 Q/4 Q | cumulative 1/4 1/2 1"
    lines.append(hdr)
    for a, v in res["arms"].items():
        pt = v["solved_at_per_task_budget"]
        cb = v["solved_at_cumulative_budget"]
        lines.append("{} {} {} {:.0f} {:.0f} {} {} {:.3f} | {} | {}".format(
            a, v["solved"], v["valid"], v["total"], v["acquisition"],
            "inf" if v["checks_per_solved"] == math.inf else "{:.1f}".format(v["checks_per_solved"]),
            "inf" if v["checks_per_valid"] == math.inf else "{:.1f}".format(v["checks_per_valid"]),
            v["mean_log2_cost"], " ".join(str(pt[k]) for k in pt), " ".join(str(cb[k]) for k in cb)))
    return "\n".join(lines)


def self_test():
    Q = 64
    rows = []
    # cycle 1: both arms equal; cycle 2: SELF cheaper; FRESH censored once; DEVSTORE given an acquisition
    spec = {1: [("t1", 8, 8, 8), ("t2", 16, 16, 16)], 2: [("t3", 32, 4, 4), ("t4", Q, 8, Q)]}
    for c, ts in spec.items():
        for arm, i in (("FRESH", 1), ("SELF", 2), ("DEVSTORE", 3)):
            for t in ts:
                rows.append({"arm": arm, "cycle": c, "task": t[0], "cost": t[i], "censored": t[i] == Q and t[0] == "t4"
                             and arm != "SELF"})
    cr = charged(rows, Q)
    r = readout(cr, Q, {2}, acq={"DEVSTORE": 20})
    f, s, d = r["arms"]["FRESH"], r["arms"]["SELF"], r["arms"]["DEVSTORE"]
    assert (f["solved"], f["total"], f["checks_per_solved"]) == (1, 96, 96), f
    assert (s["solved"], s["total"], s["checks_per_solved"]) == (2, 12, 6), s
    assert (d["solved"], d["total"], d["checks_per_solved"]) == (1, 88, 88), d
    assert f["solved_at_per_task_budget"] == {"Q/64": 0, "Q/16": 0, "Q/4": 0, "Q/1": 1}
    assert s["solved_at_per_task_budget"] == {"Q/64": 0, "Q/16": 1, "Q/4": 2, "Q/1": 2}
    # cumulative: FRESH total 96; at 24 FRESH solves 0 (t3 costs 32), SELF 2 (4 + 8), DEVSTORE 1 (20 + 4)
    assert [f["solved_at_cumulative_budget"][k] for k in ("0.25*FRESH_total", "0.5*FRESH_total", "1*FRESH_total")] \
        == [0, 1, 1]
    assert s["solved_at_cumulative_budget"]["0.25*FRESH_total"] == 2
    assert d["solved_at_cumulative_budget"]["0.25*FRESH_total"] == 1
    # validity: an invalid dev accept is solved but not valid
    rv = [dict(x, validity=not (x["arm"] == "SELF" and x["task"] == "t3")) for x in cr]
    sv = readout(rv, Q, {2})["arms"]["SELF"]
    assert (sv["solved"], sv["valid"], sv["checks_per_valid"]) == (2, 1, 12), sv
    # charge: 6.4 CPU s at tau 0.1 over 2 tasks = 32 query-equivalents per task, censored at Q; FRESH never charged
    cr2 = charged(rows, Q, {("SELF", 2): 6.4, ("FRESH", 2): 99.0}, 0.1)
    s2 = readout(cr2, Q, {2})["arms"]["SELF"]
    f2 = readout(cr2, Q, {2})["arms"]["FRESH"]
    assert s2["total"] == 36 + 40 and f2["total"] == 96, (s2, f2)
    # post-stop rows leave the window; unpaired arms are refused
    rows3 = [dict(x, post_stop=(x["arm"] == "SELF" and x["task"] == "t4")) for x in cr]
    try:
        readout(rows3, Q, {2})
        raise AssertionError("unpaired window accepted")
    except ValueError:
        pass
    try:
        charged([{"arm": "NEWARM", "cycle": 1, "task": "t", "cost": 1, "censored": False},
                 {"arm": "FRESH", "cycle": 1, "task": "t", "cost": 1, "censored": False}], Q, {}, 1.0)
        raise AssertionError("unknown arm charged silently")
    except ValueError:
        pass
    print("self-test ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rows", action="append")
    ap.add_argument("--run-log")
    ap.add_argument("--tau", type=float)
    ap.add_argument("--cap", type=int, default=4096)
    ap.add_argument("--late", default="3,4")
    ap.add_argument("--acq", action="append", default=[], help="ARM=CHECKS, spent before the window")
    ap.add_argument("--json")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if not a.rows:
        ap.error("--rows is required")
    acq = {k: float(v) for k, v in (x.split("=", 1) for x in a.acq)}
    cpu = kbuilder_cpu(a.run_log) if a.run_log else None
    out = {}
    for p in a.rows:
        rows = charged(load_rows(p), a.cap, cpu, a.tau)
        cyc = sorted({r["cycle"] for r in rows})
        late = {int(x) for x in a.late.split(",")}
        out[p] = {"charge": f"charged (tau {a.tau:g})" if (cpu is not None and a.tau) else "UNCHARGED (queries only)",
                  "acquisition_given": sorted(acq), "late": readout(rows, a.cap, late, acq),
                  "whole_chain": readout(rows, a.cap, set(cyc), acq)}
        print("== {} [{}]".format(p, out[p]["charge"]))
        print(fmt(out[p]["late"]))
        print(fmt(out[p]["whole_chain"]))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1, sort_keys=True, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
