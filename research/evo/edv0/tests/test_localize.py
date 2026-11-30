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
