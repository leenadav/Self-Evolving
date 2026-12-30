"""Self-tests of the unified core (UNI-1): budget, roles, fence, declared answer type, hash-chained question ledger, contradiction check, learner loop,
both combine modes, many-label scoring, learner flags, closed candidate list, N_max, the confirmation stage (new behaviour), the ablation hook.
python3 -B tests/test_unified_core.py   (no oracle, no numpy)"""
import os
import unittest
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import contradict as CD
from core import scoring as SC
from core.engine import Config, LearnerSpec, NMaxExceeded, UnifiedEngine
from core.learners import Candidate, Learner
from core.questions import Checker, QuestionLedger, SilentChecker
from core.store import Store, verify_chain


class Raw:  # a toy field: items are strings; the checker accepts strings with an even number of 'a'
    def __init__(self): self.calls = 0
    def answer(self, xs): self.calls += 1; return [x.count("a") % 2 == 0 for x in xs]
    def close(self): pass


def test_checker_budget_cache_ledger_roles():
    c = Checker(Raw(), budget=4)
    assert c.many(["ab", "aab", "ab"]) == [False, True, False] and c.used == 2 and len(c.ledger) == 2
    assert c.many(["ab"]) == [False] and c.used == 2           # a repeat is free
    with c.as_role("repair"):
        assert c("b") is True
    assert c.used == 3 and c.ledger.by_role() == {"propose": {"questions": 2, "accepted": 1}, "repair": {"questions": 1, "accepted": 1}}
    assert c.seen("ab") and not c.seen("zz")
    try:
        c.many(["q", "r"]); raise AssertionError("did not raise")
    except RuntimeError as e:
        assert str(e) == "budget"                              # same error as FORMAT-2's oracle
    assert c.ledger.notes and c.left() == 1


def test_fence_declared_type_and_silent():
    import hashlib
    key = lambda x: hashlib.sha256(x.encode()).hexdigest()[:16]
    c = Checker(Raw(), key=key, fence={key("aa")})
    assert c.many(["aa", "a"]) == [False, False] and c.fenced == 1 and c.used == 2 and c.ledger.by_role()["fenced"]["questions"] == 1  # fenced: charged, refused, never run
    class Bad:
        def answer(self, xs): return ["yes"] * len(xs)
        def close(self): pass
    try:
        Checker(Bad())("x"); raise AssertionError("did not raise")
    except TypeError:
        pass
    s = SilentChecker(["ab"]); assert s.many(["ab", "abc"]) == [True, False] and s.used == 0


def test_question_ledger_is_hash_chained_in_the_store():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "led.jsonl"); st = Store(p); c = Checker(Raw(), ledger=QuestionLedger(st)); c.phase = "p1"
        c.many(["a", "b", "aa"]); head = verify_chain(p); assert head == st.head
        recs = st.read(); assert recs[0]["payload"]["stage"] == "questions" and recs[0]["payload"]["role"] == "propose" and recs[0]["payload"]["answers"] == "011"


class R:
    def __init__(self, ch, text): self.ch, self.text, self.n, self.bad = ch, text, 0, 0
    def viol(self, x, V): return self.ch in x


def test_contradiction_tolerance_is_the_fields():
    rules = [R("a", "no a")]; items = ["a", "a", "b", "b"]; ans = [True, False, True, True]   # fired twice, accepted once: bad/n = .5
    assert [k.text for k in CD.contradicted(rules, items, ans, lambda x: None, (.4, .7))] == ["no a"]
    assert CD.contradicted(rules, items, ans, lambda x: None, (.6, .9)) == []


def test_contradiction_check_and_hook():
    rules = [R("z", "no z"), R("a", "no a")]
    items = ["zz", "az", "ab", "bb", "aa", "zb"]; ans = [False, False, True, True, True, False]
    out = CD.contradicted(rules, items, ans, lambda x: None, (.4, .7)); assert [k.text for k in out] == ["no a"] and rules[0].n == 3 and rules[0].bad == 0
    left = CD.prune([R("z", "no z"), R("a", "no a")], lambda it: items, lambda xs: ans, lambda x: None, (.4, .7)); assert [k.text for k in left] == ["no z"]
    try:
        CD.contradicted(rules, items, ans, lambda x: None, (.4, .7), "probe_and_prune"); raise AssertionError("did not raise")
    except NotImplementedError:
        pass


class Toy(Learner):
    name = "toy"; max_rounds = 3
    def __init__(self, checker, seeds, rng, say, rules=("z",)):
        self.log, self.c, self.chars = [], checker, rules
    def reset(self): self.log.append("reset")
    def guess(self): self.log.append("guess")
    def check(self): self.log.append("check")
    def disagreement(self): return None if self.log.count("reset") >= 2 else "bad"
    def correct(self, d): self.log.append("correct:" + d)
    def candidates(self): return [Candidate("no %s" % ch, R(ch, "no %s" % ch), self) for ch in self.chars]
    def emitted(self): return {"no %s" % ch for ch in self.chars} | {"pruned"}


