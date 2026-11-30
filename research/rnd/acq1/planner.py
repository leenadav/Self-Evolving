"""ACQ-1 arms A-pool and A-rand (M09 section 4): a query planner over candidates (site, value), Q-pool only.

  python3 -B planner.py --bundle DIR --port PORT --budget K --order pool|rand [--seed S] --out report.json

Target-free. It reads only the visible bundle (engine.py, inputs/traffic.jsonl, inputs/ordinary.jsonl) and asks the
loopback oracle for the labels of traffic inputs it chooses. It never reads labels.json, the key or any *.hidden file.

1. Trace T on every traffic and ordinary input (no oracle call). The decisive comparison of an input is the last one it
   evaluates. Its cell is (comparison, operand value).
2. A cell that an ordinary input also reaches is ranked lower, but not removed: on the seed-5 tuning tasks, removing
   such cells dropped the gap's cell on 11 of 30 tasks.
3. The unit is a cell (`--unit cell`) or a site (`--unit site`: the cells of one decisive comparison merged, one input
   per distinct value). The ordering is one of these:
   - pool: by a gap-aligned prior, the sum of four ranks.
     - depth: comparisons passed before the decisive one, deeper first;
     - nearness: the distance from the value to the values that pass the same comparison, nearer first;
     - mass: the number of traffic inputs, larger first;
     - ordinary hits: fewer first.
     The weights are fixed and were not tuned on the evaluation tasks.
   - rand: the same candidates, in a seeded shuffle. This is the placebo for the prior.
4. Query in order until the oracle disagrees with T, the budget is spent or the oracle refuses at its cap.
   - Cell unit: one input per cell.
   - Site unit: rounds over the sites, each round taking the next value of each site.
   A disagreement localises the gap at that input's decisive comparison, whose line in engine.py is the reported
   site. Localisation uses T runs, not oracle calls.

The report holds the calls used, the candidate count H and the site."""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tracer import Traced  # noqa: E402
import oracle_server  # noqa: E402


def read_jsonl(p):
    with open(p) as f:
        return [json.loads(x) for x in f if x.strip()]


def cells_of(bundle):
    with open(os.path.join(bundle, "engine.py")) as f:
        src = f.read()
    t = Traced(src)
    traffic = read_jsonl(os.path.join(bundle, "inputs", "traffic.jsonl"))
    ordinary = read_jsonl(os.path.join(bundle, "inputs", "ordinary.jsonl"))
    cells, passing, ord_cells = {}, {}, set()
    for r in ordinary:
        out, tr = t.run(bytes.fromhex(r["hex"]))
        if tr:
            ord_cells.add((tr[-1][0], tr[-1][1]))
    for r in traffic:
        x = bytes.fromhex(r["hex"])
        out, tr = t.run(x)
        for nid, v, res in tr:
            if res and isinstance(v, (int, float)):
                passing.setdefault(nid, set()).add(v)
        if not tr:
            continue
        nid, v, _ = tr[-1]
        c = cells.setdefault((nid, v), {"nid": nid, "value": v, "line": t.lines[nid], "inputs": [], "depth": 0,
                                       "t_out": out})
        c["inputs"].append(r["hex"])
        c["depth"] = max(c["depth"], len(tr) - 1)
    total = len(cells)
    for k, c in cells.items():
        c["ordinary_hits"] = int(k in ord_cells)
    cands = list(cells.values())
    for c in cands:
        ps = passing.get(c["nid"])
        if isinstance(c["value"], (int, float)) and ps:
            c["near"] = min(abs(c["value"] - p) for p in ps)
        else:
            c["near"] = float("inf")
    return t, cands, total


def site_cells(cands):
    """Site-level candidates: the cells of one decisive comparison merged, their inputs ordered nearest value first."""
    by = {}
    for c in cands:
        s = by.setdefault(c["nid"], {"nid": c["nid"], "value": None, "line": c["line"], "inputs": [], "depth": 0,
                                    "near": float("inf"), "ordinary_hits": 0, "_parts": []})
        s["_parts"].append(c)
        s["depth"] = max(s["depth"], c["depth"])
        s["near"] = min(s["near"], c["near"])
        s["ordinary_hits"] += c["ordinary_hits"]
    for s in by.values():
        parts = sorted(s["_parts"], key=lambda c: (c["ordinary_hits"], c["near"], -len(c["inputs"]), repr(c["value"])))
        s["inputs"] = [x for c in parts for x in c["inputs"][:1]]  # one input per value, best value first
        del s["_parts"]
    return list(by.values())


def order(cands, how, seed):
    key = lambda c: (c["nid"], repr(c["value"]))  # noqa: E731
    cands = sorted(cands, key=key)
    if how == "rand":
        random.Random("acq1-rand:%d" % seed).shuffle(cands)
        return cands

    def ranks(f, reverse):
        s = sorted(cands, key=lambda c: (f(c), key(c)), reverse=reverse)
        return {id(c): i for i, c in enumerate(s)}
    rd = ranks(lambda c: c["depth"], True)
    rn = ranks(lambda c: c["near"], False)
    rm = ranks(lambda c: len(c["inputs"]), True)
    ro = ranks(lambda c: c["ordinary_hits"], False)
    return sorted(cands, key=lambda c: (rd[id(c)] + rn[id(c)] + rm[id(c)] + ro[id(c)], key(c)))


def schedule(seq, unit):
    """The query sequence: cell level, one input per cell; site level, round-robin over sites, each site's inputs in
    its own order (one input per distinct value)."""
    if unit == "cell":
        return [(c, c["inputs"][0]) for c in seq]
    out, depth = [], 0
    while True:
        layer = [(c, c["inputs"][depth]) for c in seq if depth < len(c["inputs"])]
        if not layer:
            return out
        out += layer
        depth += 1


def run(bundle, port, budget, how, seed=0, unit="cell"):
    t, cands, total = cells_of(bundle)
    if unit == "site":
        cands = site_cells(cands)
    seq = order(cands, how, seed)
    calls, found = 0, None
    queried = []
    for c, x in schedule(seq, unit):
        if calls >= budget:
            break
        ans = oracle_server.query(port, x)
        if "error" in ans:
            break
        calls += 1
        t_out, tr = t.run(bytes.fromhex(x))
        queried.append({"call": calls, "line": c["line"], "value": c["value"]})
        if (ans["label"] or None) != (t_out or None):
            found = {"line": c["line"], "nid": c["nid"], "value": tr[-1][1] if tr else None, "call": calls}
            break
    rank_hint = None
    return {"schema": "acq1-report/1", "arm": "A-" + how, "unit": unit, "budget": budget, "calls": calls, "found": found,
            "H": len(cands), "cells_total": total, "queried": queried, "sites": [found["line"]] if found else [],
            "rank_hint": rank_hint}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--budget", type=int, required=True)
    ap.add_argument("--order", choices=("pool", "rand"), required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--unit", choices=("cell", "site"), default="cell")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    r = run(a.bundle, a.port, a.budget, a.order, a.seed, a.unit)
    with open(a.out, "w") as f:
        json.dump(r, f, indent=1, sort_keys=True)
    print(json.dumps({k: r[k] for k in ("arm", "calls", "H", "found")}, sort_keys=True))


if __name__ == "__main__":
    main()
