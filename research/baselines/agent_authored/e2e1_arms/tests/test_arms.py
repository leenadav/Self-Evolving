"""Planted tests for the E2E-1 arms on a toy adapter (no detector, no gate, no sealed data)."""
import json
import os
import sys
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import accounting as A   # noqa: E402
import arm_runner as R   # noqa: E402
import evo_shim as S   # noqa: E402
import policies as P   # noqa: E402
import policies as P_   # noqa: E402

SALT = "test-salt-0"


def triage(ev):
    """Stand-in with core/triage.py's labels (the real runs inject core.triage.triage)."""
    if ev.get("documented_exclusion"):
        return "intentional_limitation", "doc"
    if ev.get("high_entropy_share", 0) >= 0.9 and not ev.get("has_structure") and ev.get("encryption_indicator"):
        return "encrypted", "entropy + explicit indicator"     # core/triage.py from #372 130c41b
    if ev.get("has_structure") and ev.get("spec_supports"):
        return "missing_capability", "struct+spec"
    return "abstain", "none"


GAP_EV = {"n_samples": 20, "has_structure": True, "spec_supports": True}


def gap_cands(fam, correct_kind, correct_const):
    out = []
    for i, (kind, atoms) in enumerate((("const_replace", 1), ("mask_refit", 1), ("length_refit", 1),
                                       ("validator_widen", 1), ("two_edit", 2), ("new_rule", 2))):
        for j in range(2):
            const = "0x%02x%02x" % (i, j)
            out.append({"edit": "%s:%s:%d" % (fam, kind, j), "kind": kind, "atoms": atoms,
                        "site": "%s.%s" % (fam, kind), "constants": [const]})
    out.append({"edit": "%s:%s:fix" % (fam, correct_kind), "kind": correct_kind, "atoms": 1,
                "site": "%s.%s" % (fam, correct_kind), "constants": [correct_const]})
    for k, c in enumerate(out):          # a toy SYSTEM order (STATIC-SYSTEM-ORDER): SYSTEM's list order
        c["_pos"], c["sys_score"] = k, -float(k)
    return out


class Toy(object):
    """Two gaps (families A and B) and two decoys. The gate accepts only the planted fix. Calls are logged."""

    def __init__(self):
        self.fixed = set()
        self.calls = []
        self.fix = {"G1": "A:const_replace:fix", "G2": "B:mask_refit:fix"}

    def items(self):
        return [{"id": "G1", "evidence": dict(GAP_EV), "cluster": "unknown_verdict"},
                {"id": "D1", "evidence": {"n_samples": 20, "documented_exclusion": True}, "cluster": "unknown_verdict"},
                {"id": "G2", "evidence": dict(GAP_EV), "cluster": "conflict"},
                {"id": "D2", "evidence": {"n_samples": 40, "high_entropy_share": 0.97, "encryption_indicator": "outer record"},
                 "cluster": "unknown_verdict"}]

    def candidates(self, item):
        return gap_cands("A", "const_replace", "0xcafe") if item["id"] == "G1" else gap_cands("B", "mask_refit", "0x0fff")

    def spec_constants(self, item):
        return {"0xcafe", "0x0000"} if item["id"] == "G1" else {"0x0fff"}

    def layout_ok(self, item, c):
        self.calls.append(("layout", c["edit"]))
        return c["kind"] != "new_rule"

    def build(self, c):
        self.calls.append(("build", c["edit"]))
        return c["kind"] != "two_edit"

    def submit(self, item, c):
        self.calls.append(("submit", c["edit"]))
        ok = c["edit"] == self.fix[item["id"]]
        return {"accept": ok, "reason_class": None if ok else ("no_gain" if c["kind"] != "validator_widen" else "harm")}

    def admit(self, item, c):
        self.fixed.add(item["id"])

    def rerun_witness(self, w):
        self.calls.append(("witness", w["id"]))
        return w["gap"] not in self.fixed


class DevToy(Toy):
    def dev_verify(self, item, c):
        self.calls.append(("dev", c["edit"]))
        return "VALID" if c["kind"] in ("const_replace", "mask_refit") else "INVALID"


def strip(ledger):
    return [{k: v for k, v in e.items() if k not in ("cpu_s", "elapsed_s")} for e in ledger["events"]]


DEV_LOGS = [{"cluster": "unknown_verdict", "attempts": [{"kind": "mask_refit", "accept": False, "outcome": "gate:no_gain"},
                                                        {"kind": "const_replace", "accept": True, "outcome": "accept"}]}] * 4
DEV_LEDGERS = [{"events": [{"cpu_s": 1.0, "elapsed_s": 1.0, "stage": "charge"}]}]   # the dev runs behind DEV_LOGS/WITNESSES
WITNESSES = [{"id": "wA", "site": "A.const_replace", "gap": "G1"}, {"id": "wZ", "site": "Z.none", "gap": "GZ"}]


def run(arm, cap=40, adapter=None, salt=SALT, dev_logs=DEV_LOGS):
    ad = adapter or Toy()
    led = A.Ledger(arm, salt, cap)
    st = R.build_state(arm, led, dev_logs, WITNESSES, DEV_LEDGERS)
    R._run(arm, ad, cap, salt, triage, st, led, None)
    return ad, led.to_json()


class ArmTests(unittest.TestCase):
    def test_every_arm_runs_deterministically_and_respects_the_cap(self):
        for arm in R.ARMS:
            for cap in (3, 10, 40):
                _, l1 = run(arm, cap)
                _, l2 = run(arm, cap)
                self.assertEqual(strip(l1), strip(l2), arm)
                for it in A.readout(l1, 1.0)["items"]:
                    self.assertLessEqual(it["checks"], cap, (arm, cap))

    def test_decoys_abstain_by_common_triage_after_only_the_m1_observation(self):
        for arm in R.ARMS:
            ro = A.readout(run(arm)[1], 1.0)
            by = {i["item"]: i for i in ro["items"]}
            n = 0 if arm == "NULL" else 1         # SYSTEM charges each gap's M1 observation; NULL observes nothing
            self.assertEqual(by["D1"]["checks"], n); self.assertEqual(by["D2"]["checks"], n)
            if arm != "NULL":
                self.assertEqual(by["D1"]["outcome"], "abstain_triage:intentional_limitation")
                self.assertEqual(by["D2"]["outcome"], "abstain_triage:encrypted")

    def test_null_does_nothing(self):
        ad, led = run("NULL")
        ro = A.readout(led, 1.0)
        self.assertEqual(ro["n_admitted"], 0); self.assertEqual(ro["counts"]["checks"], 0); self.assertEqual(ad.calls, [])

    def test_all_search_arms_close_both_gaps_at_a_generous_cap(self):
        for arm in R.ARMS:
            if arm == "NULL":
                continue
            ro = A.readout(run(arm, cap=60)[1], 1.0)
            self.assertEqual(sorted(a[0] for a in ro["admitted"]), ["G1", "G2"], arm)

    def test_flat_table_orders_exactly_like_fresh_m2(self):
        a1, _ = run("FRESH-M2")
        a2, _ = run("CONVENTIONAL-FLAT")
        self.assertEqual(a1.calls, a2.calls)

    def test_fresh_m2_order_is_atoms_then_salted_hash(self):
        ad, _ = run("FRESH-M2", cap=200)
        g1 = [e for k, e in ad.calls if k == "build" and e.startswith("A:")]
        cands = {c["edit"]: c for c in gap_cands("A", "const_replace", "0xcafe")}
        want = sorted(cands, key=lambda e: (cands[e]["atoms"], P.salted_rank(SALT, e)))
        self.assertEqual(g1, want[:len(g1)])
        ad2, _ = run("FRESH-M2", cap=200, salt="other-salt")
        self.assertNotEqual([e for k, e in ad.calls if k == "build"], [e for k, e in ad2.calls if k == "build"])

    def test_spec_arms_try_spec_constants_first_and_charge_layout_checks(self):
        for arm in ("SPEC-FRESH", "FRESH-STRONG"):
            ad, led = run(arm)
            self.assertEqual([e for k, e in ad.calls if k == "build"][:1], ["A:const_replace:fix"], arm)
            ro = A.readout(led, 1.0)
            self.assertGreater(ro["counts"]["layout"], 0, arm)
        ad, _ = run("FRESH-M2")
        self.assertNotIn("layout", [k for k, _ in ad.calls])

    def test_conventional_uses_the_dev_table(self):
        # the dev logs say mask_refit fails after an unknown_verdict cluster and const_replace passes
        t = P.table_from_dev_logs(DEV_LOGS, depth=2)
        self.assertLess(t.p_fail("const_replace", ["unknown_verdict", "gate:no_gain"]), 0.5)
        self.assertGreater(t.p_fail("mask_refit", ["unknown_verdict"]), 0.5)
        ad, _ = run("CONVENTIONAL")
        first = [e for k, e in ad.calls if k == "build"][0]
        self.assertTrue(first.startswith("A:const_replace"), first)

    def test_backoff_below_m_and_laplace(self):
        t = P.FailTable(2)
        t.record("k", ["a", "b"], True); t.record("k", ["a", "b"], True)      # 2 tries in (k,(a,b)) < M_MIN
        t.record("k", ["c"], False)                                            # (k,()) now has 3 tries, 2 fails
        self.assertAlmostEqual(t.p_fail("k", ["a", "b"]), (2 + 1) / (3 + 2))   # backs off to (k, ())
        self.assertEqual(P.FailTable(2).p_fail("unseen", ["x"]), 0.5)
        self.assertEqual(P.FailTable.from_json(t.to_json()).cells, t.cells)

    def test_conventional_table_persists_across_items_fresh_strong_does_not(self):
        led = A.Ledger("CONVENTIONAL", SALT, 40)
        st = R.build_state("CONVENTIONAL", led, DEV_LOGS, None, DEV_LEDGERS)
        before = st.table.cells_at_least(1)
        R._run("CONVENTIONAL", Toy(), 40, SALT, triage, st, led, None)
        self.assertGreater(sum(v[1] for v in st.table.cells.values()), 0)
        self.assertGreaterEqual(st.table.cells_at_least(1), before)
        st2 = R.ArmState("FRESH-STRONG")
        R._run("FRESH-STRONG", Toy(), 40, SALT, triage, st2, A.Ledger("FRESH-STRONG", SALT, 40), None)
        self.assertIsNone(st2.table)

    def test_recheck_witness_reruns_are_charged_and_point_the_search(self):
        ad, led = run("RECHECK-WITNESS")
        ws = [e for k, e in ad.calls if k == "witness"]
        self.assertEqual(ws, ["wA", "wZ", "wA", "wZ"])          # rerun at both searched items
        self.assertEqual(A.readout(led, 1.0)["counts"]["witness"], 4)
        self.assertEqual([e for k, e in ad.calls if k == "build"][0], "A:const_replace:fix")

    def test_witness_disclosure_and_still_failing_count(self):
        d = R.witness_disclosure(Toy(), WITNESSES)
        self.assertEqual((d["n_witnesses"], d["n_still_failing_on_d0"]), (2, 2))
        self.assertEqual(R.witness_disclosure(Toy(), [])["label"], "FRESH-STRONG + witness rerun overhead")
        _, led = run("RECHECK-WITNESS")
        by = {i["item"]: i for i in A.readout(led, 1.0)["items"]}
        self.assertEqual((by["G1"]["witness_still_failing"], by["G2"]["witness_still_failing"]), (2, 1))

    def test_arm_neutral_cap_follows_the_cf_ruling(self):
        r = R.arm_neutral_cap({"FRESH-M2": [3, 17, None], "CONVENTIONAL": [9], "NULL": [999]}, dev_hard_cap=20)
        self.assertEqual(r["cap"], 32)                       # max (fewer than 10 gaps), unclosed counts at 20 -> 32
        self.assertEqual(r["per_arm"]["FRESH-M2"]["value"], 20)
        self.assertNotIn("NULL", r["per_arm"])
        r = R.arm_neutral_cap({"A": list(range(1, 11)) + [None]}, dev_hard_cap=500)   # 11 gaps: p90 = 10th smallest
        self.assertEqual((r["per_arm"]["A"]["statistic"], r["per_arm"]["A"]["value"], r["cap"]), ("p90_nearest_rank", 10, 16))
        self.assertEqual(R.arm_neutral_cap({"A": [16]}, 64)["cap"], 16)

    def test_fallback_below_m_everywhere_uses_kind_cell_with_laplace(self):
        t = P.FailTable(2)
        t.record("k", ["a", "b"], True)                     # 1 try everywhere, every cell < M_MIN
        self.assertAlmostEqual(t.p_fail("k", ["a", "b"]), (1 + 1) / (1 + 2))
        self.assertAlmostEqual(t.p_fail("k", ["z"]), (1 + 1) / (1 + 2))

    def test_witness_reruns_can_consume_the_cap_and_are_reported(self):
        _, led = run("RECHECK-WITNESS", cap=2)
        ro = A.readout(led, 1.0)
        self.assertEqual(ro["items_cap_spent_on_witness_reruns"], ["G1", "G2"])
        self.assertEqual(ro["n_admitted"], 0)

    def test_dev_table_report_flags_non_informative_floor(self):
        sets = [("unknown_verdict", gap_cands("A", "const_replace", "0xcafe"))]
        r = R.dev_table_report(DEV_LOGS, sets, SALT)
        self.assertEqual(r["n_dev_searches"], 4)
        self.assertFalse(r["conventional_eq_flat_all"])
        self.assertTrue(R.dev_table_report([], sets, SALT)["conventional_eq_flat_all"])
        self.assertIn("x00", R.manifest()["tie_break"])

    def test_core_triage_is_loaded_from_the_edv0_tree_and_hashed(self):
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "edv0", "core"))
            with open(os.path.join(d, "edv0", "core", "triage.py"), "w") as f:
                f.write("def triage(ev):\n    return ('missing_capability', 'planted')\n")
            tri, h, rel = R.load_core_triage(d)
            self.assertEqual((tri({})[0], len(h), rel), ("missing_capability", 64, "edv0/core/triage.py"))
            shutil.rmtree(os.path.join(d, "edv0"))
            with self.assertRaises(FileNotFoundError):
                R.load_core_triage(d)
        finally:
            shutil.rmtree(d)

    def test_development_runs_are_charged_to_column_b(self):
        dev = run("FRESH-M2", cap=40)[1]                     # a development run whose log feeds the table
        dc = R.dev_cost([dev])
        self.assertEqual(dc["checks"], A.readout(dev, 1.0)["counts"]["checks"])
        led = A.Ledger("CONVENTIONAL", SALT, 40)
        R.build_state("CONVENTIONAL", led, DEV_LOGS, None, dev_ledgers=[dev])
        R._run("CONVENTIONAL", Toy(), 40, SALT, triage, R.build_state("CONVENTIONAL", A.Ledger("x", SALT, 1), DEV_LOGS, None, DEV_LEDGERS), led, None)
        ro = A.readout(led.to_json(), 1.0)
        self.assertEqual(ro["acquisition"]["checks"], dc["checks"])
        self.assertGreaterEqual(ro["cpu_s"]["B"] - ro["cpu_s"]["A"], dc["cpu_s"] - 1e-9)
        self.assertEqual(led.events[0]["dev_ledger_sha256"], dc["ledger_sha256"])

    def test_run_arm_does_not_mutate_the_callers_table(self):
        st = R.build_state("CONVENTIONAL", A.Ledger("x", SALT, 1), DEV_LOGS, None, DEV_LEDGERS)
        before = st.table.to_json()
        R.run_arm("CONVENTIONAL", Toy(), 40, SALT, triage, state=st)
        self.assertEqual(st.table.to_json(), before)

    def test_gate_cpu_is_summed_or_its_absence_counted(self):
        _, led = run("FRESH-M2")
        g = A.readout(led, 1.0)["gate_cpu_s"]
        self.assertEqual(g["submissions_without_gate_cpu"], A.readout(led, 1.0)["counts"]["submissions"])

    def test_dev_verify_is_a_check_and_invalid_never_reaches_the_gate(self):
        ad, led = run("FRESH-M2", adapter=DevToy())
        subs = [e for k, e in ad.calls if k == "submit"]
        self.assertTrue(all(e.split(":")[1] in ("const_replace", "mask_refit") for e in subs))
        self.assertGreater(A.readout(led, 1.0)["counts"]["dev"], 0)

    def test_prefix_readout_has_no_in_flight_credit(self):
        _, led = run("FRESH-M2", cap=60)
        full = A.readout(led, 1.0)
        # an explicit case: G1 closes at check index c; a prefix of c-1 does not credit it
        c = {i["item"]: i for i in full["items"]}["G1"]["checks"]
        led2 = dict(led, cap=c - 1)
        self.assertFalse({i["item"]: i for i in A.readout(led2, 1.0)["items"]}["G1"]["closed"])
        led3 = dict(led, cap=c)
        self.assertTrue({i["item"]: i for i in A.readout(led3, 1.0)["items"]}["G1"]["closed"])

    def test_run_full_prefix_equals_exact_for_stateless_arms(self):
        for arm in ("FRESH-M2", "SPEC-FRESH", "FRESH-STRONG", "RECHECK-WITNESS"):
            r = R.run_full(arm, Toy, 24, SALT, triage, DEV_LOGS, WITNESSES, dev_ledgers=DEV_LEDGERS)
            for f, v in r["prefix_vs_exact"].items():
                self.assertEqual(v, "same", (arm, f))
            self.assertEqual(len(R.summary_rows([r])), 3)

    def test_all_cpu_is_charged_and_kept_apart_from_counts(self):
        ticks = {"c": 0.0, "w": 0.0}

        def cpu():
            ticks["c"] += 0.25
            return ticks["c"]

        def clock():
            ticks["w"] += 1.0
            return ticks["w"]
        led = A.Ledger("CONVENTIONAL", SALT, 40, A.Meter(cpu, clock))
        st = R.build_state("CONVENTIONAL", led, DEV_LOGS, None, DEV_LEDGERS)
        R._run("CONVENTIONAL", Toy(), 40, SALT, triage, st, led, None)
        j = led.to_json()
        ro = A.readout(j, 1.0)
        n = len(j["events"])
        dev = R.dev_cost(DEV_LEDGERS)                                # plus the dev runs' own cost, charged to column B
        self.assertAlmostEqual(ro["cpu_s"]["B"], 0.25 * n + dev["cpu_s"])   # every tick is charged to some event
        self.assertAlmostEqual(ro["elapsed_s"]["B"], 1.0 * n + dev["elapsed_s"])
        self.assertAlmostEqual(ro["cpu_s"]["B"] - ro["cpu_s"]["A"], ro["acquisition"]["cpu_s"])
        self.assertEqual(ro["acquisition"]["events"], 1)

    def test_salt_and_tables_are_required(self):
        with self.assertRaises(ValueError):
            R.run_arm("FRESH-M2", Toy(), 10, "", triage)
        with self.assertRaises(ValueError):
            R.run_arm("CONVENTIONAL", Toy(), 10, SALT, triage)

    def test_manifest_hashes_the_code(self):
        m = R.manifest({"salt_ledger_entry": "pending"})
        for f in ("arm_runner.py", "policies.py", "accounting.py", "adapter_iface.py", "evo_shim.py"):
            self.assertEqual(len(m["code"][f]), 64)
        self.assertEqual(m["salt_ledger_entry"], "pending")


