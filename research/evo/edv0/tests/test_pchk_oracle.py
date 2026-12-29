"""Tests of the protocol checker oracle (adapter/pchk) against a stand-in server. python3 -B tests/test_pchk_oracle.py"""
import hashlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from adapter.pchk import oracle as O
from core.questions import Checker

FAKE = [sys.executable, "-B", os.path.join(HERE, "fake_xmatch.py")]


def make(family, fence=(), allowed=("f1", "f2", "bad", "nope")):
    return O.ProtocolOracle(family, allowed, fence=fence, argv=FAKE)


def test_accepts_and_rejects_through_the_core_checker():
    o = make("f1"); c = Checker(o, budget=100)
    try:
        assert c.many([("tcp", b"\x01a"), ("tcp", b"\x02a"), ("tcp", b"\x01b")]) == [True, False, True]
        assert c.used == 3 and len(c.ledger) == 3
    finally:
        c.close()


def test_family_outside_the_allowed_list_is_refused():
    try:
        make("zzz", allowed=("f1",))
    except ValueError:
        return
    raise AssertionError("a question about a family outside the list must be refused")


def test_family_without_a_matcher_raises_before_any_question():
    try:
        make("nope")
    except O.CheckerError:
        return
    raise AssertionError("X1 strict: a family with no isolated matcher must stop the run")


def test_error_reply_is_a_bug_not_an_answer():
    o = make("bad")
    try:
        try:
            o.answer([("tcp", b"\x01")])
        except O.CheckerError:
            return
        raise AssertionError("an E reply must raise")
    finally:
        o.close()


def test_fence_answers_false_through_the_same_path_and_counts_privately():
    secret = ("tcp", b"\x01fenced")
    o = make("f1", fence=O.digest_fence({O.digest(secret[1])})); c = Checker(o, budget=100)
    try:
        # planted item: the matcher would say 1 for it (it starts with 0x01), it is in the fence, so the oracle answers False; the same bytes outside the fence answer True
        plain = make("f1")
        try:
            assert plain.answer([secret]) == [True]
        finally:
            plain.close()
        got = c.many([secret, ("tcp", b"\x01open")])
        assert got == [False, True]                       # same answer type and path as a non-accepted question; the core sees no refusal
        assert c.used == 2 and c.fenced == 0              # the core's own fence is empty: nothing distinguishes it
        assert o.judge_fenced_total() == 1
        assert set(r[1] for r in c.ledger.rows) == {"propose"}
        assert len(o.digests) == 2 and o.digests[0] == hashlib.sha256(b"\x01fenced").hexdigest()   # the digest is sha256(data), as the maker and the KH's lists define it
    finally:
        c.close()


def test_a_callable_fence_such_as_the_khs_script_is_used():
    asked = []

    def script(transport, data):
        asked.append((transport, data)); return data.endswith(b"!")

    o = make("f1", fence=script)
    try:
        assert o.answer([("tcp", b"\x01a!"), ("tcp", b"\x01a")]) == [False, True] and len(asked) == 2 and o.judge_fenced_total() == 1
    finally:
        o.close()


def test_fenced_item_on_an_unsupported_transport_does_not_raise():
    o = make("f1", fence=lambda transport, data: True)    # f1 has no udp matcher: the zero-message call returns E, the answer is still False
    try:
        assert o.answer([("udp", b"\x01x"), ("tcp", b"\x01y")]) == [False, False] and o.judge_fenced_total() == 2
    finally:
        o.close()


def test_e_on_a_supported_transport_raises_and_never_returns_false():
    o = make("bad")     # the stand-in answers E for 'bad' on tcp and udp, both of which its caps line declares
    try:
        for tr in ("tcp", "udp"):
            try:
                o.answer([(tr, b"\x01")])
            except O.CheckerError:
                continue
            raise AssertionError("E on a supported transport must raise, not return False")
    finally:
        o.close()


def test_other_transport_of_a_family_is_false_not_an_error():
    o = make("f1")
    try:
        assert o.answer([("udp", b"\x01x")]) == [False]
    finally:
        o.close()


def test_map_loader():
    m = O.load_map(b"# comment\n0a12656f\tdns\n14df4932\tntp\n")
    assert m == {"0a12656f": "dns", "14df4932": "ntp"}


class PchkOracleTests(unittest.TestCase):
    pass


for _name, _fn in sorted(list(globals().items())):
    if _name.startswith("test_") and callable(_fn):
        setattr(PchkOracleTests, _name, lambda self, f=_fn: f())


if __name__ == "__main__":
    unittest.main()