def test_loop_order():
    t = Toy(None, [], None, None).fit(); assert t.log == ["reset", "guess", "check", "correct:bad", "reset", "guess", "check"]


def test_flags_closed_list_proposers_and_n_max():
    mk = lambda chars: (lambda c, s, r, say: Toy(c, s, r, say, chars))
    specs = [LearnerSpec("one", mk(("z", "q"))), LearnerSpec("two", mk(("z", "w")))]
    chk = Checker(Raw())
    e = UnifiedEngine(specs, Config({"one": True, "two": True}), chk).run(["a"], random.Random(0))
    assert sorted(c.text for c in e.closed) == ["no q", "no w", "no z"] and {c.text: c.proposers for c in e.closed}["no z"] == ["one", "two"]   # one entry per text, both proposers named
    assert len(e.emitted) == 4 and len(e.admitted) == 3                      # 'pruned' counts toward N_max although it is not a candidate
    off = UnifiedEngine(specs, Config({"one": True, "two": False}), Checker(Raw())).run(["a"], random.Random(0)); assert sorted(c.text for c in off.closed) == ["no q", "no z"]
    try:
        UnifiedEngine(specs, Config({"one": True, "two": True}, N_max=3), Checker(Raw())).run(["a"], random.Random(0)); raise AssertionError("did not raise")
    except NMaxExceeded:
        pass
    assert Config({"one": True}).sha() != Config({"one": True, "two": True}).sha()


def test_confirmation_stage_is_new_behaviour_off_by_default():
    # field: accepted iff the count of 'a' is even. Rules: "no z" is violated by any 'z' (z is irrelevant: the checker accepts such items often) and "odd a" never fires wrongly
    class OddA:
        text = "odd number of a"; n = bad = 0
        def viol(self, x, V): return x.count("a") % 2 == 1
    class L(Toy):
        def candidates(self): return [Candidate("no z", R("z", "no z"), self), Candidate(OddA.text, OddA(), self)]
    spec = LearnerSpec("l", lambda c, s, r, say: L(c, s, r, say))
    mut = lambda x, others, r: x + "".join(r.choice("azb") for _ in range(r.randrange(1, 7)))
    chk = Checker(Raw(), budget=100); off = UnifiedEngine([spec], Config({"l": True}), chk, make_changed=mut).run(["aab"], random.Random(1))
    assert len(off.admitted) == 2 and chk.used == 0                         # K = 0: confirmation OFF, every candidate admitted, nothing asked
    chk = Checker(Raw(), budget=100); on = UnifiedEngine([spec], Config({"l": True}, K=30, tolerance=0.0, min_fire=3, confirm_label="t"), chk, make_changed=mut).run(["aab"], random.Random(1))
    assert [c.text for c in on.admitted] == ["odd number of a"]              # 'no z' fires on items the checker accepts: refused
    assert chk.ledger.by_role()["confirm"]["questions"] == chk.used > 0       # fresh questions, role confirm, charged to the budget
    assert on.confirm_stats["no z"]["accepted"] > 0 and on.confirm_stats["odd number of a"]["accepted"] == 0
    v = on.verdict("aa" + "z"); assert v.p_yes() == 1.0 and not v.decided   # the refused rule no longer decides
    chk2 = Checker(Raw(), budget=100); chk2.many(["ab", "abz"]); asked = set(chk2.cache)
    UnifiedEngine([spec], Config({"l": True}, K=10, confirm_label="t"), chk2, make_changed=mut).run(["aab"], random.Random(1))
    assert all(x not in asked or chk2.first_role[x] == "propose" for x in asked)   # fresh: nothing asked before was re-asked as 'confirm'


def _confirm_fixture():
    class OddA:
        text = "odd number of a"
        def viol(self, x, V): return x.count("a") % 2 == 1
    class L(Toy):
        def candidates(self): return [Candidate("no z", R("z", "no z"), self), Candidate(OddA.text, OddA(), self)]
    mut = lambda x, others, r: x + "".join(r.choice("azb") for _ in range(r.randrange(1, 7)))
    return LearnerSpec("l", lambda c, s, r, say: L(c, s, r, say)), mut


def _asked_confirm(label, run_seed, spec_mut=None, K=20):
    spec, mut = spec_mut or _confirm_fixture()
    chk = Checker(Raw(), budget=200); eng = UnifiedEngine([spec], Config({"l": True}, K=K, tolerance=0.0, min_fire=3, confirm_label=label), chk, make_changed=mut)
    eng.run(["aab"], random.Random(run_seed))
    return [k for k, role in chk.first_role.items() if role == "confirm"], eng, chk


def test_confirmation_draw_uses_its_own_rng_core_v11():
    # RT55: the draw does not depend on the rng the learners were given, only on the adapter label and the closed-list hash
    a, ea, _ = _asked_confirm("protocol-checker confirm X 0", 1)
    b, eb, _ = _asked_confirm("protocol-checker confirm X 0", 999)
    assert a == b and len(a) == 20 and ea.list_hash() == eb.list_hash()
    c, _, _ = _asked_confirm("protocol-checker confirm X 1", 1)
    assert c != a                                                             # a different label draws a different set


