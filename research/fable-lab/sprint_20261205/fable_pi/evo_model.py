#!/usr/bin/env python3
"""PI reference model for the 5 Dec 2026 sprint: executable checks of the theorems in THEORY.md.

Deterministic, standard library only, no network, no LLM.
Run:  python3 evo_model.py        (prints a summary and writes results.json beside this file)

The model is abstract on purpose: a task has a finite candidate universe U (think: all single edits of a
program), a hidden valid target u*, and the engine pays 1 per candidate test. A state of the engine is a
deterministic test order. Everything the sprint calls "concept", "operator" or "schema" is a generator that
reorders tests. The checks below are about what reordering can and cannot buy.
"""
import hashlib
import itertools
import json
import math
import os
from fractions import Fraction


def h64(*xs):
    return int.from_bytes(hashlib.sha256(repr(xs).encode()).digest()[:8], "big")


def shuffled(seq, *key):
    """A fixed pseudo-random order that depends only on the key (no global state)."""
    return sorted(seq, key=lambda e: h64(key, e))


# --------------------------------------------------------------------------------------------------
# Scheduler: earliest-virtual-deadline dovetailing (T5). The k-th test of generator g has deadline k/w_g.
# --------------------------------------------------------------------------------------------------
def edf_dovetail(gens, weights, is_valid, budget=None, record=None):
    """gens: candidate sequences; weights: Fractions with sum <= 1. A candidate already tested is skipped
    at no charge. Returns (cost, winner_index or None, found)."""
    n = [0] * len(gens)
    t = 0
    seen = set()
    while True:
        best = None
        for g, seq in enumerate(gens):
            if n[g] >= len(seq) or weights[g] == 0:
                continue
            dl = Fraction(n[g] + 1) / weights[g]
            if best is None or dl < best[0]:
                best = (dl, g)
        if best is None:
            return t, None, False
        g = best[1]
        u = gens[g][n[g]]
        n[g] += 1
        if u in seen:
            continue
        seen.add(u)
        t += 1
        if record is not None:
            record.append(u)
        if is_valid(u):
            return t, g, True
        if budget is not None and t >= budget:
            return t, None, False


def check_dovetail_bound(trials=400):
    """T5: cost <= min_g ceil(rank_g / w_g) for every generator that contains the target."""
    worst_ratio = Fraction(0)
    violations = 0
    for s in range(trials):
        m = 2 + h64("m", s) % 4
        universe = list(range(60))
        gens = [shuffled(universe, "g", s, g)[: 10 + h64("len", s, g) % 50] for g in range(m)]
        raw = [1 + h64("w", s, g) % 7 for g in range(m)]
        tot = sum(raw) + h64("slack", s) % 3
        weights = [Fraction(r, tot) for r in raw]
        target = universe[h64("t", s) % len(universe)]
        cost, _, found = edf_dovetail(gens, weights, lambda u: u == target)
        bounds = [math.ceil(Fraction(seq.index(target) + 1) / w) for seq, w in zip(gens, weights) if target in seq]
        if not bounds:
            continue
        b = min(bounds)
        if not found or cost > b:
            violations += 1
        worst_ratio = max(worst_ratio, Fraction(cost, b))
    return {"trials": trials, "violations": violations, "worst_cost_over_bound": float(worst_ratio)}


# --------------------------------------------------------------------------------------------------
# World: candidates are attribute tuples; a mechanism is a pattern (None = wildcard); a schema is a pattern.
# --------------------------------------------------------------------------------------------------
def universe(doms):
    return list(itertools.product(*[range(d) for d in doms]))


def match(p, u):
    return all(a is None or a == b for a, b in zip(p, u))


def lgg(p, u):
    return tuple(a if a == b else None for a, b in zip(p, u))


def psize(p, doms):
    return math.prod(d for a, d in zip(p, doms) if a is None)


class Engine:
    """Generic generator plus a library of schemas. mode:
    'generic'   no library
    'lgg'       conservative least-general-generalisation with a rank cap; the library as a whole gets eps
    'memorize'  keeps every solved target as its own generator, all generators unweighted (no cap)"""

    def __init__(self, doms, mode, eps=Fraction(1, 2), rmax=64, use_signature=True):
        self.doms, self.mode, self.eps, self.rmax, self.use_signature = doms, mode, eps, rmax, use_signature
        self.lib = []
        self.merges = 0
        self.created = 0

    def plan(self, generic_order):
        if self.mode == "generic" or not self.lib:
            return [generic_order], [Fraction(1)]
        if self.mode == "memorize":
            gens = [generic_order] + [[u for u in generic_order if match(p, u)] for p in self.lib]
            return gens, [Fraction(1, len(gens))] * len(gens)
        lib_seq = []
        for p in self.lib:
            lib_seq.extend(u for u in generic_order if match(p, u))
        return [generic_order, lib_seq], [1 - self.eps, self.eps]

    def covered(self, u):
        return any(match(p, u) for p in self.lib)

    def solve(self, generic_order, target, record=None):
        gens, weights = self.plan(generic_order)
        cost, _, found = edf_dovetail(gens, weights, lambda u: u == target, record=record)
        assert found
        return cost

    def learn(self, u):
        if self.mode == "generic" or self.covered(u):
            return
        if self.mode == "memorize":
            self.lib.append(tuple(u))
            self.created += 1
            return
        best = None
        for i, p in enumerate(self.lib):
            if self.use_signature and p[0] != u[0]:
                continue
            q = lgg(p, u)
            s = psize(q, self.doms)
            if s <= self.rmax and (best is None or s < best[0]):
                best = (s, i, q)
        if best is None:
            self.lib.insert(0, tuple(u))
            self.created += 1
        else:
            self.lib[best[1]] = best[2]
            self.merges += 1