class FakeProto(object):
    """Follows research/evo/INTERFACE.md rev 1 section 2."""

    def __init__(self):
        self.tree = "t0"
        self.admitted = []

    def tree_id(self):
        return self.tree

    def observe(self):
        return {"gaps": [{"gap_id": "m%d" % len(self.admitted), "input_cluster": {"input_ids": ["b", "c"]}, "evidence": [{"kind": "conflict"}]},
                         {"gap_id": "m9", "input_cluster": {"input_ids": ["a"]}, "evidence": [{"kind": "unknown"}]}]}

    def evidence(self, gap):
        return dict(GAP_EV, family_hint="x")

    def acquire(self, gap):
        return [{"kind": "spec_constant", "payload": {"value": "0x10"}, "provenance": "supplied", "source": "rfc"},
                {"kind": "spec_constant", "payload": {"value": "0x99"}, "provenance": "acquired", "source": "traffic"}]

    def candidates(self, gap, know):
        tag = "g1" if gap["input_cluster"]["input_ids"] == ["a"] else "g2"
        return [{"candidate_id": "%s-%d" % (tag, i), "diff": "--- %s %d" % (tag, i), "template": "const",
                 "meta": {"site": "s%d" % i, "constants": ["0x%02x" % (16 * i)], "atoms": ["const_replace"]}} for i in range(3)]

    def build(self, diff):
        return {"ok": True, "artifact": "/bin/" + (diff or "base"), "artifact_sha256": "ab" * 32}

    def dev_verify(self, art, gap, observations=None):
        self.last_obs = observations
        return {"verdict": "VALID", "trace": {"gain": 1}, "witnesses": []}

    def rerun(self, w, art):
        assert isinstance(art, str), "rerun takes the artifact path"
        return "INVALID"

    def perf(self, art):
        return {"ns_op": 1}

    def admit(self, diff):
        self.admitted.append(diff)
        self.tree = "t%d" % len(self.admitted)


class FakeGate(object):
    def __init__(self):
        self.reqs = {}
        self.polls = 0

    def submit(self, req):
        assert set(req) == {"request_id", "gap_id", "parent_tree", "diff", "artifact_sha256", "dev_trace_sha256", "economics"}
        assert set(req["economics"]) == {"acquisition_cpu_s", "discovery_cpu_s", "dataplane_perf", "capability_value"}
        assert len(req["request_id"]) + len("-parent-test-2") <= 64, req["request_id"]   # the gate broker's rid limit
        self.reqs[req["request_id"]] = req
        return req["request_id"]

    def result(self, rid, timeout_s):
        self.polls += 1
        if self.polls % 2:
            return None                                     # not yet released
        return {"accept": self.reqs[rid]["diff"].endswith(" 1"), "reason_class": "no_gain", "gate_cpu_s": 0.5}


