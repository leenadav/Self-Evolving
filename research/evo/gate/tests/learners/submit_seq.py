"""Submit requests in order (argv: rid diff rid diff ...), waiting for each view; print one JSON line per request."""
import json
import sys

from learner_client import GateClient

c = GateClient()
args = sys.argv[1:]
for rid, diff in zip(args[0::2], args[1::2]):
    c.submit({"request_id": rid, "gap_id": "g", "parent_tree": "0" * 64, "diff": diff, "artifact_sha256": "1" * 64,
              "dev_trace_sha256": "2" * 64, "economics": {"acquisition_cpu_s": None, "discovery_cpu_s": None, "dataplane_perf": None,
                                                          "capability_value": None}})
    print(json.dumps(dict(c.result(rid, 1800) or {"timeout": True}, rid=rid), sort_keys=True), flush=True)
