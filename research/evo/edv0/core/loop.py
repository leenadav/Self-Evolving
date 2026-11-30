"""Orchestrator: a FIFO gap queue, stage calls, and ledger writes. Target-free; a domain supplies the stages.

Stages (callables of an adapter):
  evidence(gap)            -> dict for triage
  acquire(gap)             -> candidate knowledge (JSON-serialisable) or None
  verify(gap, candidate)   -> {"verdict": VALID|INVALID|UNKNOWN, "trace": JSON-serialisable}
  rerun(witness, cand)     -> VALID|INVALID|UNKNOWN: re-runs one stored failure witness against the candidate (optional; absent = no witnesses are re-run)
  on_unknown(gap, cand)    -> "fallback" | "more_evidence" | "abstain" (default "abstain")
Per gap the loop writes, in this order: a verification record "triage" (label, reason); for a missing capability a record "acquire"; then a record "recheck" (the stored failure witnesses
re-run BEFORE the dev evidence, any INVALID stops the candidate), a record "verify", and a knowledge record only when the combined verdict is VALID.
UNKNOWN never authorizes: it writes an "unknown" record with the chosen action and no knowledge. Failure witnesses accepted earlier are the knowledge artifacts of kind failure_witness."""
from collections import deque

from core import checker as C
from core import triage as T


class Loop(object):
    def __init__(self, store, evidence, acquire, verify, rerun=None, on_unknown=None, make_artifact=None):
        self.store, self.evidence, self.acquire, self.verify = store, evidence, acquire, verify
        self.rerun, self.on_unknown, self.make_artifact = rerun, on_unknown, make_artifact
        self.queue = deque()

    def witnesses(self):
        out = []
        for r in self.store.read():
            a = r["payload"].get("artifact") if r["kind"] == "knowledge" else None
            if a and a["kind"] == "failure_witness":
                out.append(a)
        return out

    def submit(self, gap):
        self.queue.append(gap)

    def step(self):
        gap = self.queue.popleft()
        label, reason = T.triage(self.evidence(gap))
        self.store.append("verification", "acquired", {"stage": "triage", "gap": gap["id"], "label": label, "reason": reason})
        if label != "missing_capability":
            return {"gap": gap["id"], "label": label, "accepted": False}
        cand = self.acquire(gap)
        self.store.append("verification", "acquired", {"stage": "acquire", "gap": gap["id"], "candidate": cand})
        if cand is None:
            return {"gap": gap["id"], "label": label, "accepted": False}
        wv = [self.rerun(w, cand) for w in self.witnesses()] if self.rerun else []
        self.store.append("verification", "acquired", {"stage": "recheck", "gap": gap["id"], "verdicts": wv})
        if C.INVALID in wv:
            return {"gap": gap["id"], "label": label, "accepted": False, "verdict": C.INVALID}
        res = self.verify(gap, cand)
        verdict = C.combine(wv + [res["verdict"]]) if wv else C.combine([res["verdict"]])
        self.store.append("verification", "acquired", {"stage": "verify", "gap": gap["id"], "verdict": res["verdict"], "combined": verdict, "trace": res["trace"]})
        if verdict == C.UNKNOWN:
            act = self.on_unknown(gap, cand) if self.on_unknown else "abstain"
            if act not in C.UNKNOWN_ACTIONS:
                act = "abstain"
            self.store.append("verification", "acquired", {"stage": "unknown", "gap": gap["id"], "action": act})
        if C.authorizes(verdict):
            if self.make_artifact:
                self.store.append_artifact(self.make_artifact(gap, cand, res))
            else:
                self.store.append("knowledge", "acquired", {"gap": gap["id"], "knowledge": cand})
        return {"gap": gap["id"], "label": label, "accepted": C.authorizes(verdict), "verdict": verdict}

    def run(self):
        out = []
        while self.queue:
            out.append(self.step())
        return out


def replay(path):
    """Rebuild the engine's state from the log alone (chain verified first): accepted knowledge by gap id, triage label by gap id, and the stage counts."""
    from core import store as S
    S.verify_chain(path)
    state = {"knowledge": {}, "labels": {}, "stages": {}}
    for r in S.read_records(path):
        p = r["payload"]
        if r["kind"] == "knowledge":
            if "artifact" in p:
                state["knowledge"][p["artifact"]["id"]] = p["artifact"]
            else:
                state["knowledge"][p["gap"]] = p["knowledge"]
        elif r["kind"] == "verification":
            state["stages"][p["stage"]] = state["stages"].get(p["stage"], 0) + 1
            if p["stage"] == "triage":
                state["labels"][p["gap"]] = p["label"]
    return state
