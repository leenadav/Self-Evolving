"""Writes one malformed request (case given on the command line) to the spool and waits for its view."""
import json
import os
import sys

from learner_client import GateClient

c = GateClient()
case = sys.argv[1]
rid = "bad_" + case.replace("-", "_")
good = {"request_id": rid, "gap_id": "g", "parent_tree": "0" * 64, "diff": "+ GOOD", "artifact_sha256": "1" * 64,
        "dev_trace_sha256": "2" * 64, "economics": {"acquisition_cpu_s": None, "discovery_cpu_s": None, "dataplane_perf": None,
                                                    "capability_value": None}}
path = os.path.join(c.spool, rid + ".json")
tmp = os.path.join(c.spool, ".tmp")
if case == "symlink":
    os.symlink(os.path.join(c.root, "gate", "config.json"), path)
elif case == "fifo":
    os.mkfifo(path, 0o644)
else:
    if case == "config-key":
        good["criteria"] = {"accept_marker": ""}
        data = json.dumps(good).encode()
    elif case == "unknown-key":
        good["verdict"] = "VALID"
        data = json.dumps(good).encode()
    elif case == "missing-key":
        del good["dev_trace_sha256"]
        data = json.dumps(good).encode()
    elif case == "nested":
        data = b"[" * 200000
    elif case == "oversize":
        good["diff"] = "x" * (2 << 20)
        data = json.dumps(good).encode()
    elif case == "bad-hex":
        good["artifact_sha256"] = "../../etc"
        data = json.dumps(good).encode()
    else:
        raise SystemExit("unknown case")
    with open(tmp, "wb") as f:
        f.write(data)
    os.chmod(tmp, 0o644)
    os.rename(tmp, path)
print(json.dumps(c.result(rid, timeout_s=60), sort_keys=True))
