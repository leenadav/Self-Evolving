import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import contract as K, edv0 as E   # noqa: E402

RUNNER = '''
ORIGIN = "origin.lab.test"
def X(outcome, reason="engine", family="", hostname=None):
    pass
ANY = None
SCENARIOS = [
    ("Plain", "g", f, None),
    ("TLS", "g", f, (X("identified", family="tls", hostname=ORIGIN), X("identified", family="tls"))),
    ("Junk", "g", f, (X("unknown"), ANY)),
    ("Frag", "g", f, ("frag", ANY)),
]
'''


def ob(a, act, **kw):
    o = {"run_id": "r", "witness_id": "w", "direction": "server", "assertion": a, "actual": act, "traffic_ok": True,
         "runtime_profile": "real", "version": {"detector": "d", "contract": "c"}}
    o.update(kw)
    return o


class Contract(unittest.TestCase):
    def test_runner_parsed_without_execution(self):
        a = K.runner_assertions(RUNNER)
        self.assertIsNone(a["Plain"])
        self.assertEqual(a["TLS"][0], {"outcome": "identified", "reason": "engine", "family": "tls", "hostname": "origin.lab.test"})
        self.assertEqual(a["Junk"], ({"outcome": "unknown", "reason": "engine"}, "ANY"))
        self.assertEqual(a["Frag"][0], "frag")

    def test_classes(self):
        tls = {"outcome": "identified", "family": "tls"}
        self.assertEqual(K.classify(ob(tls, tls))[0], "agreement")
        self.assertEqual(K.classify(ob(tls, {"outcome": "unsupported"}))[0], "contract_disagreement")   # the historical server-direction shape
        self.assertEqual(K.classify(ob({"outcome": "incomplete"}, {"outcome": "detecting"}))[0], "expected_abstention")
        self.assertEqual(K.classify(ob(None, {"outcome": "unknown"}))[0], "insufficient_evidence")
        self.assertEqual(K.classify(ob(tls, {"outcome": "unknown"}, traffic_ok=False))[0], "insufficient_evidence")
        self.assertEqual(K.classify(ob(tls, {"outcome": "unknown"}, runtime_profile="fake"))[0], "insufficient_evidence")
        self.assertEqual(K.classify(ob(tls, {"outcome": "unknown"}, version={"detector": "", "contract": "c"}))[0], "insufficient_evidence")
        self.assertEqual(K.classify(ob({"outcome_in": ["identified", "budget_exhausted"]}, {"outcome": "budget_exhausted"}))[0], "agreement")

    def test_only_disagreements_open_gaps(self):
        tls = {"outcome": "identified", "family": "tls"}
        obs = [ob(tls, tls, witness_id="a"), ob(tls, {"outcome": "unsupported"}, witness_id="b"), ob(tls, {"outcome": "unsupported"}, witness_id="c"),
               ob({"outcome": "unknown"}, {"outcome": "malformed"}, witness_id="d"), ob(None, {"outcome": "unknown"}, witness_id="e")]
        _, gaps = K.open_gaps(obs)
        self.assertEqual(gaps, [{"family": "tls", "direction": "server", "actual_outcome": "unsupported", "witnesses": ["b", "c"], "n": 2, "opened": True}])

    def test_cache_refuses_unversioned_and_never_caches_verdicts(self):
        c = K.ContractCache()
        with self.assertRaises(K.ContractError):
            c.get("", lambda: {})
        n = []
        c.get("v1", lambda: n.append(1) or {"x": 1})
        c.get("v1", lambda: n.append(1) or {"x": 1})
        self.assertEqual((len(n), c.hits, c.misses), (1, 1, 1))

    def test_contract_orders_gaps_and_never_drops_one(self):
        tls = {"outcome": "identified", "family": "tls"}
        obs = {"g1": [ob(None, {"outcome": "unknown"})] * 3,                      # no applicable assertion
               "g2": [ob(tls, {"outcome": "unsupported"})] * 2,                   # contract disagreement
               "g3": [ob({"outcome": "unknown"}, {"outcome": "malformed"})] * 2}  # expected abstention
        gaps = [{"gap_id": k} for k in ("g1", "g2", "g3")]
        r = E.rank_by_contract(gaps, lambda g: obs[g["gap_id"]])
        self.assertEqual([(g["gap_id"], c) for g, c in r], [("g2", "contract_disagreement"), ("g1", "no_contract"), ("g3", "expected_abstention")])
        self.assertEqual([c for _, c in E.rank_by_contract(gaps)], ["no_contract"] * 3)

    def test_probe_only_when_the_choice_changes_the_action(self):
        a = {"file": "a.go", "confidence": 0.6}
        self.assertIsNone(E.needs_probe([a]))
        self.assertIsNone(E.needs_probe([a, {"file": "a.go", "confidence": 0.55}]))       # same file: same candidates
        self.assertIsNone(E.needs_probe([a, {"file": "b.go", "confidence": 0.3}]))        # one site clearly ahead
        self.assertEqual(E.needs_probe([a, {"file": "b.go", "confidence": 0.55}])[1]["file"], "b.go")


