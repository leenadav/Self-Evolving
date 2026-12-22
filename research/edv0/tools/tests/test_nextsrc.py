"""nextsrc: distances, K1, groups, D3 pin, the dev-scope refusal and one real sandboxed run, on synthetic data only."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nextsrc as N   # noqa: E402


def mk(t, f, o, p):
    return {"token": t, "family": f, "op": o, "payload_hex": p.hex()}


class Gate(unittest.TestCase):
    def test_self_test(self):
        N.self_test()

    def test_k1_one_copy_uses_the_whole_triple(self):
        ex = [(b"\x01" * 6, "L0")]
        r = N.gate([mk("a", "F", "o", b"\x01" * 6), mk("a", "F", "o", b"\x07" * 9)], ex, {"F": "L0"})
        self.assertEqual(r["per_family"]["F"]["new_groups"], 0)
        self.assertEqual(r["per_family"]["F"]["triples_lost_K1"], 1)

    def test_d3_pin_ties_and_group_rule(self):
        # a lone new group whose nearest reference row is another label: a miss
        r = N.gate([mk("a", "F", "o", b"\x40" * 30)], [(b"\x41" * 30, "OTHER")], {"F": "OWN"})
        self.assertEqual((r["d3_pooled_groups"], r["d3_pooled_hits"]), (1, 0))
        # new groups of the same family are labelled reference rows for each other; a far other-label row is never the nearest
        far = [(b"\xee" * 100, "OTHER")]
        rows = [mk("a", "F", "o%d" % i, bytes([0x50 + i]) * (20 + 4 * i)) for i in range(3)]
        r = N.gate(rows, far, {"F": "OWN"})
        self.assertEqual((r["d3_pooled_groups"], r["d3_pooled_hits"]), (3, 3))
        self.assertEqual(r["outcome"], "not independent by D3")
        # a tie between the own label and another label is a hit (stricter reading)
        r = N.gate([mk("a", "F", "o", b"\x40" * 10)], [(b"\x41" * 10, "OTHER"), (b"\x42" * 10, "OWN")], {"F": "OWN"})
        self.assertEqual(r["d3_pooled_hits"], 1)

    def test_unlabelled_kh_rows_never_hit(self):
        rows = [mk("a", "F", "o", b"\x20" * 12)]
        r = N.gate(rows, [(b"\xf0" * 40, "OTHER")], {"F": "OWN"}, kh=[b"\x20" * 12 + b"\x00\x00\x00"])
        self.assertEqual(r["per_family"]["F"].get("not_new_kh_generator", 0), 0)
        self.assertEqual(r["d3_pooled_hits"], 0)

    def test_pooled_stop_and_labels(self):
        ex = [(b"\xaa" * 100, "OTHER")]
        rows = [mk("t%d" % i, "F%d" % (i % 2), "o", bytes([i + 1]) * (10 + 3 * i)) for i in range(8)]
        r = N.gate(rows, ex, {"F0": "L0", "F1": "L1"})
        self.assertIn(r["outcome"], ("cannot decide", "likely underpowered", "bulk may proceed", "not independent by D3"))


class Spec(unittest.TestCase):
    def test_scope_refusal_and_dup_tokens(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "s.json")
            with open(p, "w") as fh:
                fh.write(json.dumps({"scope": "reserve", "impls": []}))
            with self.assertRaises(SystemExit):
                N.load_spec(p)
            with open(p, "w") as fh:
                fh.write(json.dumps({"scope": "dev", "impls": [{"token": "x", "ops": []}, {"token": "x", "ops": []}]}))
            with self.assertRaises(SystemExit):
                N.load_spec(p)

    def test_real_run_on_loopback(self):
        # one real operation against the sink (no namespace here: CI runners are not root); the sandbox command is checked separately
        with tempfile.TemporaryDirectory() as td:
            spec = {"scope": "dev", "python": sys.executable, "mask": [], "limit": 5,
                    "impls": [{"token": "t", "family": "F", "transport": "tcp", "port": None,
                               "ops": [{"op": "a", "code": "import socket\ns=socket.create_connection((HOST,PORT));s.send(b'hi')"}]}]}
            sp, out = os.path.join(td, "s.json"), os.path.join(td, "r.jsonl")
            with open(sp, "w") as fh:
                fh.write(json.dumps(spec))
            env = dict(os.environ, NEXTSRC_TEST_NO_NETNS="1")
            subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(N.__file__), "nextsrc.py"), "run", sp, "--out", out],
                           check=True, capture_output=True, timeout=60, env=env)
            with open(out) as fh:
                row = json.loads(fh.readline())
            self.assertEqual(row["payload_hex"], b"hi".hex())
            self.assertEqual(row["source"], N.SOURCE)

    def test_sandbox_command_uses_a_netns_and_masks(self):
        env = os.environ.pop("NEXTSRC_TEST_NO_NETNS", None)
        try:
            c = N.sandbox_cmd({"python": "py", "mask": ["/a b"]}, "r.py", "{}")
        finally:
            if env is not None:
                os.environ["NEXTSRC_TEST_NO_NETNS"] = env
        self.assertEqual(c[:3], ["unshare", "-n", "-m"])
        self.assertIn('"/a b"', c[5])


if __name__ == "__main__":
    unittest.main()
