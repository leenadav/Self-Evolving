"""Learner side of the admission gate (INTERFACE.md section 3; same paths and schema as research/evo/gate/learner_client.py, PR #373).

The learner writes requests into the spool and reads the gate-written learner view. Nothing else is shared with it.
  spool  ROOT/spool/<request_id>.json   (written as ROOT/spool/.tmp-<id>, then renamed; dot files are ignored by the gate)
  view   ROOT/view/<request_id>.json = {"accept": bool, "reason_class": str}, released at a fixed delay
  halt   ROOT/view/HALT                 -> result() is {"accept": false, "reason_class": "gate-halted"}
LocalGateStub runs a check in-process for development of the loop only. Every record it produces says
"gate: stub (not isolated)", and a stub run never counts toward the 2-gap goal."""
import json
import os
import re
import time

REQUEST_KEYS = ("request_id", "gap_id", "parent_tree", "diff", "artifact_sha256", "dev_trace_sha256", "economics")
ECON_KEYS = ("acquisition_cpu_s", "discovery_cpu_s", "dataplane_perf", "capability_value")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MAX_BYTES = 1 << 20


class GateError(Exception):
    pass


def check_request(req):
    if set(req) != set(REQUEST_KEYS):
        raise GateError("request keys must be exactly %s" % (REQUEST_KEYS,))
    if not ID_RE.match(req["request_id"]):
        raise GateError("bad request_id %r" % (req["request_id"],))
    if set(req["economics"]) != set(ECON_KEYS):
        raise GateError("economics keys must be exactly %s" % (ECON_KEYS,))
    body = json.dumps(req, sort_keys=True).encode("utf-8")
    if len(body) > MAX_BYTES:
        raise GateError("request over 1 MiB")
    return body


class GateClient(object):
    kind = "gate: isolated"

    def __init__(self, root="/srv/edv0", poll_s=1.0, timeout_s=None):
        """timeout_s: how long result() waits for a view, a run parameter (dev_run --gate-timeout-s, set from the gate lane's measured
        worst case; CF 02:30Z). None (no parameter given) refuses result(): no wait length is hardcoded here."""
        self.root, self.poll_s, self.timeout_s = root, poll_s, timeout_s

    def submit(self, req):
        body = check_request(req)
        spool = os.path.join(self.root, "spool")
        tmp = os.path.join(spool, ".tmp-" + req["request_id"])
        with open(tmp, "wb") as f:
            f.write(body)
        os.chmod(tmp, 0o644)   # the gate is not in the learner's group (gate thread, 18:52Z)
        os.rename(tmp, os.path.join(spool, req["request_id"] + ".json"))
        return req["request_id"]

    def result(self, request_id, timeout_s=None):
        """The learner view, or None when none arrived within the wait (the caller logs that as a gate ERROR, never a reject)."""
        timeout_s = self.timeout_s if timeout_s is None else timeout_s
        if timeout_s is None:
            raise GateError("no gate timeout: pass --gate-timeout-s (the gate lane's measured worst case)")
        view = os.path.join(self.root, "view")
        end = time.time() + timeout_s
        while True:
            if os.path.exists(os.path.join(view, "HALT")):
                return {"accept": False, "reason_class": "gate-halted"}
            p = os.path.join(view, request_id + ".json")
            if os.path.exists(p):
                with open(p) as f:
                    v = json.load(f)
                return {"accept": v.get("accept") is True, "reason_class": str(v.get("reason_class", ""))}
            if time.time() >= end:
                return None
            time.sleep(self.poll_s)


class LocalGateStub(object):
    """Development stand-in: `check(req)` -> (accept, reason_class). Not isolated, so it never counts toward the goal."""
    kind = "gate: stub (not isolated)"

    def __init__(self, check):
        self.check, self._res = check, {}

    def submit(self, req):
        check_request(req)
        acc, why = self.check(req)
        self._res[req["request_id"]] = {"accept": bool(acc), "reason_class": why}
        return req["request_id"]

    def result(self, request_id, timeout_s=0):
        return self._res.get(request_id)