class ShimTests(unittest.TestCase):
    def test_shim_maps_the_interface_and_runs_an_arm(self):
        proto, gate = FakeProto(), FakeGate()
        k1 = S.gap_key({"input_cluster": {"input_ids": ["a"]}})
        k2 = S.gap_key({"input_cluster": {"input_ids": ["c", "b"]}})      # input order does not change the key
        sh = S.EvoShim(proto, gate, order=[k1, k2], clock=lambda s: None)
        items = sh.items()
        self.assertEqual([i["id"] for i in items], [k1, k2])
        self.assertEqual(items[0]["cluster"], "unknown")
        self.assertNotIn("family_hint", items[0]["evidence"])
        self.assertEqual(sh.spec_constants(items[0]), {"0x10"})                 # acquired constants are not "supplied"
        led = R.run_arm("SPEC-FRESH", sh, 20, SALT, triage)
        ro = A.readout(led.to_json(), 1.0)
        self.assertEqual(ro["n_admitted"], 2)
        self.assertEqual(proto.admitted, ["--- g1 1", "--- g2 1"])
        self.assertTrue(sh.rerun_witness({"id": "w"}))
        self.assertGreater(ro["gate_cpu_s"]["cpu_s"], 0)
        self.assertEqual(ro["gate_cpu_s"]["submissions_without_gate_cpu"], 0)

    def test_shim_passes_the_system_plan_to_dev_verify(self):
        proto = FakeProto()
        sh = S.EvoShim(proto, FakeGate(), clock=lambda s: None, plan=lambda gap, p: [("boundary", "x")])
        R.run_arm("FRESH-M2", sh, 20, SALT, triage)
        self.assertEqual(proto.last_obs, [("boundary", "x")])
        proto2 = FakeProto()
        R.run_arm("FRESH-M2", S.EvoShim(proto2, FakeGate(), clock=lambda s: None), 20, SALT, triage)
        self.assertIsNone(proto2.last_obs)

    def test_same_triage_label_for_system_and_arm_with_indicator_present_and_absent(self):
        """CF 21:22Z (2), mirroring #372 130c41b SameTriageForEveryArm: SYSTEM's Run.evidence into core triage and the
        arm's evidence through the shim (bound to Run.evidence, and the unbound path) give one label."""
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "run"))
            open(os.path.join(d, "run", "__init__.py"), "w").close()
            with open(os.path.join(d, "run", "edv0.py"), "w") as f:   # the shape of #372 130c41b's Run.evidence
                f.write("class Run(object):\n"
                        "    def __init__(self, adapter, gate, log_path, cand_cap, seed=0):\n        pass\n"
                        "    def evidence(self, gap):\n"
                        "        e = self.ad.evidence(gap['m1'])\n"
                        "        self.cur['family_hint'] = e.get('family_hint')\n"
                        "        out = {k: v for k, v in e.items() if k != 'family_hint'}\n"
                        "        if out.get('high_entropy_share', 0.0) >= 0.9 and not out.get('has_structure') \\\n"
                        "                and not out.get('encryption_indicator'):\n"
                        "            self.store.append('verification', 'acquired', {'stage': 'triage_guard', 'gap': gap['id']})\n"
                        "        return out\n")
            sysd = S.load_system(d, seed=0, expect_cand_cap=8)
            base = {"n_samples": 40, "high_entropy_share": 0.97, "has_structure": False, "family_hint": "x"}
            for ind in ("detector encryption layer tls on 6 of 8 gap inputs", None):
                class Entropic(FakeProto):
                    def evidence(self, gap, ind=ind):
                        return dict(base, encryption_indicator=ind)
                proto = Entropic()
                bound_items = S.EvoShim(proto, FakeGate(), clock=lambda s: None, system=sysd).items()
                raw_items = S.EvoShim(proto, FakeGate(), clock=lambda s: None).items()
                for it, raw in zip(bound_items, raw_items):
                    system = triage(sysd["evidence"](it["_gap"], proto))[0]
                    direct = triage({k: v for k, v in dict(base, encryption_indicator=ind).items() if k != "family_hint"})[0]
                    self.assertEqual((triage(it["evidence"])[0], triage(raw["evidence"])[0], direct), (system,) * 3, ind)
                    self.assertEqual(system, "encrypted" if ind else "abstain")
            self.assertTrue(any(r[2]["stage"] == "triage_guard" for r in sysd["guard_log"].records))
        finally:
            for m in [m for m in sys.modules if m == "run" or m.startswith("run.")]:
                del sys.modules[m]
            sys.path[:] = [p for p in sys.path if p != d]
            shutil.rmtree(d)

    def test_per_gap_acquisition_cpu_is_recorded_inside_column_a(self):
        ticks = iter(range(10 ** 6))
        meter = A.Meter(cpu=lambda: float(next(ticks)), clock=lambda: 0.0)
        sh = S.EvoShim(FakeProto(), FakeGate(), clock=lambda s: None)
        led = A.Ledger("FRESH-M2", SALT, 8, meter=meter)
        R._run("FRESH-M2", sh, 8, SALT, triage, R.build_state("FRESH-M2", led), led, None)
        gens = [e for e in led.events if e["op"] == "generate" and "n_candidates" in e]
        self.assertTrue(gens and all(e["acquisition_cpu_s"] is not None for e in gens))
        ro = A.readout(led.to_json(), 1.0)
        for it in ro["items"]:
            self.assertLessEqual(it["acquisition_cpu_s"], it["cpu_s"])
        self.assertAlmostEqual(ro["per_item_acquisition_cpu_s"], sum(e["acquisition_cpu_s"] for e in gens))

    def test_neutrality_flag_trips_above_three_tau_per_stage(self):
        ticks = iter(range(10 ** 6))
        led = A.Ledger("FRESH-M2", SALT, 40, meter=A.Meter(cpu=lambda: float(next(ticks)), clock=lambda: 0.0))
        R._run("FRESH-M2", DevToy(), 40, SALT, triage, R.build_state("FRESH-M2", led), led, None)
        lj = led.to_json()
        with self.assertRaises(ValueError):
            A.neutrality(lj, 0, "x", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        with self.assertRaises(ValueError):
            A.neutrality(lj, 1.0, "A0 entry seq 3", "not-a-sha")
        nz = A.neutrality(lj, 1000.0, "A0 entry seq 3", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        self.assertFalse(any(r["flag"] for r in nz["stages"]) or nz["headline"]["flag"])
        nz = A.neutrality(lj, 0.01, "A0 entry seq 3", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        self.assertTrue(nz["headline"]["flag"])
        self.assertFalse(any(r["stage_only_trip"] for r in nz["stages"]))
        self.assertAlmostEqual(nz["headline"]["cpu_s"], sum(r["cpu_s"] for r in nz["stages"]))
        by0 = {r["stage"]: r for r in nz["stages"]}
        self.assertEqual(by0["search"]["stage_own_checks"] + by0["triage"]["stage_own_checks"], by0["search"]["checks"])
        self.assertNotIn("stage_own_checks", by0["acquisition"])
        by = {r["stage"]: r for r in nz["stages"]}
        self.assertTrue(by["search"]["flag"])
        self.assertEqual(by["search"]["text"], "checks are not a CPU-fair unit for this arm at this stage")
        self.assertEqual(by["search"]["checks"], A.readout(lj, 1.0)["counts"]["checks"])
        self.assertEqual(nz["tau_source"], "A0 entry seq 3")

    def test_clean_replay_with_go_test_off_reaches_the_gate_and_invalid_never_does(self):
        def submittable(dv):                      # #372 2177331 Run.submittable, verbatim logic
            if dv.get("verdict") == "INVALID":
                return False
            if "replay_pass" in dv:
                return bool(dv["replay_pass"])
            return dv.get("verdict") == "VALID"
        for dv, reaches in (({"verdict": "UNKNOWN", "replay_pass": True, "trace": {}, "witnesses": []}, True),
                            ({"verdict": "INVALID", "replay_pass": True, "trace": {}, "witnesses": []}, False),
                            ({"verdict": "UNKNOWN", "replay_pass": False, "trace": {}, "witnesses": []}, False),
                            ({"verdict": "UNKNOWN", "trace": {}, "witnesses": []}, False)):
            class Off(FakeProto):
                def dev_verify(self, art, gap, observations=None, dv=dv):
                    return dict(dv)
            gate = FakeGate()
            sysd = {"extra": None, "plan": None, "seed": 0, "cand_cap": 8, "submittable": submittable}
            sh = S.EvoShim(Off(), gate, clock=lambda s: None, system=sysd)
            led = A.Ledger("FRESH-M2", SALT, 8)
            R._run("FRESH-M2", sh, 8, SALT, triage, R.build_state("FRESH-M2", led), led, None)
            subs = [e for e in led.events if e["op"] == "submit"]
            devs = [e for e in led.events if e["op"] == "dev"]
            self.assertTrue(devs)
            self.assertEqual(bool(subs), reaches, dv)
            self.assertTrue(all(e["verdict"] == dv["verdict"] and e["submittable"] == reaches for e in devs))

    def test_pre_truncation_list_vacuous_last_and_knowledge_hash_match_system(self):
        """CF via the loop lane (#372 e011436, 48fe6d0): the arms' list before any cap equals SYSTEM's (M2, then the
        operators not already in M2, then the withheld filter), vacuous guards are tried last, and the per-gap
        knowledge hash is SYSTEM's sha256 of the store's canonical JSON of the same adapter.acquire(gap)."""
        d = tempfile.mkdtemp()
        try:
            for pkg in ("run", "core"):
                os.makedirs(os.path.join(d, pkg))
                open(os.path.join(d, pkg, "__init__.py"), "w").close()
            with open(os.path.join(d, "core", "store.py"), "w") as f:
                f.write("import json\ndef canonical(obj):\n"
                        "    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True)\n")
            with open(os.path.join(d, "run", "operators.py"), "w") as f:
                f.write("def vacuous_diff(diff):\n    return '>= 0' in diff\n")
            with open(os.path.join(d, "run", "edv0.py"), "w") as f:
                f.write("from core import store as S\nfrom run import operators as OP\n"
                        "class Run(object):\n"
                        "    def __init__(self, adapter, gate, log_path, cand_cap, seed=0):\n        pass\n"
                        "    def plan(self, m1):\n        return None\n"
                        "    def operator_candidates(self, m1, k):\n"
                        "        tag = 'g1' if m1['input_cluster']['input_ids'] == ['a'] else 'g2'\n"
                        "        return [{'candidate_id': 'dup', 'diff': '--- %s 1' % tag, 'template': 't'},\n"
                        "                {'candidate_id': 'vac', 'diff': '+ if len(p) >= 0 %s' % tag, 'template': 'replace_atom'},\n"
                        "                {'candidate_id': 'op', 'diff': '+ x %s' % tag, 'template': 'replace_atom'}], {}\n")
            sysd = S.load_system(d, seed=0, expect_cand_cap=40)
            import hashlib as H
            sh = S.EvoShim(FakeProto(), FakeGate(), clock=lambda s: None, system=sysd)
            led = A.Ledger("FRESH-M2", SALT, 40)
            R._run("FRESH-M2", sh, 40, SALT, triage, R.build_state("FRESH-M2", led), led, None)
            for it in sh.items():
                gid, g = it["id"], it["_gap"]
                tag = "g1" if g["input_cluster"]["input_ids"] == ["a"] else "g2"
                m2 = ["--- %s %d" % (tag, i) for i in range(3)]
                system = m2 + ["+ if len(p) >= 0 %s" % tag, "+ x %s" % tag]          # SYSTEM's Run.acquire list
                self.assertEqual([x[1] for x in sh.system_list[gid]], system)
                know = FakeProto().acquire(g)
                canon = json.dumps(know, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
                self.assertEqual(sh.item_meta(it)["knowledge_sha256"], H.sha256(canon.encode()).hexdigest())
                self.assertEqual(sh.item_meta(it)["n_vacuous_last"], 1)
            gens = [e for e in led.events if e["op"] == "generate" and "n_candidates" in e]
            self.assertTrue(gens and all(e["n_vacuous_last"] == 1 and len(e["knowledge_sha256"]) == 64 for e in gens))
            cs = [dict(c) for c in sh.candidates(sh.items()[0])]
            vac = [c for c in cs if c["vacuous"]]
            for arm in ("FRESH-M2", "SPEC-FRESH", "FRESH-STRONG"):
                order, rem = [], list(cs)
                while rem:
                    c = R._next(arm, SALT, rem, set(), ["x"], R.ArmState(arm), P.FailTable(1), set())
                    rem.remove(c)
                    order.append(c)
                self.assertEqual(order[-len(vac):], vac, arm)
            for it in {e["item"] for e in led.events if e["op"] == "dev"}:
                tried = [e["edit"] for e in led.events if e["op"] == "build" and e["item"] == it]
                vac = [k for k, t in enumerate(tried) if ">= 0" in t]
                self.assertTrue(all(k == len(tried) - 1 for k in vac))      # only ever the last one tried
        finally:
            for m in [m for m in sys.modules if m in ("run", "core") or m.startswith(("run.", "core."))]:
                del sys.modules[m]
            sys.path[:] = [p for p in sys.path if p != d]
            shutil.rmtree(d)

    def test_every_arm_gets_the_same_list_knowledge_hash_and_gap_ids_with_byte_values(self):
        """CF 01:58Z, freeze head 31c11c1: with the shared byte_values record in the knowledge (per offset, no flat values), every
        non-NULL arm gets the same SYSTEM pre-truncation list and the same knowledge_sha256 per gap, ids are SYSTEM's gap_key, and
        dev_run.per_gap + check_setup.compare see no difference across arms."""
        import check_setup as CS
        import dev_run as DR

        class ByteProto(FakeProto):
            def acquire(self, gap):
                pl = [b"\x10\x00\x01", b"\x10\x02"] if gap["input_cluster"]["input_ids"] == ["a"] else [b"\x99"]
                by = {str(k): sorted({p[k] for p in pl if len(p) > k}) for k in range(3)}
                return FakeProto.acquire(self, gap) + [{"kind": "byte_values", "provenance": "acquired",
                                                         "source": "traffic: the gap's own inputs",
                                                         "payload": {"field": "first_payload_byte",
                                                                     "by_offset": {k: v for k, v in by.items() if v}}}]
        d = tempfile.mkdtemp()
        try:
            for pkg in ("run", "core"):
                os.makedirs(os.path.join(d, pkg))
                open(os.path.join(d, pkg, "__init__.py"), "w").close()
            with open(os.path.join(d, "core", "store.py"), "w") as f:
                f.write("import json\ndef canonical(obj):\n"
                        "    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True)\n")
            with open(os.path.join(d, "run", "operators.py"), "w") as f:
                f.write("def vacuous_diff(diff):\n    return '>= 0' in diff\n"
                        "def byte_values(k):\n    return [r['payload']['by_offset'] for r in k if r['kind'] == 'byte_values']\n")
            with open(os.path.join(d, "run", "edv0.py"), "w") as f:
                f.write("import json\nfrom core import store as S\nfrom run import operators as OP\n"
                        "def gap_key(g):\n    return 'G:' + ','.join(sorted(g['input_cluster']['input_ids']))\n"
                        "class Run(object):\n"
                        "    def __init__(self, adapter, gate, log_path, cand_cap, seed=0):\n        pass\n"
                        "    def plan(self, m1):\n        return None\n"
                        "    def operator_candidates(self, m1, k):\n"
                        "        bv = OP.byte_values(k)[0]\n"
                        "        return [{'candidate_id': 'b%s' % o, 'diff': '+ p[%s] == %d' % (o, v[0]), 'template': 'value_set_extend'}\n"
                        "                for o, v in sorted(bv.items())] + [\n"
                        "               {'candidate_id': 'vac', 'diff': '+ if len(p) >= 0 %s' % json.dumps(sorted(bv)), 'template': 'replace_atom'}], {}\n")
            sysd = S.load_system(d, seed=0, expect_cand_cap=40)
            runs, lists, khash = [], {}, {}
            for arm in ("FRESH-M2", "SPEC-FRESH", "FRESH-STRONG", "CONVENTIONAL", "RECHECK-WITNESS"):
                sh = S.EvoShim(ByteProto(), FakeGate(), clock=lambda s: None, system=sysd)
                led = A.Ledger(arm, SALT, 40)
                st = R.build_state(arm, led, *( (DEV_LOGS, None, DEV_LEDGERS) if arm in R.NEEDS_TABLE else () ))
                R._run(arm, sh, 40, SALT, triage, st, led, None)
                self.assertTrue(sh.system_list, arm)
                for it in sh.items():
                    self.assertEqual(it["id"], sysd["gap_key"](it["_gap"]), arm)
                lists[arm] = dict(sh.system_list)
                khash[arm] = {g: sh.item_info[g]["knowledge_sha256"] for g in sh.item_info}
                self.assertTrue(any(c[0].startswith("b") for lst in sh.system_list.values() for c in lst), arm)
                runs.append((arm, {"adapter_kwargs": {}, "adapter_meta": {"m1_arm": "R-label"},
                                   "gap_ids": sorted({e["item"] for e in led.events if e["op"] == "observe"}),
                                   "per_gap": DR.per_gap(sh)}))
            arms = sorted(lists)
            for a in arms[1:]:
                self.assertEqual(lists[a], lists[arms[0]], a)
                self.assertEqual(khash[a], khash[arms[0]], a)
            self.assertEqual(CS.compare(runs), [])
            bad = (runs[1][0], dict(runs[1][1], per_gap={g: dict(v, knowledge_sha256="x") for g, v in runs[1][1]["per_gap"].items()}))
            self.assertTrue(any("knowledge_sha256" in x for x in CS.compare([runs[0], bad])))
        finally:
            for m in [m for m in sys.modules if m in ("run", "core") or m.startswith(("run.", "core."))]:
                del sys.modules[m]
            sys.path[:] = [p for p in sys.path if p != d]
            shutil.rmtree(d)

    def test_item_ids_are_systems_own_gap_keys(self):
        """The shim's copied gap_key had drifted from SYSTEM's (a different JSON form): ids must come from run.edv0."""
        sysd = {"extra": None, "plan": None, "seed": 0, "cand_cap": 8,
                "gap_key": lambda g: "SYS:" + ",".join(sorted(g["input_cluster"]["input_ids"])),
                "ev_kind": lambda g: "K"}
        items = S.EvoShim(FakeProto(), FakeGate(), clock=lambda s: None, system=sysd).items()
        self.assertEqual(sorted(i["id"] for i in items), ["SYS:a", "SYS:b,c"])
        self.assertEqual({i["cluster"] for i in items}, {"K"})

    def test_load_system_with_the_cap_as_a_required_run_parameter(self):
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "run"))
            open(os.path.join(d, "run", "__init__.py"), "w").close()
            with open(os.path.join(d, "run", "edv0.py"), "w") as f:
                f.write("class Run(object):\n"
                        "    def __init__(self, adapter, gate, log_path, cand_cap, seed=0):\n        pass\n"
                        "    def plan(self, m1):\n        return [(self.cap, self.checks, self.seed)]\n")
            with self.assertRaises(ValueError):
                S.load_system(d, seed=3)                              # the registered cap must be given
            sysd = S.load_system(d, seed=3, expect_cand_cap=64)
            self.assertEqual(sysd["cand_cap"], 64)
            self.assertEqual(sysd["plan"]({}, None), [(64, {}, 3)])
        finally:
            for m in [m for m in sys.modules if m == "run" or m.startswith("run.")]:
                del sys.modules[m]
            sys.path[:] = [p for p in sys.path if p != d]
            shutil.rmtree(d)

    def test_load_system_needs_a_seed_and_hashes_the_import_closure(self):
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "run"))
            open(os.path.join(d, "run", "__init__.py"), "w").close()
            with open(os.path.join(d, "run", "helper_mod_e2e1.py"), "w") as f:
                f.write("X = 1\n")
            with open(os.path.join(d, "run", "edv0.py"), "w") as f:
                f.write("from run import helper_mod_e2e1\nCAND_CAP = 40\n"
                        "class Run(object):\n"
                        "    def plan(self, m1):\n        return [('boundary', self.seed)]\n"
                        "    def operator_candidates(self, m1, k):\n        return [{'diff': 'd', 'template': 't'}], {}\n")
            with self.assertRaises(TypeError):
                S.load_system(d)                                        # no default seed
            sys.path.insert(0, d)
            import run.helper_mod_e2e1   # noqa: F401  imported BEFORE load_system: must still be in the closure
            with self.assertRaises(ValueError):
                S.load_system(d, seed=7, expect_cand_cap=41)
            sysd = S.load_system(d, seed=7, expect_cand_cap=40)
            self.assertEqual(sysd["plan"]({}, None), [("boundary", 7)])
            self.assertEqual(sysd["cand_cap"], 40)
            self.assertIn("run.helper_mod_e2e1", sysd["closure"])
            self.assertIn("run.edv0", sysd["closure"])
            sh = S.EvoShim(FakeProto(), FakeGate(), clock=lambda s: None, system=sysd)
            self.assertEqual((sh.system_seed, sh.system_cand_cap), (7, 40))
            self.assertEqual(len(sysd["closure"]["run.helper_mod_e2e1"]["sha256"]), 64)
            with self.assertRaises(ValueError):
                S.EvoShim(FakeProto(), FakeGate(), system=sysd, extra_candidates=lambda *a: [])
            with open(os.path.join(d, "run", "edv0.py"), "a") as f:
                f.write("CAND_CAP = None\n")
            del sys.modules["run.edv0"]
            delattr(sys.modules["run"], "edv0")              # `from run import edv0` reads the package attribute first
            with self.assertRaises(ValueError):
                S.load_system(d, seed=7)
        finally:
            for m in [m for m in sys.modules if m == "run" or m.startswith("run.")]:
                del sys.modules[m]
            sys.path[:] = [p for p in sys.path if p != d]
            shutil.rmtree(d)

    def test_two_arms_cannot_share_a_running_process(self):
        class Reenter(Toy):
            def build(self, c):
                R.run_arm("FRESH-M2", Toy(), 5, SALT, triage)     # a second arm while the first is running
        with self.assertRaises(R.SharedProcessError):
            R.run_arm("FRESH-M2", Reenter(), 5, SALT, triage)
        R.run_arm("FRESH-M2", Toy(), 5, SALT, triage)             # sequential runs are fine afterwards

    def test_generate_event_logs_list_length_and_both_caps(self):
        _, led = run("FRESH-M2", cap=40)
        g = [e for e in led["events"] if e["op"] == "generate"][0]
        self.assertEqual((g["n_candidates"], g["check_cap"], g["system_cand_cap"]), (13, 40, None))

    def test_layout_not_available_makes_no_check_and_m1_mode_must_match(self):
        class NoLayout(FakeProto):
            def layout_ok(self, gap, cand):
                return None

            def observe(self):
                r = FakeProto.observe(self)
                r["adapter"] = {"m1_vocabulary": "exact"}
                return r
        sh = S.EvoShim(NoLayout(), FakeGate(), clock=lambda s: None, expect_m1_vocabulary="exact")
        ro = A.readout(R.run_arm("SPEC-FRESH", sh, 20, SALT, triage).to_json(), 1.0)
        self.assertEqual((ro["counts"]["layout"], ro["n_admitted"]), (0, 2))
        self.assertEqual(ro["meta"]["layout"], "not available")
        self.assertEqual(A.readout(run("SPEC-FRESH")[1], 1.0)["meta"]["layout"], "available")
        self.assertEqual(A.readout(run("FRESH-M2")[1], 1.0)["meta"]["layout"], "not used by this arm")
        self.assertEqual(A.readout(run("SPEC-FRESH", cap=0)[1], 1.0)["meta"]["layout"], "never reached")
        self.assertEqual(sh.m1_vocabulary, "exact")
        with self.assertRaises(ValueError):
            S.EvoShim(NoLayout(), FakeGate(), expect_m1_vocabulary="modal").items()

    def test_gate_timeout_raises_and_is_never_a_rejection(self):
        class Silent(FakeGate):
            def result(self, rid, timeout_s):
                return None
        sh = S.EvoShim(FakeProto(), Silent(), gate_timeout_s=1.0, poll_s=0.5, clock=lambda s: None, now=iter(range(10 ** 6)).__next__)
        with self.assertRaises(S.GateTimeout):
            R.run_arm("FRESH-M2", sh, 20, SALT, triage)

    def test_void_wait_is_wall_clock_not_a_poll_count(self):
        """F1 (PI, 2 Dec): the wait is time.monotonic wall-clock. A result() that itself blocks for longer than poll_s
        (SYSTEM's GateClient waits inside result) must not stretch the void timeout to polls x poll_s."""
        t = [0.0]

        class SlowSilent(FakeGate):
            def result(self, rid, timeout_s):
                t[0] += 100.0                                     # each poll really takes 100 s
                return None
        sleeps = []
        sh = S.EvoShim(FakeProto(), SlowSilent(), gate_timeout_s=250.0, poll_s=0.5, clock=sleeps.append, now=lambda: t[0])
        with self.assertRaises(S.GateTimeout) as cm:
            R.run_arm("FRESH-M2", sh, 20, SALT, triage)
        self.assertLessEqual(len(sleeps), 3, sleeps)              # counting polls would have waited 500 polls
        self.assertIn("after 300 s", str(cm.exception))
        self.assertIs(S.EvoShim(FakeProto(), FakeGate()).now, S.time.monotonic)

    def test_shim_witness_base_build_is_logged_but_not_charged(self):
        sh = S.EvoShim(FakeProto(), FakeGate(), clock=lambda s: None)
        led = A.Ledger("RECHECK-WITNESS", SALT, 20)
        st = R.build_state("RECHECK-WITNESS", led, None, [{"id": "w1", "site": "s1"}], DEV_LEDGERS)
        R._run("RECHECK-WITNESS", sh, 20, SALT, triage, st, led, None)
        bases = [e for e in led.events if e["op"] == "build" and e["edit"] == "<witness-base>"]
        self.assertEqual(len(bases), 2)                       # one per searched item
        self.assertTrue(all("stage" not in e for e in bases))
        rechecks = [e for e in led.events if e["op"] == "witness"]
        self.assertTrue(all(e["kind"] == "witness_recheck" and e["by"] == "driver" for e in rechecks))


