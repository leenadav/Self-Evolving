#!/usr/bin/env python3
"""W2-C falsifier: counterexample runs against the PI model (copy of fable_pi/evo_model.py in this dir).
Deterministic, stdlib only. Run: python3 -B attacks2.py  (writes attacks2_results.json here)."""
import sys, os, math, itertools, json
from fractions import Fraction
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import evo_model as E

doms = (5, 6, 6, 8)
U = E.universe(doms)
sep = [(0, 1, None, None), (1, None, 2, None), (2, 3, None, 5), (3, None, None, 0)]
shared = [(0, 1, None, None), (0, None, 2, None), (0, 3, None, 5), (1, None, None, 0)]
BOUND_SEP = sum(1 + sum(a is None for a in p) for p in sep)
R = {}


def inunion(u, mechs):
    return any(E.match(m, u) for m in mechs)


def run(mechs, T=200, seed=7, mode="lgg", rmax=64, use_signature=True, admit="exact", budget=None,
        eps=Fraction(1, 2), switch=None, rare=None):
    """Like E.run_world (hash picker) but with (a) admission variants, (b) optional budget, (c) world switch."""
    eng = E.Engine(doms, mode, eps, rmax, use_signature)
    costs, unc, succ, unc_t = [], 0, 0, []
    for t in range(T):
        M = mechs if (switch is None or t < switch[0]) else switch[1]
        if rare is not None and E.h64("rare", seed, t) % rare[0] == 0:
            M = [rare[1]]
        order = E.shuffled(U, "ctx", seed, t)
        k = E.h64("mech", seed, t) % len(M)
        inst = [u for u in order if E.match(M[k], u)]
        target = inst[E.h64("inst", seed, t) % len(inst)]
        if admit == "equiv3":  # test suite observes attributes 0..2 only: any candidate agreeing there passes
            valid = lambda u, tg=target: u[:3] == tg[:3]
        else:
            valid = lambda u, tg=target: u == tg
        covered = any(eng.covered(u) for u in U if valid(u)) if mode != "generic" else True
        if not covered:
            unc += 1
            unc_t.append(t)
        gens, w = eng.plan(order)
        rec = []
        cost, _, found = E.edf_dovetail(gens, w, valid, budget=budget, record=rec)
        costs.append(cost)
        if found:
            succ += 1
            admitted = rec[-1]
            if admit == "wrong8" and E.h64("false", seed, t) % 8 == 0:
                admitted = U[E.h64("junk", seed, t) % len(U)]  # a false admission (passes weak tests)
            eng.learn(admitted)
    lib = eng.lib
    allm = mechs + (switch[1] if switch else []) + ([rare[1]] if rare else [])
    prec = []
    for p in lib:
        ins = [u for u in U if E.match(p, u)]
        prec.append(round(sum(inunion(u, allm) for u in ins) / len(ins), 3))
    return {"total_cost": sum(costs), "sum_log2_cost": round(sum(math.log2(max(c, 1)) for c in costs), 2),
            "expensive_searches_uncovered": unc, "first_uncovered_tasks": unc_t[:40], "successes": succ,
            "library_size": len(lib), "library": [list(p) for p in lib][:12], "library_precision": prec[:12],
            "mean_precision": round(sum(prec) / len(prec), 3) if prec else None,
            "last20_mean_cost": sum(costs[-20:]) / 20.0}


# A1: T1/T2 hold for ANY injective exhaustive order, including ones with no knowledge at all
A1 = {}
for name, o in {"lexicographic": U, "reversed": U[::-1], "hash_shuffle": E.shuffled(U, "x"),
                "adversarial_mech_last": sorted(U, key=lambda u: inunion(u, sep))}.items():
    c = {u: i + 1 for i, u in enumerate(o)}
    A1[name] = {"sum_log2": round(sum(math.log2(v) for v in c.values()), 6), "reach64": sum(v <= 64 for v in c.values())}
A1["log2_N_factorial"] = round(math.lgamma(len(U) + 1) / math.log(2), 6)
R["A1_T1T2_any_order"] = A1

# A2: the knowledge measure depends entirely on the supplied future distribution; zero over uniform
eng = E.Engine(doms, "lgg")
for t in range(200):
    order = E.shuffled(U, "ctx", 7, t)
    k = E.h64("mech", 7, t) % 4
    inst = [u for u in order if E.match(sep[k], u)]
    eng.learn(inst[E.h64("inst", 7, t) % len(inst)])
order = E.shuffled(U, "future", 1)
gen = E.Engine(doms, "generic")
cb = {u: gen.solve(order, u) for u in U}
ca = {u: eng.solve(order, u) for u in U}
bits = {u: math.log2(cb[u]) - math.log2(ca[u]) for u in U}
mech_u = [u for u in U if inunion(u, sep)]
non_u = [u for u in U if not inunion(u, sep)]
newm = [u for u in U if E.match((4, None, None, None), u)]
R["A2_knowledge_measure"] = {"library": [list(p) for p in eng.lib],
    "bits_sum_uniform_all_targets": round(sum(bits.values()), 9),
    "bits_mean_on_mechanism_targets": round(sum(bits[u] for u in mech_u) / len(mech_u), 3),
    "bits_mean_on_non_mechanism_targets": round(sum(bits[u] for u in non_u) / len(non_u), 3),
    "bits_mean_on_new_mechanism_(4,*,*,*)": round(sum(bits[u] for u in newm) / len(newm), 3),
    "n_mech": len(mech_u), "n_non": len(non_u)}