def run_world(doms, mechanisms, T, mode, seed, eps=Fraction(1, 2), rmax=64, use_signature=True, picker="hash"):
    U = universe(doms)
    eng = Engine(doms, mode, eps, rmax, use_signature)
    costs, uncovered = [], 0
    for t in range(T):
        order = shuffled(U, "ctx", seed, t)
        if picker == "hash":
            k = h64("mech", seed, t) % len(mechanisms)
            inst = [u for u in order if match(mechanisms[k], u)]
            target = inst[h64("inst", seed, t) % len(inst)]
        elif picker == "worst_in_class":  # adversary restricted to the K mechanisms: an uncovered instance if any
            pool = [u for u in order if any(match(m, u) for m in mechanisms)]
            unc = [u for u in pool if not eng.covered(u)]
            target = (unc or pool)[h64("inst", seed, t) % len(unc or pool)]
        else:  # unrestricted adversary: the last candidate the engine would test
            rec = []
            gens, weights = eng.plan(order)
            edf_dovetail(gens, weights, lambda u: False, record=rec)
            target = rec[-1]
        if mode != "generic" and not eng.covered(target):
            uncovered += 1
        costs.append(eng.solve(order, target))
        eng.learn(target)
    return {"mode": mode, "tasks": T, "total_cost": sum(costs), "max_cost": max(costs),
            "sum_log2_cost": round(sum(math.log2(c) for c in costs), 3), "uncovered_tasks": uncovered,
            "library": [list(p) for p in eng.lib], "library_size": len(eng.lib),
            "last10_mean_cost": sum(costs[-10:]) / 10.0}


def check_conservation(doms, mechanisms, seed):
    """T1/T2 on the implemented engines: over ALL possible targets of one context, at most B are within
    budget B and sum(log2 cost) >= log2(N!) (equality iff the order is a permutation without waste)."""
    U = universe(doms)
    out = {}
    for mode in ("generic", "lgg", "memorize"):
        eng = Engine(doms, mode)
        for t in range(30):  # warm the library on mechanism tasks
            order = shuffled(U, "ctx", seed, t)
            inst = [u for u in order if match(mechanisms[t % len(mechanisms)], u)]
            eng.learn(inst[h64("w", seed, t) % len(inst)])
        order = shuffled(U, "probe", seed)
        costs = [eng.solve(order, u) for u in U]
        B = 64
        out[mode] = {"N": len(U), "reach_within_64": sum(c <= B for c in costs), "distinct_costs": len(set(costs)),
                     "sum_log2_cost": round(sum(math.log2(c) for c in costs), 6),
                     "log2_N_factorial": round(math.lgamma(len(U) + 1) / math.log(2), 6)}
    return out


# --------------------------------------------------------------------------------------------------
# T4: halving over unions of at most K schemas (tiny world, exhaustive over all true pairs).
# --------------------------------------------------------------------------------------------------
def halving_experiment(doms=(2, 3, 3), r=3, K=2):
    U = universe(doms)
    pats = [p for p in itertools.product(*[[None] + list(range(d)) for d in doms]) if psize(p, doms) <= r]
    cover = {p: frozenset(u for u in U if match(p, u)) for p in pats}
    unions = set()
    for k in range(1, K + 1):
        for combo in itertools.combinations(pats, k):
            unions.add(frozenset().union(*[cover[p] for p in combo]))
    unions = sorted(unions, key=lambda s: sorted(s))
    bound = math.floor(math.log2(len(unions)))
    worst_mist, worst_w, runs = 0, 0, 0
    for true in unions:
        vs = list(unions)
        mistakes = 0
        while True:
            half = len(vs) / 2.0
            W = {u for u in U if sum(u in d for d in vs) >= half}
            worst_w = max(worst_w, len(W))
            escape = sorted(u for u in true if u not in W)  # adversary inside the true mechanisms
            if not escape:
                break
            mistakes += 1
            vs = [d for d in vs if escape[0] in d]
        worst_mist = max(worst_mist, mistakes)
        runs += 1
    return {"doms": list(doms), "schemas_rank_le_r": len(pats), "distinct_unions": len(unions),
            "worlds_checked": runs, "worst_mistakes": worst_mist, "bound_log2_unions": bound,
            "worst_cheap_set": worst_w, "bound_2Kr": 2 * K * r}