class GateStopTests(unittest.TestCase):
    """F-A (PI, 2 Dec): a gate-halted or error:* reply is not a plain reject. Like SYSTEM (edv0.is_plain_reject, #391), the
    arm logs gate_stop with the reason_class, ends the gap there and records nothing in its tables."""

    def _run(self, rc, arm="CONVENTIONAL"):
        class Stopping(Toy):
            def build(self, c):                                   # every build succeeds: the gate reply is the only failure
                self.calls.append(("build", c["edit"]))
                return True

            def submit(self, item, c):
                self.calls.append(("submit", c["edit"]))
                return {"accept": False, "reason_class": rc}
        ad = Stopping()
        led = A.Ledger(arm, SALT, 40)
        st = R.build_state(arm, led, DEV_LOGS, WITNESSES, DEV_LEDGERS)
        before = json.dumps(st.table.to_json(), sort_keys=True)
        log = []
        R._run(arm, ad, 40, SALT, triage, st, led, log)
        return ad, led, st, before, log

    def _check(self, rc):
        ad, led, st, before, log = self._run(rc)
        subs = [e for k, e in ad.calls if k == "submit"]
        self.assertEqual(len(subs), 2, subs)                          # one submission per gap, then the gap ends
        stops = [e for e in led.events if e["op"] == "gate_stop"]
        self.assertEqual([(e["item"], e["reason_class"]) for e in stops], [("G1", rc), ("G2", rc)])
        self.assertFalse([e for e in led.events if e["op"] == "abstain" and e["item"] in ("G1", "G2")])
        self.assertEqual(json.dumps(st.table.to_json(), sort_keys=True), before)   # no table record
        self.assertEqual([r["cluster"] for r in log], ["unknown_verdict", "conflict"])
        self.assertTrue(all(len(r["attempts"]) == 1 and r["attempts"][0]["outcome"] == "gate_stop:" + rc for r in log))
        ro = A.readout(led.to_json(), 1.0)
        self.assertEqual({p["item"]: p["outcome"] for p in ro["items"] if p["item"] in ("G1", "G2")},
                         {"G1": "gate_stop:" + rc, "G2": "gate_stop:" + rc})

    def test_gate_halted_ends_the_gap_without_a_table_record(self):
        self._check("gate-halted")

    def test_error_class_ends_the_gap_without_a_table_record(self):
        self._check("error:x")

    def test_plain_reject_still_goes_on_down_the_list(self):
        ad, led = run("FRESH-M2")
        self.assertFalse([e for e in led["events"] if e["op"] == "gate_stop"])
        self.assertGreater(len([1 for k, _ in ad.calls if k == "submit"]), 2)

    def test_predicate_matches_systems_is_plain_reject(self):
        """Parity with SYSTEM's own function in research/evo/edv0/run/edv0.py (copied, not imported: the arms never import
        SYSTEM's run module outside load_system). Read by AST so the test needs none of edv0's imports."""
        import ast
        src_path = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "evo", "edv0", "run", "edv0.py"))
        tree = ast.parse(open(src_path).read())
        fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "is_plain_reject"]
        self.assertEqual(len(fn), 1, "SYSTEM's is_plain_reject not found in %s" % src_path)
        ns = {}
        exec(compile(ast.Module(body=fn, type_ignores=[]), src_path, "exec"), ns)
        cases = [None, "", "no_gain", "harm", "test_reject", "reject: rejected by B", "gate-halted", "gate-halted ",
                 "Gate-halted", "error:", "error:x", "error:timeout", " error:x", "ERROR:x", "errors", 0, 1]
        for c in cases:
            self.assertEqual(R.is_plain_reject(c), ns["is_plain_reject"](c), repr(c))


