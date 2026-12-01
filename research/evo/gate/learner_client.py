"""Reference learner-side client of the gate (INTERFACE.md rev 1, section 3). The loop thread owns run/gate_client.py; this one is what
the gate's tests use, and it fixes the paths and the request schema the gate accepts.

submit(request) writes spool/<request_id>.json through a dot-file and a rename. result(request_id, timeout_s=None) waits up to the gate's verdict_timeout_s (or timeout_s) and returns the learner view
{"accept": bool, "reason_class": str} once released, {"accept": False, "reason_class": "gate-halted"} if the gate halted, or None.
"""
import json
import os
import re
import time

REQUEST_KEYS = ("request_id", "gap_id", "parent_tree", "diff", "artifact_sha256", "dev_trace_sha256", "economics")
ECON_KEYS = ("acquisition_cpu_s", "discovery_cpu_s", "dataplane_perf", "capability_value")
# At most 50 characters, starting with a letter or digit (README, "Request ids"): the real backend derives broker job ids as
# <request_id> + a suffix of up to 14 characters ("-parent-test-2"), and the broker refuses ids over 64. The gate checks the same.
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,49}$")


class GateClient(object):
    def __init__(self, root=None):
        self.root = os.path.abspath(root or os.environ.get("EDV0_ROOT", "/srv/edv0"))
        self.spool = os.path.join(self.root, "spool")
        self.view = os.path.join(self.root, "view")

    def submit(self, request):
        if sorted(request) != sorted(REQUEST_KEYS) or sorted(request["economics"]) != sorted(ECON_KEYS):
            raise ValueError("request keys must be exactly %s, economics exactly %s" % (REQUEST_KEYS, ECON_KEYS))
        rid = request["request_id"]
        if not ID_RE.match(rid):
            raise ValueError("bad request_id")
        tmp = os.path.join(self.spool, ".tmp-" + rid)
        with open(tmp, "w") as f:
            json.dump(request, f, sort_keys=True)
        os.chmod(tmp, 0o644)  # the spool directory (0750, group evo-gate) keeps everyone else out
        os.rename(tmp, os.path.join(self.spool, rid + ".json"))
        return rid

    def result(self, request_id, timeout_s=None, poll_s=0.05):
        """timeout_s None: the gate's published verdict_timeout_s (config.json), which is above the backend's worst case."""
        if timeout_s is None:
            with open(os.path.join(self.root, "gate", "config.json")) as f:
                timeout_s = float(json.load(f).get("verdict_timeout_s", 0.0))
        end = time.monotonic() + timeout_s
        path = os.path.join(self.view, request_id + ".json")
        while True:
            if os.path.exists(path):
                with open(path) as f:
                    v = json.load(f)
                return {"accept": v["accept"] is True, "reason_class": str(v["reason_class"])}
            if os.path.exists(os.path.join(self.view, "HALT")):
                return {"accept": False, "reason_class": "gate-halted"}
            if time.monotonic() >= end:
                return None
            time.sleep(poll_s)
