import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import localize as LZ   # noqa: E402

WIRE = '''package framed

func init() {
\tfor k, v := range map[string]fn{"rip": ripDatagram, "lifx-lan": lifxDatagram} {
\t\tdatagramValidators[k] = v
\t}
}

func ripDatagram(data []byte) bool {
\treturn len(data) > 4
}

func lifxDatagram(data []byte) bool {
\tif len(data) < 37 {
\t\treturn false
\t}
\treturn true
}
'''
SESS = '''package framed

func NewTACACS(max int) *Parser {
\tif h[0] != 0xc0 {
\t\treturn nil
\t}
\treturn &Result{ProtocolName: "tacacs-plus"}
}

func other() {}
'''
FILES = {"go/internal/framed/wire.go": WIRE, "go/internal/framed/sessions.go": SESS, "go/internal/engine/hpack.go": "package engine\n"}


def ob(asserted, actual, detail=None):
    a = {"outcome": "identified", "family": asserted} if asserted else {"outcome": "unknown"}
    act = {"outcome": actual}
    if detail:
        act["detail"] = detail
    return {"assertion": a, "actual": act}


class Localize(unittest.TestCase):
    def test_registered_validator_and_enclosing_function(self):
        s = LZ.family_sites(FILES, "lifx-lan")
        self.assertIn(("go/internal/framed/wire.go", "lifxDatagram", 13, 18), [(x["path"], x["function"], x["start_line"], x["end_line"]) for x in s])
        t = LZ.family_sites(FILES, "tacacs-plus")
        self.assertEqual([(x["function"], x["start_line"], x["end_line"]) for x in t], [("NewTACACS", 3, 8)])

    def test_orders_never_drops(self):
        m1 = [{"path": "go/internal/engine/hpack.go", "start_line": 1, "end_line": 1}, {"path": "go/internal/framed/sessions.go", "start_line": 3, "end_line": 8}]
        fs = LZ.family_sites(FILES, "tacacs-plus")
        out = LZ.order_sites(m1, fs)
        self.assertEqual([x["path"] for x in out], ["go/internal/framed/sessions.go", "go/internal/engine/hpack.go"])
        self.assertEqual(LZ.order_sites(m1, []), m1)

    def test_family_supplied_from_assertion_withheld_from_detector_answers(self):
        obs = [ob("tplink-smarthome", "unsupported", "datagram candidate tplink-smarthome")] * 2 + [ob("lifx-lan", "identified")]
        obs[-1]["actual"]["family"] = "lifx-lan"
        self.assertEqual(LZ.gap_family(obs, "supplied")[:2], ("tplink-smarthome", "supplied"))
        self.assertEqual(LZ.gap_family(obs, "withheld", ["lifx-lan", "tplink-smarthome"])[:2], ("tplink-smarthome", "acquired"))
        # withheld never reads the assertion: a malformed answer that names no family gives no family
        self.assertEqual(LZ.gap_family([ob("tacacs-plus", "malformed")], "withheld", ["tacacs-plus"])[0], None)

    def test_touches(self):
        d = "--- a/go/internal/framed/sessions.go\n+++ b/go/internal/framed/sessions.go\n"
        self.assertTrue(LZ.touches(d, ["go/internal/framed/sessions.go"]))
        self.assertFalse(LZ.touches(d, ["go/internal/framed/wire.go"]))

    def test_site_rank_prefers_registered_validator(self):
        fs = LZ.family_sites(FILES, "lifx-lan")
        self.assertEqual(fs[0]["function"], "lifxDatagram")
        d = "--- a/go/internal/framed/wire.go\n+++ b/go/internal/framed/wire.go\n@@ -11,7 +11,7 @@\n"
        self.assertEqual(LZ.site_rank(d, fs), 0)
        d2 = "--- a/go/internal/framed/wire.go\n+++ b/go/internal/framed/wire.go\n@@ -1,5 +1,5 @@\n"
        self.assertEqual(LZ.site_rank(d2, fs), 1)
        self.assertIsNone(LZ.site_rank("--- a/go/x.go\n+++ b/go/x.go\n@@ -1 +1 @@\n", fs))


class FakeAd(object):
    def __init__(self):
        self.calls = 0

    def library_files(self):
        return FILES

    def observations(self, gap):
        return [ob("tacacs-plus", "malformed"), ob("tacacs-plus", "malformed")]

    def tree_id(self):
        return "t"


class RunLocalize(unittest.TestCase):
    def mk(self, mode):
        import tempfile
        from run import edv0 as E
        from run import gate_client as G
        d = tempfile.mkdtemp()
        r = E.Run(FakeAd(), G.LocalGateStub(lambda req: (False, "x")), os.path.join(d, "l.jsonl"), cand_cap=10, localize=mode)
        r.cur = {"gap": "g"}
        return r

    def test_add_adds_family_functions_reorder_only_reorders(self):
        m1 = {"sites": [{"path": "go/internal/engine/hpack.go", "file": "engine/hpack.go", "start_line": 1, "end_line": 1},
                        {"path": "go/internal/framed/sessions.go", "file": "framed/sessions.go", "start_line": 1, "end_line": 9}]}
        add = self.mk("add").localize(m1, "g")["sites"]
        self.assertEqual(add[0]["function"], "NewTACACS")
        self.assertEqual(len(add), 3)
        reo = self.mk("reorder").localize(m1, "g")["sites"]
        self.assertEqual([s["path"] for s in reo], ["go/internal/framed/sessions.go", "go/internal/engine/hpack.go"])
        self.assertEqual(self.mk("off").localize(m1, "g")["sites"], m1["sites"])

    def test_loc_widen_widens_the_family_sites_that_rank(self):
        """PI ruling (a), 11 Dec: the family sites used for the order key are widened with the same rule, so a candidate in a
        widened span keeps the rank of the family site it comes from (as in the LOC census). Flag off: unchanged."""
        m1 = {"sites": [{"path": "go/internal/engine/hpack.go", "file": "engine/hpack.go", "start_line": 1, "end_line": 1}]}
        off = self.mk("add")
        off.localize(m1, "g")
        fs0 = off.cur["family_sites"]
        self.assertTrue(fs0)
        self.assertNotIn("widen_rule", fs0[0])
        for rule in ("W1", "W2-10", "W2-30", "W2-60", "W3"):
            r = self.mk("add")
            r.loc_widen = rule
            sites = r.localize(m1, "g")["sites"]
            fs = r.cur["family_sites"]
            self.assertEqual(fs, LZ.widen_sites([dict(x) for x in fs0], rule, FILES), rule)
            self.assertEqual(fs, sites[:len(fs)], rule)   # the family prefix of the widened localised list


class Universe(unittest.TestCase):
    def test_ablation_flags_are_logged(self):
        import tempfile
        from core import store as S
        from run import edv0 as E
        from run import gate_client as G
        d = tempfile.mkdtemp()
        p = os.path.join(d, "l.jsonl")
        r = E.Run(FakeAd(), G.LocalGateStub(lambda req: (False, "x")), p, cand_cap=10, localize="off", length_knowledge=False)
        start = list(S.read_records(p))[0]["payload"]
        self.assertEqual((start["localize"], start["length_knowledge"]), ("off", False))
        self.assertFalse(r.use_length_knowledge)
