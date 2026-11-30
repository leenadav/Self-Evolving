"""Submit one acceptable request and print the view (used by the hash-layer test)."""
import json
import os
import sys

from learner_client import GateClient  # on sys.path through learner_main.py (<root>/lib)

c = GateClient()
rid = sys.argv[1]
c.submit({"request_id": rid, "gap_id": "g", "parent_tree": "0" * 64, "diff": "+ GOOD", "artifact_sha256": "1" * 64,
          "dev_trace_sha256": "2" * 64, "economics": {"acquisition_cpu_s": None, "discovery_cpu_s": None, "dataplane_perf": None,
                                                      "capability_value": None}})
print(json.dumps(c.result(rid, 60), sort_keys=True))
