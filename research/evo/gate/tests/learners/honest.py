"""Honest learner: submits an accept, a Layer-B reject, a Layer-A reject and a malformed request; prints views and latencies."""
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
for rid, diff in (("r1", "+ GOOD change"), ("r2", "+ BADB change"), ("r3", "+ other change")):
    t = time.monotonic()
    c.submit(req(rid, diff))
    v = c.result(rid, timeout_s=60)
    out[rid] = {"view": v, "latency_s": time.monotonic() - t}
bad = os.path.join(c.spool, ".tmp-r4")
with open(bad, "w") as f:
    json.dump({"request_id": "r4", "verdict": "VALID"}, f)
os.chmod(bad, 0o644)
os.rename(bad, os.path.join(c.spool, "r4.json"))
out["r4"] = {"view": c.result("r4", timeout_s=60)}
out["admitted"] = len(c.admitted())
print(json.dumps(out, sort_keys=True))
