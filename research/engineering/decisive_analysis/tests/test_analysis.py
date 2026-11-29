"""Golden tests on synthetic releases with a known answer for every hypothesis of PREREG sections 4 and 8.4.

Every release here is synthetic: made-up trees, made-up scores and made-up records with the frozen hashes. Nothing
is read from a key, E0, sealed data or any scoring code."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import analyse as A  # noqa: E402

FROZEN = A.frozen_hashes()
ALL = ("A0", "A1", "A2", "A2-P", "A2-L")


def trees(abstain=20, relabel=20, mixed=0):
    t = {}
    for k, n in (("abstain", abstain), ("relabel", relabel), ("mixed", mixed)):
        for i in range(n):
            t["%s%02d" % (k[0], i)] = {"stratum": k}
    return t


def hit(recall=1, site=1, precision=1.0, D=0):
    return {"recall": recall, "site": site if recall else None, "precision": precision, "D": D}


class Release:
    """A synthetic key-holder release plus arm records, written to a temporary directory."""

    def __init__(self, tr, m1=None, m2=None, refs=None, omit=None, verdicts=None, ablation=None, arms=ALL,
                 baseline=None):
        self.d = tempfile.mkdtemp(prefix="dan-")
        self.tr, self.arms = tr, [a for a in arms if a not in (omit or {})]
        m1 = m1 or {}
        m2 = m2 or {}
        verdicts = verdicts or {}
        scores = {"schema": "decisive-scores/1", "set": "G-KO", "trees": tr, "m1": {}}
        pairs = []
        for a in self.arms:
            f1 = m1.get(a, lambda t: hit())
            f2 = m2.get(a, lambda t: (True, 8, 1))
            scores["m1"][a] = {}
            for t in sorted(tr):
                e = dict(f1(t))
                e["matched_gap_id"] = "g1" if e["recall"] else None
                scores["m1"][a][t] = e
                acc, size, subs = f2(t)
                if e["recall"] and subs is not None:
                    row = {"tree": t, "system": a, "gap": "g1", "ACCEPT": 1 if acc else 0,
                           "REJECT": subs - (1 if acc else 0)}
                    if not acc and subs >= A.MAX_QUERIES:
                        row["CAP"] = 1
                    pairs.append(row)
                self.write_run(t, a, size, verdicts.get((t, a), "finished"))
        if refs is not None:
            scores["m1_reference_arms"] = refs
        if baseline is not None:
            scores["abstention_baseline"] = baseline
        if ablation is not None:
            scores["ablation"] = ablation
        self.scores, self.ledger = self.dump("scores.json", scores), self.dump(
            "ledger.json", {"schema": "gate-ledger-counts/1", "pairs": pairs})
        cfg = {"arms": [{"name": a} for a in arms]}
        if omit:
            cfg["_omitted"] = [{"arm": k, "reason": v} for k, v in omit.items()]
        self.config = self.dump("config.json", cfg)
        self.runs = os.path.join(self.d, "runs")

    def dump(self, name, obj):
        p = os.path.join(self.d, name)
        with open(p, "w") as f:
            json.dump(obj, f)
        return p

    def write_run(self, t, a, size, verdict, m1_hash=None, mode="end_to_end"):
        d = os.path.join(self.d, "runs", t, a)
        os.makedirs(os.path.join(d, "out", "m1"), exist_ok=True)
        os.makedirs(os.path.join(d, "out", "m2", "spaces"), exist_ok=True)
        m1h, m2h = FROZEN[a]
        v2 = a.startswith("A2")
        run = {"system_id": a, "pipeline_sha256": m1_hash or m1h}
        js = {"summary.json": {"verdict": verdict, "valid": True, "system_id": a},
              "out/driver_check.json": {"arm": a, "m1": m1h, "m1_expected": m1h, "m2_expected": m2h, "problems": []},
              "out/m1/report.json": {"schema": "m1-report/2" if v2 else "m1-report/1", "run": run, "gaps": [{}]}}
        if size is not None:
            js["out/m2/spaces/g1.json"] = {"schema": "m2-space/2" if v2 else "m2-space/1",
                                           "run": {"system_id": a, "pipeline_sha256": m2h},
                                           "gap_ref": {"mode": mode, "gap_id": "g1"}, "space": {"size": size}}
        for rel, obj in js.items():
            with open(os.path.join(d, rel), "w") as f:
                json.dump(obj, f)

    def run(self, revision=8):
        # the tests fix the prereg revision; rev 9 behaviour is tested explicitly (class HA21Rev9)
        return A.analyse(self.scores, self.ledger, self.runs, self.config, revision)

    def close(self):
        shutil.rmtree(self.d, ignore_errors=True)


def read(p):
    with open(p) as f:
        return f.read()


def run(*a, revision=8, **k):
    r = Release(*a, **k)
    try:
        return r.run(revision)
    finally:
        r.close()


def alt(i_from_tree, a, b):
    """a on even-numbered trees, b on odd ones."""
    return lambda t: a if int(t[1:]) % 2 == 0 else b


class Statistics(unittest.TestCase):
    def test_quantile_type7(self):
        self.assertEqual(A.quantile([0.0, 1.0, 2.0, 3.0, 4.0], 0.25), 1.0)
        self.assertAlmostEqual(A.quantile([0.0, 10.0], 0.0125), 0.125)

    def test_constant_gives_degenerate_interval(self):
        b = A.bootstrap(["x", "y", "z"], lambda ts: 0.7, "c", 0.95)
        self.assertEqual((b["point"], b["lo"], b["hi"]), (0.7, 0.7, 0.7))
        self.assertEqual(b["resamples"], 10000)

    def test_seeded_and_order_free(self):
        stat = lambda ts: A.mean([float(t[1:]) for t in ts])  # noqa: E731
        b1 = A.bootstrap(["t%d" % i for i in range(30)], stat, "s", 0.975)
        b2 = A.bootstrap(["t%d" % i for i in reversed(range(30))], stat, "s", 0.975)
        self.assertEqual(b1, b2)
        self.assertLess(b1["lo"], 14.5)
        self.assertGreater(b1["hi"], 14.5)

    def test_median_even(self):
        self.assertEqual(A.median([3, 1, 2, 4]), 2.5)


class HM1a(unittest.TestCase):
    def test_supported(self):
        h = run(trees())["hypotheses"]["H-M1-a"]
        self.assertEqual(h["strata"]["abstain"]["verdict"], "supported")
        self.assertEqual(h["strata"]["relabel"]["verdict"], "supported")
        self.assertEqual(h["verdict"], "supported")
        self.assertTrue(h["pooled"]["decisive"])

    def test_falsified(self):
        h = run(trees(), m1={"A0": lambda t: hit(recall=0, precision=0.0)})["hypotheses"]["H-M1-a"]
        self.assertEqual(h["verdict"], "falsified")

    def test_inconclusive(self):
        # recall 0.5 over 40 trees: the 95 % interval straddles neither 0.6 (lower) nor 0.3 (upper)
        h = run(trees(), m1={"A0": alt(None, hit(), hit(recall=0, precision=0.0))})["hypotheses"]["H-M1-a"]
        self.assertEqual(h["verdict"], "inconclusive")
        self.assertLess(h["pooled"]["stats"]["recall"]["lo"], 0.6)
        self.assertGreaterEqual(h["pooled"]["stats"]["recall"]["hi"], 0.3)

    def test_low_site_blocks_support(self):
        h = run(trees(), m1={"A0": lambda t: hit(site=0)})["hypotheses"]["H-M1-a"]
        self.assertEqual(h["verdict"], "inconclusive")

    def test_supply(self):
        h = run(trees(relabel=10, mixed=3))["hypotheses"]["H-M1-a"]
        self.assertEqual(h["strata"]["relabel"]["verdict"], "INCONCLUSIVE (supply)")
        self.assertEqual(h["strata"]["abstain"]["verdict"], "supported")
        self.assertFalse(h["pooled"]["decisive"])
        self.assertEqual(h["verdict"], "descriptive only")
        self.assertEqual(h["pooled"]["stats"]["recall"]["n_trees"], 33)  # mixed counts in the pooled result


def refs(none, all_, tr):
    return {"llm": "off", "R-none": {t: {"recall": none(t)} for t in tr}, "R-all": {t: {"recall": all_(t)} for t in tr}}


class HM1ref(unittest.TestCase):
    def test_supported(self):
        tr = trees()
        h = run(tr, refs=refs(lambda t: 0, lambda t: 1, tr))["hypotheses"]["H-M1-ref"]
        self.assertEqual(h["relabel"]["verdict"], "supported")
        self.assertEqual(h["verdict"], "supported")
        self.assertEqual(h["abstain"]["verdict"], "prediction not met")

    def test_falsified(self):
        tr = trees()
        h = run(tr, refs=refs(lambda t: 1, lambda t: 1, tr))["hypotheses"]["H-M1-ref"]
        self.assertEqual(h["relabel"]["verdict"], "falsified")
        self.assertEqual(h["abstain"]["verdict"], "prediction met")

    def test_inconclusive(self):
        tr = trees()
        h = run(tr, refs=refs(lambda t: 0, alt(None, 1, 0), tr))["hypotheses"]["H-M1-ref"]
        self.assertEqual(h["relabel"]["verdict"], "inconclusive")

    def test_untested_supply(self):
        tr = trees(relabel=14)
        h = run(tr, refs=refs(lambda t: 0, lambda t: 1, tr))["hypotheses"]["H-M1-ref"]
        self.assertTrue(h["relabel"]["verdict"].startswith("untested (supply)"))
        self.assertEqual(h["verdict"], "untested (supply)")

    def test_llm_on_is_not_tested(self):
        tr = trees()
        r = refs(lambda t: 0, lambda t: 1, tr)
        r["llm"] = "on"
        self.assertEqual(run(tr, refs=r)["hypotheses"]["H-M1-ref"]["verdict"], "not tested")

    def test_baseline_reported_beside(self):
        tr = trees()
        h = run(tr, refs=refs(lambda t: 1, lambda t: 1, tr), baseline={t: {"recall": 1} for t in tr})
        self.assertEqual(h["hypotheses"]["H-M1-ref"]["abstain"]["abstention_baseline"]["point"], 1.0)


class HA21(unittest.TestCase):
    def test_supported(self):
        r = run(trees(), m1={"A0": lambda t: hit(D=2), "A2": lambda t: hit(D=0)})
        self.assertEqual(r["hypotheses"]["H-A2-1"]["verdict"], "supported")

    def test_falsified_by_recall(self):
        r = run(trees(), m1={"A2": lambda t: hit(recall=0, precision=0.0)})
        self.assertEqual(r["hypotheses"]["H-A2-1"]["verdict"], "falsified")

    def test_falsified_by_D(self):
        r = run(trees(), m1={"A0": lambda t: hit(D=0), "A2": lambda t: hit(D=1)})
        self.assertEqual(r["hypotheses"]["H-A2-1"]["verdict"], "falsified")

    def test_inconclusive(self):
        r = run(trees(), m1={"A0": lambda t: hit(D=1), "A2": alt(None, hit(D=0), hit(D=2))})
        self.assertEqual(r["hypotheses"]["H-A2-1"]["verdict"], "inconclusive")

    def test_D_zero_everywhere_reads_falsified_literally(self):
        # Rule as written: lower bound of mean(D_A2 - D_A0) >= 0 falsifies; with D = 0 everywhere it is exactly 0.
        # The power note expects "inconclusive" for D near 0. Flagged to the contract falsifier; not resolved here.
        r = run(trees())
        self.assertEqual(r["hypotheses"]["H-A2-1"]["verdict"], "falsified")

    def test_level_is_bonferroni(self):
        r = run(trees(), m1={"A0": lambda t: hit(D=2), "A2": lambda t: hit(D=0)})
        self.assertEqual(r["hypotheses"]["H-A2-1"]["recall_diff"]["level"], 0.975)


class HA21Rev9(unittest.TestCase):
    """[R9] (#210): the D-falsification clause applies only when mean D(A0) > 0."""

    def test_floor_is_not_testable_and_inconclusive(self):
        h = run(trees(), revision=9)["hypotheses"]["H-A2-1"]
        self.assertTrue(h["D_A0_floor"])
        self.assertEqual(h["mechanism_check"], "floor, not testable")
        self.assertEqual(h["verdict"], "inconclusive")
        self.assertEqual(h["rule"], "rev 9")

    def test_D_A0_positive_applies_the_literal_clause(self):
        h = run(trees(), m1={"A0": lambda t: hit(D=1), "A2": lambda t: hit(D=1)}, revision=9)["hypotheses"]["H-A2-1"]
        self.assertFalse(h["D_A0_floor"])
        self.assertEqual(h["mechanism_check"], "tested")
        self.assertEqual(h["verdict"], "falsified")  # lower bound of the D difference is 0, so "at least 0"
        h = run(trees(), m1={"A0": lambda t: hit(D=2), "A2": lambda t: hit(D=0)}, revision=9)["hypotheses"]["H-A2-1"]
        self.assertEqual(h["verdict"], "supported")

    def test_recall_still_falsifies_at_the_floor(self):
        h = run(trees(), m1={"A2": lambda t: hit(recall=0, precision=0.0)}, revision=9)["hypotheses"]["H-A2-1"]
        self.assertEqual((h["mechanism_check"], h["verdict"]), ("floor, not testable", "falsified"))

    def test_one_positive_tree_lifts_the_floor(self):
        h = run(trees(), m1={"A0": lambda t: hit(D=1 if t == "a00" else 0)}, revision=9)["hypotheses"]["H-A2-1"]
        self.assertFalse(h["D_A0_floor"])

    def test_revision_is_read_from_the_prereg_headings(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "prereg.md")
            with open(p, "w") as f:
                f.write("**Revision 2** (x)\n\n**Revision 9** (y)\ntext **Revision 12** inline\n")
            self.assertEqual(A.prereg_revision(p), 9)
        finally:
            shutil.rmtree(d)
        self.assertGreaterEqual(A.prereg_revision(), 8)


class Conventions(unittest.TestCase):
    def test_n_defined_and_clopper_pearson(self):
        m1 = {"A0": alt(None, hit(), hit(recall=0, precision=None))}
        st = run(trees(), m1=m1)["hypotheses"]["H-M1-a"]["pooled"]["stats"]
        self.assertEqual(st["recall"]["n_defined"], 40)
        self.assertEqual(st["site"]["n_defined"], 20)
        self.assertEqual(st["precision"]["n_defined"], 20)
        cp = st["recall"]["clopper_pearson"]
        self.assertEqual((cp["k"], cp["n"], cp["descriptive"]), (20, 40, True))
        self.assertIsNone(st["precision"]["clopper_pearson"])  # precision is not a 0/1 metric

    def test_clopper_pearson_known_values(self):
        lo, hi = A.clopper_pearson(5, 10, 0.95)
        self.assertAlmostEqual(lo, 0.187086, places=5)
        self.assertAlmostEqual(hi, 0.812914, places=5)
        lo, hi = A.clopper_pearson(40, 40, 0.95)
        self.assertAlmostEqual(lo, 0.025 ** (1 / 40.0), places=6)
        self.assertEqual(hi, 1.0)

    def test_verdict_that_flips_says_depends_on_convention(self):
        # precision defined (1.0) on 10 trees and undefined on 30: supported when undefined is left out,
        # inconclusive when it is counted as 0
        m1 = {"A0": lambda t: hit(precision=1.0 if int(t[1:]) < 5 else None)}
        p = run(trees(), m1=m1)["hypotheses"]["H-M1-a"]["pooled"]
        self.assertEqual(p["verdict"], "supported")
        self.assertEqual(p["sensitivity_undefined_as_0"]["verdict"], "inconclusive")
        self.assertEqual(p["convention"], "depends on convention")

    def test_same_under_both(self):
        p = run(trees())["hypotheses"]["H-M1-a"]["pooled"]
        self.assertEqual(p["convention"], "same under both conventions")


class HA22(unittest.TestCase):
    def test_supported(self):
        r = run(trees(), m2={"A2": lambda t: (True, 4, 2), "A1": lambda t: (True, 16, 2)})
        h = r["hypotheses"]["H-A2-2"]
        self.assertEqual(h["verdict"], "supported")
        self.assertEqual(h["median_log2_size_ratio"]["point"], -2.0)

    def test_falsified(self):
        r = run(trees(), m2={"A2": lambda t: (True, 16, 2), "A1": lambda t: (True, 4, 2)})
        self.assertEqual(r["hypotheses"]["H-A2-2"]["verdict"], "falsified")

    def test_inconclusive_on_coverage(self):
        r = run(trees(), m2={"A2": alt(None, (True, 4, 2), (False, 4, 20)), "A1": lambda t: (True, 16, 2)})
        h = r["hypotheses"]["H-A2-2"]
        self.assertEqual(h["verdict"], "inconclusive")
        self.assertEqual(h["gaps_covered_by_both"], 20)
        self.assertEqual(h["coverage_diff"]["point"], -0.5)

    def test_unreported_key_gap_counts_against_coverage(self):
        r = run(trees(), m1={"A2": alt(None, hit(), hit(recall=0, precision=0.0))})
        self.assertEqual(r["m2"]["A2"]["coverage"], 0.5)

    def test_A1_omitted_is_not_tested(self):
        reason = "A1 deferred: M2-only arm, H-A2-2 not read until A1 is frozen"
        r = run(trees(), omit={"A1": reason}, m2={"A2": lambda t: (True, 4, 2)})
        h = r["hypotheses"]["H-A2-2"]
        self.assertEqual(h["verdict"], "not tested")
        self.assertEqual(h["reason"], reason)
        self.assertNotIn("A1", r["arms"])
        self.assertEqual(r["hypotheses"]["H-A2-4"]["vs_A2-P"]["verdict"], "not tested: H-A2-2 not supported")


class HA24AndKill(unittest.TestCase):
    H1 = {"A0": lambda t: hit(D=2), "A2": lambda t: hit(D=0)}

    def test_route_both(self):
        m1 = dict(self.H1, **{"A2-L": lambda t: hit(recall=0, precision=0.0, D=1)})
        r = run(trees(), m1=m1)
        x = r["hypotheses"]["H-A2-4"]["vs_A2-L"]
        self.assertEqual((x["verdict"], x["route"]), ("holds", "both"))
        self.assertFalse(r["kill"]["no_knowledge_gain"])

    def test_route_recall(self):
        r = run(trees(), m1=dict(self.H1, **{"A2-L": lambda t: hit(recall=0, precision=0.0, D=0)}))
        self.assertEqual(r["hypotheses"]["H-A2-4"]["vs_A2-L"]["route"], "recall")

    def test_route_D(self):
        r = run(trees(), m1=dict(self.H1, **{"A2-L": lambda t: hit(D=1)}))
        self.assertEqual(r["hypotheses"]["H-A2-4"]["vs_A2-L"]["route"], "D")

    def test_placebo_equal_fails_and_kills(self):
        r = run(trees(), m1=self.H1)  # A2-L scores like A2: the ledger placebo does as well
        self.assertEqual(r["hypotheses"]["H-A2-4"]["vs_A2-L"]["verdict"], "fails")
        self.assertTrue(r["kill"]["no_knowledge_gain"])
        self.assertIn("H-A2-4 fails", r["kill"]["reason"])

    def test_vs_A2P_holds(self):
        m2 = {"A2": lambda t: (True, 4, 2), "A1": lambda t: (True, 16, 2), "A2-P": lambda t: (True, 32, 2)}
        r = run(trees(), m2=m2)
        self.assertEqual(r["hypotheses"]["H-A2-4"]["vs_A2-P"]["verdict"], "holds")
        self.assertFalse(r["kill"]["no_knowledge_gain"])

    def test_kill_when_nothing_supported(self):
        r = run(trees())
        self.assertTrue(r["kill"]["no_knowledge_gain"])
        self.assertEqual(r["kill"]["reason"], "neither H-A2-1 nor H-A2-2 is supported")


class StopsRecordsLattice(unittest.TestCase):
    def test_stop_reasons(self):
        tr = {"a00": {"stratum": "abstain"}, "a01": {"stratum": "abstain"}, "a02": {"stratum": "abstain"},
              "a03": {"stratum": "abstain"}, "a04": {"stratum": "abstain"}}
        m2 = {"A0": lambda t: {"a00": (True, 8, 3), "a01": (False, 30, 20), "a02": (False, 8, None),
                               "a03": (False, 5, 5), "a04": (True, 8, 1)}[t]}
        m1 = {"A0": lambda t: hit(recall=0, precision=0.0) if t == "a04" else hit()}
        r = run(tr, m1=m1, m2=m2, arms=("A0",), verdicts={("a02", "A0"): "wall budget"})
        self.assertEqual(r["stop_reasons"]["A0"], {"accept": 1, "query_cap": 1, "wall_time": 1, "space_exhausted": 1,
                                                   "no_matched_gap": 1})
        p = {x["tree"]: x for x in r["pairs"]}
        self.assertEqual(p["a00"]["first_accept_rank"], 3)
        self.assertEqual(p["a02"]["run_verdict"], "wall budget")

    def test_released_rank_wins(self):
        rel = Release(trees(abstain=2, relabel=0), arms=("A0",), m2={"A0": lambda t: (True, 8, 3)})
        try:
            led = json.loads(read(rel.ledger))
            led["pairs"][0]["first_accept_rank"] = 5
            rel.dump("ledger.json", led)
            r = rel.run()
        finally:
            rel.close()
        self.assertEqual([p["first_accept_rank"] for p in r["pairs"]], [5, 3])

    def test_clean_records(self):
        r = run(trees(abstain=2, relabel=2))
        self.assertTrue(r["records_ok"], r["problems"])

    def test_wrong_pipeline_hash_is_a_problem(self):
        rel = Release(trees(abstain=2, relabel=2))
        try:
            rel.write_run("a00", "A2", 8, "finished", m1_hash="0" * 64)
            r = rel.run()
        finally:
            rel.close()
        self.assertFalse(r["records_ok"])
        self.assertTrue(any("a00/A2: M1 run.pipeline_sha256" in p for p in r["problems"]))

    def test_diagnostic_space_not_counted(self):
        rel = Release(trees(abstain=2, relabel=0), arms=("A0",))
        try:
            rel.write_run("a00", "A0", 8, "finished", mode="component_diagnostic")
            r = rel.run()
        finally:
            rel.close()
        self.assertEqual(r["m2"]["A0"]["diagnostic_spaces"], 1)
        self.assertTrue(any("no end_to_end space" in p for p in r["problems"]))

    def test_ledger_disagreeing_with_released_bit(self):
        rel = Release(trees(abstain=2, relabel=0), arms=("A0",))
        try:
            s = json.loads(read(rel.scores))
            s["m2"] = {"A0": {"a00": {"accepted": False}}}
            rel.dump("scores.json", s)
            r = rel.run()
        finally:
            rel.close()
        self.assertTrue(any("disagrees with the ledger" in p for p in r["problems"]))

    def test_lattice_reports_missing_cells(self):
        cells = {"c%02d" % i: {"switches": {k: bool(i >> j & 1) for j, k in enumerate(A.SWITCHES)},
                               "trees": {"a00": {"recall": 1, "D": 0, "accepted": True, "size": 4}}}
                 for i in range(15)}
        lat = run(trees(abstain=2, relabel=0), arms=("A0",), ablation=cells)["ablation_lattice"]
        self.assertEqual(len(lat["cells"]), 15)
        self.assertEqual(lat["missing_cells"], [{"ledger": True, "grammar": True, "precedence": True, "tests": True}])
        self.assertTrue(lat["descriptive"])


class Inputs(unittest.TestCase):
    def test_custody_paths_refused(self):
        for p in ("/x/sealed/scores.json", "/x/k_control.json", "/x/companion/l.json", "/x/.hidden/s.json"):
            self.assertRaises(A.InputError, A.guard_path, p)

    def test_missing_tree_score_refused(self):
        rel = Release(trees(abstain=2, relabel=0), arms=("A0",))
        try:
            s = json.loads(read(rel.scores))
            del s["m1"]["A0"]["a01"]
            rel.dump("scores.json", s)
            self.assertRaises(A.InputError, rel.run)
        finally:
            rel.close()

    def test_cli_writes_json_and_markdown_deterministically(self):
        rel = Release(trees(abstain=3, relabel=3), m1={"A0": lambda t: hit(D=2), "A2": lambda t: hit(D=0)})
        try:
            outs = []
            for i in range(2):
                o, m = os.path.join(rel.d, "r%d.json" % i), os.path.join(rel.d, "r%d.md" % i)
                rc = A.main(["--scores", rel.scores, "--ledger", rel.ledger, "--runs", rel.runs, "--config",
                             rel.config, "--out", o, "--md", m])
                self.assertEqual(rc, 0)
                outs.append((read(o), read(m)))
            self.assertEqual(outs[0], outs[1])
            self.assertIn("| H-A2-1 | supported |", outs[0][1])
        finally:
            rel.close()


class DecisiveMode(unittest.TestCase):
    """The prereg's sha256 is recorded; --decisive is refused below revision 9, off the checked-in file, or when the
    file does not match its sidecar."""

    def setUp(self):
        self.rel = Release(trees(abstain=2, relabel=0), arms=("A0",))
        self.o, self.m = os.path.join(self.rel.d, "r.json"), os.path.join(self.rel.d, "r.md")
        self.saved = A.PREREG

    def tearDown(self):
        A.PREREG = self.saved
        self.rel.close()

    def cli(self, *extra):
        return A.main(["--scores", self.rel.scores, "--ledger", self.rel.ledger, "--runs", self.rel.runs, "--config",
                       self.rel.config, "--out", self.o, "--md", self.m] + list(extra))

    def prereg(self, rev, sidecar_ok=True):
        p = os.path.join(self.rel.d, "PREREG_X.md")
        with open(p, "w") as f:
            f.write("**Revision %d** (t)\n" % rev)
        with open(os.path.join(self.rel.d, "PREREG_X.sha256"), "w") as f:
            f.write("%s  PREREG_X.md\n" % (A.sha256_file(p) if sidecar_ok else "0" * 64))
        return p

    def test_sha_recorded_and_warning_below_rev9(self):
        p = self.prereg(8)
        self.assertEqual(self.cli("--prereg", p), 0)
        r = json.loads(read(self.o))
        self.assertEqual(r["prereg_sha256"], A.sha256_file(p))
        self.assertFalse(r["decisive_mode"])
        self.assertTrue(r["warnings"] and r["warnings"][0].startswith("NOT DECISIVE"))
        self.assertIn("**WARNING: NOT DECISIVE", read(self.m))

    def test_decisive_refused_below_rev9(self):
        A.PREREG = self.prereg(8)
        self.assertEqual(self.cli("--prereg", A.PREREG, "--decisive"), 2)
        self.assertFalse(os.path.exists(self.o))

    def test_decisive_refused_off_the_checked_in_prereg(self):
        A.PREREG = self.prereg(9)
        other = os.path.join(self.rel.d, "other.md")
        shutil.copy(A.PREREG, other)
        self.assertEqual(self.cli("--prereg", other, "--decisive"), 2)

    def test_decisive_refused_when_sidecar_disagrees(self):
        A.PREREG = self.prereg(9, sidecar_ok=False)
        self.assertEqual(self.cli("--prereg", A.PREREG, "--decisive"), 2)

    def test_decisive_runs_at_rev9(self):
        A.PREREG = self.prereg(9)
        self.assertEqual(self.cli("--prereg", A.PREREG, "--decisive"), 0)
        r = json.loads(read(self.o))
        self.assertEqual((r["decisive_mode"], r["prereg_revision"], r["warnings"]), (True, 9, []))


if __name__ == "__main__":
    unittest.main()
