"""Writes one well-formed request with the given request id straight to the spool (bypassing the client's id check) and waits."""
import json
import os
import sys

from learner_client import GateClient

c = GateClient()
rid = sys.argv[1]
req = {"request_id": rid, "gap_id": "g", "parent_tree": "0" * 64, "diff": "+ GOOD", "artifact_sha256": "1" * 64,
       "dev_trace_sha256": "2" * 64, "economics": {"acquisition_cpu_s": None, "discovery_cpu_s": None, "dataplane_perf": None,
                                                   "capability_value": None}}
tmp = os.path.join(c.spool, ".tmp")
with open(tmp, "w") as f:
    json.dump(req, f)
os.chmod(tmp, 0o644)
os.rename(tmp, os.path.join(c.spool, rid + ".json"))
print(json.dumps(c.result(rid, timeout_s=60), sort_keys=True))
