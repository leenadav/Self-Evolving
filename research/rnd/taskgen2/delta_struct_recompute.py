#!/usr/bin/env python3
"""Independent recompute of Delta_struct (implementation B: integer counting, no entropy formula).

Shares no code with delta_struct.py. It evaluates the label with its own evaluator, counts integer
co-occurrences n(z, y) over the enumerated space of size N, and computes each mutual information directly as
  I(Y; Z) = sum_{z,y} (n_zy / N) * log2(n_zy * N / (n_z * n_y)),
for Z = X_joint and Z = X_i. --check SPEC.json recomputes and compares against delta_struct.py's output
(loaded as a module, used only for the comparison; tolerance 1e-9 on every field). Usage: delta_struct_recompute.py SPEC.json [--check] | --self-test
Standard library only, Python 3.9 syntax.
"""
import argparse
import importlib.util
import json
import math
import sys
from collections import Counter
from pathlib import Path


def _rows(cards):
    # mixed-radix counter instead of itertools.product
    total = 1
    for c in cards:
        total *= c
    for idx in range(total):
        x, r = [], idx
        for c in reversed(cards):
            x.append(r % c)
            r //= c
        yield tuple(reversed(x))


def _label(lab, cards, x):
    vs = lab["vars"]
    t = lab["type"]
    if t == "parity":
        assert all(cards[v] == 2 for v in vs)
        return sum(x[v] for v in vs) % 2
    if t == "and":
        assert all(cards[v] == 2 for v in vs)
        return 1 if sum(x[v] for v in vs) == len(vs) else 0
    if t == "table":
        return lab["table"][",".join(str(x[v]) for v in vs)]
    raise ValueError(t)


def _mi(pairs, n):
    nzy = Counter(pairs)
    nz = Counter(z for z, _ in pairs)
    ny = Counter(y for _, y in pairs)
    s = 0.0
    for (z, y), c in nzy.items():
        s += (c / n) * math.log2(c * n / (nz[z] * ny[y]))
    return 0.0 if abs(s) < 1e-12 else s


def recompute(spec):
    cards = [int(c) for c in spec["features"]]
    lab = spec["label"]
    rows = [(x, _label(lab, cards, x)) for x in _rows(cards)]
    n = len(rows)
    i_joint = _mi(rows, n)
    i_single = [_mi([(x[i], y) for x, y in rows], n) for i in range(len(cards))]
    hy = -sum((c / n) * math.log2(c / n) for c in Counter(y for _, y in rows).values())
    m = max(i_single)
    k = len(lab["vars"])
    mps = None
    if k > 1:
        mps = 0.0
        for mask in range(1, 1 << len(cards)):  # bitmask walk, not combinations
            sel = [i for i in range(len(cards)) if mask >> i & 1]
            if len(sel) >= k:
                continue
            mps = max(mps, _mi([(tuple(x[i] for i in sel), y) for x, y in rows], n))
    d = i_joint - m
    return {"H_Y": 0.0 if abs(hy) < 1e-12 else hy, "I_joint": i_joint, "I_single": i_single,
            "max_proper_subset": mps, "max_single": m, "argmax_single": i_single.index(m), "delta_struct": 0.0 if abs(d) < 1e-12 else d}


def compare(a, b, tol=1e-9):
    bad = []
    for k in ("H_Y", "I_joint", "max_single", "delta_struct"):
        if abs(a[k] - b[k]) > tol:
            bad.append(k)
    if len(a["I_single"]) != len(b["I_single"]) or any(abs(p - q) > tol for p, q in zip(a["I_single"], b["I_single"])):
        bad.append("I_single")
    pa, pb = a.get("max_proper_subset"), b.get("max_proper_subset")
    if (pa is None) != (pb is None) or (pa is not None and abs(pa - pb) > tol):
        bad.append("max_proper_subset")
    if a["argmax_single"] != b["argmax_single"] and abs(a["I_single"][b["argmax_single"]] - a["max_single"]) > tol:
        bad.append("argmax_single")
    return bad


def _run_a(spec_path):
    # Loads implementation A only to compare outputs; B's computation above never calls into A.
    a_path = Path(__file__).resolve().with_name("delta_struct.py")
    sp = importlib.util.spec_from_file_location("delta_struct_impl_a", str(a_path))
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    with open(spec_path) as fh:
        return json.loads(json.dumps(mod.compute(json.load(fh))))


def _self_test():
    import tempfile
    cases = [
        ({"features": [2, 2], "label": {"type": "parity", "vars": [0, 1]}}, 1.0, 0.0),
        ({"features": [2, 2], "label": {"type": "and", "vars": [0, 1]}}, 0.5, 0.8112781244591328 - 0.5),
        ({"features": [2, 2, 2, 2], "label": {"type": "parity", "vars": [0, 2, 3]}}, 1.0, 0.0),
        ({"features": [2, 2, 2], "label": {"type": "and", "vars": [0, 1, 2]}}, None, None),
        ({"features": [3, 2, 2], "label": {"type": "table", "vars": [0, 1],
          "table": {"0,0": 0, "0,1": 1, "1,0": 1, "1,1": 0, "2,0": 1, "2,1": 1}}}, None, None),
    ]
    with tempfile.TemporaryDirectory() as td:
        for k, (spec, want_d, want_m) in enumerate(cases):
            b = recompute(spec)
            if spec["label"]["type"] == "parity" and len(spec["label"]["vars"]) > 1:
                assert b["max_proper_subset"] == 0.0, (k, b)
            if want_d is not None:
                assert abs(b["delta_struct"] - want_d) < 1e-9, (k, b)
                assert abs(b["max_single"] - want_m) < 1e-9, (k, b)
            p = Path(td) / f"s{k}.json"
            p.write_text(json.dumps(spec))
            a = _run_a(p)
            bad = compare(a, b)
            assert not bad, (k, bad, a, b)
        # the comparison must catch a disagreement
        b = recompute(cases[0][0])
        wrong = dict(b, delta_struct=b["delta_struct"] - 0.01)
        assert compare(wrong, b) == ["delta_struct"]
    print("delta_struct_recompute self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        _self_test()
        return 0
    if not a.spec:
        ap.error("SPEC.json or --self-test")
    with open(a.spec) as fh:
        b = recompute(json.load(fh))
    if a.check:
        bad = compare(_run_a(a.spec), b)
        print(json.dumps({"recompute": b, "mismatch": bad}, sort_keys=True))
        return 1 if bad else 0
    print(json.dumps(b, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
