#!/usr/bin/env python3
"""Host-typed refit, extended to offset shifts and enum extensions (math lane, M12/M13). Prereg: PREREG_HOST_REFIT_EXT.md.

host_refit_mask.py (imported; its constant and mask refits, cleanliness check, composition and scoring are unchanged)
abstains when the blocking atom `A == c` has a CONSTANT right side and A takes more than 3 values on the label's
training probes. Two further host-typed refits are tried there, in this order:
  (a) OFFSET SHIFT: A holds exactly one reader call (_u8/_u16le/_u16be/_u32le/_u32be) with a constant offset o.
      For every o' in 0..31, o' != o, rewrite the offset and keep the atom when `A' == c` holds on every training probe
      labelled L. If exactly one o' survives, the atom becomes `A' == c` (the field moved). Otherwise go to (b).
  (b) ENUM EXTENSION: S = the values of A on the training probes labelled L. If |S| <= 8 and the Good-Turing estimate
      of the unseen mass, N1/n (N1 = values seen exactly once, n = probes labelled L), is at most 0.05, the atom
      becomes `A in S` (the stage added values). Otherwise abstain.
Only the host atom and labelled training probes are read; no library. Holdout probes only score.

  python3 -B host_refit_ext.py run --pool DIR --anatomy results/open_anatomy.json --out OUT
"""
import ast
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import host_refit as H  # noqa: E402
import host_refit_mask as HM  # noqa: E402  (installs the mask refit as H.refit)

_mask_refit = H.refit
OMAX, SMAX, GT = 32, 8, 0.05


def find_block(src, lab, missed):
    ns = H.helper_ns(src)
    st = H.rule_sites(src, lab)
    hits = [(ri, ai, v) for ri, ai, v in st
            if all(H.ev(ast.unparse(v), ns, m) in (False, None) for m in missed)
            and all(all(H.ev(ast.unparse(w), ns, m) for r2, a2, w in st if (r2, a2) != (ri, ai) and r2 == ri)
                    for m in missed)]
    return (hits[0], ns) if len(hits) == 1 else (None, ns)


def readers(node):
    return [n for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id in HM.__dict__.get("READERS", {"_u8", "_u16le", "_u16be", "_u32le", "_u32be"})
            and len(n.args) > 1 and isinstance(n.args[1], ast.Constant) and isinstance(n.args[1].value, int)]


def refit(src, probes, lab, missed):
    fx, why = _mask_refit(src, probes, lab, missed)
    if fx is not None:
        return fx, why
    blk, ns = find_block(src, lab, missed)
    if blk is None:
        return None, why
    ri, ai, v = blk
    if not (isinstance(v, ast.Compare) and len(v.ops) == 1 and isinstance(v.ops[0], ast.Eq)
            and isinstance(v.comparators[0], ast.Constant)):
        return None, why
    pos = [m for m, y in probes if y == lab]
    rd = readers(v.left)
    if len(rd) == 1:
        o = rd[0].args[1].value
        ok = []
        for o2 in range(OMAX):
            if o2 == o:
                continue
            rd[0].args[1].value = o2
            txt = ast.unparse(v)
            if all(H.ev(txt, ns, m) is True for m in pos):
                ok.append(txt)
        rd[0].args[1].value = o
        if len(ok) == 1:
            return (ri, ai, ok[0]), None
    A = ast.unparse(v.left)
    vals = [H.ev(A, ns, m) for m in pos]
    if None in vals:
        return None, why + "; enum unreadable"
    c = collections.Counter(vals)
    n1 = sum(1 for x in c.values() if x == 1)
    if len(c) > SMAX or n1 / len(vals) > GT:
        return None, "%s; enum |S|=%d N1/n=%.2f" % (why, len(c), n1 / len(vals))
    return (ri, ai, "%s in (%s)" % (A, ", ".join(map(str, sorted(c))))), None


H.refit = refit


def self_test():
    src = ("LABELS = ('a', 'unknown')\n\ndef _u8(m, o):\n    if o >= len(m):\n        raise IndexError(o)\n"
           "    return m[o]\n\ndef classify(m):\n    try:\n        if _u8(m, 0) == 1 and _u8(m, 1) == 7:\n"
           "            return 'a'\n    except IndexError:\n        pass\n    return 'unknown'\n")
    pr = [(bytes([1, v, 7, 0]), "a") for v in (0, 9, 20, 33, 40)]
    fx, _ = refit(src, pr, "a", [p[0] for p in pr])
    assert fx == (0, 1, "_u8(m, 2) == 7"), fx
    pr2 = [(bytes([1, v, v, 0]), "a") for v in (7, 8, 9, 7, 8, 9, 7, 8, 9, 7, 8, 9)]
    fx2, _ = refit(src, pr2, "a", [p[0] for p in pr2 if p[0][1] != 7])
    assert fx2 is None or "in (" in fx2[2], fx2
    print("host_refit_ext self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    sys.exit(H.main())