# --------------------------------------------------------------------------------------------------
# T6: identification on a lawful channel; S/G boundaries of a threshold version space.
# --------------------------------------------------------------------------------------------------
REFUSED = "REFUSED"


def identify_threshold(pos_values, neg_values, dom_max, lawful, truth):
    """Hypotheses: accept iff x <= v. S = tightest consistent v, G = loosest. lawful(x) says [redacted-dk3] a trusted
    expected result exists for x; truth is used ONLY to answer lawful queries (it stands for that source)."""
    S = max(pos_values)
    G = min([v - 1 for v in neg_values if v > S] + [dom_max])
    lo, hi, queries, refused = S, G, 0, 0
    band = [x for x in range(S + 1, G + 1)]
    lawful_band = [x for x in band if lawful(x)]
    refused = len(band) - len(lawful_band)
    while True:  # greedy halving over lawful inputs that still split [lo, hi]
        cand = [x for x in lawful_band if lo < x <= hi]
        if not cand:
            break
        x = min(cand, key=lambda z: abs((z - lo) - (hi - z + 1)))
        queries += 1
        if x <= truth:
            lo = x
        else:
            hi = x - 1
    kind = "EXACT" if lo == hi else "CLASS"
    return {"S_dev": S, "G_dev": G, "result": kind, "interval": [lo, hi], "class_size": hi - lo + 1,
            "queries": queries, "band_inputs_without_lawful_source": refused,
            "contains_truth": lo <= truth <= hi}


def main():
    res = {}
    res["T5_dovetail_bound"] = check_dovetail_bound()

    doms = (5, 6, 6, 8)  # N = 1440 candidates per task
    sep = [(0, 1, None, None), (1, None, 2, None), (2, 3, None, 5), (3, None, None, 0)]  # distinct signatures
    res["T1_T2_conservation"] = check_conservation(doms, sep, seed=1)

    T = 200
    res["K_mechanism_world"] = {m: run_world(doms, sep, T, m, seed=7) for m in ("generic", "lgg", "memorize")}
    g, l = res["K_mechanism_world"]["generic"], res["K_mechanism_world"]["lgg"]
    res["K_mechanism_world"]["acquired_bits_lgg_vs_generic"] = round(g["sum_log2_cost"] - l["sum_log2_cost"], 3)
    res["K_mechanism_world"]["mistake_bound_K_times_h_plus_1"] = sum(1 + sum(a is None for a in p) for p in sep)

    res["K_mechanism_worst_in_class"] = {m: run_world(doms, sep, T, m, seed=7, picker="worst_in_class")
                                         for m in ("generic", "lgg")}

    # mechanisms that share a signature: conservative lgg with a rank cap, with and without the signature guard
    shared = [(0, 1, None, None), (0, None, 2, None), (0, 3, None, 5), (1, None, None, 0)]
    res["shared_signature_world"] = {
        "lgg_rank_cap_48": run_world(doms, shared, T, "lgg", seed=7, rmax=48),
        "lgg_no_rank_cap": run_world(doms, shared, T, "lgg", seed=7, rmax=10 ** 9),
        "generic": run_world(doms, shared, T, "generic", seed=7),
    }

    # no shared structure: every target is a fresh uniformly spread candidate (unbounded diversity)
    diverse = [tuple(None for _ in doms)]
    res["no_structure_world"] = {m: run_world(doms, diverse, T, m, seed=11, rmax=64) for m in ("generic", "lgg", "memorize")}

    # unrestricted adversary (T3): the engine never gets below N
    res["unrestricted_adversary"] = {m: run_world(doms, sep, 40, m, seed=3, picker="adversary") for m in ("generic", "lgg")}

    res["T4_halving"] = halving_experiment()

    truth = 255
    res["T6_identification"] = {
        "no_lawful_source_in_band": identify_threshold([10, 200, 249], [], 255, lambda x: False, truth),
        "lawful_up_to_252": identify_threshold([10, 200, 249], [], 255, lambda x: x <= 252, truth),
        "fully_lawful_band": identify_threshold([10, 200, 249], [], 255, lambda x: True, truth),
        "fully_lawful_band_truth_251": identify_threshold([10, 200, 249], [], 255, lambda x: True, 251),
    }

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    slim = json.loads(json.dumps(res))
    for w in slim.values():
        if isinstance(w, dict):
            for v in w.values():
                if isinstance(v, dict):
                    v.pop("library", None)
    print(json.dumps(slim, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
