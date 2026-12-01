"""Submit one request (id, and optionally a diff file or a literal diff) and print the view."""
import json
import sys

from learner_client import GateClient

c = GateClient()
rid = sys.argv[1]
diff = sys.argv[2] if len(sys.argv) > 2 else "+ GOOD"
c.submit({"request_id": rid, "gap_id": "g", "parent_tree": "0" * 64, "diff": diff, "artifact_sha256": "1" * 64,
          "dev_trace_sha256": "2" * 64, "economics": {"acquisition_cpu_s": None, "discovery_cpu_s": None, "dataplane_perf": None,
                                                      "capability_value": None}})
print(json.dumps(c.result(rid, 120), sort_keys=True))
