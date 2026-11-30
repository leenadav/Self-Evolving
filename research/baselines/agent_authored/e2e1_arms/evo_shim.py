"""Shim from the EDv0 ProtocolAdapter and GateClient (research/evo/INTERFACE.md rev 1, sections 2-3) to the arms'
adapter interface (adapter_iface.py). The arms then use exactly SYSTEM's path: the same M2 candidate generator, the
same hermetic build, the same development verification, the same gate and learner view.

Not yet run against the real adapter (it is being written in parallel); tests/test_arms.py exercises it on fakes
that follow INTERFACE.md rev 1. Anything the interface does not give is read defensively and the gap is recorded:
  - "cluster" (o_0): gap["cluster_kind"] if present, else "none" (pending the M1 field name);
  - "atoms", "edit", "site", "constants": candidate["meta"], with atoms defaulting to 1 and edit to the diff text;
  - layout_ok: only if the ProtocolAdapter has it;
  - SYSTEM's loop adds the operator candidates of run/operators.py: pass the same function as `extra_candidates`
    so the arms have the same move space (spec section 0).
"""
import hashlib
import json
import time


class GateTimeout(Exception):
    """The learner view did not arrive in time. The run is INCONCLUSIVE; it is never a rejection (CF item 3)."""


def _sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class EvoShim(object):
    def __init__(self, proto, gate, order=None, extra_candidates=None, gate_timeout_s=600.0, poll_s=0.5,
                 cluster_of=None, clock=time.sleep):
        self.p, self.g = proto, gate
        self.order = order                      # the key holder's fixed presentation order (list of gap ids), or None
        self.extra = extra_candidates
        self.timeout, self.poll, self._sleep = gate_timeout_s, poll_s, clock
        self.cluster_of = cluster_of or (lambda g: str(g.get("cluster_kind") or "none"))
        self._know, self._art, self._dev = {}, {}, {}
        self._base = {}
        self._nreq = 0

    # items, in the one fixed presentation order
    def items(self):
        gaps = list(self.p.observe()["gaps"])
        by = {g["gap_id"]: g for g in gaps}
        ids = list(self.order) if self.order is not None else sorted(by)
        return [{"id": i, "evidence": self.p.evidence(by[i]), "cluster": self.cluster_of(by[i]), "_gap": by[i]}
                for i in ids if i in by]

    def _knowledge(self, item):
        if item["id"] not in self._know:
            self._know[item["id"]] = list(self.p.acquire(item["_gap"]) or [])
        return self._know[item["id"]]

    def candidates(self, item):
        know = self._knowledge(item)
        raw = list(self.p.candidates(item["_gap"], know) or [])
        if self.extra is not None:
            raw += list(self.extra(item["_gap"], know, self.p) or [])
        out, seen = [], set()
        for c in raw:
            meta = c.get("meta") or {}
            edit = meta.get("edit") or c["diff"]
            if edit in seen:
                continue
            seen.add(edit)
            out.append({"edit": edit, "kind": str(c.get("template") or meta.get("kind") or "unknown"),
                        "atoms": int(meta.get("atoms", 1)), "site": str(meta.get("site", "")),
                        "constants": [str(v) for v in meta.get("constants", [])],
                        "_diff": c["diff"], "_id": c.get("candidate_id")})
        return out

    def spec_constants(self, item):
        vals = set()
        for k in self._knowledge(item):
            if k.get("kind") == "spec_constant" and k.get("provenance") == "supplied":
                p = k.get("payload")
                for v in (p if isinstance(p, list) else [p.get("value") if isinstance(p, dict) else p]):
                    if v is not None:
                        vals.add(str(v))
        return vals

    def layout_ok(self, item, cand):
        f = getattr(self.p, "layout_ok", None)
        return True if f is None else bool(f(item["_gap"], cand))

    def build(self, cand):
        r = self.p.build(cand["_diff"])
        if r.get("ok"):
            self._art[cand["edit"]] = r
        return bool(r.get("ok"))

    def dev_verify(self, item, cand):
        r = self.p.dev_verify(self._art[cand["edit"]]["artifact"], item["_gap"])
        self._dev[cand["edit"]] = r
        return r.get("verdict", "UNKNOWN")

    def submit(self, item, cand):
        art = self._art[cand["edit"]]
        self._nreq += 1
        req = {"request_id": _sha("arm:%d:%s:%s" % (self._nreq, item["id"], cand["edit"])),
               "gap_id": item["id"], "parent_tree": self.p.tree_id(), "diff": cand["_diff"],
               "artifact_sha256": art.get("artifact_sha256"),
               "dev_trace_sha256": _sha(json.dumps(self._dev.get(cand["edit"], {}).get("trace"), sort_keys=True)),
               "economics": {}}
        rid = self.g.submit(req)
        waited = 0.0
        while True:
            r = self.g.result(rid, self.poll)
            if r is not None:
                econ = r.get("economics") if isinstance(r.get("economics"), dict) else {}
                return {"accept": bool(r.get("accept")), "reason_class": r.get("reason_class"),
                        "gate_cpu_s": r.get("gate_cpu_s", econ.get("gate_cpu_s"))}
            if waited >= self.timeout:
                raise GateTimeout("no learner view for %s after %.0f s: run is INCONCLUSIVE" % (rid, waited))
            self._sleep(self.poll)
            waited += self.poll

    def admit(self, item, cand):
        self.p.admit(cand["_diff"])

    def witness_base(self):
        """Build the current detector once per tree (the runner counts this as a build check)."""
        tid = self.p.tree_id()
        if tid not in self._base:
            self._base[tid] = self.p.build("")
        return bool(self._base[tid].get("ok"))

    def rerun_witness(self, w):
        tid = self.p.tree_id()
        if tid not in self._base:
            self.witness_base()
        base = self._base[tid]
        if not base.get("ok"):
            return False
        return self.p.rerun(w, base["artifact"]) == "INVALID"
