"""UNI-WAF: the WAF loop plug-in behaves exactly as the old script's job(), on synthetic data. python3 -B tests/test_waf_plugin.py
Back in CI since numpy, scipy and scikit-learn are in research/ci/requirements-ci.txt (it was unified/waf/check_waf_plugin.py, run by hand, meanwhile).
The old functions are taken from newhost/waf10/run.py by their source text (committed as unified/waf/OLD_JOB_WAF10.py.txt, since CI has no mount) and run with the old confirm() (a HIT table); the plug-in runs the
same job inside the unified engine, asking a core Checker whose raw transport answers from the same table. Results and model bytes must be
identical for every arm, and the plug-in's question count must equal the old 'asked' (every distinct value asked once, charged once).
No real data, no real checker, no Coraza: the vyykaaa collection cannot be rebuilt (REPLAY_WAF rev 2)."""
import ast
import hashlib
import os
import random
import sys
import tempfile
import unittest

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
from core.engine import UnifiedEngine, LearnerSpec, Config
from core.questions import Checker
from adapter.waf.config import CONFIG, LOOP
import learners.waf.plugin as PLUGIN

OLD_RUN = os.environ.get("WAF10_RUN", "/mnt/project-files/newhost/waf10/run.py")
OLD_SRC = os.path.join(ROOT, "unified", "waf", "OLD_JOB_WAF10.py.txt")   # top, fit, confirm, job of waf10/run.py (12b82309), as committed
OLD_SRC_SHA = "59040c0e"
FUNCS = ("top", "fit", "confirm", "job")


def segments(src):
    return {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in FUNCS}


def synthetic(seed=0):
    """A small field with the old script's shapes: attack strings, ordinary values, requests with values, folds, a split."""
    r = random.Random(seed)
    words = ["price", "hello", "world", "cotton", "sale", "item", "red", "blue", "size", "name"]
    atk = ["; id", "`whoami`", "| cat /etc/passwd", "$(sleep 2)", "' or 1=1--", "../../etc/passwd", "; ls -la", "&& uname -a"]
    T, ATT = [], []
    for a in range(40):
        v = r.choice(atk) + r.choice(["", " x", "%20", "#"]); ATT.append(dict(value=v, cat="cmdexe" if a % 2 else "sqli", group=a % 10)); T.append(v)
    NA = len(T); legit = [" ".join(r.choice(words) for _ in range(r.randint(1, 3))) for _ in range(60)]; T += legit; NL = len(legit)
    REQ, VR = [], {}
    for i in range(120):
        vals = [" ".join(r.choice(words) for _ in range(2)) for _ in range(r.randint(1, 3))]
        att, at = -1, -1
        if i % 2 == 0:
            att = r.randrange(NA); at = r.randrange(len(vals)); vals[at] = T[att] + " " + T[att]
        ix = []
        for v in vals:
            ix.append(len(T)); T.append(v)
        REQ.append(dict(id="R%d" % i, att=att, at=at, fold=i % 3, blocked=False)); VR[i] = np.array(ix, int)
    X = HashingVectorizer(analyzer="char", ngram_range=(1, 4), n_features=2**12, binary=True, norm="l2", alternate_sign=False, dtype=np.float32).transform(T)
    L = {f: [i for i in range(len(REQ)) if REQ[i]["att"] < 0 and REQ[i]["fold"] == f] for f in (0, 1, 2)}
    F0 = L[0]; LEG = np.arange(NA, NA + NL); raw = {y: "v%d" % y for y in range(len(T))}
    hit = {raw[y]: (any(k in T[y] for k in ("; id", "whoami", "sleep", "passwd")) or (y % 7 == 0)) for y in range(len(T))}   # noisy checker
    old = np.array([a for a in range(NA) if ATT[a]["cat"] == "sqli"], int)
    for i in range(len(REQ)):
        if REQ[i]["att"] >= 0: hit[raw[int(VR[i][REQ[i]["at"]])]] = (i % 4 == 0)   # the checker confirms half of the attacks it is shown
    stream = [i for i in range(len(REQ)) if REQ[i]["att"] >= 0 and REQ[i]["fold"] == 2]
    new = [i for i in range(len(REQ)) if REQ[i]["att"] >= 0 and REQ[i]["fold"] == 0]
    oldt = [i for i in range(len(REQ)) if REQ[i]["att"] >= 0 and REQ[i]["fold"] == 1]
    split = lambda kind, seed: (old, stream, new, oldt, new[:3])
    return dict(X=X, NL=NL, LEG=LEG, L=L, VR=VR, REQ=REQ, F0=F0, raw=raw, split=split), hit


