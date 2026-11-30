#!/usr/bin/env python3
"""Exact random-order null for the frequency prior of library.py (M12). Prereg: PREREG_LIB_NULL.md.

library.py compared the frequency order with the plain (first-appearance) order, which is arbitrary and may be
unusually bad. This script evaluates EVERY candidate of library.py's candidate set on the tasks the frequency order
covered (train), so that the uniform random order has an exact expected rank, E = (N+1)/(h+1) for N candidates of
which h pass training. It also gives the frequency order with ties broken at random (exact expectation), the
holdout rate of an arbitrary training-passing candidate, and the AUC of the frequency key for passing.

Candidate set, key and evaluation are library.py's, imported unchanged. Reads per task: engine.py, probes and chain
of the public demo pool only; never oracle.py, claims.json, INDEX.json or a sealed pool. Holdout probes only score.

  python3 -B lib_null.py run --pool DIR --library results/library.json --out results/lib_null.json
  python3 -B lib_null.py --self-test
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import library as L  # noqa: E402

TA, TE = L.TA, L.TE


def expected_first(groups):
    """groups: list of (size, passes) in order, ties random within a group. Exact expected rank of the first pass."""
    before = 0
    for n, h in groups:
        if h:
            return before + (n + 1) / (h + 1)
        before += n
    return None


def auc(keys_pass, keys_fail):
    if not keys_pass or not keys_fail:
        return None
    fs = sorted(keys_fail)
    import bisect
    s = 0.0
    for k in keys_pass:
        lo, hi = bisect.bisect_left(fs, k), bisect.bisect_right(fs, k)
        s += lo + 0.5 * (hi - lo)
    return s / (len(keys_pass) * len(fs))


def run_task(pool, tid, eng, fa, fr):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    donors = [s for x, ch, s in eng if ch != chain]
    cand, seen = [], set()
    for kind, desc, esrc, added in L.candidates(t.src, donors):
        if esrc in seen:
            continue
        seen.add(esrc)
        if kind == "atom":
            key = len(fa.get(desc.split(" += ", 1)[1], set()) - {chain})
        else:
            rt = L.rule_text_of(esrc, t.src)
            key = len(fr.get(rt, set()) - {chain}) if rt else 0
        cand.append((kind, desc, esrc, key))
    passes = []
    for c in cand:
        ok = False
        try:
            fn = TA._classify(c[2])
            ok = all(fn(m) == lab for m, lab in t.probes)
        except Exception:
            pass
        passes.append(ok)
    n, h = len(cand), sum(passes)
    freq = sorted(range(n), key=lambda i: (-cand[i][3], i))
    freq_rank = next((r for r, i in enumerate(freq, 1) if passes[i]), None)
    keys = sorted({c[3] for c in cand}, reverse=True)
    groups = [(sum(1 for c in cand if c[3] == k), sum(1 for c, p in zip(cand, passes) if c[3] == k and p)) for k in keys]
    hold = [TE.holdout_ok(d, cand[i][2]) for i in range(n) if passes[i]]
    top_k = next((k for k, (_, hh) in zip(keys, groups) if hh), None)
    hold_top = [TE.holdout_ok(d, cand[i][2]) for i in range(n) if passes[i] and cand[i][3] == top_k]
    return {"n_cand": n, "h": h, "h_all": sum(hold), "e_uniform": (n + 1) / (h + 1) if h else None,
            "freq_rank": freq_rank, "e_freq_tierandom": expected_first(groups),
            "holdout_frac_all_passing": (sum(hold) / h) if h else None,
            "holdout_frac_top_group": (sum(hold_top) / len(hold_top)) if hold_top else None,
            "auc_key": auc([c[3] for c, p in zip(cand, passes) if p], [c[3] for c, p in zip(cand, passes) if not p]),
            "freq_first_all": TE.holdout_ok(d, cand[freq[freq_rank - 1]][2]) if freq_rank else None}


def self_test():
    assert expected_first([(4, 0), (3, 1)]) == 4 + 2.0
    assert expected_first([(9, 9)]) == 1.0
    assert auc([2, 2], [1, 1]) == 1.0 and auc([1], [1]) == 0.5
    print("lib_null self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--library")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    eng = L.engines(a.pool)
    fa, fr = {}, {}
    for _, ch, s in eng:
        at, ru = L.texts(s)
        for x in at:
            fa.setdefault(x, set()).add(ch)
        for x in ru:
            fr.setdefault(x, set()).add(ch)
    lib = json.load(open(a.library))["tasks"]
    rows = {}
    for tid in sorted(lib):
        if not lib[tid]["freq"]["train"]:
            continue
        r = run_task(a.pool, tid, eng, fa, fr)
        rows[tid] = r
        print(tid, json.dumps(r), flush=True)
    rs = list(rows.values())
    gu = sorted(math.log2(r["e_uniform"] / r["freq_rank"]) for r in rs)
    gt = sorted(math.log2(r["e_uniform"] / r["e_freq_tierandom"]) for r in rs)
    hp = sum(r["h"] for r in rs)
    aucs = sorted(r["auc_key"] for r in rs if r["auc_key"] is not None)
    s = {"tasks": len(rs),
         "freq_beats_uniform": sum(r["freq_rank"] < r["e_uniform"] for r in rs),
         "median_gain_vs_uniform_bits": gu[len(gu) // 2] if gu else None,
         "tierandom_beats_uniform": sum(r["e_freq_tierandom"] <= r["e_uniform"] for r in rs),
         "median_gain_tierandom_vs_uniform_bits": gt[len(gt) // 2] if gt else None,
         "pooled_holdout_frac_all_passing": (sum(r["h_all"] for r in rs) / hp) if hp else None,
         "freq_first_holdout": sum(bool(r["freq_first_all"]) for r in rs),
         "median_auc_key": aucs[len(aucs) // 2] if aucs else None,
         "evaluated_total": sum(r["n_cand"] for r in rs)}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
