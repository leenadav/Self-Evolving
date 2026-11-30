"""Orchestrator: a FIFO gap queue, stage calls, and ledger writes. Target-free; a domain supplies the stages.

Stages (callables of an adapter):
  evidence(gap)            -> dict for triage
  acquire(gap)             -> candidate knowledge (JSON-serialisable) or None
  verify(gap, candidate)   -> {"ok": bool, "trace": JSON-serialisable}
Per gap the loop writes, in this order: a verification record "triage" (label, reason), then for a missing capability a verification record "acquire" and a verification record "verify",
and a knowledge record (provenance "acquired") only when verify said ok. Gaps with any other label, or an abstain, end after the triage record. Nothing else touches the store."""
from collections import deque

from core import triage as T


class Loop(object):
    def __init__(self, store, evidence, acquire, verify):
        self.store, self.evidence, self.acquire, self.verify = store, evidence, acquire, verify
        self.queue = deque()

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
        res = self.verify(gap, cand)
        self.store.append("verification", "acquired", {"stage": "verify", "gap": gap["id"], "ok": bool(res["ok"]), "trace": res["trace"]})
        if res["ok"]:
            self.store.append("knowledge", "acquired", {"gap": gap["id"], "knowledge": cand})
        return {"gap": gap["id"], "label": label, "accepted": bool(res["ok"])}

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
            state["knowledge"][p["gap"]] = p["knowledge"]
        elif r["kind"] == "verification":
            state["stages"][p["stage"]] = state["stages"].get(p["stage"], 0) + 1
            if p["stage"] == "triage":
                state["labels"][p["gap"]] = p["label"]
    return state
