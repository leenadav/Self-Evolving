"""Lifted library atoms (M12): one borrowed atom appended to a SET of rules at once (pairs, then triples).

RESULTS_LIB_LIB.md found that all 18 two-library-edit fixes were the same borrowed atom on two sibling rules. They were
reached only where adding it to one rule was a clean partial. This operator adds the atom to every pair of rules, then
to every triple, directly, with no partial needed. Targets: the 33 demo tasks still open after lib_lib. Atoms come from
other chains only, in the library's frequency order (number of other chains holding the atom). Stop at the first
training pass, cap CAP checks. Holdout only scores. Reads only what library.py reads.
"""
import argparse
import ast
import itertools
import json
import os
import sys

import cross_donor as CD
import library as L
import two_edit as TE

TA = L.TA
CAP = 30000


def atoms_by_freq(eng, chain):
    cnt, helpers, first = {}, {}, {}
    for _, ch, s in eng:
        if ch == chain:
            continue
        _, dh, blocks = CD.module_parts(s)
        for b in blocks:
            iff = b.body[0]
            for a in (iff.test.values if isinstance(iff.test, ast.BoolOp) else [iff.test]):
                at = ast.unparse(a)
                cnt.setdefault(at, set()).add(ch)
                if at not in first:
                    first[at] = len(first)
                    helpers[at] = dh
    return sorted(cnt, key=lambda a: (-len(cnt[a]), first[a])), helpers, cnt


def lifted(src, at, rule_set, dh):
    tree, have, tb = CD.module_parts(src)
    new_names = []
    for ri in rule_set:
        t_if = tb[ri].body[0]
        if at in {ast.unparse(x) for x in (t_if.test.values if isinstance(t_if.test, ast.BoolOp) else [t_if.test])}:
            return None, None
        new = ast.parse(at, mode="eval").body
        if isinstance(t_if.test, ast.BoolOp):
            t_if.test.values.append(new)
        else:
            t_if.test = ast.BoolOp(op=ast.And(), values=[t_if.test, new])
    new_names = CD.add_helpers(tree, have, CD.calls(ast.parse(at, mode="eval").body), dh)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree), new_names


def run_task(pool, tid, eng):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    atoms, helpers, cnt = atoms_by_freq(eng, chain)
    n_rules = len(CD.module_parts(t.src)[2])
    checks, seen = 0, set()
    for size in (2, 3):
        for at in atoms:
            for rs in itertools.combinations(range(n_rules), size):
                src, added = lifted(t.src, at, rs, helpers[at])
                if src is None or src in seen:
                    continue
                seen.add(src)
                checks += 1
                if checks > CAP:
                    return {"train": False, "all": False, "checks": checks, "capped": True}
                try:
                    fn = TA._classify(src)
                    ok = all(fn(m) == lab for m, lab in t.probes)
                except Exception:
                    ok = False
                if ok:
                    return {"train": True, "all": TE.holdout_ok(d, src), "checks": checks, "capped": False,
                            "atom": at, "rules": list(rs), "n_chains": len(cnt[at]), "helpers_added": added}
    return {"train": False, "all": False, "checks": checks, "capped": False}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        CD.self_test()
        print("lib_lift self-test: ok")
        return 0
    prev = json.load(open(a.open_from))["tasks"]
    eng = L.engines(a.pool)
    logf = a.out + ".log"
    done = {}
    if os.path.exists(logf):
        for line in open(logf):
            p = line.split(" ", 1)
            if len(p) == 2 and p[0].startswith("t"):
                done[p[0]] = json.loads(p[1])
    log = open(logf, "a")
    for tid in sorted(prev):
        if prev[tid]["all"] or tid in done:
            continue
        done[tid] = run_task(a.pool, tid, eng)
        print(tid, json.dumps(done[tid]), file=log, flush=True)
    tr = [r for r in done.values() if r["train"]]
    s = {"tasks": len(done), "train": len(tr), "all": sum(r["all"] for r in tr),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
         "capped": sum(r["capped"] for r in done.values()), "checks": sum(r["checks"] for r in done.values())}
    json.dump({"summary": s, "tasks": done}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s), file=log, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