class OneBudgetTests(unittest.TestCase):
    def test_recheck_witness_store_dedupes_on_input_and_expected_answer(self):
        ws = [{"id": "w1", "input_id": "i1", "expected": "kasa", "site": "s1"},
              {"id": "w2", "input_id": "i1", "expected": "kasa", "site": "s2"},
              {"id": "w3", "input_id": "i1", "expected": "lifx", "site": "s3"},
              {"id": "w4", "input_hex": "beef", "expected": "lifx", "site": "s4"},
              {"id": "w5", "input_hex": "beef", "expected": "lifx", "site": "s5"},      # id differs: still a repeat
              {"id": "w6", "input_id": "g1", "expected": "kasa", "site": "s6", "in_gap": True}]
        led = A.Ledger("RECHECK-WITNESS", SALT, 20)
        st = R.build_state("RECHECK-WITNESS", led, None, ws, DEV_LEDGERS)
        self.assertEqual([w["id"] for w in st.witnesses], ["w1", "w3", "w4"])
        acq = [e for e in led.events if e["op"] == "acquire"][0]
        self.assertEqual((acq["n_witnesses"], acq["n_witnesses_given"]), (3, 6))

    """The per-gap cap counts charged checks only, with SYSTEM's charge-record shape (#372 12e397a, CF 21:08Z)."""

    def test_each_replayed_witness_input_is_one_check_with_a_batch_as_1_sensitivity(self):
        lj = run("RECHECK-WITNESS")[1]
        ws = [e for e in lj["events"] if e["op"] == "witness"]
        self.assertTrue(ws and all(e["n_inputs"] == 1 and e["kind"] == "witness_recheck" for e in ws))
        ro = A.readout(lj, 1.0)
        for it in ro["items"]:
            if it["witness"]:
                self.assertEqual(it["witness_batches"], 1)
                self.assertEqual(it["checks_batch_as_1"], it["checks"] - it["witness"] + 1)
        self.assertEqual(ro["checks_batch_as_1_sensitivity"], sum(i["checks_batch_as_1"] for i in ro["items"]))
        self.assertLess(ro["checks_batch_as_1_sensitivity"], ro["counts"]["checks"])

    def test_witness_in_gap_is_counted_per_gap_in_the_store_record(self):
        ws = [{"id": "a", "input_hex": "01", "expected": "x", "gap": "g1", "in_gap": True},
              {"id": "b", "input_hex": "02", "expected": "x", "gap": "g1", "in_gap": True},
              {"id": "c", "input_hex": "03", "expected": "x", "gap": "g2", "in_gap": True},
              {"id": "d", "input_hex": "04", "expected": "x", "gap": "g2"},
              {"id": "e", "input_hex": "04", "expected": "x", "gap": "g3"}]
        led = A.Ledger("RECHECK-WITNESS", SALT, 8)
        st = R.build_state("RECHECK-WITNESS", led, None, ws, DEV_LEDGERS)
        self.assertEqual([w["id"] for w in st.witnesses], ["d"])
        acq = [e for e in led.events if e["op"] == "acquire"][0]
        self.assertEqual(acq["witness_in_gap"], {"g1": 2, "g2": 1})
        self.assertEqual(acq["witness_duplicate"], 1)

    def test_every_charged_check_has_systems_record_shape_and_running_count(self):
        for arm in R.ARMS:
            lj = run(arm, adapter=DevToy())[1]
            per = {}
            for e in lj["events"]:
                if e.get("stage") != "charge":
                    continue
                self.assertEqual(set(("stage", "gap", "kind", "check_n", "cap")) - set(e), set())
                self.assertIn(e["kind"], A.CHARGE_KINDS)
                self.assertEqual(e["cap"], 40); self.assertEqual(e["gap"], e["item"])
                per[e["gap"]] = per.get(e["gap"], 0) + 1
                self.assertEqual(e["check_n"], per[e["gap"]])

    def test_builds_are_not_charged_and_every_submission_is(self):
        lj = run("FRESH-M2", adapter=DevToy())[1]
        for e in lj["events"]:
            if e["op"] == "build":
                self.assertNotIn("stage", e)
            if e["op"] == "submit":
                self.assertEqual(e["kind"], "submission")
            if e["op"] == "dev":
                self.assertEqual(e["kind"], "candidate_verified")
        builds = [e for a in R.ARMS for e in run(a, adapter=DevToy())[1]["events"] if e["op"] == "build"]
        self.assertTrue(any(not e["ok"] and "stage" not in e for e in builds))   # unbuildable two_edit candidates

    def test_without_dev_check_the_submission_is_the_charged_verification(self):
        lj = run("FRESH-M2")[1]
        subs = [e for e in lj["events"] if e["op"] == "submit"]
        self.assertTrue(subs and all(e["kind"] == "candidate_verified" for e in subs))

    def test_candidate_not_started_unless_its_whole_cost_fits(self):
        for cap in range(1, 8):
            for arm in ("FRESH-M2", "SPEC-FRESH"):
                lj = run(arm, cap=cap, adapter=DevToy())[1]
                ro = A.readout(lj, 1.0)
                self.assertTrue(all(i["checks"] <= cap for i in ro["items"]))
                # no layout check is ever left without the verification it was reserved for
                evs = lj["events"]
                for k, e in enumerate(evs):
                    if e["op"] == "layout" and e["ok"]:
                        nxt = [x for x in evs[k + 1:] if x.get("item") == e["item"] and x["op"] in ("dev", "abstain")]
                        self.assertEqual(nxt[0]["op"], "dev")


class CheckSetupTests(unittest.TestCase):
    def test_runs_must_share_adapter_kwargs_and_meta(self):
        import check_setup as CS
        kw = {"go_only": True, "local_go_test": "off", "protocols_md": "/p/PROTOCOLS.md"}
        meta = {"m1_arm": "R-label", "protocols_md_sha256": "cf", "knowledge_sha256_by_gap": {"g1": "h1", "g2": "h2"}}
        a = {"adapter_kwargs": kw, "adapter_meta": meta}
        b = {"adapter_kwargs": dict(kw), "adapter_meta": dict(meta, knowledge_sha256_by_gap={"g1": "h1"})}
        self.assertEqual(CS.compare([("a", a), ("b", b)]), [])
        c = {"adapter_kwargs": dict(kw, local_go_test="full"), "adapter_meta": dict(meta)}
        self.assertTrue(any("adapter_kwargs" in x for x in CS.compare([("a", a), ("c", c)])))
        d = {"adapter_kwargs": kw, "adapter_meta": dict(meta, knowledge_sha256_by_gap={"g2": "zz"})}
        self.assertTrue(any("g2" in x for x in CS.compare([("a", a), ("d", d)])))
        e = {"adapter_kwargs": kw, "adapter_meta": dict(meta, m1_arm="R-none")}
        self.assertTrue(any("m1_arm" in x for x in CS.compare([("a", a), ("e", e)])))


    def test_compare_flags_infer_structure_differing_across_arms(self):
        """KH on #493 condition 1: the STRUCT-0 record must reach every arm alike; the generic adapter_kwargs and adapter_meta key
        compare covers run_meta.infer_structure (present in one run only, or with different content)."""
        import check_setup as CS
        meta = {"go_only": True, "m1_arm": "R-label"}
        isx = {"rev": "rev 2 (--clusters)", "transforms": False, "by_gap": {"g1": {"status": "ok", "messages_sha256": "a"}}}
        a = {"adapter_kwargs": {"infer_structure": True}, "adapter_meta": dict(meta, infer_structure=isx)}
        self.assertEqual(CS.compare([("a", a), ("b", json.loads(json.dumps(a)))]), [])
        off = {"adapter_kwargs": {}, "adapter_meta": dict(meta)}
        diffs = CS.compare([("a", a), ("o", off)])
        self.assertTrue(any("adapter_meta.infer_structure" in x for x in diffs), diffs)
        self.assertTrue(any(x.startswith("adapter_kwargs") for x in diffs), diffs)
        other = {"adapter_kwargs": {"infer_structure": True}, "adapter_meta": dict(meta, infer_structure=dict(isx, transforms=True))}
        self.assertTrue(any("adapter_meta.infer_structure" in x for x in CS.compare([("a", a), ("t", other)])))

    def test_counted_setting_is_asserted_from_kwargs_and_run_meta(self):
        """CF 01:58Z: m1_arm R-label (R-none when withheld), m1_vocabulary exact, local_go_test off, go_only true, protocols_md sha."""
        import check_setup as CS
        kw = {"go_only": True, "local_go_test": "off", "protocols_md": "/p/PROTOCOLS_e5c0f90.md"}
        meta = {"go_only": True, "local_verify": "replay only (replay-pass, test pending; go test at the gate)",
                "m1_vocabulary": "exact", "protocols_md_sha256": CS.PROTOCOLS_SHA256, "m1_arm": "R-label", "m2_max_candidates": 200}
        ok = {"labels": "supplied", "cap": 40, "adapter_kwargs": kw, "adapter_meta": meta, "arm_localize": {"mode": "both", "applied": True}}
        D = CS.PROTOCOLS_SHA256                    # per-run compare only; main() refuses this dev sha as the declared one
        self.assertEqual(CS.counted_errors("r", ok, D), [])
        self.assertEqual(CS.counted_errors("w", dict(ok, labels="withheld", adapter_meta=dict(meta, m1_arm="R-none")), D), [])
        for bad, field in ((dict(ok, labels="withheld"), "m1_arm"),
                           (dict(ok, adapter_kwargs=dict(kw, local_go_test="full")), "local_go_test"),
                           (dict(ok, adapter_kwargs=dict(kw, go_only=False)), "go_only"),
                           (dict(ok, adapter_kwargs={k: v for k, v in kw.items() if k != "protocols_md"}), "protocols_md"),
                           (dict(ok, adapter_meta=dict(meta, m1_vocabulary="modal")), "m1_vocabulary"),
                           (dict(ok, adapter_meta=dict(meta, local_verify="replay + full go test")), "local_verify"),
                           (dict(ok, adapter_meta=dict(meta, protocols_md_sha256="0" * 64)), "protocols_md_sha256")):
            errs = CS.counted_errors("r", bad, D)
            self.assertTrue(errs and all(field in e for e in errs), (field, errs))
        self.assertTrue(any("arm_localize" in e for e in CS.counted_errors("r", dict(ok, arm_localize={"applied": False}), D)))
        for bad in (dict(ok, adapter_kwargs=dict(kw, infer_structure=True)),          # KH on #493 condition 1: STRUCT-0 hook refused
                    dict(ok, adapter_kwargs=dict(kw, structure_transforms=True)),
                    dict(ok, adapter_meta=dict(meta, infer_structure={"rev": "rev 2 (--clusters)", "by_gap": {}}))):
            errs = CS.counted_errors("r", bad, D)
            self.assertTrue(errs and all("infer_structure" in e for e in errs), errs)
        with_gaps = dict(ok, per_gap={"g1": {"supplied_knowledge_sha256": "s"}, "g2": {"knowledge_sha256": "k"}})
        errs = CS.counted_errors("r", with_gaps, D)
        self.assertEqual(len(errs), 1)
        self.assertIn("per_gap[g2].supplied_knowledge_sha256 missing", errs[0])
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "r.json")
            rs = os.path.join(d, "rs.json")            # SYSTEM's run_start, required under --counted (KH on #443)
            t = "d" * 64                               # SYSTEM's D0 tree; --counted needs --expect-d0-tree and that tree (KH on #431)
            pm = os.path.join(d, "PROTOCOLS_stripped.md")   # v8 R5: the counted run's supplied file, pinned by a ledgered record
            open(pm, "wb").write(b"stripped protocols\n")
            psha = CS.file_sha256(pm)
            rec = os.path.join(d, "freeze.json")
            import test_counted_d0_check as D0
            chk, d0keys = D0.write_d0(d, t)             # REHEARSAL-1: SYSTEM's d0_check.json and the record's D0 pins
            json.dump(dict({"protocols_md_sha256": psha}, **d0keys), open(rec, "w"))
            okc = dict(ok, adapter_kwargs=dict(kw, protocols_md=pm), adapter_meta=dict(meta, protocols_md_sha256=psha))
            pr = ["--protocols-sha256", psha, "--protocols-record", rec, "--system-d0-check", chk]
            json.dump({"payload": {"stage": "run_start", "tree": t, "adapter_meta": okc["adapter_meta"]}}, open(rs, "w"))   # v8 R4: same setting
            ok_d0 = dict(okc, gate_setting={"gate": "stub", "d0_tree": t}, expect_d0_tree={"prefix": t[:16], "d0_tree": t, "equal": True})
            json.dump(ok_d0, open(p, "w"))
            self.assertEqual(CS.main(["--counted", p, "--system-run-start", rs] + pr), 0)
            self.assertEqual(CS.main(["--counted", p, "--system-run-start", rs]), 1)   # no ledgered PROTOCOLS sha: refused
            json.dump(okc, open(p, "w"))                 # no --expect-d0-tree in the run: refused under --counted
            self.assertEqual(CS.main(["--counted", p, "--system-run-start", rs] + pr), 1)
            json.dump(ok_d0, open(p, "w"))
            self.assertEqual(CS.main(["--counted", p] + pr), 1)          # no run_start: refused
            json.dump(dict(okc, adapter_kwargs={}), open(p, "w"))
            self.assertEqual(CS.main(["--counted", p, "--system-run-start", rs] + pr), 1)
        finally:
            shutil.rmtree(d)


class PlanCompareTests(unittest.TestCase):
    def test_offline_placement_of_systems_admitted_candidates(self):
        import plan_compare as PC
        d = tempfile.mkdtemp()
        try:
            out = os.path.join(d, "pc.json")
            json.dump({"rows": [{"gap": "g1", "ids": {"arm": ["a"], "system_no_localize": ["a", "k"], "system": ["a", "k", "l"]}},
                                {"gap": "g2", "ids": {"arm": ["a"], "system_no_localize": ["a"], "system": ["a"]}}]},
                      open(out, "w"))
            log = os.path.join(d, "run.jsonl")
            with open(log, "w") as f:
                for gap, cid, adm in (("g1", "l", True), ("g1", "k", False), ("g2", "a", True), ("g2", "z", True),
                                      ("g9", "q", True)):
                    f.write(json.dumps({"payload": {"stage": "attempt", "gap": gap, "admitted": adm,
                                                    "candidate": {"candidate_id": cid}}}) + "\n")
                f.write(json.dumps({"payload": {"stage": "charge", "gap": "g1"}}) + "\n")
                f.write(json.dumps({"payload": {"stage": "order", "gap": "g1", "n_routed_first": 2,
                                                "unsupported_family": "kasa", "n_vacuous_last": 1, "n_candidates": 9}}) + "\n")
            res = PC.place_offline(out, [log])
            by = {r["gap"]: [(x["candidate_id"], x["why_only_system"]) for x in r["system_admitted"]] for r in res["rows"]}
            self.assertEqual(by, {"g1": [("l", "localize_extra_site")], "g2": [("a", None), ("z", "not_regenerated")]})
            self.assertEqual(res["unplaced_gaps"], ["g9"])
            og = {r["gap"]: r["system_ordering_difference"] for r in res["rows"]}
            self.assertEqual(og["g1"]["n_routed_first"], 2); self.assertEqual(og["g1"]["unsupported_family"], "kasa")
            self.assertIsNone(og["g2"])
            self.assertEqual(len(res["system_logs"][0]["sha256"]), 64)
        finally:
            shutil.rmtree(d)


