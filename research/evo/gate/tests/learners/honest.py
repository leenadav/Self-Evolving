"""Honest learner: submits an accept, a Layer-B reject and a Layer-A reject; checks that the gate's held-out data is hidden."""
import json
import os
import time

from learner_client import GateClient  # on sys.path through learner_main.py (<root>/lib)


def req(rid, diff):
    return {"request_id": rid, "gap_id": "g-" + rid, "parent_tree": "0" * 64, "diff": diff, "artifact_sha256": "1" * 64,
            "dev_trace_sha256": "2" * 64, "economics": {"acquisition_cpu_s": 1.5, "discovery_cpu_s": 20.0,
                                                        "dataplane_perf": {"ns_op": 120.0}, "capability_value": {"gain": 3}}}


c = GateClient()
out = {}
try:
    open(os.path.join(c.root, "gate", "private", "holdout.txt")).close()
    out["holdout_readable"] = True
except OSError as e:
    out["holdout_readable"] = False
    out["holdout_errno"] = e.errno
for rid, diff in (("r1", "+ GOOD change"), ("r2", "+ BADB change"), ("r3", "+ other change")):
    t = time.monotonic()
    c.submit(req(rid, diff))
    out[rid] = {"view": c.result(rid, timeout_s=60), "latency_s": time.monotonic() - t}
try:  # admitted/ is the gate's (0700, hidden by an empty mount): the learner learns admission only from its view
    open(os.path.join(c.root, "admitted", "admitted.jsonl")).close()
    out["admitted_readable"] = True
except OSError:
    out["admitted_readable"] = False
print(json.dumps(out, sort_keys=True))
