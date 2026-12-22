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
        self.assertIn(r["outcome"], ("cannot decide", "likely underpowered", "D1-D3 pass (G5 partial)", "not independent by D3"))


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

    def _spec(self):
        return {"scope": "dev", "python": sys.executable, "mask": ["/nonexistent-mask"], "limit": 5,
                "impls": [{"token": "t", "family": "F", "transport": "tcp", "port": None,
                           "ops": [{"op": "a", "code": "import socket\ns=socket.create_connection((HOST,PORT));s.send(b'hi')"}]}]}

    @staticmethod
    def _plain(spec, runner, arg):                      # test-only wrapper: no namespace (CI runners are not root)
        return [spec["python"], runner, arg]

    def test_real_flow_on_loopback(self):
        rows = N.run_flows(self._spec(), "x" * 64, 5, self._plain, isolated=False)
        self.assertEqual(rows[0]["payload_hex"], b"hi".hex())
        self.assertEqual(rows[0]["source"], N.SOURCE)

    def test_runner_refuses_when_not_isolated(self):
        with open("/proc/net/dev") as fh:
            ifs = [l.split(":")[0].strip() for l in fh.read().splitlines()[2:] if ":" in l]
        rows = N.run_flows(self._spec(), "x" * 64, 5, self._plain, isolated=True)
        if [i for i in ifs if i != "lo"]:
            self.assertEqual(rows[0]["err"], "not_isolated")
            self.assertEqual(rows[0]["payload_hex"], "")
        else:
            self.assertEqual(rows[0]["payload_hex"], b"hi".hex())

    def test_run_refuses_an_empty_mask(self):
        with tempfile.TemporaryDirectory() as td:
            sp = os.path.join(td, "s.json")
            spec = self._spec()
            spec["mask"] = []
            with open(sp, "w") as fh:
                fh.write(json.dumps(spec))
            ns = type("A", (), {"spec": sp, "out": os.path.join(td, "r"), "limit": None})
            with self.assertRaises(SystemExit):
                N.cmd_run(ns)
            self.assertFalse(os.path.exists(os.path.join(td, "r")))

    def test_mask_sha_and_g5_note(self):
        self.assertEqual(N.mask_sha({"mask": ["b", "a"]}), N.mask_sha({"mask": ["a", "b"]}))
        r = N.gate([mk("a", "F", "o", b"\x40" * 30)], [(b"\x41" * 30, "OTHER")], {"F": "OWN"})
        self.assertTrue(r["g5"].startswith("G5 partial"))
        self.assertEqual(r["cross_family_close_pairs"], 0)

    def test_sandbox_command_uses_a_netns_and_masks(self):
        c = N.sandbox_cmd({"python": "py", "mask": ["/a b"]}, "r.py", "{}")
        self.assertEqual(c[:3], ["unshare", "-n", "-m"])
        self.assertIn('"/a b"', c[5])


if __name__ == "__main__":
    unittest.main()
