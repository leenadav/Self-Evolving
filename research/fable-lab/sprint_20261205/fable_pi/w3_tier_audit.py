#!/usr/bin/env python3
"""PI audit of w3_instrument/results_w3.json: on how many gaps does the prototype's EXACT claim rest on its
cheapest-edit prior?  Run: python3 w3_tier_audit.py  (writes w3_tier_audit.txt)"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "..", "w3_instrument", "results_w3.json")))
lines = []
for mode in ("W3_noquery", "W3_query"):
    rows = d[mode]
    claimed = [r for r in rows if r["verdict"] in ("exact", "behavioural", "gate_rejected", "wrong_accepted")]
    wrong = [r for r in claimed if r["verdict"] in ("gate_rejected", "wrong_accepted")]
    ok = [r for r in rows if r["verdict"] in ("exact", "behavioural")]
    led = lambda r, k: r["ledger"].get(k, 0)
    lines.append("%s: EXACT claims %d, wrong %d; successes %d; one consistent edit in the whole grammar %d; "
                 "claim rests on the cheapest tier (more consistent edits at higher cost) %d; "
                 "found by a chain of two probes %d"
                 % (mode, len(claimed), len(wrong), len(ok), sum(led(r, "N_consistent") == 1 for r in ok),
                    sum(led(r, "N_consistent") > led(r, "N_min_cost") for r in ok),
                    sum(led(r, "N_consistent") == 0 for r in ok)))
open(os.path.join(HERE, "w3_tier_audit.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
