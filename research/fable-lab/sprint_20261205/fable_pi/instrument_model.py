#!/usr/bin/env python3
"""Exact check of T1' (THEORY.md): verification-type checks reach B candidates, observation-type checks reach
up to the product of their outcome alphabets.

World: a program with M guard sites, guard i is `x_i <= c_i`; an input is accepted iff every guard passes.
A knockout tightens one constant c_j to c_j - d. The learner sees the knocked-out program and labelled positives
(inputs the original accepts; labels are supplied). Candidate space: every (site, constant) single edit, N = M*V.

Engine VERIFY: tests candidates one at a time (pass = the edited program accepts every positive), in a fixed
               order that does not depend on the readings. One test = one check.
Engine OBSERVE: one probe (one check) records, for every site, the largest x_i over the positives that the
               knocked-out program rejects at that site. Decoding gives the site and the tightest constant S.
               The loosest constant G comes from the domain (no labelled negative reaches the guard).
               Exact identification then needs lawful queries inside (S, G]; without them the claim is CLASS[S,G].

Deterministic, standard library only.  Run: python3 instrument_model.py  (writes instrument_results.json)
"""
import hashlib
import json
import math
import os

M, V, NPOS, BUDGET = 8, 256, 40, 64


def h64(*xs):
    return int.from_bytes(hashlib.sha256(repr(xs).encode()).digest()[:8], "big")


def make_world(seed):
    consts = [32 + h64("c", seed, i) % (V - 64) for i in range(M)]
    pos = []
    k = 0
    while len(pos) < NPOS:  # positives sampled below each bound, so the bound itself is rarely hit
        x = tuple(h64("x", seed, k, i) % (consts[i] + 1) for i in range(M))
        pos.append(x)
        k += 1
    return consts, pos


def accepts(consts, x):
    return all(a <= c for a, c in zip(x, consts))


def run(seeds=40):
    rows = []
    for seed in range(seeds):
        consts, pos = make_world(seed)
        order = sorted(((i, v) for i in range(M) for v in range(V)), key=lambda e: h64("ord", seed, e))
        for j in range(M):
            for d in (1, 4, 16):
                ko = list(consts)
                ko[j] = consts[j] - d
                failing = [x for x in pos if not accepts(ko, x)]
                if not failing:
                    rows.append({"observable": False})
                    continue
                # VERIFY: first candidate in the fixed order that accepts every positive
                cost_v, first = None, None
                for n, (i, v) in enumerate(order, 1):
                    cand = list(ko)
                    cand[i] = v
                    if all(accepts(cand, x) for x in pos):
                        cost_v, first = n, (i, v)
                        break
                # OBSERVE: one probe; reading = per-site max over positives rejected at that site
                reading = tuple(max([x[i] for x in failing if x[i] > ko[i]], default=-1) for i in range(M))
                sites = [i for i in range(M) if reading[i] >= 0]
                site = sites[0]
                S, G = reading[site], V - 1
                band = G - S + 1
                rows.append({"observable": True, "cost_verify": cost_v,
                             "verify_exact": first == (j, consts[j]), "verify_site_ok": first[0] == j,
                             "obs_site_ok": sites == [j], "obs_class_contains_truth": S <= consts[j] <= G,
                             "S_equals_truth": S == consts[j], "band": band,
                             "queries_if_band_lawful": math.ceil(math.log2(band)) if band > 1 else 0,
                             "bits_before": math.log2(M * V), "bits_after": math.log2(band)})
    obs = [r for r in rows if r["observable"]]
    n = len(obs)
    return {
        "candidate_space": M * V, "budget": BUDGET, "knockouts": len(rows), "observable_on_positives": n,
        "VERIFY": {
            "solved_dev_within_budget": sum(r["cost_verify"] <= BUDGET for r in obs),
            "mean_checks_to_first_dev_pass": round(sum(r["cost_verify"] for r in obs) / n, 2),
            "max_checks": max(r["cost_verify"] for r in obs),
            "first_dev_pass_is_exact_inverse": sum(r["verify_exact"] for r in obs),
            "first_dev_pass_at_right_site": sum(r["verify_site_ok"] for r in obs),
        },
        "OBSERVE": {
            "checks_for_probe": 1,
            "site_decoded_uniquely": sum(r["obs_site_ok"] for r in obs),
            "class_contains_truth": sum(r["obs_class_contains_truth"] for r in obs),
            "tightest_S_equals_truth": sum(r["S_equals_truth"] for r in obs),
            "typed_EXACT_without_band_queries": sum(r["band"] == 1 for r in obs),
            "max_total_checks_if_band_lawful": 1 + max(r["queries_if_band_lawful"] for r in obs),
            "mean_bits_before_probe": round(sum(r["bits_before"] for r in obs) / n, 2),
            "mean_bits_after_probe": round(sum(r["bits_after"] for r in obs) / n, 2),
            "probe_real_cost_values_recorded_per_gap": M * NPOS,
        },
    }


if __name__ == "__main__":
    res = run()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "instrument_results.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    print(json.dumps(res, indent=1, sort_keys=True))
