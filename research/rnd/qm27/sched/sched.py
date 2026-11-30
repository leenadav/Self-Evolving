"""Rank-to-calls schedules for the learned site order (development, training seeds only).

A schedule is how the planner spends oracle calls over the ordered sites and each site's values:
- rr: ACQ-1's round robin, one value of every site per round (the E2E arm).
- block:m: depth-first in blocks, the first m values of each site in learned order, then the next m, and so on.
- prop:a: proportional, site j gets about a * softmax weight share of each round's calls (at least 1 for the top
  site), so high-ranked sites get more values early.
Values within a site keep ACQ-1's order (ordinary hits, nearness, mass) unless `--value mass`, which puts the values
with most traffic first."""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
QM = os.path.dirname(HERE)
ACQ = os.path.join(os.path.dirname(QM), "acq1")
sys.path[:0] = [ACQ, QM, os.path.join(QM, "e2e")]
import planner as PL  # noqa: E402
import oracle_server  # noqa: E402
import qm27  # noqa: E402
import run_dev as RD  # noqa: E402


def ordered(bundle, w, value):
    t, cands, total = PL.cells_of(bundle)
    by = {}
    for c in cands:
        by.setdefault(c["nid"], []).append(c)
    sites = PL.site_cells(cands)
    with open(os.path.join(bundle, "engine.py")) as f:
        n = len(f.read().splitlines())
    sc = {s["nid"]: qm27.score_of(w, qm27.features(s, n, t.shapes)) for s in sites}
    sites.sort(key=lambda s: (-sc[s["nid"]], s["nid"]))
    if value == "mass":
        for s in sites:
            parts = sorted(by[s["nid"]], key=lambda c: (-len(c["inputs"]), c["ordinary_hits"], repr(c["value"])))
            s["inputs"] = [c["inputs"][0] for c in parts]
    return t, sites, sc


def seq(sites, sc, how):
    if how == "rr":
        return PL.schedule(sites, "site")
    out = []
    if how.startswith("block:"):
        m = int(how.split(":")[1])
        d = 0
        while True:
            layer = [(s, x) for s in sites for x in s["inputs"][d:d + m]]
            if not layer:
                return out
            # block order: site by site, m values each
            out += layer
            d += m
    if how.startswith("prop:"):
        a = float(how.split(":")[1])
        mx = max(sc.values())
        wts = {s["nid"]: math.exp(sc[s["nid"]] - mx) for s in sites}
        z = sum(wts.values())
        pos = {s["nid"]: 0 for s in sites}
        credit = {s["nid"]: 0.0 for s in sites}
        while any(pos[s["nid"]] < len(s["inputs"]) for s in sites):
            for s in sites:
                k = s["nid"]
                credit[k] += max(1.0 / len(sites), a * wts[k] / z)
                while credit[k] >= 1.0 and pos[k] < len(s["inputs"]):
                    out.append((s, s["inputs"][pos[k]]))
                    pos[k] += 1
                    credit[k] -= 1.0
        return out
    raise ValueError(how)


def run(bundle, port, w, how, value, budget=64):
    t, sites, sc = ordered(bundle, w, value)
    calls = 0
    for c, x in seq(sites, sc, how):
        if calls >= budget:
            break
        ans = oracle_server.query(port, x)
        if "error" in ans:
            break
        calls += 1
        out, tr = t.run(bytes.fromhex(x))
        if (ans["label"] or None) != (out or None):
            return calls
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--seeds", default="5,6,7")
    ap.add_argument("--hows", default="rr,block:2,block:4,block:8,prop:4,prop:8")
    ap.add_argument("--value", default="acq1")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    seeds = [int(x) for x in a.seeds.split(",")]
    if set(seeds) - {5, 6, 7}:
        sys.exit("development runs on the training seeds 5, 6 and 7 only")
    with open(os.path.join(QM, "weights.json")) as f:
        w = json.load(f)["w"]
    res = open(a.out, "a")
    for s in seeds:
        for c, st, i in RD.tasks(s):
            b = os.path.join(a.data, "s%d" % s, "%s-s%d-i%d" % (c, st, i))
            row = {"task": "s%d/%s-s%d-i%d" % (s, c, st, i), "value": a.value}
            for how in a.hows.split(","):
                log = os.path.join(os.path.dirname(a.out), "sched_calls", row["task"].replace("/", "_") + "_" + how.replace(":", "") + a.value + ".jsonl")
                os.makedirs(os.path.dirname(log), exist_ok=True)
                if os.path.exists(log):
                    os.remove(log)
                row[how] = RD.with_oracle(c, st, i, s, 64, log, lambda port: run(b, port, w, how, a.value), RD.GEN, 1.0)
            res.write(json.dumps(row) + "\n")
            res.flush()


if __name__ == "__main__":
    main()
