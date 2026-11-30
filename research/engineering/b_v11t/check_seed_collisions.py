#!/usr/bin/env python3
"""Collision check for the B-V11T seed blocks (independently agent-authored, not human-authored).
  python3 -B check_seed_collisions.py --registry ../m3_generator/results/v12_seeds_used.jsonl --main 50001-50240 --control 60001-60240 [--before-line N]
--before-line N checks against only the first N registry lines (the registry as it was before this registration, 452 lines), so the check can be rerun after the 480 reserved lines were appended."""
import argparse, json
ap = argparse.ArgumentParser(); ap.add_argument("--registry", required=True); ap.add_argument("--main", required=True); ap.add_argument("--control", required=True); ap.add_argument("--before-line", type=int)
a = ap.parse_args()
rng = lambda s: set(range(int(s.split("-")[0]), int(s.split("-")[1]) + 1))
rows = [json.loads(l) for l in open(a.registry) if l.strip()]
if a.before_line:
    rows = rows[:a.before_line]
used = {r["seed"] for r in rows if isinstance(r.get("seed"), int)}
M, C = rng(a.main), rng(a.control)
allb = M | C
bands = {x + d for x in allb for d in (-5000, 5000)}
res = {"registry_lines_checked": len(rows), "distinct_registered_seeds": len(used), "main_size": len(M), "control_size": len(C),
       "main_in_registry": sorted(M & used), "control_in_registry": sorted(C & used), "main_control_overlap": sorted(M & C),
       "plus_minus_5000_in_registry": sorted(bands & used), "in_2026120101_to_2026120104": sorted(allb & {2026120101, 2026120102, 2026120103, 2026120104})}
res["clear"] = not any(res[k] for k in ("main_in_registry", "control_in_registry", "main_control_overlap", "plus_minus_5000_in_registry", "in_2026120101_to_2026120104"))
print(json.dumps(res, sort_keys=True, indent=1))
