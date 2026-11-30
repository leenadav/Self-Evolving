#!/usr/bin/env python3
"""Templated replacement without degenerate instances (math lane, M12). Prereg: PREREG_LIB_REPLACE_T2.md.

RESULTS_LIB_REPLACE_T.md, reading 4: re-instantiating a relational form can yield a tautology such as
`_u8(m, 12) == _u8(m, 12)`, which deletes an atom; the one holdout failure of lib_replace_t was such an instance.
This script runs lib_replace_t.py (imported unchanged: candidate set, order, cap, scoring) with one change: an
instance is dropped when some comparison in it has syntactically equal sides (ast.dump equal). Nothing else moves.

  python3 -B lib_replace_t2.py run --pool DIR --open-from results/lib_replace_t_shardK_in.json --out OUT
"""
import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_replace_t as T  # noqa: E402

_orig = T.instances


def degenerate(txt):
    for n in ast.walk(ast.parse(txt, mode="eval")):
        if isinstance(n, ast.Compare):
            sides = [n.left] + list(n.comparators)
            if any(ast.dump(a) == ast.dump(b) for a, b in zip(sides, sides[1:])):
                return True
    return False


def instances(at, own_offsets):
    return [x for x in _orig(at, own_offsets) if not degenerate(x)]


T.instances = instances


def self_test():
    assert degenerate("_u8(m, 12) == _u8(m, 12)")
    assert not degenerate("_u8(m, 12) == _u8(m, 11)")
    assert not degenerate("_u8(m, 13) & 15 == _u8(m, 13) >> 4")
    v = instances("_u8(m, 10) == _u8(m, 9)", {12})
    assert "_u8(m, 12) == _u8(m, 12)" not in v and len(v) == 15, v
    print("lib_replace_t2 self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    sys.exit(T.main())
