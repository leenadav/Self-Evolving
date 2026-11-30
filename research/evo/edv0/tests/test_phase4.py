"""Codex Phase IV integration tests (PI decision 21:20Z §4): sidecar binding, retained contracts and the stale-objective
control, the five negative controls, a fail-closed assertion parser."""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from core import store as S, triage as T   # noqa: E402
from run import contract as K, sidecar as SC   # noqa: E402

GO = "package framed\n\nfunc lifx(d []byte) bool {\n\treturn len(d) >= 36\n}\n"


class Sidecar(unittest.TestCase):
    def setUp(self):
        self.clone = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.clone, "go", "internal", "framed"))
        with open(os.path.join(self.clone, "go", "internal", "framed", "wire.go"), "w") as f:
            f.write(GO)
        self.inputs = {"i1": "/stage/i1.bin", "i2": "/stage/i2.bin"}

    def tearDown(self):
        shutil.rmtree(self.clone)

    def rec(self, **kw):
        r = {"schema": SC.SCHEMA_IN, "gap_id": "c1", "input_cluster": {"input_ids": ["i1", "i2"]},
             "sites": [{"file": "framed/wire.go", "start_line": 3, "end_line": 5}], "m2_fragment": {"edit": "x"}}
        r.update(kw)
        return r

    def test_historical_paths_and_patch_lines_are_rejected(self):
        for site in ({"file": "lab/culvert/culvert-lab-a0aecf8.patch", "start_line": 1, "end_line": 2},
                     {"file": "/home/user/protocol-detector/go/internal/framed/wire.go", "start_line": 3, "end_line": 5},
                     {"file": "../outside.go", "start_line": 1, "end_line": 1},
                     {"file": "go/detector/detector.go", "start_line": 1, "end_line": 1},
                     {"file": "framed/wire.go", "start_line": 3, "end_line": 5, "patch_line": 812}):
            self.assertEqual(SC.translate(self.rec(sites=[site]), self.inputs, self.clone)["status"], SC.REJECTED, site)

    def test_unbound_records_are_unavailable(self):
        self.assertEqual(SC.translate(self.rec(input_cluster={"input_ids": ["i1", "gone"]}), self.inputs, self.clone)["status"], SC.UNAVAILABLE)
        self.assertEqual(SC.translate(self.rec(sites=[{"file": "framed/none.go", "start_line": 1, "end_line": 1}]), self.inputs, self.clone)["status"], SC.UNAVAILABLE)
        self.assertEqual(SC.translate(self.rec(sites=[{"file": "framed/wire.go", "start_line": 3, "end_line": 99}]), self.inputs, self.clone)["status"], SC.UNAVAILABLE)

    def test_symlink_out_of_the_tree_is_rejected(self):
        os.symlink("/etc/hostname", os.path.join(self.clone, "go", "internal", "framed", "link.go"))
        r = SC.translate(self.rec(sites=[{"file": "framed/link.go", "start_line": 1, "end_line": 1}]), self.inputs, self.clone)
        self.assertEqual(r["status"], SC.REJECTED)

    def test_bound_record_is_a_valid_m1_gap_without_the_m2_fragment(self):
        r = SC.translate(self.rec(), self.inputs, self.clone)
        self.assertEqual(r["status"], SC.BOUND)
        g = r["gap"]
        for k in ("gap_id", "input_cluster", "sites", "claimed_missing_capability"):
            self.assertIn(k, g)
        self.assertEqual(g["sites"][0]["path"], "go/internal/framed/wire.go")
        self.assertNotIn("m2_fragment", g)
        self.assertIn("m2_fragment", r["dropped"])


class RetainedContracts(unittest.TestCase):
    def test_contract_artifact_is_storable_and_never_an_admission_certificate(self):
        d = tempfile.mkdtemp()
        try:
            st = S.Store(os.path.join(d, "s.jsonl"))
            a = K.contract_artifact(b"SCENARIOS = [...]", "TLS", "server", {"outcome": "identified", "family": "tls"}, "build D real", "culvert-profile-1", 0.01)
            st.append_artifact(a)
            self.assertFalse(a["payload"]["admission_certificate"])
            with self.assertRaises(K.ContractError):
                K.contract_artifact(b"x", "TLS", "server", {}, "", "p", 0)
        finally:
            shutil.rmtree(d)

    def test_stale_objective_under_the_same_key_gives_no_false_claim(self):
        """Phase IV control: the runner's objective for a scenario changes under the same scenario name. Keyed by content
        sha256 the cache misses and re-reads (0 false claims); a scenario-name key would reuse the stale assertion."""
        old = b'SCENARIOS = [("TLS", "g", f, (X("identified", family="tls"), ANY))]'
        new = b'SCENARIOS = [("TLS", "g", f, (X("outside_profile"), ANY))]'
        actual = {"outcome": "outside_profile"}
        stale = {"outcome": "identified", "family": "tls"}
        fresh = {"outcome": "outside_profile"}

        def obs(a):
            return {"run_id": "r", "witness_id": "w", "direction": "client", "assertion": a, "actual": actual, "traffic_ok": True,
                    "runtime_profile": "real", "version": {"detector": "d", "contract": "c"}}
        by_name, by_content = K.ContractCache(), K.ContractCache()
        by_name.get("TLS", lambda: stale)
        by_content.get(K.sha(old), lambda: stale)
        bad = by_name.get("TLS", lambda: fresh)               # same key: stale hit
        good = by_content.get(K.sha(new), lambda: fresh)       # version changed: miss, fresh read
        self.assertEqual(K.classify(obs(bad))[0], "contract_disagreement")     # the false claim an unversioned key makes
        self.assertEqual(K.classify(obs(good))[0], "agreement")
        self.assertEqual((by_content.hits, by_content.misses), (0, 2))
        a_old = K.contract_artifact(old, "TLS", "client", stale, "D real", "p1", 0)
        cur = dict(a_old["payload"], content_sha256=K.sha(new))
        self.assertEqual(K.reusable(a_old, cur)[0], False)
        self.assertEqual(K.reusable(a_old, a_old["payload"])[0], True)


