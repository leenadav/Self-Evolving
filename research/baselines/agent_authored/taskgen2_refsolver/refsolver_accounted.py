#!/usr/bin/env python3
"""Accounted wrapper for the frozen taskgen/2 reference solver (independently agent-authored, not human-authored).

Calls refsolver.py UNCHANGED (its sha256 is checked against the ledger-15 value before use) and adds the accounting the PI asked for, so a strong-fresh comparison charges verification in the same
units as the E-CUM arms (check calls plus CPU): per solve, the candidate enumeration CPU, the number of check() calls, the number of candidate builds, the number of probe evaluations (calls of the edited
engine's classify, counted by a profile hook, not by changing the solver) and the total CPU seconds (process time). The cost, censoring and accepted candidate are the frozen solver's own, bit for bit.
  python3 -B refsolver_accounted.py solve --task DIR [--store FILE] --cap Q
  python3 -B refsolver_accounted.py --self-test
CPU seconds are machine-dependent and are reported, never thresholded; the counts are deterministic."""
import argparse, hashlib, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PIN = "62fb5c596608ea396be9e0f49d1efffc62bc7f37fc7c5642bffde7f0f6c29c7a"
if hashlib.sha256(open(os.path.join(HERE, "refsolver.py"), "rb").read()).hexdigest() != PIN:
    raise SystemExit("refsolver.py is not the frozen file (ledger entry 15)")
import refsolver as R


def solve_accounted(task_dir, store, cap, cache=None):
    """The frozen solve(), run with counters. Returns {**solve_result, 'accounting': {...}}."""
    c = {"check_calls": 0, "probe_evals": 0}
    orig = R.check

    def counting_check(*a, **k):
        c["check_calls"] += 1
        return orig(*a, **k)

    def prof(frame, event, arg):
        if event == "call" and frame.f_code.co_filename == "cand" and frame.f_code.co_name == "classify":
            c["probe_evals"] += 1

    t0 = time.process_time()
    cache = cache or R.cold_candidates(task_dir)
    gen_cpu = time.process_time() - t0
    R.check = counting_check
    sys.setprofile(prof)
    t1 = time.process_time()
    try:
        res = R.solve(task_dir, store, cap, cache)
    finally:
        sys.setprofile(None); R.check = orig
    search_cpu = time.process_time() - t1
    res = dict(res)
    res["accounting"] = {"check_calls": c["check_calls"], "probe_evals": c["probe_evals"], "enumeration_cpu_s": round(gen_cpu, 4),
                         "search_cpu_s": round(search_cpu, 4), "total_cpu_s": round(gen_cpu + search_cpu, 4), "n_candidates": res.get("n_candidates")}
    return res


def gate_accounted(task_dir, matched, mismatched, oracle, cap):
    cache = R.cold_candidates(task_dir)
    return {n: solve_accounted(task_dir, s, cap, cache) for n, s in (("FRESH", None), ("matched", matched), ("mismatched", mismatched), ("ORACLE", oracle))}


def self_test():
    import tempfile, shutil
    tmp = tempfile.mkdtemp()
    try:
        t = os.path.join(tmp, "toy"); R.toy_task(t, "_u8(m, 3) == _u8(m, 4)")
        cache = R.cold_candidates(t)
        for st in (None, [{"family": "fieldeq", "w": "u8"}], [{"family": "const", "w": "u8"}]):
            a = solve_accounted(t, st, 4096, cache); f = R.solve(t, st, 4096, cache)
            assert {k: a[k] for k in f} == f, (a, f)                                   # the frozen result, unchanged
            assert a["accounting"]["check_calls"] == a["cost"] and not a["censored"]    # one check per position up to the accept
            assert a["accounting"]["probe_evals"] >= 1
            b = solve_accounted(t, st, 4096, cache)
            assert (a["accounting"]["check_calls"], a["accounting"]["probe_evals"]) == (b["accounting"]["check_calls"], b["accounting"]["probe_evals"])   # counts deterministic
        c = solve_accounted(t, None, 3, cache)
        assert c["censored"] and c["accounting"]["check_calls"] == 3                  # censoring: the cap's checks are charged
        assert R.check.__name__ == "check"                                             # the frozen check is restored
        g = gate_accounted(t, [{"family": "fieldeq"}], [{"family": "const"}], [{"family": "fieldeq"}], 4096)
        assert g["ORACLE"]["accounting"]["probe_evals"] <= g["FRESH"]["accounting"]["probe_evals"]
        print("self-test ok", json.dumps({k: {"cost": v["cost"], **{x: v["accounting"][x] for x in ("check_calls", "probe_evals")}} for k, v in g.items()}, sort_keys=True))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", nargs="?"); ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--task"); ap.add_argument("--store"); ap.add_argument("--cap", type=int, default=4096)
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.cmd == "solve":
        print(json.dumps(solve_accounted(a.task, json.load(open(a.store)) if a.store else None, a.cap), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
