#!/usr/bin/env python3
"""SEL-B tests on the SYNTHETIC traffic of fable_dev/tests/test_protocol.py (invented layouts, no real traffic)."""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FABLE = os.environ.get("FABLE_DIR") or os.path.join(HERE, "..", "..", "fable_dev")
sys.path.insert(0, FABLE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(FABLE, "tests"))

import harness  # noqa: E402
import nested  # noqa: E402
import selb  # noqa: E402
import selb_data  # noqa: E402
import selb_run  # noqa: E402
import test_protocol as tp  # noqa: E402
from fdata import tok  # noqa: E402

FAMS = tp.FAMS                     # fam0..fam5
SYN_FINAL = (tok("fam4"), tok("fam5"))
SYN_DESIGN = tuple(tok(f) for f in FAMS[:4])


def write_traffic(d):
    p = os.path.join(d, "traffic.jsonl")
    with open(p, "w") as fh:
        for r in tp.synth_rows():
            fh.write(json.dumps(r) + "\n")
    return p


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.path = write_traffic(cls.tmp)
        selb_data.FINAL, selb_data.DESIGN, selb_data.EXPECT_REFUSED = SYN_FINAL, SYN_DESIGN, None
        selb_data.MODE["final"] = None

    def ns(self, **kw):
        a = argparse.Namespace(traffic=self.path, out=os.path.join(self.tmp, kw.pop("sub", "o")), eps=[0.02, 0.05], J=10,
                               delta=0.05, procs=2, seq="tau", no_sha_check=True, control=False, final_pass=None, rule=None)
        for k, v in kw.items():
            setattr(a, k, v)
        return a

    def test_cp_upper(self):
        self.assertAlmostEqual(selb.cp_upper(0, 100, 0.05), 1 - 0.05 ** (1 / 100), places=6)
        self.assertEqual(selb.cp_upper(5, 5, 0.05), 1.0)
        self.assertLess(selb.cp_upper(1, 300, 0.05), 0.016)

    def test_refusal(self):
        selb_run.install(SYN_DESIGN)
        B = harness.Bench(self.path, check_sha=False)
        self.assertFalse({tok(l) for l in B.data.labels} & set(SYN_FINAL))
        self.assertGreater(B.data.refused, 0)

    def test_inner_split_groups_whole(self):
        selb_run.install(SYN_DESIGN)
        B = harness.Bench(self.path, check_sha=False)
        fo = B.targets[0]
        task, test = B.task(fo, 0)
        masks = selb.inner_split(B, fo, 0, task, 10)
        allm = 0
        for m in masks:
            self.assertFalse(allm & m)
            allm |= m
            self.assertTrue(m & task.pos)                    # every sub-fold holds a training positive group
        self.assertEqual(allm, task.train)
        for i in range(B.n):                                 # a group never spans two sub-folds
            if (task.train >> i) & 1:
                u = B.unit[i]
                js = {j for j, m in enumerate(masks) if m & B.unit_mask[u] & task.train}
                self.assertEqual(len(js), 1)

    def test_fable_picks_equals_nested_run(self):
        """fable_picks (used in the final pass on one pooled table) reproduces nested.run's picks on its per-fo tables."""
        selb_run.install(SYN_DESIGN)
        res = nested.run(self.path, engines=selb_run.ENGINES, late=selb_run.LATE, procs=1, inner_only=True, check_sha=False,
                         log=lambda *x: None)
        B = harness.Bench(self.path, check_sha=False)
        nested._W["B"], nested._W["E"] = B, {}
        cfgs_all = nested.grid(selb_run.ENGINES + selb_run.LATE)
        for i, l in enumerate(B.targets):
            _, table = nested._inner_fo((i, tuple(cfgs_all)))
            base, picks = selb_run.fable_picks(table, lambda cfgs: nested._inner_fo((i, tuple(cfgs)))[1])
            for p in selb_run.POINTS:
                self.assertEqual(list(picks[p]), res["picks"][p][tok(l)], (p, tok(l)))

    def test_design_control_permutes(self):
        selb_data.MODE["final"] = None
        selb_run.design(self.ns(sub="dc", control=True))
        selb_run.design(self.ns(sub="dr"))
        c = json.load(open(os.path.join(self.tmp, "dc", "design_control.json")))
        r = json.load(open(os.path.join(self.tmp, "dr", "design.json")))
        self.assertEqual(c["permute_seed"], nested.PERMUTE_SEED)
        self.assertNotEqual(c["fable_b0"]["outer"], r["fable_b0"]["outer"])

    def test_final_refuses_without_rule(self):
        rule = os.path.join(self.tmp, "RULE.md")
        open(rule, "w").write("rule")
        with self.assertRaises(SystemExit):
            selb_run.final(self.ns(sub="f0", final_pass="0" * 64, rule=rule))

    def test_design_then_final(self):
        selb_data.MODE["final"] = None
        selb_run.design(self.ns(sub="d"))
        o = json.load(open(os.path.join(self.tmp, "d", "design.json")))
        self.assertEqual(sorted(o["families"]), sorted(SYN_DESIGN))
        self.assertNotIn(SYN_FINAL[0], json.dumps(o))
        rule = os.path.join(self.tmp, "RULE.md")
        open(rule, "w").write("rule")
        sha = hashlib.sha256(b"rule").hexdigest()
        selb_run.final(self.ns(sub="f", final_pass=sha, rule=rule))
        f = json.load(open(os.path.join(self.tmp, "f", "final.json")))
        self.assertEqual(sorted(f["families"]), sorted(SYN_FINAL))
        self.assertEqual(f["final_log"][0]["rule_sha"], sha)
        self.assertEqual(f["design_input_sha256"], o["input_sha256"])
        c = json.load(open(os.path.join(self.tmp, "f", "final_control.json")))
        self.assertEqual(c["permute_seed"], nested.PERMUTE_SEED)
        selb_data.MODE["final"] = None


if __name__ == "__main__":
    unittest.main()
