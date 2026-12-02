#!/usr/bin/env python3
"""Offline replay of check-order policies on a dev verdict table (verdict_table.py), charged by the CF unit table
(build+dev check = 1, build failure = 0, one witness recheck = 1, gate submission = 1).

Every verdict comes from the table, i.e. from the frozen adapter on dev data; nothing is estimated. A policy may only use
results it has already paid for (adaptive orders learn from earlier charged rechecks, never from the table directly).
Stops a gap at its first submittable candidate (the gate verdict is not simulated: the gate holdout is never read).

  python3 -B policy_sim.py verdict_table.json [--caps 64,200,100000]
"""
import argparse
import json

INV = "INVALID"


class Store:
    def __init__(self):
        self.keys, self.stats = [], {}     # stats: key -> [rechecks paid, INVALIDs seen]

    def add(self, keys):
        for k in keys:
            k = json.dumps(k)
            if k not in self.stats:
                self.keys.append(k)
                self.stats[k] = [0, 0]


def run_gap(T, gid, store, cap, policy, dev_stats):
    g = T["gaps"][gid]
    used, rech, out = 1, 0, {"tested": 0, "built": 0, "submittable_rank": None, "reached_rank": 0}   # 1 = the m1 observation
    for cid in g["order"]:
        c = g["cands"][cid]
        W = list(store.keys)
        need = (2 * len(W) + 2) if policy == "frozen" else 2
        if cap - used < need:
            out["stop"] = "budget"
            break
        out["reached_rank"] = c["rank"]
        if not c.get("build_ok"):
            continue
        out["built"] += 1
        row = T["recheck"][gid + ":" + cid]

        def recheck(keys, row=row):
            nonlocal used, rech
            for k in keys:
                if used >= cap:
                    return "cap"
                used += 1
                rech += 1
                v = row[k]
                store.stats[k][0] += 1
                if v == INV:
                    store.stats[k][1] += 1
                    return "kill"
            return "pass"

        def dev(c=c):
            nonlocal used
            used += 1
            dev_stats[0] += 1
            store.add(c["dev_witness_keys"])
            ok = c["submittable"]
            if not ok:
                dev_stats[1] += 1
            return ok

        if policy == "frozen":
            r = recheck(W)
            if r == "cap":
                out["stop"] = "budget"
                break
            if r == "kill":
                continue
            ok = dev()
        elif policy in ("dev_first", "dev_first_norecheck"):
            ok = dev()
            if ok and policy == "dev_first":
                r = recheck(W)
                ok = r == "pass"
        elif policy == "adaptive":
            # cost-aware order of a conjunction of pass/fail tests: highest estimated kill rate per unit cost first
            # (Laplace estimates from results already charged in this run); every test costs 1 unit here
            tests = [("w", k, (store.stats[k][1] + 1.0) / (store.stats[k][0] + 2.0)) for k in W]
            tests.append(("dev", None, (dev_stats[1] + 1.0) / (dev_stats[0] + 2.0)))
            tests.sort(key=lambda t: -t[2])
            ok, killed = True, False
            for kind, k, _ in tests:
                if used >= cap:
                    killed = True
                    out["stop"] = "budget"
                    break
                if kind == "dev":
                    if not dev():
                        killed = True
                        break
                elif recheck([k]) == "kill":
                    killed = True
                    break
            ok = not killed
            if out.get("stop"):
                break
        out["tested"] += 1
        if ok:
            core = 0 if policy == "dev_first_norecheck" else len(store.keys)
            if cap - used < core + 1:
                out["stop"] = "valid_unaffordable"
                break
            used += core + 1
            rech += core
            out["submittable_rank"] = c["rank"]
            out["stop"] = "submittable"
            break
    out.update(checks=used, rechecks=rech)
    out.setdefault("stop", "list_end")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("table")
    ap.add_argument("--caps", default="64,200,100000")
    a = ap.parse_args()
    with open(a.table) as f:
        T = json.load(f)
    gids = sorted(T["gaps"], key=lambda g: list(T["gaps"]).index(g))
    res = []
    for cap in [int(x) for x in a.caps.split(",")]:
        for pol in ("frozen", "dev_first", "dev_first_norecheck", "adaptive"):
            store, dev_stats = Store(), [0, 0]
            for gid in T.get("gap_order") or gids:
                r = run_gap(T, gid, store, cap, pol, dev_stats)
                r.update(cap=cap, policy=pol, gap=gid)
                res.append(r)
                print(json.dumps(r, sort_keys=True))
    return res


if __name__ == "__main__":
    main()
