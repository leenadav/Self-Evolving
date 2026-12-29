"""UNI-WAF adapter: checker transport with WAF-8's sure controls, segmentation, budget through the core Checker. python3 -B tests/test_waf_adapter.py
A fake checker (a few lines of Python started as a process) stands in for checker.py: it reports each control's targets and 'cmd' for values with
';' in them. A second fake breaks one control: the adapter must stop (ControlsFailed), never retry."""
import base64
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
from adapter.waf.adapter import WafAdapter, CONTROLS, ControlsFailed, records, value_text, read_item

FAKE = r'''
import json, sys
C = %s
for ln in sys.stdin:
    r = json.loads(ln); v = r["value"]
    hits = C[v] if r["id"].startswith("control") else (["cmd"] if ";" in v else [])
    if %s and v == "price": hits = ["sql"]
    print(json.dumps(dict(id=r["id"], hits=hits, how="", errors=[])))
'''


def fake(broken=False):
    f = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False); f.write(FAKE % (json.dumps(CONTROLS), broken)); f.close(); return [sys.executable, "-I", f.name]


b64 = lambda s: base64.b64encode(s.encode()).decode()


class WafAdapterTests(unittest.TestCase):
    def test_answers_and_counting(self):
        a = WafAdapter(fake()); c = a.checker(budget=3)
        self.assertEqual(c.many([b64("a; id"), b64("hello")]), [True, False])
        self.assertEqual(c.many([b64("a; id")]), [True]); self.assertEqual(c.used, 2)       # repeats are free
        with self.assertRaises(RuntimeError):
            c.many([b64("x"), b64("y")])                                                       # over budget
        self.assertEqual(len(c.ledger.rows[0][3]), 16)

    def test_failed_control_stops(self):
        c = WafAdapter(fake(broken=True)).checker()
        with self.assertRaises(ControlsFailed):
            c.many([b64("hello")])

    def test_segmentation(self):
        with tempfile.NamedTemporaryFile("wb", delete=False) as f:
            f.write(b'{"id": "a", "value": "x"}\n\n{"id": "b", "value": "y"}\n')
        self.assertEqual([r["id"] for r in records(read_item(f.name))], ["a", "b"])
        self.assertEqual(value_text(b64("caf\u00e9")), "caf\u00e9")

    def test_no_copy_maker_no_menu(self):
        a = WafAdapter(fake())
        self.assertIsNone(a.mutate); self.assertIsNone(a.menu); self.assertIsNone(a.ablated().menu)


class HarnessTests(unittest.TestCase):
    def test_harness_asks_the_checker_only_through_the_adapter(self):
        """CF tier 2: the harness must not start checker.py itself (the old ask() is deleted); CHK appears only in the adapter's argv."""
        with open(os.path.join(ROOT, "unified", "replay", "waf10_replay.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("def ask(", src)
        uses = [ln for ln in src.splitlines() if "CHK" in ln and not ln.lstrip().startswith("#")]
        self.assertTrue(all("WafAdapter([sys.executable, \"-I\", CHK])" in ln or "= sys.argv[1:7]" in ln for ln in uses), uses)


if __name__ == "__main__":
    unittest.main()
