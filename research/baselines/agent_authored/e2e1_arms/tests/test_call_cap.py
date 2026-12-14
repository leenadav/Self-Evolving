"""The arms honour SYSTEM's --replay-call-cap (plan step12/ARMS_CALL_CAP_PLAN.md, CF-accepted with conditions): dev_run sets the
shared adapter's replay_call_cap exactly as SYSTEM's Run does, so the adapter's dev_verify runs BOTH projections (anchor and
candidate) under the cap. Off leaves the adapter untouched. The validation rule is checked against SYSTEM's Run code itself."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import dev_run as D   # noqa: E402

EDV0 = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "evo", "edv0"))
PA = RUN = None
_SAVED = {}
_TOPS = ("adapter", "run", "core", "dev_gaps")


def _mine(name):
    return name.split(".")[0] in _TOPS


def setUpModule():
    """Import SYSTEM's adapter and Run from the real edv0 tree, and undo it afterwards, so other test modules that load
    their own edv0 tree (test_arms' fake trees) never see these modules."""
    global PA, RUN
    _SAVED["path"] = list(sys.path)
    _SAVED["mods"] = {k: v for k, v in sys.modules.items() if _mine(k)}
    for k in list(_SAVED["mods"]):
        del sys.modules[k]
    sys.path.insert(0, EDV0)
    from adapter.protocol import adapter as pa
    from run import edv0 as run_mod
    PA, RUN = pa, run_mod


def tearDownModule():
    for k in [k for k in sys.modules if _mine(k)]:
        del sys.modules[k]
    sys.modules.update(_SAVED["mods"])
    sys.path[:] = _SAVED["path"]

VALUES = [None, 1, 30, 300, 0, -1, True, False, "30", 1.5]


class _Gate(object):
    timeout_s = None


class _Ad(object):
    m1_vocab = "exact"
    m1_arm = "R-label"


def system_refuses(v):
    """True iff SYSTEM's own Run.__init__ refuses replay_call_cap=v (its ValueError names replay_call_cap)."""
    with tempfile.TemporaryDirectory() as d:
        try:
            RUN.Run(_Ad(), _Gate(), os.path.join(d, "log.jsonl"), cand_cap=1, replay_call_cap=v)
        except ValueError as e:
            if "replay_call_cap" in str(e):
                return True
        except Exception:
            pass   # anything else fails after the cap check: the cap itself was accepted
    return False


class Validation(unittest.TestCase):
    def test_same_verdict_as_systems_run_on_every_value(self):
        for v in VALUES:
            self.assertEqual(bool(D.call_cap_errors(v)), system_refuses(v), v)

    def test_systems_run_refuses_the_bad_values(self):   # the comparison above is not vacuous
        self.assertEqual([v for v in VALUES if system_refuses(v)], [0, -1, True, False, "30", 1.5])


class Apply(unittest.TestCase):
    def test_off_leaves_the_adapter_untouched(self):
        ad = _Ad()
        D.apply_call_cap(ad, None)
        self.assertNotIn("replay_call_cap", vars(ad))

    def test_on_sets_the_same_attribute_as_systems_run(self):
        ad = _Ad()
        D.apply_call_cap(ad, 30)
        self.assertEqual(ad.replay_call_cap, 30)
        with tempfile.TemporaryDirectory() as d:
            sad = _Ad()
            try:
                RUN.Run(sad, _Gate(), os.path.join(d, "log.jsonl"), cand_cap=1, replay_call_cap=30)
            except Exception:
                pass
            if "replay_call_cap" in vars(sad):        # SYSTEM's Run got far enough to set it: same attribute, same value
                self.assertEqual(vars(sad)["replay_call_cap"], vars(ad)["replay_call_cap"])
        with open(RUN.__file__) as f:
            self.assertIn("self.ad.replay_call_cap = self.replay_call_cap", f.read())


class BlockingReplay(object):
    """Enough of a ProtocolAdapter for its real dev_verify: the candidate's replay really blocks (sleep) and is cut by the
    call cap; every projections() call records the call_cap it got."""
    local_go_test = "off"
    parent_relative_cap = False    # the adapter's defaults for #471's opt-ins (off)
    chunk_walls = False

    def __init__(self, d, cap):
        self.anchor, self.art = os.path.join(d, "anchor"), os.path.join(d, "art")
        for p in (self.anchor, self.art):
            with open(p, "wb") as f:
                f.write(os.path.basename(p).encode())
        self.built, self.meta, self.calls = {}, {"i1": {}}, []
        D.apply_call_cap(self, cap)

    def current_build(self):
        return self.anchor

    def projections(self, artifact, call_cap=None, **kw):
        self.calls.append((os.path.basename(artifact), call_cap))
        if artifact == self.art:
            subprocess.run(["sleep", "5"], timeout=call_cap or 30)
        return {"i1": "x"}


class BothProjectionsUnderTheCap(unittest.TestCase):
    def test_anchor_and_candidate_get_the_cap_and_the_blocked_replay_stops_at_it(self):
        with tempfile.TemporaryDirectory() as d:
            ad = BlockingReplay(d, 1)
            r = PA.ProtocolAdapter.dev_verify(ad, ad.art, {"gap_id": "g"})
            self.assertEqual(ad.calls, [("anchor", 1), ("art", 1)])
            self.assertEqual(r["label"], "replay timeout")
            self.assertEqual(r["trace"]["replay_timeout"]["seconds"], 1)


class CliRefusals(unittest.TestCase):
    ARGV = ["--arm", "FRESH-M2", "--edv0", "x", "--traffic", "t", "--work", "w", "--cap", "1", "--salt", "s", "--seed", "0",
            "--cand-cap", "1", "--m2-max-candidates", "1", "--out", "o"]

    def test_refused_with_the_isolated_gate(self):
        with self.assertRaises(SystemExit) as cm:
            D.main(self.ARGV + ["--gate", "isolated", "--replay-call-cap", "30"])
        self.assertIn("--replay-call-cap is for --gate stub", str(cm.exception))

    def test_bad_values_are_refused_before_anything_runs(self):
        for v in ("0", "-1"):
            with self.assertRaises(SystemExit) as cm:
                D.main(self.ARGV + ["--gate", "stub", "--repo", "r", "--holdout", "h", "--replay-call-cap", v])
            self.assertIn("replay_call_cap must be a positive int", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