def test_confirmation_draw_does_not_depend_on_the_closed_list_but_the_hash_is_ledgered_first_core_v11():
    spec, mut = _confirm_fixture()
    class L1(Toy):
        def candidates(self): return [Candidate("no z", R("z", "no z"), self)]
    spec1 = LearnerSpec("l", lambda c, s, r, say: L1(c, s, r, say))
    _, ea, ca = _asked_confirm("lab", 1, (spec, mut)); _, eb, cb = _asked_confirm("lab", 1, (spec1, mut))
    assert ea.list_hash() != eb.list_hash()                                   # two different closed lists ...
    assert ea.confirm_drawn == eb.confirm_drawn and len(ea.confirm_drawn) >= 20   # ... the SAME drawn candidates before the already-asked filter (RT55 D1)
    class Store:
        def __init__(self): self.rows = []
        def append(self, *x): self.rows.append(x)
    st = Store(); chk = Checker(Raw(), budget=200)
    e = UnifiedEngine([spec], Config({"l": True}, K=5, min_fire=1, confirm_label="lab"), chk, make_changed=mut, store=st); e.run(["aab"], random.Random(1))
    stages = [x[2]["stage"] for x in st.rows if "stage" in x[2]]
    rec = [x[2] for x in st.rows if x[2].get("stage") == "confirm_rng"]
    assert len(rec) == 1 and rec[0]["label"] == "lab" and rec[0]["list_hash"] == ea.list_hash() and rec[0]["candidates"] == 2
    assert stages.index("confirm_rng") < stages.index("confirm")              # the hash is recorded before the draw's questions are asked (C3)
    assert any("closed list %s" % ea.list_hash() in note for _, note in chk.ledger.notes)
    done = [x[2] for x in st.rows if x[2].get("stage") == "confirm"][0]
    assert done["drawn"] == len(e.confirm_drawn) and done["skipped_already_asked"] == e.confirm_skipped and "drawn_sha" in done   # D2
    first_note_at = [at for at, note in chk.ledger.notes if "closed list" in note][0]
    assert first_note_at <= min(r[0] for r in chk.ledger.rows if r[1] == "confirm")   # the note precedes the first confirmation question in the ledger


def test_confirmation_needs_a_label_and_k0_is_unchanged_core_v11():
    spec, mut = _confirm_fixture()
    try:
        UnifiedEngine([spec], Config({"l": True}, K=5), Checker(Raw(), budget=50), make_changed=mut).run(["aab"], random.Random(1))
    except ValueError:
        pass
    else:
        raise AssertionError("K > 0 without a label must refuse")
    off = UnifiedEngine([spec], Config({"l": True}), Checker(Raw(), budget=50), make_changed=mut).run(["aab"], random.Random(1))
    assert len(off.admitted) == 2
    assert "confirm_label" not in Config({"l": True}).as_dict()               # a K = 0 config keeps its v1 sha


def test_split_scoring_both_modes_and_multilabel():
    yes, no = SC.Verdict.yes_no(1.0, decided=False), SC.Verdict.yes_no(0.0, decided=True)
    fb = [SC.Verdict.yes_no(1.0), SC.Verdict.yes_no(0.0), SC.Verdict.yes_no(0.0), SC.Verdict.yes_no(1.0)]
    rv = [yes, no, yes, yes]; truth = [True, False, False, True]
    e = SC.evaluate(truth, rv, fb, SC.RULES_FIRST)
    assert e["share"]["rules_decided"] == .25 and e["share"]["combined_by_fallback"] == .75 and e["combined"]["balanced"] == 1.0 and e["rules"]["balanced"] < 1.0 and e["fallback"]["balanced"] == 1.0
    e = SC.evaluate(truth, rv, fb, SC.AVERAGING); assert [v.p_yes() for v in e["combined_verdicts"]] == [1.0, 0.0, .5, 1.0]
    only = SC.evaluate(truth, rv); assert only["fallback"] is None and only["combined"] == only["rules"]
    lab = lambda d: SC.Verdict(d, True)
    t = [{"a", "b"}, {"c"}]; rv = [lab({"a": .9, "b": .6, "c": .1}), lab({"a": .2, "b": .2, "c": .7})]
    e = SC.evaluate(t, rv, multi=True); assert e["rules"]["exact"] == 1.0 and e["rules"]["f1"] == 1.0
    rep = SC.ablation_report(dict(combined={"balanced": .9}), dict(combined={"balanced": .5})); assert rep["full"]["balanced"] == .9 and rep["ablated"]["balanced"] == .5



class UnifiedCoreTests(unittest.TestCase):
    pass


for _name, _fn in sorted(list(globals().items())):
    if _name.startswith("test_") and callable(_fn):
        setattr(UnifiedCoreTests, _name, lambda self, f=_fn: f())


if __name__ == "__main__":
    unittest.main()
