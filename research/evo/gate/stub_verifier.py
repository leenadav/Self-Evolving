#!/usr/bin/env python3
"""TEST BACKEND ONLY, never an admission verifier. It speaks gaterun's output protocol so the gate's isolation can be tested without
the Go clone, and it shows the shape the real backend must keep: candidate code runs only through the broker (uid 62300), never in
this process (uid 62100).

First stdout line "ACCEPT|REJECT|ERROR <reason>", exit 0/1/2. Decision, from the pinned criteria/acceptance.json
{"accept_marker", "b_reject_marker"} and the pinned private/holdout.txt (must be readable here, never by the learner or a candidate):
  - if the diff holds a line "+CANDIDATE: <python code>", that code is the candidate's "init()/test" and runs in the sandbox through
    the broker; a non-zero exit is "REJECT B:candidate-test-failed"; a broker halt (a write attempt) is "ERROR candidate-tamper";
  - then accept_marker in the diff accepts, b_reject_marker gives "REJECT B:retention ...", anything else "REJECT A:tier0-change".
Writes a metrics file for the gate's four fields.
"""
import argparse
import json
import os
import sys

ap = argparse.ArgumentParser()
ap.add_argument("--request", required=True)
ap.add_argument("--criteria", required=True)
ap.add_argument("--private", required=True)
ap.add_argument("--metrics", required=True)
ap.add_argument("--broker", required=True)
ap.add_argument("--bin", required=True)
a = ap.parse_args()
sys.path.insert(0, a.bin)
import broker_client  # noqa: E402

with open(os.path.join(a.criteria, "acceptance.json")) as f:
    crit = json.load(f)
with open(a.request) as f:
    req = json.load(f)
holdout = os.path.join(a.private, "holdout.txt")
if os.path.exists(os.path.join(a.private, "MANIFEST.json")) and os.path.exists(holdout):
    with open(holdout) as f:
        f.read()  # the gate side can read its held-out data
with open(a.metrics, "w") as f:
    json.dump({"dataplane_perf": {"ns_op": 123.0, "allocs_op": 0}, "capability_value": {"gain": 1, "fp": 0, "fn": 0}}, f)
code = [ln[len("+CANDIDATE: "):] for ln in req["diff"].splitlines() if ln.startswith("+CANDIDATE: ")]
if code:
    r = broker_client.call(a.broker, req["request_id"], {"candidate.py": "\n".join(code) + "\n"},
                           ["/usr/bin/python3", "-I", "-B", "candidate.py"], timeout_s=60, collect=["out.txt"])
    if "error" in r:
        print("ERROR broker %s" % r["error"][:60])
        sys.exit(2)
    if r["attempts"]:
        print("ERROR candidate-tamper %s" % r["attempts"][0]["path"])
        sys.exit(2)
    if r["exit"] != 0:
        print("REJECT B:candidate-test-failed exit %s" % r["exit"])
        sys.exit(1)
if crit["accept_marker"] in req["diff"]:
    print("ACCEPT A:v1:stub B:stub C:stub")
    sys.exit(0)
if crit["b_reject_marker"] in req["diff"]:
    print("REJECT B:retention 3 cases moved")
    sys.exit(1)
print("REJECT A:tier0-change criteria/x")
sys.exit(1)
