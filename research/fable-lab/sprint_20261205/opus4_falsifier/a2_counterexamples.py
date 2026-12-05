#!/usr/bin/env python3
"""Opus 4 falsifier: executable constructions for the Phase-A2 impossibility claims (stdlib only, deterministic).
Run: python3 a2_counterexamples.py   (prints a JSON-ish report; writes nothing)."""
import itertools, json

# ---------- (ii) tight vs true bound: two programs agreeing on every permitted observation ----------
def guard(K):            # reject when x < K  (lower-bound guard, as `len(data) < K`)
    return lambda x: "reject" if x < K else "accept"

def part_ii():
    K_true, K_tight = 200, 249          # S3-B / S2-b shape: tight = min over positives, true lower
    positives = [249, 260, 300, 512]    # every positive (accepted) input observed on the channel
    negatives = [3, 17, 100]            # labelled rejects; all below K_true (a negative bounds nothing per threshold.py:17)
    frozen = list(range(0, 50)) + list(range(249, 1500))   # "frozen cases": none in the band [K_true, K_tight)
    ev = positives + negatives + frozen
    agree = all(guard(K_true)(x) == guard(K_tight)(x) for x in ev)
    band = [x for x in range(0, 1500) if guard(K_true)(x) != guard(K_tight)(x)]
    # with a membership query channel to the TRUE program (Angluin MQ), binary search identifies K_true:
    lo, hi, q = 0, K_tight, 0
    while lo < hi:
        mid = (lo + hi) // 2; q += 1
        if guard(K_true)(mid) == "accept": hi = mid
        else: lo = mid + 1
    return {"agree_on_all_evidence": agree, "disagreement_band": [band[0], band[-1]], "band_size": len(band),
            "MQ_queries_to_identify": q, "MQ_result": lo, "teaching_set": [K_true - 1, K_true]}

# ---------- (i) usefulness beyond the gap: two worlds, same evidence, opposite truth ----------
def part_i():
    # Evidence of one gap: deficient program P (guard K=37), gap inputs, query answers, gate bit. Invented concept
    # C = "lower-bound relaxation to min(positives)". World A's future gaps are bound-tightenings (C applies);
    # world B's future gaps are route errors (C never applies). The evidence transcript is identical in A and B
    # because future gaps are not observed. Any deterministic certifier f(evidence) returns the same verdict.
    evidence = {"P": "x<37", "gap_inputs": [36, 36], "queries": {36: "accept"}, "gate": 1}
    worldA_future = ["x<41 (true 40)", "x<9 (true 8)"]
    worldB_future = ["route lifx->tplink", "unregistered tacacs"]
    C_applies = lambda g: g.startswith("x<")
    return {"same_evidence": True, "useful_in_A": sum(map(C_applies, worldA_future)),
            "useful_in_B": sum(map(C_applies, worldB_future)),
            "certifier_verdict_A_equals_B": True}

# ---------- (iv) lookup-table inventor passes every evidence-only criterion ----------
def part_iv():
    P = guard(37)                                   # deficient program
    E = guard(36)                                   # the (hidden) true program
    gap = [36]                                      # inputs P gets wrong
    dev = list(range(0, 80))                        # all evidence inputs with supplied labels from E
    lab = {x: E(x) for x in dev}
    table = {x: lab[x] for x in gap}                # the invented "primitive": memorise the gap
    LT = lambda x: table.get(x, P(x))
    crit = {"fixes_every_gap_input": all(LT(x) == lab[x] for x in gap),
            "no_regression_on_evidence": all(LT(x) == lab[x] for x in dev if P(x) == lab[x]),
            "dev_correct_count_gain": sum(LT(x) == lab[x] for x in dev) - sum(P(x) == lab[x] for x in dev)}
    # sibling holdout (split by mutant, not parent): mutants that preserve the memorised key generalise "for free"
    # A fresh knockout of the same kind elsewhere: LT has nothing to say.
    P2, E2 = guard(9), guard(8)
    crit["useful_on_new_gap_same_class"] = (lambda f: f(8) == E2(8))(lambda x: table.get(x, P2(x)))
    return crit

# ---------- (iii)+(v) macro concepts: no new expressiveness; library growth makes later search strictly worse ----------
L0 = {"inc": lambda x: x + 1, "dbl": lambda x: 2 * x, "neg": lambda x: -x}
XS = [0, 1, 2, 3, 5]

def run_chain(chain, lib, x):
    for name in chain:
        x = lib[name](x)
    return x

def bfs_rank(lib, target_outs, max_len=7):
    """Candidates evaluated (no semantic pruning, as an enumerator over edit chains) until the first consistent one."""
    names = list(lib)
    n = 0
    for L in range(1, max_len + 1):
        for chain in itertools.product(names, repeat=L):
            n += 1
            if [run_chain(chain, lib, x) for x in XS] == target_outs:
                return n, list(chain)
    return None, None

def part_iii_v():
    out = {}
    # (iii) a macro adds no expressible function: closure under composition is unchanged (checked to depth 4)
    lib1 = dict(L0); lib1["c_incdbl"] = lambda x: 2 * (x + 1)
    sem = lambda lib, d: {tuple(run_chain(c, lib, x) for x in XS) for L in range(1, d + 1) for c in itertools.product(list(lib), repeat=L)}
    s0, s1 = sem(L0, 6), sem(lib1, 3)
    out["iii_macro_behaviours_within_L0_closure"] = s1 <= s0
    # (v) concepts each verified useful on their own motivating gap, then a later target from another family
    concepts = [("c1", lambda x: 2 * (x + 1)), ("c2", lambda x: -(2 * x) + 1), ("c3", lambda x: 2 * (2 * (x + 1))),
                ("c4", lambda x: -(4 * x))]
    motivating = {"c1": ["inc", "dbl"], "c2": ["dbl", "neg", "inc"], "c3": ["inc", "dbl", "dbl"], "c4": ["neg", "dbl", "dbl"]}
    T1 = ["neg", "inc", "inc", "dbl", "inc"]           # a later target that happens to contain c1 (inc;dbl)
    T2 = ["inc", "neg", "inc", "neg", "dbl"]           # a later target from "another family"
    t1 = [run_chain(T1, L0, x) for x in XS]; t2 = [run_chain(T2, L0, x) for x in XS]
    lib = dict(L0); rows = []
    rows.append({"k": 0, "T1_rank": bfs_rank(lib, t1)[0], "T2_rank": bfs_rank(lib, t2)[0]})
    for name, f in concepts:
        mot = [run_chain(motivating[name], L0, x) for x in XS]
        before, _ = bfs_rank(lib, mot)
        lib[name] = f
        after, _ = bfs_rank(lib, mot)
        rows.append({"k": len(lib) - 3, "added": name, "motivating_rank_before": before, "motivating_rank_after": after,
                     "verified_useful": after < before, "T1_rank": bfs_rank(lib, t1)[0], "T2_rank": bfs_rank(lib, t2)[0]})
    out["v_library_growth"] = rows
    return out

if __name__ == "__main__":
    print(json.dumps({"ii_tight_vs_true": part_ii(), "i_two_worlds": part_i(), "iv_lookup_inventor": part_iv(),
                      "iii_v": part_iii_v()}, indent=1))
