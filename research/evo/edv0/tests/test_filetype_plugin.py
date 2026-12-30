"""UNI-FT plug-in tests: combine mode b through the core equals the old engine.together bit for bit; the labels are heard only through the core
Checker, with the right roles and budget; bind() refuses unknown names. python3 -B tests/test_filetype_plugin.py
The end-to-end check (the whole FILETYPE-10 script, old vs unified, on a made-up sample, result.json byte-equal) is unified/filetype/e2e_synthetic.py."""
import ast
import hashlib
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from adapter.filetype_uni.adapter import FiletypeAdapter  # noqa: E402
from learners.filetype import plugin  # noqa: E402

OLD = os.environ.get("FT_OLD", os.path.join(ROOT, "adapter", "filetype"))
WEIGHT = 0.5
# engine.together, verbatim from PR #545 c8b5a0b5 adapter/filetype/code8/engine.py (b3d7a25f); test_reference_is_verbatim checks it when the old tree is there
TOGETHER = '''def together(names, P, votes):
    """Both halves answer: the guesser's probability of a kind and WEIGHT times the share of its five rules that say yes. names: the guesser's kinds; P: its probabilities,
    a row per file; votes: {kind: votes per file}. Returns the scores, a row per file, on the same scale as P."""
    W, at = [list(row) for row in P], {k: j for j, k in enumerate(names)}
    for k, v in votes.items():
        for row, n in zip(W, v):
            row[at[k]] += WEIGHT * n / 5
    return [[x / (1 + WEIGHT) for x in row] for row in W]'''
TOGETHER_SHA = "3f53dcdf0d72d0bf3394f545e7c49c95de01b5312e6de321f4de9f6320aa9ae3"   # sha256 of together()'s source segment in engine.py b3d7a25f
ns = {"WEIGHT": WEIGHT}
exec(TOGETHER, ns)
together = ns["together"]


class CombineTests(unittest.TestCase):
    def test_reference_is_verbatim(self):
        """The text above hashes to the sha of together()'s source in engine.py b3d7a25f. Where the old tree is here (FT_OLD or the
        repository's adapter/filetype once #545 merges), it is also compared with the file itself."""
        self.assertEqual(hashlib.sha256(TOGETHER.encode()).hexdigest(), TOGETHER_SHA)
        p = os.path.join(OLD, "code8", "engine.py")
        if os.path.exists(p):
            src = open(p).read()
            seg = [ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "together"][0]
            self.assertEqual(seg, TOGETHER)
            self.assertIn("WEIGHT, LEVEL = 0.5, 0.3", src)

    def test_together_core_is_bit_equal(self):
        r = random.Random(7)
        for trial in range(300):
            names = ["k%d" % j for j in range(r.randint(2, 12))]
            n = r.randint(1, 40)
            P = []
            for _ in range(n):
                w = [r.random() ** r.choice((1, 3, 9)) for _ in names]
                s = sum(w); P.append([x / s for x in w])
            voted = r.sample(names, r.randint(0, len(names)))
            votes = {k: [r.randint(0, 5) for _ in range(n)] for k in voted}
            a, b = together(names, P, votes), plugin.together_core(names, P, votes)
            self.assertEqual([[x.hex() for x in row] for row in a], [[x.hex() for x in row] for row in b], trial)


class HearTests(unittest.TestCase):
    def test_labels_only_through_the_checker(self):
        R = [dict(id="f%d" % i, y="k%d" % (i % 3)) for i in range(250)]
        ada = FiletypeAdapter({x["id"]: x["y"] for x in R})
        plugin.bind(R=R)
        ask = ada.checker(200)
        got = plugin.hear(ask, list(range(100)), 1)
        self.assertEqual(got, {i: R[i]["y"] for i in range(100)})
        got2 = plugin.hear(ask, list(range(100, 200)), 2)
        self.assertEqual(list(got2), list(range(100, 200)))
        self.assertEqual(ask.used, 200)
        self.assertEqual(ask.ledger.by_role(), {"propose": {"questions": 100, "accepted": 100}, "repair": {"questions": 100, "accepted": 100}})
        self.assertEqual(ask.ledger.by_phase()["cycle2"]["questions"], 100)
        with self.assertRaises(RuntimeError):
            plugin.hear(ask, [200], 3)                     # budget: 2 cycles of 100

    def test_bind_refuses_unknown(self):
        with self.assertRaises(KeyError):
            plugin.bind(answers={})


class LearnerTests(unittest.TestCase):
    def test_fallback_offers_nothing(self):
        ln = plugin.factory(("engine", 1))(None, [], None, None)
        self.assertEqual((ln.kind, ln.name, ln.candidates()), ("fallback", "filetype_loop", []))


if __name__ == "__main__":
    unittest.main()