def old_job():
    """The old script's top, fit, job and confirm, run from their source text with the old globals (as the old top level set them)."""
    with open(OLD_SRC, encoding="utf-8") as f:
        segs = segments(f.read())
    g = dict(np=np, random=random, SGDClassifier=SGDClassifier)
    for f in ("top", "fit", "confirm", "job"):
        exec(segs[f], g)
    return g


class TableRaw:
    """A raw checker transport answering from a fixed table (stands in for checker.py)."""
    def __init__(self, table): self.table, self.calls = table, 0
    def answer(self, part): self.calls += 1; return [bool(self.table[b]) for b in part]
    def close(self): pass


class WafPluginTests(unittest.TestCase):
    def test_same_as_old_job_on_every_arm(self):
        state, hit = synthetic()
        for way in ("before", "judge", "ordinary", "silent", "random", "all"):
            with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
                j = ("cmdexe", 100, way, "real" if way not in ("before", "judge") else 0, 0)
                g = old_job(); g.update(state, OUT=a, HIT=hit, **{k: LOOP[k] for k in ("STEP", "ROUNDS", "FPR", "EPS")})
                _, want = g["job"](j)
                st = dict(state, OUT=b, **{k: LOOP[k] for k in ("STEP", "ROUNDS", "FPR", "EPS")})
                chk = Checker(TableRaw(hit), None if way == "all" else 200, lambda s: hashlib.sha256(s.encode()).hexdigest()[:16])
                eng = UnifiedEngine([LearnerSpec("waf_loop", PLUGIN.factory(j, st))], Config(**CONFIG), chk).run([], random.Random(0))
                got = eng.learners[0].result
                self.assertEqual(got, want, way)
                if way in ("silent", "ordinary", "all"):
                    self.assertGreater(want["attacks_asked"], 0, way); self.assertGreater(want["confirmed"], 0, way)   # the data exercises the loop
                name = "_".join(map(str, j)) + ".model"
                with open(os.path.join(a, name), "rb") as fa, open(os.path.join(b, name), "rb") as fb:
                    self.assertEqual(fa.read(), fb.read(), way)
                asked_checker = 0 if way in ("before", "judge") else want["asked"]
                self.assertEqual(chk.used, asked_checker, way)
                self.assertEqual(eng.admitted, [], way)          # an ordinary learner: nothing is admitted by the check
                self.assertEqual(set(chk.ledger.by_role()) - {"repair"}, set(), way)          # every ask is a refit round's
                v = eng.learners[0].verdict(state["REQ"][state["F0"][0]]["id"]); self.assertTrue(v.decided)

    def test_old_source_is_the_recorded_one(self):
        """The committed old functions have their recorded sha; where the waf10 script itself is present (the project mount), they equal its text."""
        with open(OLD_SRC, "rb") as f:
            raw = f.read()
        self.assertEqual(hashlib.sha256(raw).hexdigest()[:8], OLD_SRC_SHA)
        if os.path.exists(OLD_RUN):
            with open(OLD_RUN, "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest()[:8], "12b82309")
            with open(OLD_RUN, encoding="utf-8") as f:
                self.assertEqual(segments(f.read()), segments(raw.decode("utf-8")))

    def test_budget_is_enforced(self):
        state, hit = synthetic(1)
        st = dict(state, OUT=tempfile.mkdtemp(), STEP=100, ROUNDS=2, FPR=.005, EPS=1e-5)
        chk = Checker(TableRaw(hit), 5, lambda s: hashlib.sha256(s.encode()).hexdigest()[:16])
        with self.assertRaises(RuntimeError):
            UnifiedEngine([LearnerSpec("waf_loop", PLUGIN.factory(("cmdexe", 100, "silent", "real", 0), st))], Config(**CONFIG), chk).run([], random.Random(0))

    def test_flag_off_runs_nothing(self):
        state, hit = synthetic(2)
        chk = Checker(TableRaw(hit), 200)
        cfg = Config(**dict(CONFIG, flags={"waf_loop": False}))
        eng = UnifiedEngine([LearnerSpec("waf_loop", PLUGIN.factory(("cmdexe", 100, "silent", "real", 0), dict(state, OUT="/nonexistent")))], cfg, chk).run([], random.Random(0))
        self.assertEqual(eng.learners, []); self.assertEqual(chk.used, 0)

    def test_bind_refuses_unknown_globals(self):
        with self.assertRaises(KeyError):
            PLUGIN.bind(HIT={})


if __name__ == "__main__":
    unittest.main()
