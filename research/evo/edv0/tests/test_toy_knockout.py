import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from core import loop as L, store as S, triage as T   # noqa: E402


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.p = os.path.join(tempfile.mkdtemp(), "log.jsonl")

    def test_chain_verifies_and_resumes(self):
        st = S.Store(self.p)
        a = st.append("knowledge", "supplied", {"x": 1})
        b = st.append("verification", "acquired", {"y": [1, 2]})
        self.assertEqual(b["prev"], a["entry_sha256"])
        self.assertEqual(S.verify_chain(self.p), b["entry_sha256"])
        st2 = S.Store(self.p)                      # reopen: continues the chain
        c = st2.append("knowledge", "acquired", {"z": 3})
        self.assertEqual(c["seq"], 2); self.assertEqual(c["prev"], b["entry_sha256"])

    def test_tampering_drop_and_reorder_are_detected(self):
        st = S.Store(self.p)
        for i in range(4):
            st.append("knowledge", "supplied", {"i": i})
        with open(self.p) as f:
            lines = f.read().splitlines()
        for name, bad in (("edit", [lines[0].replace('"i":0', '"i":9')] + lines[1:]), ("drop", lines[:1] + lines[2:]), ("reorder", [lines[1], lines[0]] + lines[2:])):
            q = self.p + "." + name
            with open(q, "w") as f:
                f.write("\n".join(bad) + "\n")
            with self.assertRaises(S.StoreError, msg=name):
                S.verify_chain(q)
        with self.assertRaises(S.StoreError):
            S.Store(self.p).append("knowledge", "invented", {})
        with self.assertRaises(S.StoreError):
            S.Store(self.p).append("note", "supplied", {})


class TriageTests(unittest.TestCase):
    def test_one_planted_case_per_label_and_abstain(self):
        planted = {
            "missing_capability": {"n_samples": 20, "has_structure": True, "spec_supports": True},
            "intentional_limitation": {"n_samples": 20, "documented_exclusion": True, "has_structure": True},
            "insufficient_evidence": {"n_samples": 3, "has_structure": True, "spec_supports": True},
            "encrypted": {"n_samples": 50, "high_entropy_share": 0.97, "encryption_indicator": "outer record type"},
            "ambiguous": {"n_samples": 20, "conflicting": True, "has_structure": True, "spec_supports": True},
            T.ABSTAIN: {"n_samples": 20, "has_structure": True},
        }
        for want, ev in planted.items():
            self.assertEqual(T.triage(ev)[0], want, want)
        # high entropy alone (no indicator) never labels encrypted
        self.assertEqual(T.triage({"n_samples": 50, "high_entropy_share": 0.97})[0], T.ABSTAIN)
        self.assertEqual(T.triage({})[0], T.ABSTAIN)
        self.assertEqual(sorted(T.LABELS), sorted(k for k in planted if k != T.ABSTAIN))


# a toy domain: a classifier over messages; a "knockout" removes one protocol from its table
TABLE = {b"\x16\x03": "tls", b"SSH-": "ssh", b"GET ": "http"}


def classify(msg, table):
    for magic, name in table.items():
        if msg.startswith(magic):
            return name
    return "unknown"


class ToyKnockout(unittest.TestCase):
    def test_loop_runs_and_replay_reproduces_the_state(self):
        known = {k: v for k, v in TABLE.items() if v != "ssh"}                 # the knockout
        traffic = [b"SSH-2.0-a", b"SSH-2.0-b", b"SSH-1.99-c", b"SSH-2.0-d", b"SSH-2.0-e", b"SSH-2.0-f", b"SSH-2.0-g", b"SSH-2.0-h"]
        held_out = [b"SSH-2.0-zz", b"SSH-1.5-yy"]
        noise = [bytes([(i * 37 + j * 11) % 256 for j in range(16)]) for i in range(9)]
        gaps = [
            {"id": "g-ssh", "samples": traffic, "spec": True},
            {"id": "g-few", "samples": traffic[:2], "spec": True},
            {"id": "g-rand", "samples": noise, "spec": False, "entropy": 0.98},
        ]

        def evidence(g):
            common = os.path.commonprefix(g["samples"])
            return {"n_samples": len(g["samples"]), "has_structure": len(common) >= 3, "spec_supports": g["spec"], "high_entropy_share": g.get("entropy", 0.0),
                    "encryption_indicator": "toy outer record" if g.get("entropy") else None}

        def acquire(g):
            return {"magic": os.path.commonprefix(g["samples"]).decode("latin-1"), "name": "ssh"}

        def verify(g, cand):
            magic = cand["magic"].encode("latin-1")
            hits = sum(1 for m in held_out if m.startswith(magic))
            wrong = sum(1 for m in (b"GET /", b"\x16\x03\x01") if m.startswith(magic))
            return {"verdict": "VALID" if hits == len(held_out) and wrong == 0 else "INVALID", "trace": {"held_out_hits": hits, "false_matches": wrong}}

        p = os.path.join(tempfile.mkdtemp(), "run.jsonl")
        loop = L.Loop(S.Store(p), evidence, acquire, verify)
        for g in gaps:
            loop.submit(g)
        res = loop.run()
        self.assertEqual([(r["gap"], r["label"], r["accepted"]) for r in res],
                         [("g-ssh", "missing_capability", True), ("g-few", "insufficient_evidence", False), ("g-rand", "encrypted", False)])
        state = L.replay(p)
        self.assertEqual(state["knowledge"], {"g-ssh": {"magic": "SSH-", "name": "ssh"}})
        self.assertEqual(state["labels"], {"g-ssh": "missing_capability", "g-few": "insufficient_evidence", "g-rand": "encrypted"})
        self.assertEqual(state["stages"], {"triage": 3, "acquire": 1, "recheck": 1, "verify": 1})
        # the acquired knowledge actually closes the gap on held-out traffic
        patched = dict(known); patched[state["knowledge"]["g-ssh"]["magic"].encode("latin-1")] = "ssh"
        self.assertTrue(all(classify(m, known) == "unknown" and classify(m, patched) == "ssh" for m in held_out))
        # replaying twice gives the same state, and the log is a valid chain whose records are all provenance "acquired"
        self.assertEqual(L.replay(p), state)
        recs = S.read_records(p)
        self.assertTrue(all(r["provenance"] == "acquired" for r in recs))
        json.dumps(recs)


if __name__ == "__main__":
    unittest.main()