if __name__ == "__main__":
    unittest.main()


def row(i, label, transport="udp"):
    return {"input_id": i, "transport": transport, "hex": "0000", "label": label}


def ident(fam):
    return {"observation": {"status": "identified", "application_protocol": fam}}


def status(s):
    return {"observation": {"status": s}}


class TheoristConditions(unittest.TestCase):
    """The Theorist's miss / false-open predictions (e2e1_prereg/CONTRACT_READER_MISS_AND_FALSE_OPEN_CONDITIONS.md),
    pinned as the reader's current, documented limits. A change to any of these is a design change, not a fix."""

    def gaps(self, rows, replay):
        return K.open_gaps(K.dev_observations(rows, replay, "r", "d", "c"))[1]

    def test_m1_no_row_exercises_the_gap_opens_nothing(self):
        # the knockout only changes 36-byte inputs; with those rows deleted, every remaining row still agrees
        rows = [row("a", "lifx-lan"), row("b", "!unknown")]
        self.assertEqual(self.gaps(rows, {"a": ident("lifx-lan"), "b": status("unknown")}), [])

    def test_m2_crash_is_a_stage_failure_not_traffic_failed(self):
        rows = [row("a", "lifx-lan"), row("b", "lifx-lan")]
        obs, gaps = K.open_gaps(K.dev_observations(rows, {"b": ident("lifx-lan")}, "r", "d", "c"))   # "a" panicked: no replay
        self.assertEqual(gaps, [])
        self.assertEqual(obs[0]["contract_class"], "stage_failure")
        self.assertNotIn("traffic", obs[0]["contract_reason"])
        self.assertEqual(E.contract_summary(obs[:1]), "stage_failure")

    def test_f1_one_wrong_label_is_held_not_opened(self):
        rows = [row("a", "tplink-smarthome"), row("b", "lifx-lan")]
        rep = {"a": ident("lifx-lan"), "b": ident("lifx-lan")}
        self.assertEqual(K.MIN_N, 2)
        self.assertEqual(self.gaps(rows, rep), [])
        held = K.disagreement_groups(K.dev_observations(rows, rep, "r", "d", "c"))[1]
        self.assertEqual([(g["family"], g["n"], g["opened"]) for g in held], [("tplink-smarthome", 1, False)])
        rows.append(row("c", "tplink-smarthome"))   # a second distinct witness opens it
        rep["c"] = ident("lifx-lan")
        self.assertEqual([g["n"] for g in self.gaps(rows, rep)], [2])

    def test_m5_over_permissive_gap_opens_with_empty_family(self):
        rows = [row("a", "!unknown"), row("b", "!unknown")]
        gaps = self.gaps(rows, {"a": ident("lifx-lan"), "b": ident("lifx-lan")})
        self.assertEqual([(g["family"], g["actual_outcome"], g["n"]) for g in gaps], [("", "identified", 2)])

    def test_m6_one_cause_two_outcomes_opens_two_gaps(self):
        rows = [row(i, "tacacs-plus", "tcp") for i in "abcd"]
        gaps = self.gaps(rows, {"a": status("malformed"), "b": status("malformed"), "c": {"unsupported": "x"}, "d": {"unsupported": "x"}})
        self.assertEqual(sorted(g["actual_outcome"] for g in gaps), ["malformed", "unsupported"])

    def test_m3_abstention_to_other_abstention_is_not_a_gap(self):
        rows = [row("a", "!incomplete", "tcp")]
        obs, gaps = K.open_gaps(K.dev_observations(rows, {"a": status("malformed")}, "r", "d", "c"))
        self.assertEqual((obs[0]["contract_class"], gaps), ("expected_abstention", []))

    def test_f3_reason_text_alone_opens_a_lab_gap(self):
        c, _ = K.classify(ob({"outcome": "identified", "reason": "engine", "family": "tls"},
                             {"outcome": "identified", "reason": "engine2", "family": "tls"}))
        self.assertEqual(c, "contract_disagreement")
