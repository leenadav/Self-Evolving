"""Tests of the protocol checker source loader (adapter/pchk/loader.py) on SYNTHETIC rows and a synthetic split. python3 -B tests/test_pchk_loader.py"""
import hashlib
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from adapter.pchk import loader as L


def setup():
    lab = {"A": "famA", "B": "famB", "F": "famF", "Z": "other"}
    tk = {k: L.tok(v) for k, v in lab.items()}
    L.SEL_DESIGN, L.SEL_FINAL = (tk["A"], tk["B"]), (tk["F"],)
    msgs = {"a1": b"a-one", "a2": b"a-two", "a3": b"a-three", "a1dup": b"a-one", "b1": b"b-one", "b2": b"b-two", "f1": b"f-one", "z1": b"z-one", "a4": b"a-four"}
    rows = [dict(label=lab[k[0].upper()], hex=msgs[k].hex(), transport="tcp") for k in msgs]
    dg = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
    split = {tk["A"]: dict(message_unit={dg(msgs["a1"]): "u1", dg(msgs["a2"]): "u2", dg(msgs["a3"]): "u3"}, unit_half={"u1": "train", "u2": "test", "u3": "train"}),
             tk["B"]: dict(message_unit={dg(msgs["b1"]): "v1", dg(msgs["b2"]): "v2"}, unit_half={"v1": "train", "v2": "test"})}
    return rows, split, tk, msgs, dg


def test_train_half_only_and_counts():
    rows, split, tk, msgs, dg = setup()
    items, cnt = L.load(rows, split)
    assert [m[1] for m in items[tk["A"]]] == sorted([msgs["a1"], msgs["a3"]], key=dg)
    assert [m[1] for m in items[tk["B"]]] == [msgs["b1"]]
    a = cnt[tk["A"]]
    assert (a["rows"], a["distinct"], a["train"], a["test"], a["unsplit"]) == (5, 4, 2, 1, 1)          # a4 is in no unit: counted, never passed on
    assert cnt["_all"] == dict(rows=9, final_refused=1, other_label=1, design_rows=7)
    for lst in items.values():
        assert all(m[1] not in (msgs["a2"], msgs["b2"], msgs["f1"], msgs["z1"]) for m in lst)         # no test-half, SEL-FINAL or other-label byte


def test_final_equal_drop_and_confirm_base():
    rows, split, tk, msgs, dg = setup()
    items, cnt = L.load(rows, split)
    kept, dropped = L.drop_final_equal(items, {dg(msgs["a1"])})
    assert dropped[tk["A"]] == 1 and dropped[tk["B"]] == 0 and [m[1] for m in kept[tk["A"]]] == [msgs["a3"]]
    base = L.confirm_base(kept, tk["A"])
    assert [t for t, _ in base] == [tk["B"]]
    lines = L.counts_line(cnt, dropped)
    assert "final-equal dropped 1 train left 1" in lines[0]


def test_wrong_files_are_refused():
    for fn, arg in ((L.rows_of, b"not the registered file\n"), (L.split_of, b"{}")):
        try:
            fn(arg)
        except SystemExit:
            continue
        raise AssertionError("a file with an unregistered sha256 must be refused")


class PchkLoaderTests(unittest.TestCase):
    def setUp(self):
        self._saved = (L.SEL_DESIGN, L.SEL_FINAL)

    def tearDown(self):
        L.SEL_DESIGN, L.SEL_FINAL = self._saved


for _name, _fn in sorted(list(globals().items())):
    if _name.startswith("test_") and callable(_fn):
        setattr(PchkLoaderTests, _name, lambda self, f=_fn: f())

_ = json
if __name__ == "__main__":
    unittest.main()
