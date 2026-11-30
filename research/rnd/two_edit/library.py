"""Cross-chain primitive library with a frequency prior (M12).

The leak checks (RESULTS_SELF_DONOR.md, PREREG_CROSS_DONOR_PAST.md) show that the donor covers that survive come
from OTHER chains: shared primitives such as checksum and XOR helpers. This script measures that transfer cleanly
and asks whether a cross-task frequency prior finds the fix sooner.

For a target task, the library is every atom and every rule found in the engines of OTHER chains (the target's own
chain is excluded, past and future). The candidate edits are those of cross_donor.candidates: append a library atom
to a target rule, or insert a library rule, copying any missing helper. Two orders over the same candidate set:
  plain: first appearance, donors in sorted task-id order (the cross_donor order);
  freq:  by the number of distinct other chains whose engines contain the atom or rule text, descending; ties keep
         the plain order.
For each order the rank of the first training pass is recorded, and its holdout result. Gain = log2 plain − log2 freq.

Reads per task: engine.py, probes, and chain from task.json. Never oracle.py, claims.json, INDEX.json or a sealed pool.
Holdout probes only score.
"""
import argparse
import ast
import json
import math
import os
import sys

import cross_donor as CD
import two_edit as TE

TA = CD.TA
CAP = CD.CAP


def engines(pool):
    out = []
    for tid in sorted(os.listdir(pool)):
        if not os.path.isfile(os.path.join(pool, tid, "engine.py")):
            continue
        with open(os.path.join(pool, tid, "task.json")) as f:
            ch = json.load(f).get("chain")
        with open(os.path.join(pool, tid, "engine.py")) as f:
            out.append((tid, ch, f.read()))
    return out


def texts(src):
    _, _, blocks = CD.module_parts(src)
    atoms, rules = set(), set()
    for b in blocks:
        iff = b.body[0]
        for a in (iff.test.values if isinstance(iff.test, ast.BoolOp) else [iff.test]):
            atoms.add(ast.unparse(a))
        rules.add(ast.unparse(b))
    return atoms, rules


def candidates(src, donor_srcs):
    """cross_donor.candidates, plus the atom or rule text each edit uses (for the frequency key)."""
    for kind, desc, esrc, added in CD.candidates(src, donor_srcs):
        yield kind, desc, esrc, added


def rule_text_of(esrc, src):
    """The inserted rule text: the try-block of esrc not present in src."""
    have = {ast.unparse(b) for b in CD.module_parts(src)[2]}
    new = [ast.unparse(b) for b in CD.module_parts(esrc)[2] if ast.unparse(b) not in have]
    return new[0] if new else None


def run_task(pool, tid, eng, freq_atoms, freq_rules):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    donors = [s for x, ch, s in eng if ch != chain]
    cand, seen = [], set()
    for kind, desc, esrc, added in candidates(t.src, donors):
        if esrc in seen:
            continue
        seen.add(esrc)
        if kind == "atom":
            key = len(freq_atoms.get(desc.split(" += ", 1)[1], set()) - {chain})
        else:
            rt = rule_text_of(esrc, t.src)
            key = len(freq_rules.get(rt, set()) - {chain}) if rt else 0
        cand.append((kind, desc, esrc, added, key))
    plain = list(range(len(cand)))
    freq = sorted(plain, key=lambda i: (-cand[i][4], i))
    memo = {}

    def ok(i):
        if i not in memo:
            memo[i] = False
            try:
                fn = TA._classify(cand[i][2])
                memo[i] = all(fn(m) == lab for m, lab in t.probes)
            except Exception:
                pass
        return memo[i]

    r = {"n_cand": len(cand)}
    for name, order in (("plain", plain), ("freq", freq)):
        hit = None
        for rank, i in enumerate(order[:CAP], 1):
            if ok(i):
                hit = (rank, i)
                break
        if hit is None:
            r[name] = {"train": False, "all": False, "rank": None, "capped": len(order) > CAP}
        else:
            rank, i = hit
            k = cand[i]
            r[name] = {"train": True, "all": TE.holdout_ok(d, k[2]), "rank": rank, "kind": k[0], "fix": k[1],
                       "helpers_added": k[3], "n_chains": k[4]}
    r["evaluated"] = len(memo)
    return r


def self_test():
    CD.self_test()
    print("library self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--prior")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    eng = engines(a.pool)
    freq_atoms, freq_rules = {}, {}
    for _, ch, s in eng:
        at, ru = texts(s)
        for x in at:
            freq_atoms.setdefault(x, set()).add(ch)
        for x in ru:
            freq_rules.setdefault(x, set()).add(ch)
    prior = json.load(open(a.prior))["tasks"]
    rows = {}
    for tid in sorted(prior):
        p = prior[tid]
        if p["single_all"] or p.get("two_all"):
            continue
        r = run_task(a.pool, tid, eng, freq_atoms, freq_rules)
        r["had_clean_partial"] = p["n_clean_partial"] > 0
        rows[tid] = r
        print(tid, json.dumps(r), flush=True)
    both = [r for r in rows.values() if r["plain"]["all"] and r["freq"]["all"]]
    gains = sorted(math.log2(r["plain"]["rank"]) - math.log2(r["freq"]["rank"]) for r in both)
    s = {"open_tasks": len(rows),
         "plain_all": sum(r["plain"]["all"] for r in rows.values()),
         "freq_all": sum(r["freq"]["all"] for r in rows.values()),
         "plain_train": sum(r["plain"]["train"] for r in rows.values()),
         "freq_train": sum(r["freq"]["train"] for r in rows.values()),
         "covered_both": len(both),
         "median_gain_bits": gains[len(gains) // 2] if gains else None,
         "mean_gain_bits": (sum(gains) / len(gains)) if gains else None,
         "freq_better": sum(g > 0 for g in gains), "freq_worse": sum(g < 0 for g in gains),
         "evaluated_total": sum(r["evaluated"] for r in rows.values())}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