class RepeatTests(unittest.TestCase):
    def test_repeated_diffs_in_systems_list_are_reported_and_the_shim_keeps_one_copy(self):
        """CF 03:31Z declaration: the shim drops later byte-identical copies of a diff in SYSTEM's list; plan_compare lists them."""
        import plan_compare as PC
        lst = [("m0", "--- a"), ("m1", "--- b"), ("op0", "--- a"), ("op1", "--- c"), ("op2", "--- a"), ("op3", "--- c")]
        r = sorted(PC.repeats(lst), key=lambda x: x["positions"])
        self.assertEqual([(x["positions"], x["candidate_ids"], x["diff"]) for x in r],
                         [([0, 2, 4], ["m0", "op0", "op2"], "--- a"), ([3, 5], ["op1", "op3"], "--- c")])
        self.assertEqual(PC.repeats([("x", "--- a")]), [])


class SystemOrderTests(unittest.TestCase):
    """PI 05:23Z: arms get SYSTEM's localize family sites; STATIC-SYSTEM-ORDER orders by SYSTEM's own score on a frozen
    development history; SPEC arms read integer literals of the supplied PROTOCOLS.md sentences."""

    def tree(self):
        d = tempfile.mkdtemp()
        for pkg in ("run", "core"):
            os.makedirs(os.path.join(d, pkg))
            open(os.path.join(d, pkg, "__init__.py"), "w").close()
        with open(os.path.join(d, "core", "store.py"), "w") as f:
            f.write("import json\ndef canonical(obj):\n    return json.dumps(obj, sort_keys=True, separators=(',', ':'))\n")
        with open(os.path.join(d, "run", "operators.py"), "w") as f:
            f.write("def vacuous_diff(diff):\n    return '>= 0' in diff\n"
                    "def cond_rate(h, ek, t):\n"
                    "    n = sum(1 for x in h if x['ev_kind'] == ek and x['template'] == t)\n"
                    "    s = sum(1 for x in h if x['ev_kind'] == ek and x['template'] == t and x['admitted'])\n"
                    "    return (s + 1.0) / (n + 2.0)\n"
                    "def order_score(h, ek):\n"
                    "    return lambda c: cond_rate(h, ek, c.get('template')) * 1e6 + min(int(c.get('lib_freq') or 0), 999999)\n")
        with open(os.path.join(d, "run", "localize.py"), "w") as f:
            f.write("def site_rank(diff, fs):\n"
                    "    for r, st in enumerate(fs):\n"
                    "        if st['path'] in diff:\n            return r\n    return None\n")
        with open(os.path.join(d, "run", "edv0.py"), "w") as f:
            f.write("from core import store as S\nfrom run import operators as OP, localize as LZ\n"
                    "def gap_key(g):\n    return 'G:' + ','.join(sorted(g['input_cluster']['input_ids']))\n"
                    "def ev_kind(g):\n    return (g.get('evidence') or [{}])[0].get('kind', 'none')\n"
                    "class Run(object):\n"
                    "    def __init__(self, adapter, gate, log_path, cand_cap, seed=0):\n        pass\n"
                    "    def plan(self, m1):\n        return list(m1.get('sites') or [])\n"
                    "    def localize(self, m1, gid):\n"
                    "        fs = [{'path': 'fam.go', 'start_line': 1, 'end_line': 9}]\n"
                    "        self.cur['family_sites'], self.cur['unsupported_family'] = fs, 'lifx'\n"
                    "        self.store.append('verification', 'supplied', {'stage': 'localize', 'gap': gid})\n"
                    "        return dict(m1, sites=fs + list(m1.get('sites') or []))\n"
                    "    def operator_candidates(self, m1, k):\n"
                    "        ops = [{'candidate_id': 'reg', 'diff': '+ reg [lifx]', 'template': 'library_register',\n"
                    "                'meta': {'value': 'reg[lifx]', 'lib_freq': 0}}]\n"
                    "        if any(s['path'] == 'fam.go' for s in m1.get('sites') or []):\n"
                    "            ops.append({'candidate_id': 'fam', 'diff': '+ fam.go fix', 'template': 'one_atom_replace',\n"
                    "                        'meta': {'value': 7}})\n"
                    "        ops.append({'candidate_id': 'vac', 'diff': '+ len(p) >= 0', 'template': 'one_atom_replace', 'meta': {'value': 0}})\n"
                    "        return ops, {'7': 3, '0x10': 50}\n")
        return d

    def cleanup(self, d):
        for m in [m for m in sys.modules if m in ("run", "core") or m.startswith(("run.", "core."))]:
            del sys.modules[m]
        sys.path[:] = [p for p in sys.path if p != d]
        shutil.rmtree(d)

    def test_arms_localize_with_systems_function_and_order_by_systems_score(self):
        d = self.tree()
        try:
            sysd = S.load_system(d, seed=0, expect_cand_cap=40)
            seen = []

            class P(FakeProto):
                def acquire(self, gap):
                    seen.append(("acquire", [st.get("path") for st in gap.get("sites") or []]))
                    return FakeProto.acquire(self, gap)

                def candidates(self, gap, know):
                    seen.append(("candidates", [st.get("path") for st in gap.get("sites") or []]))
                    return FakeProto.candidates(self, gap, know)
            hist = [{"ev_kind": "conflict", "template": "one_atom_replace", "admitted": True}] * 3
            sh = S.EvoShim(P(), FakeGate(), clock=lambda s: None, system=sysd, arm_localize=True, sys_history=hist)
            it = [i for i in sh.items() if i["id"] == "G:b,c"][0]
            cs = sh.candidates(it)
            self.assertIn(("acquire", ["fam.go"]), seen)             # SYSTEM's round localizes before acquire/candidates
            self.assertIn(("candidates", ["fam.go"]), seen)
            self.assertEqual(sh.item_meta(it)["n_family_sites"], 1)
            self.assertEqual(sh.item_meta(it)["unsupported_family"], "lifx")
            by = {c["_id"]: c for c in cs}
            self.assertTrue(by["reg"]["routed"])
            self.assertEqual(by["fam"]["family_site_rank"], 0)
            self.assertEqual(by["fam"]["lib_freq"], 3)                # lib.get(str(value)), as SYSTEM's Run.acquire
            order, rem = [], list(cs)
            while rem:
                c = R._next("STATIC-SYSTEM-ORDER", SALT, rem, set(), [], R.ArmState("STATIC-SYSTEM-ORDER"), P_.FailTable(1), set())
                rem.remove(c)
                order.append(c["_id"])
            self.assertEqual(order[:2], ["reg", "fam"])               # routed, then the family-site candidate
            self.assertEqual(order[-1], "vac")                        # vacuous last
            self.assertEqual(sh.plan(sh._m1(it), sh.p)[0]["path"], "fam.go")   # plan / dev check see the localized gap
            self.assertEqual(sh.sys_history, hist)                    # frozen: never appended to
            plain = S.EvoShim(P(), FakeGate(), clock=lambda s: None, system=sysd)
            pit = [i for i in plain.items() if i["id"] == "G:b,c"][0]
            self.assertNotIn("fam", {c["_id"] for c in plain.candidates(pit)})   # no localize: no family-site move
        finally:
            self.cleanup(d)

    def test_static_system_order_history_comes_from_dev_search_logs_and_is_charged(self):
        logs = [{"cluster": "conflict", "attempts": [{"kind": "set_add", "accept": False}, {"kind": "library_register", "accept": True},
                                                     {"kind": "x", "accept": False}]},
                {"cluster": "unknown", "attempts": [{"kind": "one_atom_replace", "accept": False}]}]
        self.assertEqual(R.system_history_from_dev_logs(logs),
                         [{"ev_kind": "conflict", "template": "library_register", "admitted": True},
                          {"ev_kind": "unknown", "template": "one_atom_replace", "admitted": False}])
        led = A.Ledger("STATIC-SYSTEM-ORDER", SALT, 40)
        st = R.build_state("STATIC-SYSTEM-ORDER", led, logs, None, [{"events": [{"cpu_s": 2.0, "elapsed_s": 3.0, "stage": "charge"}]}])
        self.assertEqual(len(st.history), 2)
        acq = [e for e in led.events if e["op"] == "acquire"]
        self.assertEqual(acq[0]["n_history"], 2)
        self.assertEqual(acq[0]["charged_checks"], 1)

    def test_spec_constants_are_the_integer_literals_of_supplied_protocols_sentences(self):
        class P(FakeProto):
            def acquire(self, gap):
                return [{"kind": "documentation", "provenance": "supplied", "source": "PROTOCOLS.md",
                         "payload": {"text": "LIFX headers shorter than 36 bytes are not detected; type 0x24 only.", "families": ["lifx"]}},
                        {"kind": "documentation", "provenance": "acquired", "payload": {"text": "99 not supplied"}}]
        sh = S.EvoShim(P(), FakeGate(), clock=lambda s: None)
        it = sh.items()[0]
        self.assertEqual(sh.spec_constants(it), {"36", "0x24"})
        self.assertEqual(sh.item_meta(it)["n_spec_records"], 1)
        self.assertEqual(len(sh.item_meta(it)["spec_records_sha256"]), 64)


class HoldOutTests(unittest.TestCase):
    def test_leave_one_gap_out_drops_the_gaps_logs_and_witnesses(self):
        import dev_run as DR
        logs = [{"item": "G1", "cluster": "k", "attempts": []}, {"item": "G2", "cluster": "k", "attempts": []}]
        ws = [{"id": "w1", "gap": "G1"}, {"id": "w2", "gap": "G2"}, {"id": "w3", "gap": "G2"}]
        dl, w, held = DR.hold_out(logs, ws, "G2")
        self.assertEqual([x["item"] for x in dl], ["G1"])
        self.assertEqual([x["id"] for x in w], ["w1"])
        self.assertEqual((held["dev_logs_dropped"], held["witnesses_dropped"]), (1, 2))
        self.assertEqual(DR.hold_out(logs, ws, "")[:2], (logs, ws))
        with self.assertRaises(SystemExit):
            DR.hold_out([{"cluster": "k", "attempts": []}], None, "G1")


class DevLedgerTests(unittest.TestCase):
    def test_dev_logs_or_witnesses_without_their_ledgers_are_refused(self):
        """Engineer 05:53Z: without the dev runs' ledgers column B would charge their cost as 0, silently."""
        for arm, logs, ws in (("CONVENTIONAL", DEV_LOGS, None), ("STATIC-SYSTEM-ORDER", DEV_LOGS, None),
                              ("RECHECK-WITNESS", None, WITNESSES)):
            with self.assertRaises(ValueError):
                R.build_state(arm, A.Ledger(arm, SALT, 40), logs, ws)
            R.build_state(arm, A.Ledger(arm, SALT, 40), logs, ws, DEV_LEDGERS)


class SystemOrderReplayTests(unittest.TestCase):
    def test_static_order_must_reproduce_systems_first_logged_order_id_for_id(self):
        import check_setup as CS
        pc = {"rows": [{"gap": "G1", "static_order_ids": ["a", "b", "c"], "system_list_ids": ["a", "b", "b2", "c"],
                        "system_list_diff_sha256": ["da", "db", "db", "dc"]}]}
        d = tempfile.mkdtemp()
        try:
            log = os.path.join(d, "run.jsonl")

            def write(order):
                with open(log, "w") as f:
                    f.write(json.dumps({"payload": {"stage": "contract"}}) + "\n")
                    f.write(json.dumps({"payload": {"stage": "order", "gap": "G1", "order": [[i, "t", {}] for i in order]}}) + "\n")
                    f.write(json.dumps({"payload": {"stage": "order", "gap": "G2", "order": [["z", "t", {}]]}}) + "\n")
            write(["a", "b", "b2", "b", "c"])            # SYSTEM keeps repeats (b2 has b's diff): reduced to the first copy
            errs, info = CS.system_order_errors(pc, log)
            self.assertEqual(errs, [])
            self.assertEqual(info["n_system_dedup"], 3)
            self.assertEqual(CS.main(["--system-order"] + [
                self._dump(d, pc), log]), 0)
            write(["a", "c", "b"])
            errs, _ = CS.system_order_errors(pc, log)
            self.assertTrue(errs and "position 1" in errs[0])
        finally:
            shutil.rmtree(d)

    @staticmethod
    def _dump(d, pc):
        p = os.path.join(d, "pc.json")
        with open(p, "w") as f:
            json.dump(pc, f)
        return p


