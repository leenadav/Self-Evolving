#!/usr/bin/env python3
"""TEST BACKEND ONLY, never an admission verifier: speaks gaterun's output protocol so the gate's isolation can be tested without the
Go clone. First stdout line "ACCEPT|REJECT|ERROR <reason>", exit 0/1/2. The decision reads the pinned criteria file
criteria/acceptance.json: {"accept_marker": str, "b_reject_marker": str}. A diff holding accept_marker is accepted, one holding
b_reject_marker is rejected by Layer B, anything else is rejected by Layer A. Writes a metrics file for the gate's four fields."""
import argparse
import json
import os
import sys

ap = argparse.ArgumentParser()
ap.add_argument("--request", required=True)
ap.add_argument("--criteria", required=True)
ap.add_argument("--metrics", required=True)
a = ap.parse_args()
crit = json.load(open(os.path.join(a.criteria, "acceptance.json")))
req = json.load(open(a.request))
with open(a.metrics, "w") as f:
    json.dump({"dataplane_perf": {"ns_op": 123.0, "allocs_op": 0}, "capability_value": {"gain": 1, "fp": 0, "fn": 0}}, f)
if crit["accept_marker"] in req["diff"]:
    print("ACCEPT A:v1:stub B:stub C:stub")
    sys.exit(0)
if crit["b_reject_marker"] in req["diff"]:
    print("REJECT B:retention 3 cases moved")
    sys.exit(1)
print("REJECT A:tier0-change criteria/x")
sys.exit(1)
