"""Rows for the PR B A/B: per gap, from each loop ledger's attempt records (outcome, admitted, checks, tally), replay timeouts per
gap, and wall time (run_start to run_end wall_t). Counts only; gap ids are the loop's hashes plus M1 ids.
usage: python3 -B ab_rows.py OFF/run.jsonl N3/run.jsonl"""
import json
import sys


def load(p):
    recs = [json.loads(x)["payload"] for x in open(p)]
    att = {r["gap"]: r for r in recs if r.get("stage") == "attempt"}
    ch = {}
    for r in recs:
        if r.get("stage") == "charge":
            ch[r["gap"]] = max(ch.get(r["gap"], 0), r.get("check_n", 0))
    rt = {}
    for r in recs:
        if r.get("stage") == "replay_timeout":
            rt[r["gap"]] = rt.get(r["gap"], 0) + 1
    ws = [r.get("wall_t") for r in recs if r.get("wall_t") is not None]
    start = next(r for r in recs if r.get("stage") == "run_start")
    end = [r for r in recs if r.get("stage") == "run_end"]
    return {"att": att, "checks": ch, "rt": rt, "tb": [r for r in recs if r.get("stage") == "timeout_budget"],
            "start": start, "end": end[-1] if end else None, "wall": (max(ws) - min(ws)) if ws else None, "n": len(recs)}


def row(a, g):
    x = a["att"].get(g) or {}
    t = dict(x.get("tally") or {})
    return {"outcome": x.get("outcome"), "admitted": bool(x.get("admitted")), "m1": x.get("m1_gap_id"), "checks": a["checks"].get(g, 0),
            "timeouts": a["rt"].get(g, 0), "tally": t}


off, n3 = load(sys.argv[1]), load(sys.argv[2])
gaps = sorted(set(off["att"]) | set(n3["att"]))
out = {"records": {"off": off["n"], "n3": n3["n"]}, "wall_s_from_wall_t": {"off": off["wall"], "n3": n3["wall"]},
       "run_end": {"off": bool(off["end"]), "n3": bool(n3["end"])}, "timeout_budget_records": len(n3["tb"]), "rows": []}
for g in gaps:
    ro, rn = row(off, g), row(n3, g)
    same = {k: ro[k] == rn[k] for k in ("outcome", "admitted", "checks", "timeouts", "tally")}
    out["rows"].append({"gap": g, "m1": ro["m1"] or rn["m1"], "off": ro, "n3": rn, "identical": all(same.values()),
                        "differs_in": [k for k, v in same.items() if not v]})
out["closures"] = {"off": sum(r["off"]["admitted"] for r in out["rows"]), "n3": sum(r["n3"]["admitted"] for r in out["rows"])}
out["rows_changed"] = [r["gap"] for r in out["rows"] if not r["identical"]]
print(json.dumps(out, indent=1, sort_keys=True))
