"""Self-tests of core v2 items 4 and 2 (flags, default OFF): accept-firing candidates and the two-sided confirmation check, the full label
ledger for multi-label fields, question choice by candidate split, and that every flag off leaves v1's behaviour and Config sha unchanged.
python3 -B tests/test_core_v2.py   (no oracle, no numpy)"""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.engine import Config, LearnerSpec, UnifiedEngine
from core.learners import Candidate, Learner
from core.questions import Checker, QuestionLedger


class Raw:  # accepted iff the number of 'a' is even (as in test_unified_core)
    def answer(self, xs): return [x.count("a") % 2 == 0 for x in xs]
    def close(self): pass


class Fires:
    def __init__(self, text, f): self.text, self.f, self.n, self.bad = text, f, 0, 0
    def viol(self, x, V): return self.f(x)


class L(Learner):
    name = "l"
    def __init__(self, cands): self.cands = cands
    def reset(self): pass
    def guess(self): pass
    def candidates(self): return [Candidate(t, Fires(t, f), self, polarity=p) for t, f, p in self.cands]


def mut(x, others, r): return x + "".join(r.choice("azb") for _ in range(r.randrange(1, 7)))


def run(cands, **cfg):
    spec = LearnerSpec("l", lambda c, s, r, say: L(cands)); chk = Checker(Raw(), budget=500)
    return UnifiedEngine([spec], Config({"l": True}, **cfg), chk, make_changed=mut).run(["aab"], random.Random(3)), chk


EVEN = ("even a (recogniser)", lambda x: x.count("a") % 2 == 0, "accept")         # right
HAS_B = ("has b (too loose recogniser)", lambda x: "b" in x, "accept")             # fires on refused items too
ODD = ("odd a", lambda x: x.count("a") % 2 == 1, "reject")


def test_v1_config_sha_and_defaults_unchanged():
    v1 = {"flags": {"l": True}, "combine": "rules_first", "K": 0, "N_max": None, "tolerance": 0.0, "min_fire": 1, "check": "mostly_accepted"}
    assert Config({"l": True}).as_dict() == v1                                   # no v2 key in a v1 config: same sha as core v1
    assert Config({"l": True}, two_sided=True).sha() != Config({"l": True}).sha()
    assert Config({"l": True}, choice="split").as_dict()["choice"] == "split"
    try:
        Candidate("x", Fires("x", len), L([]), polarity="maybe"); raise AssertionError("did not raise")
    except ValueError:
        pass


def test_two_sided_off_is_v1():
    e, _ = run([EVEN, HAS_B, ODD], K=40, min_fire=3)                            # two_sided off: polarity ignored, accept rules judged as reject rules
    assert e.confirm_stats["odd a"]["admitted"] and not e.confirm_stats["even a (recogniser)"]["admitted"]
    assert "polarity" not in e.confirm_stats["has b (too loose recogniser)"]


def test_two_sided_catches_too_loose_recogniser():
    e, chk = run([EVEN, HAS_B, ODD], K=40, min_fire=3, two_sided=True)
    st = e.confirm_stats
    assert st["even a (recogniser)"]["admitted"] and st["even a (recogniser)"]["refused"] == 0
    assert not st["has b (too loose recogniser)"]["admitted"] and st["has b (too loose recogniser)"]["refused"] > 0
    assert st["odd a"]["admitted"]
    v = e.verdict("aab"); assert v.p_yes() == 1.0 and v.decided                   # accepted by the recogniser: decided
    v = e.verdict("ab"); assert v.p_yes() == 0.0 and v.decided                    # refused by the reject rule
    assert chk.ledger.by_role()["confirm"]["questions"] == chk.used == 40


def test_full_label_ledger():
    class Lab:
        def answer(self, xs): return ["kind-%d" % (len(x) % 3) for x in xs]
        def close(self): pass
    c1 = Checker(Lab(), answer_type=str, ledger=QuestionLedger())
    c1.many(["a", "bb", "ccc"])
    assert [r[4] for r in c1.ledger.rows] == [True, True, True]                  # v1: the label is lost (bool of a non-empty string)
    c2 = Checker(Lab(), answer_type=str, ledger=QuestionLedger(full_labels=True))
    c2.many(["a", "bb", "ccc", "dddd"])
    assert [r[4] for r in c2.ledger.rows] == ["kind-1", "kind-2", "kind-0", "kind-1"]
    assert c2.ledger.labels() == {"kind-1": 2, "kind-2": 1, "kind-0": 1} and c2.ledger.digest() != c1.ledger.digest()
    b1, b2 = QuestionLedger(), QuestionLedger(full_labels=True)
    for b in (b1, b2): b.add_batch("propose", "p", ["k1", "k2"], [True, False])
    assert [r[4] for r in b1.rows] == [r[4] for r in b2.rows] and b1.by_role() == b2.by_role()


def test_split_choice_asks_informative_items():
    cands = [("has z", lambda x: "z" in x, "reject"), ("has b", lambda x: "b" in x[3:], "reject"), ODD]
    e_r, c_r = run(cands, K=8)
    e_s, c_s = run(cands, K=8, choice="split", choice_pool=6)
    assert c_r.used == c_s.used == 8                                            # same number of questions
    def balance(e, chk):
        asked = [x for x, r in chk.first_role.items() if r == "confirm"]
        return sum(min(s, 3 - s) for s in (sum(bool(c.rule.viol(x, None)) for c in e.closed) for x in asked))
    assert balance(e_s, c_s) >= balance(e_r, c_r)
    assert e_s.confirm_stats and all(k in e_s.confirm_stats for k in ("has z", "has b", "odd a"))


class CoreV2Tests(unittest.TestCase):
    pass


for _name, _fn in sorted(list(globals().items())):
    if _name.startswith("test_") and callable(_fn):
        setattr(CoreV2Tests, _name, lambda self, f=_fn: f())


if __name__ == "__main__":
    unittest.main()
