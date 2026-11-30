#!/usr/bin/env python3
"""The AMENDMENT_3 V12 placebo test (v12_placebo.py, UNCHANGED and not edited here) run on the independent kind-share mode.

A thin wrapper: it imports v12_placebo, points its seed registry at results/v12_ks_seeds_used.jsonl (append-only, written and committed before any run), and makes every task it draws in independent
kind-share mode at the given beta (default 0.01, the chosen beta; traffic beta and task beta must agree). The sampler, the placebo planting, the window, the classifier, the pass rule and the
modes (main, leak, diag) are v12_placebo's own. One run per seed; a seed is refused unless its latest registry line is a reservation.

  python3 v12_placebo_ks.py --mode main|leak|diag --seed S [--beta 0.01] [--tasks 200] [--out FILE]
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate as G
import v12_placebo as V

V.REGISTRY = os.path.join(HERE, "results", "v12_ks_seeds_used.jsonl")
_draw = G.draw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", required=True, choices=["main", "leak", "diag"])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--tasks", type=int, default=200)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--beta", type=float, default=0.01)
    ap.add_argument("--traffic-n", type=int, default=4000)
    ap.add_argument("--window", type=float, default=4.0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    G.draw = lambda *args, **kw: _draw(*args, kind_share_beta=a.beta, **kw)
    doc = V.run(a.mode, a.seed, a.tasks, a.n, a.beta, a.traffic_n, a.window)
    doc["kind_share_mode"] = {"independent": True, "beta": a.beta, "registry": "results/v12_ks_seeds_used.jsonl"}
    print(json.dumps({"mode": doc["mode"], "seed": doc["seed"], "evaluated": doc["evaluated"], "excluded": len(doc["excluded"]), "summary": doc["summary"], "verdict": doc["verdict"],
                      "report_sha256": doc["report_sha256"]}, sort_keys=True))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(doc, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
