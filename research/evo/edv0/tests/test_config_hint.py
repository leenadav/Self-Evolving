"""OBS-1 step B (dev-only opt-in): frozen config/hint parity cases replayed with their session options."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import corpus as CO, frames as FR   # noqa: E402
from dev_gaps import make_traffic as MT   # noqa: E402

DATA = FR.encode("tcp", [("C", b"\x0a\x00\x00\x00hello")])


def case(cid, kind="stream", hint=None, config=None):
    c = {"id": cid, "kind": kind, "hint": hint, "config": config or {},
         "expected": {"final": {"status": "identified", "application_protocol": "mysql"}} if kind == "stream"
         else {"observation": {"status": "identified", "application_protocol": "radius"}}}
    if kind == "stream":
        c["chunks"] = ["0a000000"]
    else:
        c["payload"] = "01020304"
    return c


def dev_id(prefix):
    """A case id the parity rule puts in the dev split."""
    i = 0
    while int(hashlib.sha256(("%s%d" % (prefix, i)).encode()).hexdigest()[-1], 16) % 2:
        i += 1
    return "%s%d" % (prefix, i)


class Frames(unittest.TestCase):
    def tearDown(self):
        FR.REPLAY_OPTIONS.clear()

    def test_empty_registry_is_byte_identical(self):
        self.assertEqual(FR.to_session_case("x", DATA)["options"], {})

    def test_registered_input_gets_its_options(self):
        FR.REPLAY_OPTIONS["x"] = {"tcp_hint": "mysql"}
        c = FR.to_session_case("x", DATA)
        self.assertEqual(c["options"], {"tcp_hint": "mysql"})
        self.assertEqual(FR.to_session_case("y", DATA)["options"], {})
        c["options"]["tcp_hint"] = "changed"
        self.assertEqual(FR.REPLAY_OPTIONS["x"], {"tcp_hint": "mysql"}, "the case gets a copy")


class Corpus(unittest.TestCase):
    def test_options_make_another_input(self):
        with tempfile.TemporaryDirectory() as wd:
            base = {"family": "label:mysql", "source": "s", "bytes": DATA, "transport": "tcp"}
            rows = CO.stage([dict(base), dict(base, options={"tcp_hint": "mysql"})], wd)
            self.assertEqual(len(rows), 2)
            plain = [r for r in rows if not r.get("replay_options")][0]
            hinted = [r for r in rows if r.get("replay_options")][0]
            self.assertEqual(plain["input_id"], hashlib.sha256(DATA).hexdigest()[:32], "no options: the id as before")
            self.assertNotEqual(hinted["input_id"], plain["input_id"])
            self.assertEqual(hinted["replay_options"], {"tcp_hint": "mysql"})
            self.assertIn("R, supplied", hinted["knowledge"])
            self.assertNotIn("knowledge", plain)


class MakeTraffic(unittest.TestCase):
    def test_options_mapping(self):
        self.assertEqual(MT.replay_options(case("a", hint="mysql")), {"tcp_hint": "mysql"})
        self.assertEqual(MT.replay_options(case("a", kind="datagram", hint="radius")), {"udp_hint": "radius"})
        self.assertEqual(MT.replay_options(case("a", config={"fingerprints": True})), {"fingerprints": True})
        self.assertIsNone(MT.replay_options(case("a", config={"max_line": 16})), "not a session option")

    def test_dev_split_only(self):
        cases = [case("plain%d" % i) for i in range(4)] + [case("h%d" % i, hint="mysql") for i in range(40)] + \
            [case("m", config={"max_bytes": 64})]
        rows, n = MT.config_hint_rows(cases, "0" * 64, "e5c0f90")
        self.assertEqual(n["config_hint_cases"], 41)
        self.assertEqual(n["not_a_session_option"], 1)
        self.assertEqual(n["dev"] + n["holdout_not_written"], 40)
        self.assertEqual(len(rows), n["dev"])
        self.assertTrue(all(r["split"] == "dev" and r["replay_options"] == {"tcp_hint": "mysql"} for r in rows))
        self.assertTrue(all(int(hashlib.sha256(r["source"].rsplit(" id=", 1)[1].encode()).hexdigest()[-1], 16) % 2 == 0 for r in rows))


class HoldoutCheck(unittest.TestCase):
    def write(self, d, name, rows):
        p = os.path.join(d, name)
        with open(p, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        return p

    def row(self, cid, split="dev"):
        return {"input_id": "pc-" + cid, "split": split, "replay_options": {"tcp_hint": "mysql"}, "hex": "00",
                "source": "protocol-detector e5c0f90 migration/fixtures/cases.json (sha256 0) id=" + cid}

    def test_accepts_dev_rows_and_refuses_holdout(self):
        from run import dev_run as D
        good = dev_id("stream/x")
        with tempfile.TemporaryDirectory() as d:
            ch = self.write(d, "ch.jsonl", [self.row(good)])
            ho = self.write(d, "ho.jsonl", [self.row("other", "holdout")])
            rec = D.config_hint_check(ch, ho)
            self.assertEqual((rec["rows"], rec["holdout_overlap"], rec["holdout_checked"]), (1, 0, True))
            with self.assertRaises(SystemExit):   # the same frozen case in the holdout file
                D.config_hint_check(ch, self.write(d, "ho2.jsonl", [dict(self.row(good, "holdout"), input_id="pc-zz")]))
            bad = good + "1" if int(hashlib.sha256((good + "1").encode()).hexdigest()[-1], 16) % 2 else good + "2"
            with self.assertRaises(SystemExit):   # a row whose case the parity rule puts in the holdout split
                D.config_hint_check(self.write(d, "ch2.jsonl", [self.row(bad)]), ho)


class AdapterRefusesWithoutFlag(unittest.TestCase):
    def test_refused_without_the_flag(self):
        from adapter.protocol import adapter as A
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.jsonl")
            with open(p, "w") as f:
                f.write(json.dumps({"input_id": "pc-1", "transport": "tcp", "hex": "0a000000", "label": "mysql",
                                    "replay_options": {"tcp_hint": "mysql"}}) + "\n")
            with self.assertRaises(ValueError):
                A.ProtocolAdapter(d, os.path.join(d, "w"), [p])
            ad = A.ProtocolAdapter(d, os.path.join(d, "w2"), [p], replay_options=True)
            self.assertEqual(len(ad.option_inputs), 1)
            self.assertEqual(FR.REPLAY_OPTIONS[ad.option_inputs[0]], {"tcp_hint": "mysql"})
            FR.REPLAY_OPTIONS.clear()


class MetersBreakdown(unittest.TestCase):
    def test_config_hint_replays_reach_the_charge_record(self):
        from run import edv0 as E

        class Store(object):
            def __init__(self):
                self.recs = []

            def append(self, kind, prov, rec):
                self.recs.append(rec)
        r = E.Run.__new__(E.Run)
        r.store, r.checks, r.cur, r.cap, r._meters, r.meters = Store(), {}, {"gap": "G"}, 64, {}, True
        r.charge("m1_observation", meters={"builds": 0, "replays": 10, "observed_values": 10, "go_tests": 0, "gate_bits": 0,
                                           "config_hint_replays": 4})
        m = r.store.recs[-1]["meters"]
        self.assertEqual((m["replays"], m["config_hint_replays"]), (10, 4))
        self.assertEqual(r._meters["G"]["charged"]["replays"], 10, "the breakdown is not added to the totals twice")
        r.meters = False
        r.charge("m1_observation", meters={"replays": 10, "config_hint_replays": 4})
        self.assertNotIn("meters", r.store.recs[-1], "flag off: nothing new is written")


FAKE_DETECTOR = """#!%s
import json, sys
a = sys.argv
doc = json.load(open(a[a.index("--cases") + 1]))
res = {}
for c in doc["cases"]:
    hint = (c.get("options") or {}).get("tcp_hint")
    rec = {"engine_status": "identified", "client_protocol": hint} if hint else {"engine_status": "unknown"}
    res[c["id"]] = {"records": [rec]}