# A3: K-mechanism assumption: identical prefix, switched world; rare 5th mechanism never trips the alarm
R["A3_switch_world"] = {
    "sep_forever": run(sep),
    "switch_at_100_to_new4": run(sep, switch=(100, [(0, None, None, 7), (1, 4, None, None), (2, None, 5, None), (4, None, None, None)])),
    "rare_5th_mech_1_in_40": run(sep, rare=(40, (4, 2, None, None))),
    "declared_bound_K_h_plus_1": BOUND_SEP}

# A4: learning from a behaviourally-equivalent or wrong admitted fix instead of the revealed target
R["A4_admission"] = {"exact_target": run(sep), "equiv_on_attrs_0_2": run(sep, admit="equiv3"),
                     "false_admission_1_in_8": run(sep, admit="wrong8"),
                     "false_admission_1_in_8_no_cap": run(sep, admit="wrong8", rmax=10 ** 9),
                     "declared_bound_K_h_plus_1": BOUND_SEP}

# A6: shared signatures / signature guard is an oracle
bound_shared = sum(1 + sum(a is None for a in p) for p in shared)
R["A6_signature"] = {"shared_cap48": run(shared, rmax=48), "shared_nocap": run(shared, rmax=10 ** 9),
                     "sep_no_signature_guard": run(sep, use_signature=False),
                     "sep_no_guard_no_cap": run(sep, use_signature=False, rmax=10 ** 9),
                     "bound_shared_K_h_plus_1": bound_shared}

# A7: T5 under a hard budget of 64 charged checks
A7 = {}
for nm, mech in (("K_mechanism", sep), ("no_structure", [(None, None, None, None)])):
    A7[nm] = {"generic": run(mech, mode="generic", budget=64)["successes"]}
    for e in (Fraction(1, 8), Fraction(1, 2)):
        A7[nm]["lgg_eps_" + str(e)] = run(mech, budget=64, eps=e)["successes"]
    A7[nm]["memorize"] = run(mech, mode="memorize", budget=64)["successes"]
gr = [E.shuffled(U, "ctx", 7, t).index(U[E.h64("q", t) % len(U)]) + 1 for t in range(1000)]
A7["fraction_targets_with_generic_rank_le_64_at_w1"] = sum(g <= 64 for g in gr) / 1000.0
A7["fraction_with_bound_le_64_at_w_1_minus_eps_half"] = sum(math.ceil(g / 0.5) <= 64 for g in gr) / 1000.0
R["A7_T5_budget64_successes_of_200"] = A7

# A5: T4a engine size: number of schemas of rank <= r and of unions of K of them in the model's own world
pats = [p for p in itertools.product(*[[None] + list(range(d)) for d in doms]) if E.psize(p, doms) <= 64]
R["A5_T4a_hypothesis_count"] = {"schemas_rank_le_64": len(pats),
    "log10_unions_K4_upper": round(4 * math.log10(len(pats) + 1), 2),
    "mistake_bound_K_log2_S_plus_1": round(4 * math.log2(len(pats) + 1), 2),
    "observed_lgg_uncovered_sep": R["A3_switch_world"]["sep_forever"]["expensive_searches_uncovered"]}


# A8: T6 when the threshold family is false (fully lawful channel)
def ident(pos, neg, dom_max, lawful, truth_fn):
    S = max(pos)
    G = min([v - 1 for v in neg if v > S] + [dom_max])
    lo, hi, q = S, G, 0
    band = [x for x in range(S + 1, G + 1) if lawful(x)]
    while True:
        cand = [x for x in band if lo < x <= hi]
        if not cand:
            break
        x = min(cand, key=lambda z: abs((z - lo) - (hi - z + 1)))
        q += 1
        if truth_fn(x):
            lo = x
        else:
            hi = x - 1
    return {"result": "EXACT" if lo == hi else "CLASS", "interval": [lo, hi], "queries": q}


hole_in_band = lambda x: x <= 251 or x == 254
hole_below_S = lambda x: x <= 251 and x != 100
r1 = ident([10, 200, 249], [], 255, lambda x: True, hole_in_band)
r2 = ident([10, 200, 249], [], 255, lambda x: True, hole_below_S)
r3 = ident([10, 200, 249], [], 255, lambda x: False, hole_below_S)
def disagree(res, tf):
    lo, hi = res["interval"]
    return [x for x in range(256) if (x <= lo or x > hi) and ((x <= lo) != tf(x))]
R["A8_T6_family_false"] = {
    "hole_in_band_fully_lawful": dict(r1, wrong_on_inputs_outside_abstention=disagree(r1, hole_in_band)),
    "hole_below_S_fully_lawful": dict(r2, wrong_on_inputs_outside_abstention=disagree(r2, hole_below_S)),
    "hole_below_S_no_lawful_CLASS": dict(r3, wrong_on_inputs_outside_abstention=disagree(r3, hole_below_S),
                                         abstention_fraction=round((r3["interval"][1] - r3["interval"][0]) / 256, 4))}

with open(os.path.join(HERE, "attacks2_results.json"), "w") as f:
    json.dump(R, f, indent=1, sort_keys=True)
slim = json.loads(json.dumps(R))
for v in slim.values():
    if isinstance(v, dict):
        for w in v.values():
            if isinstance(w, dict):
                w.pop("library", None); w.pop("first_uncovered_tasks", None)
print(json.dumps(slim, indent=0, sort_keys=True))
