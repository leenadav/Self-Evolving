"""ACQ-1 planner with a learned site order (Q-M-27 end to end). Target-free, like acq1/planner.py.

  python3 -B planner_learned.py --bundle DIR --port PORT --budget 64 --weights W.json --out report.json

It is ACQ-1's site-level planner (candidates, schedule, stopping rule and report schema `acq1-report/1`, all
imported unchanged from acq1/planner.py). The only change is the order of the sites: by descending learned score
w·x under qm27's name-free features, ties by node id. The weights are a frozen, hashed program file (MF11). It reads
only the visible bundle and the oracle socket, never labels.json, the key or any *.hidden file."""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
QM = os.path.dirname(HERE)
ACQ = os.path.join(os.path.dirname(QM), "acq1")
sys.path[:0] = [ACQ, QM]
import planner as PL  # noqa: E402
import oracle_server  # noqa: E402
import qm27  # noqa: E402


def learned_order(bundle, w):
    t, cands, total = PL.cells_of(bundle)
    sites = PL.site_cells(cands)
    with open(os.path.join(bundle, "engine.py")) as f:
        n_lines = len(f.read().splitlines())
    seq = sorted(sites, key=lambda s: (-qm27.score_of(w, qm27.features(s, n_lines, t.shapes)), s["nid"]))
    return t, seq, total


def run(bundle, port, budget, w, name):
    t, seq, total = learned_order(bundle, w)
    calls, found, queried = 0, None, []
    for c, x in PL.schedule(seq, "site"):
        if calls >= budget:
            break
        ans = oracle_server.query(port, x)
        if "error" in ans:
            break
        calls += 1
        t_out, tr = t.run(bytes.fromhex(x))
        queried.append({"call": calls, "line": c["line"]})
        if (ans["label"] or None) != (t_out or None):
            found = {"line": c["line"], "nid": c["nid"], "value": tr[-1][1] if tr else None, "call": calls}
            break
    return {"schema": "acq1-report/1", "arm": name, "unit": "site", "budget": budget, "calls": calls, "found": found,
            "H": len(seq), "cells_total": total, "queried": queried, "sites": [found["line"]] if found else []}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--budget", type=int, required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--name", default="A-learned")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    with open(a.weights) as f:
        w = json.load(f)["w"]
    r = run(a.bundle, a.port, a.budget, w, a.name)
    with open(a.out, "w") as f:
        json.dump(r, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
