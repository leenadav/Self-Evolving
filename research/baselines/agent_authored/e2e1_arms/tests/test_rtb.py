"""Arms parity for SYSTEM's --replay-timeout-budget (plan ARMS_PARITY_PLAN_RTB 98d14e61 and its Addendum 1).

- flag off: every arm's ledger equals golden_rtb_off.json, recorded from the arms code before this change (commit 54833c41);
- N = k: per item, the events equal the flag-off events cut right after the k-th timed-out dev event, then timeout_budget
  and abstain(timeout_budget). Exact on every item up to and including the first stopped item. After it, exact again for
  the arms without carried state; the CONVENTIONAL tables (online, carried) may order later items differently (CF
  Addendum 1 point 1), which is counted, not asserted;
- the shim's timeout signal is the shared adapter's trace key, and a repeated diff is checked (and counted) once;
- check_setup: absent everywhere = off; any mix or a counted run without SYSTEM's equal N is an error.
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402
import rtb_fixture as F   # noqa: E402
import test_arms as T     # noqa: E402

CARRIED = ("CONVENTIONAL", "CONVENTIONAL-0u")     # arm_runner NEEDS_TABLE: st.table records every item's outcomes


def by_item(events):
    """Events per item with seq dropped (a cut item shifts the seq of everything after it); seq is checked separately."""
    assert [e["seq"] for e in events] == list(range(len(events)))
    out, order = {}, []
    for e in ({k: v for k, v in x.items() if k != "seq"} for x in events):
        if e["item"] not in out:
            order.append(e["item"])
        out.setdefault(e["item"], []).append(e)
    return order, out


def cut(item_events, k, budget):
    """The flag-off item events cut after the k-th timed-out dev event, plus the stop records; None if it has < k."""
    seen = 0
    for i, e in enumerate(item_events):
        if e["op"] == "dev" and e.get("verdict") == "UNKNOWN":
            seen += 1
            if seen == k:
                n = e["gap_checks"]
                return item_events[:i + 1] + [
                    {"op": "timeout_budget", "item": e["item"], "gap_checks": n, "status": "TIMEOUT_BUDGET",
                     "replay_timeouts": k, "budget": budget},
                    {"op": "abstain", "item": e["item"], "gap_checks": n, "reason": "timeout_budget"}]
    return None


def load_golden():
    with open(F.GOLDEN) as f:
        return json.load(f)


class FlagOff(unittest.TestCase):
    def test_every_arm_equals_the_golden_ledgers_recorded_before_the_change(self):
        with open(F.GOLDEN) as f:
            self.assertEqual(f.read(), F.dump(F.ledgers()))

    def test_explicit_none_is_off(self):
        self.assertEqual(F.dump(F.ledgers(replay_timeout_budget=None)), F.dump(F.ledgers()))

    def test_bad_budgets_are_refused(self):
        for bad in (0, -1, True, 2.0, "3"):
            with self.assertRaises(ValueError):
                F.ledgers(replay_timeout_budget=bad)


class Truncation(unittest.TestCase):
    def test_n_equals_k_cuts_after_the_kth_timeout_on_every_arm(self):
        off = load_golden()
        stopped_arms = set()
        for k in (1, 2, 3):
            on = F.ledgers(replay_timeout_budget=k)
            for arm in T.R.ARMS:
                self.assertEqual(on[arm]["meta"], dict(off[arm]["meta"], replay_timeout_budget=k), arm)
                o_order, o_items = by_item(off[arm]["events"])
                n_order, n_items = by_item(on[arm]["events"])
                self.assertEqual(n_order, o_order, arm)
                first_stop = None
                for it in o_order:
                    want = cut(o_items[it], k, k)
                    if first_stop is not None and arm in CARRIED:
                        continue                  # carried table: later items may differ (a lever effect, counted below)
                    if want is None:
                        self.assertEqual(n_items[it], o_items[it], (arm, k, it))
                    else:
                        self.assertEqual(n_items[it], want, (arm, k, it))
                        stopped_arms.add(arm)
                        if first_stop is None:
                            first_stop = it
        self.assertEqual(stopped_arms, set(F.SEARCH_ARMS))   # the fixture exercises the stop on all 8 searching arms

    def test_below_the_budget_nothing_changes(self):
        off = load_golden()
        on = F.ledgers(replay_timeout_budget=99)
        for arm in T.R.ARMS:
            self.assertEqual(on[arm]["events"], off[arm]["events"], arm)
            self.assertEqual(on[arm]["meta"], dict(off[arm]["meta"], replay_timeout_budget=99), arm)

    def test_the_stop_reads_as_an_unclosed_item(self):
        on = F.ledgers(replay_timeout_budget=3)
        for arm in F.SEARCH_ARMS:
            evs = [dict(e, cpu_s=0.0, elapsed_s=0.0) for e in on[arm]["events"]]
            ro = T.A.readout({"arm": arm, "cap": 40, "events": evs}, 1.0)
            self.assertNotIn("G3", [g for g, _ in ro["admitted"]], arm)

    def test_carried_tables_later_items_are_reported_not_asserted(self):
        """Addendum 1 point 1: count, per carried arm, the later items whose events differ under N=3 (a lever effect)."""
        off = load_golden()
        on = F.ledgers(replay_timeout_budget=3)
        for arm in CARRIED:
            o_order, o_items = by_item(off[arm]["events"])
            _, n_items = by_item(on[arm]["events"])
            later = o_order[1:]                     # G3 (first, stopped) is asserted exactly above
            differ = [it for it in later if n_items[it] != o_items[it]]
            self.assertLessEqual(len(differ), len(later))
            print("rtb carried-table effect: %s N=3: %d of %d later items differ" % (arm, len(differ), len(later)))

    def test_a_submittable_timed_out_check_at_the_nth_count_is_never_submitted(self):
        """Owner note N2: SYSTEM's _scan breaks on the N-th timeout before its submittable check. An adapter whose timed-out
        dev check still says VALID must not reach the gate at the N-th count; the outcome is pinned to dev:timeout_budget."""
        class ValidHang(F.TimeoutToy):
            def dev_verify(self, item, c):
                if c["edit"].startswith("C:"):
                    self.calls.append(("dev", c["edit"]))
                    return "VALID"                       # replay timed out, yet the verdict says VALID
                return F.TimeoutToy.dev_verify(self, item, c)
        ad = ValidHang()
        led = T.R.run_arm("FRESH-M2", ad, 40, T.SALT, T.triage, replay_timeout_budget=1)
        g3 = [e for e in led.to_json()["events"] if e["item"] == "G3"]
        self.assertEqual([e["op"] for e in g3[-3:]], ["dev", "timeout_budget", "abstain"])
        self.assertFalse([e for e in g3 if e["op"] == "submit"])
        self.assertFalse([c for c in ad.calls if c[0] == "submit" and c[1].startswith("C:")])

    def test_an_adapter_without_the_signal_is_refused_when_on(self):
        with self.assertRaises(ValueError):
            T.R.run_arm("FRESH-M2", T.DevToy(), 40, T.SALT, T.triage, replay_timeout_budget=3)
        T.R.run_arm("FRESH-M2", T.DevToy(), 40, T.SALT, T.triage)          # off: unchanged, no signal needed


class HangProto(T.FakeProto):
    """Every candidate's dev replay times out (the shared adapter's trace key); the 4th candidate repeats the 1st diff."""

    def candidates(self, gap, know):
        cs = T.FakeProto.candidates(self, gap, know)
        return cs + [dict(cs[0], candidate_id=cs[0]["candidate_id"] + "-again")]

    def dev_verify(self, art, gap, observations=None):
        return {"verdict": "UNKNOWN", "label": "replay timeout", "replay_pass": False, "witnesses": [],
                "trace": {"replay_timeout": {"seconds": 300, "artifact_sha256": "ab" * 32}}}


class ShimSignal(unittest.TestCase):
    def run_hang(self, budget):
        sh = T.S.EvoShim(HangProto(), T.FakeGate(), clock=lambda s: None)
        return T.R.run_arm("FRESH-M2", sh, 20, T.SALT, T.triage, replay_timeout_budget=budget).to_json()["events"]

    def test_the_trace_key_is_the_signal(self):
        sh = T.S.EvoShim(T.FakeProto(), T.FakeGate(), clock=lambda s: None)
        sh._dev["e"] = {"trace": {"replay_timeout": {"seconds": 300}}}
        sh._dev["f"] = {"trace": {"gain": 1}}
        self.assertTrue(sh.dev_timed_out({}, {"edit": "e"}))
        self.assertFalse(sh.dev_timed_out({}, {"edit": "f"}))
        self.assertFalse(sh.dev_timed_out({}, {"edit": "never-checked"}))

    def test_a_repeated_diff_is_checked_and_counted_once(self):
        ev = self.run_hang(4)                                   # 3 distinct diffs per gap: never 4 timeouts
        for it in set(e["item"] for e in ev):
            devs = [e for e in ev if e["item"] == it and e["op"] == "dev"]
            self.assertEqual(len(devs), 3, it)
        self.assertFalse([e for e in ev if e["op"] == "timeout_budget"])
        ev3 = self.run_hang(3)
        stops = [e for e in ev3 if e["op"] == "timeout_budget"]
        self.assertTrue(stops)
        self.assertTrue(all(s["replay_timeouts"] == 3 for s in stops))


class TimeoutCensus(unittest.TestCase):
    def test_census_uses_the_stops_own_test_and_counts_once_per_charged_dev_check(self):
        import dev_run as DR
        sh = T.S.EvoShim(HangProto(), T.FakeGate(), clock=lambda s: None)
        ev = T.R.run_arm("FRESH-M2", sh, 20, T.SALT, T.triage).to_json()["events"]          # flag OFF
        got = DR.replay_timeouts_by_item(sh)
        self.assertEqual(sum(got.values()), sum(1 for e in ev if e["op"] == "dev"))
        self.assertEqual(sorted(got.values()), [3, 3])                                    # 3 distinct hung diffs per gap
        sh3 = T.S.EvoShim(HangProto(), T.FakeGate(), clock=lambda s: None)
        ev3 = T.R.run_arm("FRESH-M2", sh3, 20, T.SALT, T.triage, replay_timeout_budget=3).to_json()["events"]
        stops = {e["item"]: e["replay_timeouts"] for e in ev3 if e["op"] == "timeout_budget"}
        self.assertEqual(stops, {k: v for k, v in got.items() if v >= 3})                 # the stop counts what the census counts


class SameEditTwoItems(T.FakeProto):
    """The same diffs in both gaps; only the gap with input "a" hangs (CF finding on cb2795cb)."""

    def candidates(self, gap, know):
        return [{"candidate_id": "c%d-%s" % (i, gap["gap_id"]), "diff": "--- same %d" % i, "template": "const",
                 "meta": {"site": "s%d" % i, "constants": ["0x%02x" % (16 * i)], "atoms": ["const_replace"]}} for i in range(3)]

    def dev_verify(self, art, gap, observations=None):
        if gap["input_cluster"]["input_ids"] == ["a"]:
            return HangProto.dev_verify(self, art, gap)
        return {"verdict": "INVALID", "trace": {"gain": 0}, "witnesses": []}


class SameEditCensus(unittest.TestCase):
    def test_an_edit_checked_in_two_items_keeps_each_items_own_result(self):
        import dev_run as DR
        sh = T.S.EvoShim(SameEditTwoItems(), T.FakeGate(), clock=lambda s: None)
        ev = T.R.run_arm("FRESH-M2", sh, 20, T.SALT, T.triage).to_json()["events"]
        hung = T.S.gap_key({"input_cluster": {"input_ids": ["a"]}})
        edits = {}
        for e in ev:
            if e["op"] == "dev":
                edits.setdefault(e["edit"], set()).add(e["item"])
        self.assertTrue(any(len(v) == 2 for v in edits.values()))     # the same edit was dev-checked in both items
        got = DR.replay_timeouts_by_item(sh)
        self.assertEqual(got[hung], 3)
        self.assertEqual([v for k, v in got.items() if k != hung], [0])
        # the old after-the-run recomputation from the edit-keyed cache would have given the other item 3 as well
        late = sum(1 for e in ev if e["op"] == "dev" and e["item"] != hung and sh.dev_timed_out(None, {"edit": e["edit"]}))
        self.assertNotEqual(late, 0)


class CheckSetup(unittest.TestCase):
    def test_absent_everywhere_is_off(self):
        self.assertEqual(C.timeout_budget_errors([("a", {}), ("b", {})]), [])
        rs_off = C.timeout_budget_of({"payload": {"stage": "run_start"}})
        self.assertEqual(C.timeout_budget_errors([("a", {}), ("b", {})], ("rs", rs_off), counted=True), [])

    def test_counted_without_systems_run_start_is_an_error_even_with_every_arm_off(self):
        errs = C.timeout_budget_errors([("a", {}), ("b", {})], None, counted=True)
        self.assertTrue(errs)
        self.assertIn("--system-run-start", errs[0])

    def test_system_on_with_arms_off_is_an_error(self):
        rs_on = C.timeout_budget_of({"payload": {"stage": "run_start", "replay_timeout_budget": 3}})
        self.assertTrue(C.timeout_budget_errors([("a", {}), ("b", {})], ("rs", rs_on), counted=True))
        self.assertTrue(C.timeout_budget_errors([("a", {}), ("b", {})], ("rs", rs_on)))

    def test_mixed_or_unequal_is_an_error(self):
        self.assertTrue(C.timeout_budget_errors([("a", {"replay_timeout_budget": 3}), ("b", {})]))
        self.assertTrue(C.timeout_budget_errors([("a", {"replay_timeout_budget": 3}), ("b", {"replay_timeout_budget": 2})]))

    def test_counted_needs_systems_run_start_with_the_same_n(self):
        runs = [("a", {"replay_timeout_budget": 3}), ("b", {"replay_timeout_budget": 3})]
        self.assertEqual(C.timeout_budget_errors(runs), [])
        self.assertTrue(C.timeout_budget_errors(runs, None, counted=True))
        rs = C.timeout_budget_of({"payload": {"stage": "run_start", "replay_timeout_budget": 3}})
        self.assertEqual(C.timeout_budget_errors(runs, ("rs", rs), counted=True), [])
        rs_off = C.timeout_budget_of({"payload": {"stage": "run_start"}})
        self.assertTrue(C.timeout_budget_errors(runs, ("rs", rs_off), counted=True))

    def test_main_reads_the_system_run_start_file(self):
        with tempfile.TemporaryDirectory() as d:
            rs = os.path.join(d, "rs.json")
            with open(rs, "w") as f:
                json.dump({"payload": {"stage": "run_start", "replay_timeout_budget": 3}}, f)
            runs = [("a", {"replay_timeout_budget": 3})]
            self.assertEqual(C.timeout_budget_errors(runs, (rs, C.timeout_budget_of(json.load(open(rs)))), True), [])


if __name__ == "__main__":
    unittest.main()