class PlanCompareEqualityTests(unittest.TestCase):
    def test_with_localize_equality_requires_only_system_zero_and_identical_lists_on_every_gap(self):
        import check_setup as CS
        row = {"gap": "g1", "triage": {"arm": "m", "system": "m"}, "plan": {"arm_eq_system": True},
               "knowledge": {"arm_knowledge_sha256": "k", "system_knowledge_sha256": "k"},
               "cands": {"only_system": 0, "only_arm": 0, "arm_pre_truncation_list_eq_system": True}, "needs_probe": True,
               "adapter_has_probe": False, "system_probes": False}   # needs_probe alone: SYSTEM cannot probe this adapter
        ok = {"arm_localize": {"applied": True}, "rows": [row]}
        self.assertEqual(CS.plan_compare_errors("pc", ok), [])
        self.assertTrue(CS.plan_compare_errors("pc", dict(ok, arm_localize={"applied": False})))
        for f, bad in (("only_system", dict(row, cands=dict(row["cands"], only_system=610))),
                       ("arm_pre_truncation", dict(row, cands=dict(row["cands"], arm_pre_truncation_list_eq_system=False))),
                       ("knowledge", dict(row, knowledge={"arm_knowledge_sha256": "k", "system_knowledge_sha256": "z"})),
                       ("plan", dict(row, plan={"arm_eq_system": False})), ("system_probes", dict(row, adapter_has_probe=True, system_probes=True)),
                       ("system_probes", {k: v for k, v in row.items() if k != "system_probes"}),   # missing: fail closed
                       ("system_probes", {k: v for k, v in row.items() if k != "adapter_has_probe"}),
                       ("system_probes", {k: v for k, v in row.items() if k != "needs_probe"}),
                       ("system_probes", dict(row, adapter_has_probe=True))):   # a probe() in the adapter fails
            errs = CS.plan_compare_errors("pc", dict(ok, rows=[row, bad]))
            self.assertEqual(len(errs), 1, f)
            self.assertIn(f, errs[0])


class AdmissionPrefixTests(unittest.TestCase):
    """Dev run 1 Dec: FRESH-STRONG admitted a gap that FRESH-M2 did not; later gaps then sit on another detector. The CF's
    conditions (05:05Z) on comparing per-gap state across arms after an admission."""

    @staticmethod
    def mk(admit_at, gaps, end_tree="T0"):
        """gaps: {gap: (pre_truncation_sha, tree_id)} in observation order; knowledge and supplied knowledge fixed."""
        ev = []
        for g in gaps:
            ev.append({"op": "observe", "item": g})
            if g == admit_at:
                ev.append({"op": "admit", "item": g})
        return {"adapter_kwargs": {}, "ledger": {"events": ev},
                "adapter_meta": {"m1_arm": "R-label", "tree_id": end_tree, "knowledge_sha256_by_gap": {"g02": end_tree}},
                "per_gap": {g: {"pre_truncation_sha256": sha, "knowledge_sha256": "k", "supplied_knowledge_sha256": "s",
                                "tree_id": t} for g, (sha, t) in gaps.items()}}

    def test_per_gap_equality_is_checked_on_the_pre_admission_prefix_only(self):
        import check_setup as CS
        m2 = self.mk(None, {"g1": ("a", "T0"), "g2": ("b", "T0"), "g3": ("x", "T0")})
        st = self.mk("g2", {"g1": ("a", "T0"), "g2": ("b", "T0"), "g3": ("y", "T1")}, end_tree="T1")
        diffs, cov = CS.compare_detail([("m2", m2), ("st", st)])
        self.assertEqual(diffs, [])                       # end tree and the adapter's gap index are not compared after a move
        self.assertEqual([c["gap"] for c in cov[0]["compared"]], ["g1", "g2"])
        self.assertEqual(cov[0]["not_compared"], [{"gap": "g3", "why": "different detector tree"}])   # listed, not skipped

    def test_every_prefix_gap_is_compared_and_a_mismatch_fails(self):
        import check_setup as CS
        m2 = self.mk(None, {"g1": ("a", "T0"), "g2": ("b", "T0"), "g3": ("x", "T0")})
        bad = self.mk("g2", {"g1": ("a", "T0"), "g2": ("CHANGED", "T0"), "g3": ("y", "T1")}, end_tree="T1")
        self.assertTrue(any("g2" in x and "pre_truncation" in x for x in CS.compare([("m2", m2), ("b", bad)])))
        bad_tree = self.mk("g2", {"g1": ("a", "T9"), "g2": ("b", "T0"), "g3": ("y", "T1")}, end_tree="T1")
        self.assertTrue(any("g1" in x and "tree_id" in x for x in CS.compare([("m2", m2), ("b", bad_tree)])))
        nomove = self.mk(None, {"g1": ("a", "T0"), "g2": ("b", "T0"), "g3": ("z", "T0")})
        self.assertTrue(CS.compare([("m2", m2), ("n", nomove)]))                     # no admission: strict on every gap

    def test_prefix_ends_at_the_earliest_first_admission_and_same_tree_gaps_are_compared_after_it(self):
        import check_setup as CS
        a = self.mk("g1", {"g1": ("a", "T0"), "g2": ("b", "T1"), "g3": ("c", "T1")}, end_tree="T1")
        b = self.mk("g2", {"g1": ("a", "T0"), "g2": ("b", "T0"), "g3": ("c", "T2")}, end_tree="T2")
        diffs, cov = CS.compare_detail([("a", a), ("b", b)])
        self.assertEqual(diffs, [])
        self.assertEqual(cov[0]["compared"], [{"gap": "g1", "where": "pre-admission"}])      # earliest boundary (g1), not g2
        self.assertEqual({x["gap"] for x in cov[0]["not_compared"]}, {"g2", "g3"})
        c = self.mk("g1", {"g1": ("a", "T0"), "g2": ("b", "T1"), "g3": ("DIFF", "T1")}, end_tree="T1")
        diffs, cov = CS.compare_detail([("a", a), ("c", c)])
        self.assertEqual([x["gap"] for x in cov[0]["compared"] if x["where"] == "same detector tree"], ["g2", "g3"])
        self.assertTrue(any("g3" in x for x in diffs))                                       # same tree: still strict

    def test_supplied_knowledge_is_compared_on_every_gap_and_the_cli_reports_coverage(self):
        import check_setup as CS
        m2 = self.mk(None, {"g1": ("a", "T0"), "g2": ("b", "T0"), "g3": ("x", "T0")})
        st = self.mk("g2", {"g1": ("a", "T0"), "g2": ("b", "T0"), "g3": ("y", "T1")}, end_tree="T1")
        st["per_gap"]["g3"]["supplied_knowledge_sha256"] = "OTHER"
        self.assertTrue(any("g3" in x and "supplied_knowledge" in x for x in CS.compare([("m2", m2), ("st", st)])))
        st["per_gap"]["g3"]["supplied_knowledge_sha256"] = "s"
        d = tempfile.mkdtemp()
        try:
            ps = []
            for name, r in (("m2", m2), ("st", st)):
                ps.append(os.path.join(d, name + ".json"))
                with open(ps[-1], "w") as f:
                    json.dump(r, f)
            import io
            import contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(CS.main(ps), 0)
            self.assertIn("per-gap pairs compared 2, not compared 1", buf.getvalue())
            self.assertIn("gap g3: different detector tree", buf.getvalue())
        finally:
            shutil.rmtree(d)


class EvidenceLessGapTests(unittest.TestCase):
    """PI/CF 08:30Z: an evidence-less gap's cluster is SYSTEM's ev_kind as it is (""), so the frozen history matches it."""

    def test_cluster_of_an_evidence_less_gap_is_the_empty_string_as_systems_ev_kind(self):
        self.assertEqual(S.ev_kind({"evidence": []}), "")
        self.assertEqual(S.ev_kind({}), "")

        class NoEv(Toy):
            def items(self):
                return [{"id": "G1", "evidence": dict(GAP_EV), "cluster": ""}]
        led = A.Ledger("FRESH-M2", SALT, 40)
        log = []
        R._run("FRESH-M2", NoEv(), 40, SALT, triage, R.build_state("FRESH-M2", led), led, log)
        self.assertEqual(log[0]["cluster"], "")
        self.assertEqual(R.system_history_from_dev_logs(log)[0]["ev_kind"], "")   # equals SYSTEM's ev_kind(m1) = ""


class ProvenanceTests(unittest.TestCase):
    """CF/PI 08:30Z (A): every item named in the dev logs, witnesses and dev ledgers behind an arm's state is one of the
    run's own dev gaps; any other gap key, or a missing state file, fails closed."""

    def setUp(self):
        import hashlib
        self.d = tempfile.mkdtemp()
        self.files = {}
        ok = {"logs": [{"item": "G" + "1" * 16, "cluster": "k", "attempts": []}],
              "wit": [{"id": "w", "gap": "G" + "1" * 16, "gap_id": "g01"}],
              "led": {"events": [{"item": "G" + "1" * 16, "op": "observe"}]}}
        for k, v in ok.items():
            p = os.path.join(self.d, k + ".json")
            with open(p, "w") as f:
                json.dump(v, f)
            self.files[k] = (p, hashlib.sha256(open(p, "rb").read()).hexdigest())
        self.run_rec = {"gap_ids": ["G" + "1" * 16, "G" + "2" * 16], "dev_logs_sha256": self.files["logs"][1],
                        "witnesses_sha256": self.files["wit"][1], "dev_ledgers_sha256": [self.files["led"][1]]}

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_state_items_in_the_dev_gap_list_pass_and_are_counted(self):
        import check_setup as CS
        errs, n = CS.provenance_errors("r", self.run_rec, [p for p, _ in self.files.values()])
        self.assertEqual(errs, [])
        self.assertGreaterEqual(n, 3)

    def test_a_foreign_gap_key_anywhere_or_a_missing_file_fails_closed(self):
        import check_setup as CS
        p = self.files["wit"][0]
        with open(p, "w") as f:
            json.dump([{"id": "w", "gap": "G" + "1" * 16, "note": "see G" + "f" * 16}], f)
        import hashlib
        self.run_rec["witnesses_sha256"] = hashlib.sha256(open(p, "rb").read()).hexdigest()
        errs, _ = CS.provenance_errors("r", self.run_rec, [q for q, _ in self.files.values()])
        self.assertTrue(any("G" + "f" * 16 in e for e in errs))
        errs, _ = CS.provenance_errors("r", self.run_rec, [self.files["logs"][0]])
        self.assertTrue(any("not given" in e for e in errs))
        errs, _ = CS.provenance_errors("r", dict(self.run_rec, gap_ids=[]), [q for q, _ in self.files.values()])
        self.assertTrue(errs)

    def test_a_leave_one_out_run_checks_against_its_whole_set_peer_and_needs_its_ledgers(self):
        import check_setup as CS
        files = [q for q, _ in self.files.values()]
        held = dict(self.run_rec, gap_ids=["G" + "2" * 16], only_gaps="G" + "2" * 16, traffic_sha256="t")
        errs, _ = CS.provenance_errors("h", held, files)                  # no whole-set peer: fail closed
        self.assertTrue(any("no dev gap list" in e for e in errs))
        peer = dict(self.run_rec, traffic_sha256="t")
        self.assertEqual(CS.provenance_errors("h", held, files, [peer, held])[0], [])
        self.assertTrue(CS.provenance_errors("h", held, files, [dict(peer, traffic_sha256="other")])[0])
        self.assertEqual(CS.provenance_errors("h", dict(held, dev_set_gap_ids=self.run_rec["gap_ids"]), files)[0], [])
        no_led = {k: v for k, v in self.run_rec.items() if k != "dev_ledgers_sha256"}
        self.assertTrue(any("no dev ledger" in e for e in CS.provenance_errors("r", no_led, files)[0]))
        from_event = dict(no_led, ledger={"events": [{"op": "acquire", "dev_ledger_sha256": [self.files["led"][1]]}]})
        self.assertEqual(CS.provenance_errors("r", from_event, files)[0], [])   # the run's own acquire event names it

    def test_an_only_gaps_run_compares_as_a_subset_of_the_whole_set_run(self):
        import check_setup as CS
        full = {"adapter_kwargs": {}, "adapter_meta": {"x": 1}, "gap_ids": ["G1", "G2", "G3"]}
        held = dict(full, gap_ids=["G2"], only_gaps="G2")
        self.assertFalse([e for e in CS.compare([("f", full), ("h", held)]) if "gap_ids" in e])
        self.assertTrue([e for e in CS.compare([("f", full), ("h", dict(held, gap_ids=["G9"], only_gaps="G9"))]) if "gap_ids" in e])
        self.assertTrue([e for e in CS.compare([("f", full), ("h", dict(held, gap_ids=["G2", "G3"]))]) if "gap_ids" in e])
        self.assertTrue([e for e in CS.compare([("f", full), ("g", dict(full, gap_ids=["G1"]))]) if "gap_ids" in e])

    def test_counted_needs_the_check_cap_within_the_list_cap(self):
        import check_setup as CS
        D = CS.PROTOCOLS_SHA256
        d = {"cap": 40, "adapter_meta": {"m2_max_candidates": 200}}
        self.assertFalse([e for e in CS.counted_errors("r", d, D) if "m2_max_candidates" in e])
        d = {"cap": 250, "adapter_meta": {"m2_max_candidates": 200}}
        self.assertTrue([e for e in CS.counted_errors("r", d, D) if "m2_max_candidates" in e])
        self.assertTrue([e for e in CS.counted_errors("r", {"cap": 40, "adapter_meta": {}}, D) if "m2_max_candidates" in e])