def ob(a, act, **kw):
    o = {"run_id": "r", "witness_id": kw.pop("w", "w"), "direction": "server", "assertion": a, "actual": act, "traffic_ok": True,
         "runtime_profile": "real", "version": {"detector": "d", "contract": "c"}, "prefix": "1603"}
    o.update(kw)
    return o


class NegativeControls(unittest.TestCase):
    """Each control must open no gap."""

    def gaps(self, obs):
        return K.open_gaps(obs)[1]

    def test_intentional_profile_limit(self):
        self.assertEqual(self.gaps([ob({"outcome": "outside_profile"}, {"outcome": "outside_profile"}, w=w) for w in "ab"]), [])

    def test_unobservable_encrypted_inner(self):
        # the inner protocol has no comparable reference: insufficient evidence, never a gap; entropy alone is no label
        self.assertEqual(self.gaps([ob(None, {"outcome": "identified", "family": "tls"}, w=w) for w in "ab"]), [])
        self.assertNotEqual(T.triage({"n_samples": 50, "high_entropy_share": 0.97, "has_structure": True})[0], "encrypted")

    def test_ambiguous_identity(self):
        self.assertEqual(self.gaps([ob({"outcome": "unknown"}, {"outcome": "unknown", "reason": "ambiguous_candidates"}, w=w) for w in "ab"]), [])

    def test_absent_evidence(self):
        self.assertEqual(self.gaps([ob(None, {"outcome": "unknown"}, w=w) for w in "ab"]), [])
        self.assertEqual(self.gaps([ob({"outcome": "identified", "family": "x"}, {}, w=w, traffic_ok=False) for w in "ab"]), [])

    def test_misleading_look_alike_and_destination_hint(self):
        # a look-alike prefix and an unknown peer: the contract says unknown and the detector agrees; unknown-clustering alerts
        obs = [ob({"outcome": "unknown"}, {"outcome": "unknown"}, w=w, destination_hint="443/tls") for w in "abc"]
        self.assertEqual(self.gaps(obs), [])
        self.assertEqual(len(K.unknown_clusters(obs)), 1)


class FailClosed(unittest.TestCase):
    def test_empty_or_mis_anchored_assertion_table_fails(self):
        with self.assertRaises(K.ContractError):
            K.runner_assertions("SCENARIOS = []\n")
        with self.assertRaises(K.ContractError):       # only the policy table exists: never read it as SCENARIOS
            K.runner_assertions('POLICY_SCENARIOS = [("p", "g", f, None)]\n')
        with self.assertRaises(K.ContractError):       # a table with no directional assertion at all
            K.runner_assertions('SCENARIOS = [("Plain", "g", f, None), ("Churn", "g", f, "churn")]\n')


if __name__ == "__main__":
    unittest.main()


class SameTriageForEveryArm(unittest.TestCase):
    """CF 21:22Z (2): SYSTEM (Run.evidence) and an arm (adapter evidence straight into core triage) give one label."""

    def test_indicator_present_and_absent(self):
        from run import edv0 as E

        class Ad(object):
            def __init__(self, ev):
                self.ev = ev

            def evidence(self, m1):
                return dict(self.ev)

            def tree_id(self):
                return "t"
        base = {"n_samples": 40, "high_entropy_share": 0.97, "has_structure": False, "family_hint": "x"}
        for ind in ("detector encryption layer tls on 6 of 8 gap inputs", None):
            ev = dict(base, encryption_indicator=ind)
            d = tempfile.mkdtemp()
            try:
                from run import gate_client as G
                run = E.Run(Ad(ev), G.LocalGateStub(lambda r: (False, "x")), os.path.join(d, "l.jsonl"), cand_cap=5)
                run.cur = {"gap": "g"}
                system = T.triage(run.evidence({"id": "g", "m1": {}}))[0]
                arm = T.triage({k: v for k, v in ev.items() if k != "family_hint"})[0]
                self.assertEqual(system, arm, ind)
                self.assertEqual(system, "encrypted" if ind else T.ABSTAIN)
            finally:
                shutil.rmtree(d)
