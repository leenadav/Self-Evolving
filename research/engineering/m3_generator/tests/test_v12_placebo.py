"""Self-tests of v12_placebo.py (amended V12). Development seeds only; registry is redirected to a temp file."""
import json, os, random, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import generate as G, v12_placebo as V
import m3_task as T


def task(i=0):
    while True:
        try:
            return G.draw("E1", 1, i, 4999, "D", relabel_share=V.RELABEL_SHARE, decorrelate_dispatch=True)
        except T.Infeasible:
            i += 1


class Placebo(unittest.TestCase):
    def test_placebo_is_a_real_gap_at_another_site(self):
        for i in range(12):
            t = task(i)
            for s in T.sites_of(t.mE):
                if s["key"] != t.key or s["kind_i"] == t.site["kind_i"]:
                    continue
                try:
                    ph = V.Placebo(t, s["id"])
                except T.Infeasible:
                    continue
                xs = V.conditioned(ph, random.Random(1), 20, tries=20000)
                if xs is None:
                    continue
                self.assertEqual(ph.site["id"], s["id"])
                self.assertTrue(all(ph.fE(x) != ph.fT(x) for x in xs))
                return
        self.fail("no reachable placebo in 12 tasks")

    def test_marker_is_separable_and_plain_is_not(self):
        rng = random.Random(3)
        neg = [bytes(rng.randrange(256) for _ in range(20)) for _ in range(300)]
        pos = [bytes(rng.randrange(256) for _ in range(20)) for _ in range(300)]
        marked = [x[:-1] + bytes([V.MARKER]) for x in pos]
        self.assertGreater(V.balanced_accuracy(marked, neg, False), 0.8)
        self.assertLess(V.balanced_accuracy(pos, neg, False), 0.65)

    def test_registry_refuses_reused_seed(self):
        old = V.REGISTRY
        V.REGISTRY = os.path.join(tempfile.mkdtemp(), "r.json")
        try:
            V.register(77, "x")
            with self.assertRaises(SystemExit):
                V.run("main", 77, 1, 50, 0.05, 500)
        finally:
            V.REGISTRY = old

    def test_registry_is_append_only_and_written_before_the_run(self):
        old = V.REGISTRY
        V.REGISTRY = os.path.join(tempfile.mkdtemp(), "r.jsonl")
        try:
            V.register(1, "a")
            V.register(2, "b")
            self.assertEqual(sorted(V.load_registry()), ["1", "2"])
            self.assertEqual(len(open(V.REGISTRY).read().splitlines()), 2)
        finally:
            V.REGISTRY = old

    def test_a_reserved_seed_runs_once(self):
        old = V.REGISTRY
        V.REGISTRY = os.path.join(tempfile.mkdtemp(), "r.jsonl")
        try:
            V.register(5, "reserved for the amended run")
            V.run("main", 5, 1, 30, 0.05, 400)
            with self.assertRaises(SystemExit):
                V.run("main", 5, 1, 30, 0.05, 400)
        finally:
            V.REGISTRY = old

    def test_window_counts_and_modes(self):
        t = task(0)
        for mode in ("main", "leak", "diag"):
            r = V.one_task(t, mode, 40, 0.05, 800, 4.0)
            if "excluded" in r:
                continue
            self.assertGreaterEqual(r["n_controls"], r["n_controls_window2"])
            self.assertEqual(sorted(k for k in r if k in ("real", "graded_leak", "old_sampler")), ["graded_leak", "old_sampler"] if mode == "diag" else ["real"])

    def test_summarise_passes_only_below_thresholds(self):
        mk = lambda d: [{"real": {n: {"A_gap": 0.5 + d, "median_A_ctrl": 0.5} for n in ("agnostic", "with_type")}} for _ in range(10)]
        self.assertTrue(all(s["passes_v12"] for s in V.summarise(mk(0.0)).values()))
        self.assertFalse(any(s["passes_v12"] for s in V.summarise(mk(0.1)).values()))


if __name__ == "__main__":
    unittest.main()
