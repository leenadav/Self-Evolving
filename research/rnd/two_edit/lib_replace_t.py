#!/usr/bin/env python3
"""Templated replacement (math lane, M12). Prereg: PREREG_LIB_REPLACE_T.md.

lib_replace.py replaces one atom by a library atom verbatim. Where the needed relation exists in the library only at
other offsets (e.g. the nibble relation `_u8(m, X) & 15 == _u8(m, Y) >> 4` at other X, Y), verbatim borrowing fails.
This operator borrows the relational FORM and re-instantiates its offsets: for a relational library atom (one that
reads the message at least twice) the offset slots are the integer second arguments of _u8/_u16le/_u16be/_u32le/
_u32be calls. When replacing atom a of rule r, the first slot takes an offset that a itself reads (same slot kind),
and every other slot ranges over 0..15. Order: library atoms by the number of other chains holding them, then the
target's sites in source order, then the instantiations in increasing offset order. Stop at the first training pass,
cap CAP checks. Targets: the open tasks left by lib_replace. Holdout only scores. Reads engine.py, probes and chain.

  python3 -B lib_replace_t.py run --pool DIR --open-from results/lib_replace.json --out results/lib_replace_t.json
"""
import argparse
import ast
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cross_donor as CD  # noqa: E402
import lib_lift as LL  # noqa: E402
import lib_replace as LR  # noqa: E402
import library as L  # noqa: E402
import rule_induce4 as R4  # noqa: E402
import two_edit as TE  # noqa: E402

TA = L.TA
CAP = 60000
READERS = {"_u8", "_u16le", "_u16be", "_u32le", "_u32be"}


def slots(node):
    return [n.args[1] for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id in READERS and len(n.args) > 1 and isinstance(n.args[1], ast.Constant)
            and isinstance(n.args[1].value, int)]


def instances(at, own_offsets):
    tree = ast.parse(at, mode="eval")
    sl = slots(tree)
    if not sl or not own_offsets:
        return []
    out, seen = [], set()
    for first in sorted(own_offsets):
        for rest in itertools.product(range(16), repeat=len(sl) - 1):
            for s, v in zip(sl, (first,) + rest):
                s.value = v
            txt = ast.unparse(tree)
            if txt not in seen:
                seen.add(txt)
                out.append(txt)
    return out


def run_task(pool, tid, eng):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, cnt = LL.atoms_by_freq(eng, chain)
    order = [a for a in order if R4.relational(a) and len(slots(ast.parse(a, mode="eval"))) <= 2]
    _, _, tb = CD.module_parts(t.src)
    site_atoms = {}
    for ri, b in enumerate(tb):
        test = b.body[0].test
        vals = test.values if isinstance(test, ast.BoolOp) else [test]
        for ai, v in enumerate(vals):
            site_atoms[(ri, ai)] = {s.value for s in slots(v)}
    checks, tried = 0, set()
    for at in order:
        for (ri, ai), own in site_atoms.items():
            for inst in instances(at, own):
                if (ri, ai, inst) in tried:
                    continue
                tried.add((ri, ai, inst))
                src = LR.replaced(t.src, ri, ai, inst, helpers[at])
                if src is None:
                    continue
                checks += 1
                if checks > CAP:
                    return {"train": False, "all": False, "checks": checks, "capped": True}
                try:
                    fn = TA._classify(src)
                    if all(fn(m) == lab for m, lab in t.probes):
                        return {"train": True, "all": TE.holdout_ok(d, src), "checks": checks, "capped": False,
                                "fix": "r%d.a%d := %s" % (ri, ai, inst), "from": at, "n_chains": len(cnt[at])}
                except Exception:
                    continue
    return {"train": False, "all": False, "checks": checks, "capped": False}


def self_test():
    v = instances("_u8(m, 6) & 15 == _u8(m, 5) >> 4", {13})
    assert "_u8(m, 13) & 15 == _u8(m, 11) >> 4" in v and len(v) == 16, v[:3]
    assert instances("_u8(m, 0) == 3", set()) == []
    print("lib_replace_t self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    eng = L.engines(a.pool)
    src = json.load(open(a.open_from))["tasks"]
    rows = {}
    for tid in sorted(src):
        if src[tid].get("all"):
            continue
        rows[tid] = run_task(a.pool, tid, eng)
        print(tid, json.dumps(rows[tid]), flush=True)
    tr = [r for r in rows.values() if r["train"]]
    s = {"tasks": len(rows), "train": len(tr), "all": sum(r["all"] for r in tr),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
         "capped": sum(r["capped"] for r in rows.values()), "checks": sum(r["checks"] for r in rows.values())}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