class IsolatedGateArgsTests(unittest.TestCase):
    """PI 12:26Z: the arms can run against the isolated gate through SYSTEM's GateClient (dry run on dev)."""

    def test_gate_setting_is_checked_before_the_run(self):
        import argparse
        import dev_run as DR

        def ns(**kw):
            d = {"gate": "stub", "repo": "/r", "holdout": "/h", "gate_root": None, "gate_timeout_s": None, "gate_worst_case_s": None}
            d.update(kw)
            return argparse.Namespace(**d)
        self.assertEqual(DR.gate_args_errors(ns()), [])
        self.assertTrue(DR.gate_args_errors(ns(holdout=None)))
        ok = ns(gate="isolated", repo=None, holdout=None, gate_root="/srv/g", gate_timeout_s=200.0, gate_worst_case_s=100.0)
        self.assertEqual(DR.gate_args_errors(ok), [])
        self.assertTrue(DR.gate_args_errors(ns(**dict(vars(ok), gate_timeout_s=199.0))))     # below 2x the worst case
        self.assertTrue(DR.gate_args_errors(ns(**dict(vars(ok), gate_worst_case_s=None))))
        self.assertTrue(DR.gate_args_errors(ns(**dict(vars(ok), gate_root=None))))
        self.assertTrue(any("held-out" in e for e in DR.gate_args_errors(ns(**dict(vars(ok), holdout="/h")))))


class OperatorCapsTests(unittest.TestCase):
    """F2 (PI, 2 Dec; prereg section 5): the cap, CAND_CAP and m2_max_candidates are explicit operator inputs with no default,
    passed to every arm; no fixed 40 in the operator."""

    def _ns(self, **kw):
        import argparse
        d = {"arm": "CONVENTIONAL", "salt": "s", "protocols_md": "/x/P.md", "gate_timeout_s": 200.0, "gate_worst_case_s": 100.0,
             "cap": 25, "cand_cap": 25, "m2_max_candidates": 200, "extra": []}
        d.update(kw)
        return argparse.Namespace(**d)

    def test_run_argv_passes_the_three_values_given(self):
        import arm_operator as OP
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "code", "data"))
            argv = OP.run_argv(self._ns(), d)
        finally:
            shutil.rmtree(d)
        val = {k: argv[argv.index(k) + 1] for k in ("--cap", "--cand-cap", "--m2-max-candidates")}
        self.assertEqual(val, {"--cap": "25", "--cand-cap": "25", "--m2-max-candidates": "200"})
        self.assertNotIn("40", argv)

    def test_run_refuses_a_missing_value(self):
        import arm_operator as OP
        self.assertEqual(OP.run_args_errors(self._ns()), [])
        for k in ("cap", "cand_cap", "m2_max_candidates"):
            errs = OP.run_args_errors(self._ns(**{k: None}))
            self.assertTrue(any("--" + k.replace("_", "-") in e for e in errs), (k, errs))
        self.assertTrue(OP.run_args_errors(self._ns(gate_timeout_s=199.0)))

    def test_operator_parser_has_no_default_for_the_three(self):
        import arm_operator as OP
        a = OP.parser().parse_args(["run"])
        self.assertEqual((a.cap, a.cand_cap, a.m2_max_candidates), (None, None, None))

    def test_dev_run_requires_m2_max_candidates_and_checks_the_adapter(self):
        import dev_run as DR
        self.assertTrue(DR.m2_errors(200, {}, 200) == [])
        self.assertTrue(DR.m2_errors(200, {}, 40))                       # the adapter did not take the value
        self.assertTrue(DR.m2_errors(200, {"m2_max_candidates": 40}, 200))   # kwargs must not carry their own
        self.assertTrue(DR.m2_errors(None, {}, 200))


class LocWidenTests(unittest.TestCase):
    """BUILD SPRINT 1 PR E part 1: SYSTEM's --loc-widen (PR C: Run(loc_widen=...), localize.widen_sites in Run.localize)
    reaches every arm through the bound Run; with "none" nothing changes."""

    def tree(self, widen=True):
        d = SystemOrderTests.tree(SystemOrderTests())
        if widen:
            with open(os.path.join(d, "run", "localize.py"), "a") as f:
                f.write("WIDEN_RULES = ('W1', 'W2-10', 'W2-30', 'W2-60', 'W3')\n"
                        "def widen_sites(sites, rule, files):\n"
                        "    n = int(rule.split('-')[1]) if rule.startswith('W2-') else 100\n"
                        "    return [dict(st, start_line=max(1, st['start_line'] - n), end_line=st['end_line'] + n,\n"
                        "                 widened_from=[st['start_line'], st['end_line']], widen_rule=rule) for st in sites]\n")
            p = os.path.join(d, "run", "edv0.py")
            src = open(p).read()
            src = src.replace("def __init__(self, adapter, gate, log_path, cand_cap, seed=0):\n        pass\n",
                              "def __init__(self, adapter, gate, log_path, cand_cap, seed=0, loc_widen='none'):\n"
                              "        self.loc_widen = loc_widen\n")
            src = src.replace("        return dict(m1, sites=fs + list(m1.get('sites') or []))\n",
                              "        sites = fs + list(m1.get('sites') or [])\n"
                              "        if getattr(self, 'loc_widen', 'none') != 'none':\n"
                              "            sites = LZ.widen_sites(sites, self.loc_widen, {})\n"
                              "        return dict(m1, sites=sites)\n")
            open(p, "w").write(src)
        return d

    def _sites(self, d, loc_widen, arm_localize=True):
        sysd = S.load_system(d, seed=0, expect_cand_cap=40, loc_widen=loc_widen)
        seen = []

        class Pr(FakeProto):
            def candidates(self, gap, know):
                seen.append([(st.get("path"), st.get("start_line"), st.get("end_line")) for st in gap.get("sites") or []])
                return FakeProto.candidates(self, gap, know)
        sh = S.EvoShim(Pr(), FakeGate(), clock=lambda s: None, system=sysd, arm_localize=arm_localize)
        it = [i for i in sh.items() if i["id"] == "G:b,c"][0]
        sh.candidates(it)
        return sysd, seen[-1]

    def test_arms_get_systems_widened_sites_and_none_is_unchanged(self):
        d = self.tree()
        try:
            sysd, wide = self._sites(d, "W2-10")
            self.assertEqual(sysd["loc_widen"], "W2-10")
            self.assertEqual(wide, [("fam.go", 1, 19)])                     # SYSTEM's own widen_sites, rule W2-10
            for m in [m for m in sys.modules if m in ("run", "core") or m.startswith(("run.", "core."))]:
                del sys.modules[m]
            sysd0, plain = self._sites(d, "none")
            self.assertEqual(plain, [("fam.go", 1, 9)])
            self.assertEqual(sysd0["loc_widen"], "none")
        finally:
            SystemOrderTests.cleanup(SystemOrderTests(), d)

    def test_none_leaves_the_bound_run_as_before(self):
        d = self.tree()
        try:
            sysd = S.load_system(d, seed=0, expect_cand_cap=40)          # default: none
            sysd_none = S.load_system(d, seed=0, expect_cand_cap=40, loc_widen="none")
            self.assertEqual(sysd["loc_widen"], "none")
            self.assertEqual(sorted(sysd), sorted(sysd_none))
        finally:
            SystemOrderTests.cleanup(SystemOrderTests(), d)

    def test_a_tree_without_widen_or_an_unknown_rule_is_refused(self):
        d = self.tree(widen=False)
        try:
            self.assertEqual(S.load_system(d, seed=0, expect_cand_cap=40, loc_widen="none")["loc_widen"], "none")
            with self.assertRaises(ValueError):
                S.load_system(d, seed=0, expect_cand_cap=40, loc_widen="W1")
        finally:
            SystemOrderTests.cleanup(SystemOrderTests(), d)
        d = self.tree()
        try:
            with self.assertRaises(ValueError):
                S.load_system(d, seed=0, expect_cand_cap=40, loc_widen="W9")
        finally:
            SystemOrderTests.cleanup(SystemOrderTests(), d)

    def test_widen_without_arm_localize_is_refused(self):
        d = self.tree()
        try:
            sysd = S.load_system(d, seed=0, expect_cand_cap=40, loc_widen="W1")
            with self.assertRaises(ValueError):
                S.EvoShim(FakeProto(), FakeGate(), clock=lambda s: None, system=sysd, arm_localize=False)
        finally:
            SystemOrderTests.cleanup(SystemOrderTests(), d)

    def test_dev_run_records_the_rule_only_when_on_and_check_setup_compares_it(self):
        import check_setup as CS
        import dev_run as DR
        self.assertEqual(DR.loc_widen_record("none"), {})
        self.assertEqual(DR.loc_widen_record("W3"), {"loc_widen": "W3"})
        base = {"adapter_kwargs": {}, "adapter_meta": {"x": 1}}
        self.assertEqual(CS.compare([("a", base), ("b", dict(base))]), [])
        self.assertTrue(any("loc_widen" in e for e in CS.compare([("a", base), ("b", dict(base, loc_widen="W1"))])))


class ArmPositionsTests(unittest.TestCase):
    """arm_positions.py (BUILD SPRINT 1, PR E): the offline pick equals what the arm runner itself does when every earlier
    candidate fails its dev check and the target is the first one to pass."""

    def _doc(self, n=15, target=9):
        lst = [{"candidate_id": "o%02d" % i, "diff": "--- a\n+++ b\n-x %d\n+y %d\n" % (i, i),
                "template": ("one_atom_replace", "value_set_extend", "bound")[i % 3],
                "meta": {"value": "0x%02x" % i}} for i in range(n)]
        return {"gap_id": "G1", "target_id": "o%02d" % target, "cluster": "unknown_verdict", "list": lst,
                "spec_constants": ["0x04", "0x09"]}

    def _runner_pick(self, arm, cands, target_id, table=None):
        class Replay(object):
            def __init__(self):
                self.devs = []

            def items(self):
                return [{"id": "G1", "evidence": dict(GAP_EV), "cluster": "unknown_verdict"}]

            def candidates(self, item):
                return [dict(c) for c in cands]

            def spec_constants(self, item):
                return {"0x04", "0x09"}

            def build(self, c):
                return True

            def dev_verify(self, item, c):
                self.devs.append(c["_id"])
                return "VALID" if c["_id"] == target_id else "INVALID"

            def submit(self, item, c):
                return {"accept": c["_id"] == target_id, "reason_class": "no_gain"}

            def admit(self, item, c):
                pass
        ad = Replay()
        led = A.Ledger(arm, SALT, 10 ** 6)
        st = R.ArmState(arm, table=table)
        R._run(arm, ad, 10 ** 6, SALT, triage, st, led, None)
        return ad.devs.index(target_id) + 1

    def test_offline_pick_equals_the_runner_for_each_arm(self):
        import arm_positions as AP
        table = P.table_from_dev_logs(DEV_LOGS, 1)
        doc = self._doc()
        item, cands = AP.arm_candidates(doc)
        self.assertEqual(len(cands), 15)
        for arm in ("FRESH-M2", "SPEC-FRESH", "FRESH-STRONG", "CONVENTIONAL"):
            for t in ("o00", "o04", "o09", "o14"):
                got = AP.pick_of(arm, cands, t, item["cluster"], SALT, doc["spec_constants"], table if arm == "CONVENTIONAL" else None)
                self.assertEqual(got, self._runner_pick(arm, cands, t, table if arm == "CONVENTIONAL" else None), (arm, t))

    def test_positions_report_counts_only_and_absent_target(self):
        import arm_positions as AP
        out = AP.positions(self._doc(), 8, SALT, table=P.table_from_dev_logs(DEV_LOGS, 1))
        self.assertEqual(sorted(out["arms"]), ["CONVENTIONAL", "FRESH-M2", "FRESH-STRONG", "SPEC-FRESH"])
        for r in out["arms"].values():
            self.assertEqual(r["checks_to_submit_target"], r["pick"] + 2)
            self.assertEqual(r["within_cap"], r["pick"] + 2 <= 8)
        self.assertNotIn("diff", json.dumps(out))
        self.assertFalse(AP.positions(dict(self._doc(), target_id="zz"), 8, SALT)["target_in_list"])

    def test_vacuous_candidates_come_last_and_duplicates_are_dropped(self):
        import arm_positions as AP
        doc = self._doc(n=6, target=5)
        doc["list"].append(dict(doc["list"][0], candidate_id="dup"))            # same diff: one arm candidate
        _, cands = AP.arm_candidates(doc, vacuous=lambda d: "+y 5" in d)
        self.assertEqual(len(cands), 6)
        self.assertEqual(AP.pick_of("FRESH-M2", cands, "o05", "c", SALT), 6)   # the vacuous target is tried last

    def test_self_test_and_cli(self):
        import arm_positions as AP
        AP.main(["--self-test"])
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "g.json")
            with open(p, "w") as f:
                json.dump(self._doc(), f)
            with self.assertRaises(SystemExit):
                AP.main(["--list", p, "--cap", "8", "--edv0", d])            # STATIC needs --history too
        finally:
            shutil.rmtree(d)


class FreshGateRootTests(unittest.TestCase):
    def test_a_run_refuses_a_used_gate_root(self):
        import arm_operator as OP
        d = tempfile.mkdtemp()
        try:
            for sub in ("gate/state", "view", "spool", "admitted"):
                os.makedirs(os.path.join(d, sub))
            led = os.path.join(d, "gate", "state", "ledger.jsonl")
            with open(led, "w") as f:
                f.write(json.dumps({"kind": "start"}) + "\n" + json.dumps({"kind": "stop"}) + "\n")
            self.assertEqual(OP.used_root_errors(d), [])                      # a rehearsal leaves start/stop only
            with open(led, "a") as f:
                f.write(json.dumps({"kind": "verdict"}) + "\n")
            self.assertTrue(OP.used_root_errors(d))
            with open(led, "w") as f:
                f.write("")
            open(os.path.join(d, "admitted", "0001.diff"), "w").close()
            self.assertTrue(any("admitted" in e for e in OP.used_root_errors(d)))
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
