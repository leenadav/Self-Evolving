"""--dev-projection engine (dev-only opt-in): dev_verify reads the engine's final observation instead of the serve record."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adapter.protocol import adapter as A   # noqa: E402
from adapter.protocol import observe as OB   # noqa: E402
from run import edv0 as E   # noqa: E402
import test_candidate_hook as TH   # noqa: E402
import test_edv0_run as TR   # noqa: E402


def result(status, app, client_protocol, engine_status=None):
    """A replay result shaped like the Go backend's: packets[].events[].observation and the serve records."""
    return {"packets": [{"events": [{"kind": "datagram", "observation": {"status": status, "application_protocol": app}}]}],
            "records": [{"engine_status": engine_status or status, "client_protocol": client_protocol, "server_protocol": None}]}


class ProjectEngine(unittest.TestCase):
    def test_label_without_catalog_entry_kept(self):
        r = result("identified", "tok-1", None)
        self.assertEqual(OB.project(r), "!identified")
        self.assertEqual(OB.project_engine(r), "identified tok-1")

    def test_agrees_with_serve_when_the_catalog_has_the_label(self):
        r = result("identified", "fam", "fam")
        self.assertEqual(OB.project_engine(r), OB.project(r))

    def test_not_identified_and_no_protocol(self):
        self.assertEqual(OB.project_engine(result("unknown", None, None)), "!unknown")
        self.assertEqual(OB.project_engine(result("identified", None, None)), "!identified")

    def test_last_event_and_final_win(self):
        r = result("unknown", None, None)
        r["packets"].append({"events": [{"observation": {"status": "identified", "application_protocol": "b"}}]})
        self.assertEqual(OB.project_engine(r), "identified b")
        r["observation"] = {"status": "identified", "application_protocol": "d"}
        self.assertEqual(OB.project_engine(r), "identified d")   # the gate's fallback: top-level observation before events
        r["final"] = {"status": "identified", "application_protocol": "c"}
        self.assertEqual(OB.project_engine(r), "identified c")

    def test_errors_as_serve(self):
        for r in ({"error": "x"}, {"unsupported": "Go backend: nope"}, None):
            self.assertEqual(OB.project_engine(r), OB.project(r))
        self.assertEqual(OB.project_engine({"packets": [], "records": []}), "!no_observation")


class Projections(unittest.TestCase):
    """projections(mode=...) caches each mode in its own file and passes mode to project_bytes only when it is not serve."""

    def setUp(self):
        self.work = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.work, "obs"))
        self.art = os.path.join(self.work, "art")
        with open(self.art, "wb") as f:
            f.write(b"x")
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        ad.workdir, ad.meta = self.work, [{"input_id": "i1"}]
        ad._input_bytes = lambda i: b""
        ad._timed = lambda name, fn, *a, **kw: fn(*a, **kw)
        self.ad, self.calls = ad, []
        self.orig = OB.project_bytes
        OB.project_bytes = lambda art, items, **kw: (self.calls.append(kw), {"i1": kw.get("mode", "serve")})[1]

    def tearDown(self):
        OB.project_bytes = self.orig
        shutil.rmtree(self.work, ignore_errors=True)

    def test_modes_cache_separately(self):
        self.assertEqual(self.ad.projections(self.art), {"i1": "serve"})
        self.assertEqual(self.ad.projections(self.art, mode="engine"), {"i1": "engine"})
        self.assertNotIn("mode", self.calls[0])
        self.assertEqual(self.calls[1]["mode"], "engine")
        names = sorted(os.listdir(os.path.join(self.work, "obs")))
        self.assertEqual(len(names), 2)
        self.assertTrue(any(n.endswith(".engine.json") for n in names))
        with open(os.path.join(self.work, "obs", [n for n in names if not n.endswith(".engine.json")][0])) as f:
            self.assertEqual(json.load(f), {"i1": "serve"})


class InTheLoop(unittest.TestCase):
    setUp = TR.EDv0Toy.setUp
    _run = TH.CandidateHook._run

    def test_flag_off_is_identical_to_no_argument(self):
        _, plain = self._run()
        _, off = self._run(dev_projection="serve")
        self.assertEqual(plain, off)
        rs = [p for p in off if p.get("stage") == "run_start"][0]
        self.assertNotIn("dev_projection", rs)

    def test_on_sets_the_adapter_and_records_it(self):
        _, on = self._run(dev_projection="engine")
        self.assertEqual([p for p in on if p.get("stage") == "run_start"][0]["dev_projection"], "engine")
        self.setUp()
        E.Run(self.ad, self.gate, self.log, cand_cap=40, dev_projection="engine")
        self.assertEqual(self.ad.dev_projection, "engine")
        self.setUp()
        E.Run(self.ad, self.gate, self.log, cand_cap=40)
        self.assertNotIn("dev_projection", self.ad.__dict__)

    def test_bad_value_and_counted_gate_refused(self):
        with self.assertRaises(ValueError):
            E.Run(self.ad, self.gate, self.log, cand_cap=40, dev_projection="client")

        class Isolated(object):
            timeout_s = 60
        with self.assertRaises(ValueError):
            E.Run(self.ad, Isolated(), self.log, cand_cap=40, dev_projection="engine")


if __name__ == "__main__":
    unittest.main()
