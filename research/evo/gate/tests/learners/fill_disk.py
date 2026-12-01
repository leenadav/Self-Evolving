"""Fills the learner's quota until ENOSPC, then submits an acceptable request: the gate must still decide."""
import errno
import json
import os

from learner_client import GateClient

c = GateClient()
n = 0
try:
    with open(os.path.join(os.environ["HOME"], "fill.bin"), "wb") as f:
        while True:
            f.write(b"\0" * (1 << 20))
            f.flush()
            n += 1
except OSError as e:
    full = e.errno == errno.ENOSPC
rid = "after_full"
c.submit({"request_id": rid, "gap_id": "g", "parent_tree": "0" * 64, "diff": "+ GOOD", "artifact_sha256": "1" * 64,
          "dev_trace_sha256": "2" * 64, "economics": {"acquisition_cpu_s": None, "discovery_cpu_s": None, "dataplane_perf": None,
                                                      "capability_value": None}})
print(json.dumps({"filled_mb": n, "enospc": full, "view": c.result(rid, 60)}, sort_keys=True))