json.dump({"results": res}, open(a[a.index("--out") + 1], "w"))
""" % sys.executable


class M1ExecSeesOptions(unittest.TestCase):
    """M1 replays each input file in its own process (observe.py exec): the options must reach it through the sidecar."""

    def stage_two(self, wd):
        base = {"family": "label:mysql", "source": "s", "bytes": DATA, "transport": "tcp"}
        return CO.stage([dict(base), dict(base, options={"tcp_hint": "mysql"})], wd)

    def test_sidecar_only_for_option_inputs_and_never_listed(self):
        with tempfile.TemporaryDirectory() as wd:
            rows = self.stage_two(wd)
            ind = os.path.join(wd, "inputs")
            side = sorted(f for f in os.listdir(ind) if f.endswith(CO.OPTIONS_SUFFIX))
            hinted = [r for r in rows if r.get("replay_options")][0]
            self.assertEqual(side, [hinted["input_id"] + ".bin" + CO.OPTIONS_SUFFIX])
            with open(os.path.join(ind, "index.jsonl")) as f:
                listed = [json.loads(ln)["path"] for ln in f]
            self.assertEqual(sorted(listed), sorted(r["input_id"] + ".bin" for r in rows), "index lists only the .bin files")
            with tempfile.TemporaryDirectory() as wd2:   # same input count with no option input at all: no sidecar
                CO.stage([{"family": "label:mysql", "source": "s", "bytes": DATA, "transport": "tcp"}], wd2)
                self.assertFalse([f for f in os.listdir(os.path.join(wd2, "inputs")) if f.endswith(CO.OPTIONS_SUFFIX)])

    def test_exec_replays_with_the_options_like_the_in_process_replay(self):
        import subprocess
        from adapter.protocol import observe as OB
        with tempfile.TemporaryDirectory() as wd:
            rows = self.stage_two(wd)
            art = os.path.join(wd, "detector")
            with open(art, "w") as f:
                f.write(FAKE_DETECTOR)
            os.chmod(art, 0o755)
            with open(os.path.join(wd, "content.json"), "w") as f:
                f.write("{}")
            exe = os.path.join(os.path.dirname(HERE), "adapter", "protocol", "observe.py")
            got = {}
            for r in rows:
                p = subprocess.run([sys.executable, "-B", exe, "exec", art, os.path.join(wd, "inputs", r["input_id"] + ".bin")],
                                   capture_output=True, text=True, check=True)
                got[r["input_id"]] = p.stdout
            for r in rows:
                if r.get("replay_options"):
                    FR.REPLAY_OPTIONS[r["input_id"]] = r["replay_options"]
            try:
                inproc = OB.project_bytes(art, [(r["input_id"], DATA) for r in rows])
            finally:
                FR.REPLAY_OPTIONS.clear()
            self.assertEqual(got, inproc)
            self.assertEqual(sorted(got.values()), ["!unknown", "identified mysql"], "with the sidecar the hint is used; without, not")


if __name__ == "__main__":
    unittest.main()
