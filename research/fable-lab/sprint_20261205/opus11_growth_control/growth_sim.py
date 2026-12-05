#!/usr/bin/env python3
"""Opus11 growth control: exhaustive theorem checks + scheduler simulation + EDv0 budget table.
Python 3 stdlib only. All randomness is random.Random(seed) used ONLY to generate task sequences/instances,
never inside a scheduler/learner. Usage: python3 growth_sim.py  -> writes results.json"""
import itertools, math, json, random, time
from fractions import Fraction as Fr
T0 = time.time(); OUT = {}

# ---------- core: exact position of step (i, r) in the virtual-time merge (no dedup, finite lanes) ----------
def pos(i, r, w, lens):
    """position (1-based) of lane i's r-th step; lanes merged by (k/w_j, j) ascending; lane j has lens[j] items."""
    p = 0
    for j, wj in enumerate(w):
        if wj == 0: continue
        if j == i: c = r
        elif j < i: c = math.floor(Fr(r) * wj / w[i])          # ties: lower index first
        else: c = math.ceil(Fr(r) * wj / w[i]) - 1
        p += min(c, lens[j])
    return p
def cost(ranks, w, lens):
    best = None
    for i, r in enumerate(ranks):
        if r is not None and w[i] > 0:
            q = pos(i, r, w, lens); best = q if best is None or q < best else best
    return best
def merge_order(w, steps):  # brute-force reference scheduler: argmin (n_i+1)/w_i, ties by index
    n = [0]*len(w); seq = []
    for _ in range(steps):
        i = min((j for j in range(len(w)) if w[j] > 0), key=lambda j: (Fr(n[j]+1)/w[j], j)); n[i] += 1; seq.append((i, n[i]))
    return seq

# ---------- (a) conservation of reach ----------
def check_a():
    ok1 = all(abs(sum(math.log(p+1) for p in perm) - math.lgamma(n+1)) < 1e-9
              for n in range(1, 8) for perm in itertools.permutations(range(n)))
    # A2: universe 0..6, generic order identity, one concept lane = any ordered 3-subset; any interleaving of length B
    cases = viol = 0; maxgain = 0
    for B in range(1, 7):
        R0 = set(range(B))
        for conc in itertools.permutations(range(7), 3):
            for pat in itertools.product((0, 1), repeat=B):
                gi = ci = 0; R = set()
                for b in pat:
                    if b == 1 and ci < 3: R.add(conc[ci]); ci += 1
                    else: R.add(gi); gi += 1
                cases += 1
                if len(R) > B or len(R - R0) > len(R0 - R): viol += 1
                maxgain = max(maxgain, len(R - R0))
    return {"A1_sum_log_position_invariant_all_perms_n_le_7": ok1, "A2_cases": cases, "A2_violations(|reach|>B or brought-in>pushed-out)": viol}

# ---------- (b) weighted dovetail bound, exhaustive ----------
def check_b():
    grid = [Fr(k, 6) for k in range(1, 6)]; cases = viol = tight = 0; ref_mismatch = 0
    for m in (1, 2, 3):
        for w in itertools.product(grid, repeat=m):
            if sum(w) > 1: continue
            for ranks in itertools.product(list(range(1, 7)) + [None], repeat=m):
                if all(r is None for r in ranks): continue
                lens = [10**9]*m; c = cost(list(ranks), list(w), lens); cases += 1
                bnd = min(sum(math.floor(Fr(r)*wj/w[i]) for wj in w) for i, r in enumerate(ranks) if r is not None)
                lev = min(Fr(r)/w[i] for i, r in enumerate(ranks) if r is not None)
                if c > bnd or c > lev: viol += 1
                if c == bnd: tight += 1
                # brute-force reference
                seq = merge_order(list(w), c); hit = [k for k, (i, n) in enumerate(seq, 1) if ranks[i] == n]
                if not hit or hit[0] != c: ref_mismatch += 1
    return {"B_cases": cases, "B_violations": viol, "B_cases_with_equality_to_floor_bound": tight, "B_closed_form_vs_bruteforce_mismatch": ref_mismatch}

# ---------- (c) unweighted hybrid lower bound (resumable lanes), exhaustive ----------
def check_c():
    res = {}
    for m, Tmax in ((2, 12), (3, 8)):
        for T in range(m, Tmax+1):
            best = None
            for seq in itertools.product(range(m), repeat=T):
                n = [0]*m; worst = Fr(0)
                for t, i in enumerate(seq, 1): n[i] += 1; worst = max(worst, Fr(t, n[i]))
                worst = max([worst] + [Fr(T+1, n[i]+1) for i in range(m)])
                best = worst if best is None else min(best, worst)
            res[f"m{m}_T{T}"] = {"min_over_schedules_worst_ratio": float(best), "bound_(T+1)/(floor(T/m)+1)": (T+1)/(T//m+1),
                                 "holds": best >= Fr(T+1, T//m+1)}
    # restart (non-resumable) model, cyclic geometric strategy b=m/(m-1): ratio 1 + m^m/(m-1)^(m-1) (KMSY optimal)
    rr = {}
    for m in (2, 3, 4, 5):
        b = m/(m-1); worst = 0
        for k in range(m, 60):
            r = b**(k-m) * (1+1e-12)
            worst = max(worst, (sum(b**j for j in range(k)) + r)/r)
        rr[m] = {"cyclic_geometric_numeric": round(worst, 4), "formula_1+m^m/(m-1)^(m-1)": round(1+m**m/(m-1)**(m-1), 4)}
    res["restart_model"] = rr
    return res

# ---------- (d) ski-rental retention, exhaustive ----------
def check_d():
    res = {}
    for R in range(1, 7):
        worst_by_tau = {}
        for tau in range(0, 16):  # evict after tau idle tasks
            worst = Fr(0)
            for g in range(0, 40):
                onl = g if g <= tau else tau + R; opt = min(g, R)
                if opt > 0: worst = max(worst, Fr(onl, opt))
            worst_by_tau[tau] = worst
        tau_star = min(worst_by_tau, key=lambda t: (worst_by_tau[t], t))
        # multi-gap sequences, rule tau=R-1: total online <= (2-1/R) OPT + (R-1) tail
        viol = 0
        for gaps in itertools.product(range(0, 2*R+2), repeat=3):
            for tail in range(0, 2*R+2):
                onl = sum(g if g <= R-1 else (R-1)+R for g in gaps) + min(tail, R-1)
                opt = sum(min(g, R) for g in gaps)
                if onl > (2 - Fr(1, R))*opt + (R-1): viol += 1
        res[R] = {"best_threshold": tau_star, "best_ratio": str(worst_by_tau[tau_star]), "2-1/R": str(2-Fr(1, R)), "multigap_violations": viol}
    return res

# ---------- (2) simulation ----------
def make_world(seed=7, U=500, K=6, L=40):
    rg = random.Random(seed); univ = list(range(U)); gen = univ[:]; rg.shuffle(gen)
    pool = univ[:]; rg.shuffle(pool); classes = [pool[k*L:(k+1)*L] for k in range(K)]
    return gen, classes
def run(tasks, gen, classes, sched, eps=Fr(1, 4), M=12, P=150, junk_every=2, L=40, seed=11, premium=False):
    """tasks: list of (class_id, j) -> solution = classes[k][j] (class concept rank j+1).
    Acquisition model (SUPPLIED abstraction, not learned here): after each task, engine acquires the concept of the
    task's class (class-generalizing) if absent, and every `junk_every`-th task also a spurious memorizing concept."""
    rg = random.Random(seed); U = len(gen); gpos = {c: i+1 for i, c in enumerate(gen)}
    lib = []  # list of dicts: name, seq(dict cand->rank), len, last_use, idle_rent, credit
    tot = 0; worst = 0; maxlib = 0; tests = []; shadow = 0; evict = 0
    for t, (k, j) in enumerate(tasks):
        s = classes[k][j]; rG = gpos[s]
        if sched == "GEN": active = []
        elif sched == "ORACLE": active = [{"name": f"C{kk}", "seq": {c: i+1 for i, c in enumerate(classes[kk])}, "len": L} for kk in sorted(set(k2 for k2, _ in tasks))]
        else: active = lib
        m = len(active)
        if m == 0: w = [Fr(1)]
        elif sched == "RR": w = [Fr(1, m+1)]*(m+1)
        else: w = [1-eps] + [eps/m]*m
        lens = [U] + [a["len"] for a in active]
        ranks = [rG] + [a["seq"].get(s) for a in active]
        c = cost(ranks, w, lens); tot += c; tests.append(c); worst = max(worst, Fr(c, rG))
        if sched in ("GEN", "ORACLE"): continue
        # bookkeeping: which lane solved; rent of the others
        solver = min((i for i in range(len(ranks)) if ranks[i] is not None), key=lambda i: pos(i, ranks[i], w, lens))
        for i, a in enumerate(active, 1):
            used = min(a["len"], pos(i, a["len"], w, lens)) if False else None
            steps_i = 0
            # steps consumed by lane i before the solving step
            ii, rr = solver, ranks[solver]
            if i == ii: steps_i = rr
            elif i < ii: steps_i = min(a["len"], math.floor(Fr(rr)*w[i]/w[ii]))
            else: steps_i = min(a["len"], math.ceil(Fr(rr)*w[i]/w[ii]) - 1)
            if i == solver:
                # measured saving by shadow replay without this concept (no charged checks; counted as shadow evals)
                w2 = [1-eps] + ([eps/(m-1)]*(m-1) if m > 1 else []); r2 = [rG] + [b["seq"].get(s) for b in active if b is not a]
                l2 = [U] + [b["len"] for b in active if b is not a]; c2 = cost(r2, w2, l2); shadow += c2
                a["credit"] = max(a["credit"], c2 - c); a["idle_rent"] = 0; a["last_use"] = t
            else: a["idle_rent"] += steps_i
        if sched == "RET":
            keep = []
            for a in lib:
                if a["idle_rent"] >= max(a["credit"], a.get("prem", P) if premium else P): evict += 1
                else: keep.append(a)
            lib[:] = keep
        # acquisition
        names = {a["name"] for a in lib}
        new = []
        if f"C{k}" not in names: new.append({"name": f"C{k}", "seq": {c: i+1 for i, c in enumerate(classes[k])}, "len": L})
        if junk_every and t % junk_every == 0:
            js = [s] + rg.sample(range(U), L-1)  # memorizes this task's solution: helps only exact repeats
            new.append({"name": f"J{t}", "seq": {c: i+1 for i, c in reversed(list(enumerate(js)))}, "len": L})
        for a in new:
            a.update(last_use=t, idle_rent=0, credit=0, prem=c)   # no self-credit; ski-rental allowance = measured miss cost c of motivating task
            if sched == "RET" and len(lib) >= M:
                lib.sort(key=lambda b: b["last_use"]); lib.pop(0); evict += 1   # LRU slot eviction
            lib.append(a)
        maxlib = max(maxlib, len(lib))
    return {"total_tests": tot, "worst_task_slowdown_vs_generic": round(float(worst), 3), "final_library": len(lib) if sched not in ("GEN", "ORACLE") else None,
            "max_library": maxlib, "evictions": evict, "shadow_replay_steps(uncharged,enumeration_only)": shadow,
            "tasks_over_64": sum(1 for x in tests if x > 64), "mean_tests": round(tot/len(tasks), 2)}

def sim():
    gen, classes = make_world(); res = {}
    rg = random.Random(3); K = 6; N = 240
    zipf = [1/(k+1) for k in range(K)]
    stoch = [(rg.choices(range(K), zipf)[0], rg.randrange(10)) for _ in range(N)]
    # adversarial-for-growth: every task a fresh class (needs more classes)
    genA, classesA = make_world(seed=8, U=4000, K=90, L=40)
    advers = [(k, rg.randrange(10)) for k in range(90)]
    # thrash adversary for cap M: cycle over M+1 classes
    genT, classesT = make_world(seed=9, U=1200, K=13, L=40)
    thrash = [(t % 13, 0) for t in range(130)]
    for name, (tk, g, cl) in {"K6_zipf_N240": (stoch, gen, classes), "adversarial_new_class_every_task_N90": (advers, genA, classesA),
                              "thrash_cycle_13_classes_cap12_N130": (thrash, genT, classesT)}.items():
        res[name] = {}
        for sched in ("GEN", "RR", "WD", "RET", "ORACLE"):
            res[name][sched] = run(tk, g, cl, sched, junk_every=(2 if not name.startswith("thrash") else 0))
        res[name]["RET_skirental_premium"] = run(tk, g, cl, "RET", junk_every=(2 if not name.startswith("thrash") else 0), premium=True)
        res[name]["RET_skirental_premium_cap14"] = run(tk, g, cl, "RET", junk_every=(2 if not name.startswith("thrash") else 0), premium=True, M=14)
        # proved per-task bound check for WD vs GEN: cost <= rG/(1-eps)
        res[name]["bound_note"] = "WD worst slowdown must be <= 1/(1-eps)=1.333 (Thm B); RR has no such bound"
    return res

# ---------- (3) EDv0 64-check budget table ----------
def edv0_table(B=64):
    rows = []
    for rG in (8, 16, 32, 48, 56, 63, 64, 88):
        for eps in (Fr(1, 8), Fr(1, 4), Fr(1, 2)):
            for L in (9, None):
                mmax = None
                for m in range(0, 2000):
                    w = [1-eps] + ([eps/m]*m if m else []); lens = [10**6] + [L or 10**6]*m
                    if pos(0, rG, w if m else [Fr(1)], lens if m else [10**6]) <= B: mmax = m
                    else:
                        if L is None or m > B: break
                # concept rank-1 lane (first of 9) position with m concepts sharing eps
                rows.append({"rank_generic": rG, "eps": str(eps), "concept_len": L or "inf", "max_concepts_generic_still_fits": mmax,
                             "rank1_concept_cost_at_m=8": pos(1, 1, [1-eps] + [eps/8]*8, [10**6] + [L or 10**6]*8)})
    return rows

if __name__ == "__main__":
    OUT["a_conservation"] = check_a(); print("a", OUT["a_conservation"], round(time.time()-T0, 1))
    OUT["b_dovetail"] = check_b(); print("b", OUT["b_dovetail"], round(time.time()-T0, 1))
    OUT["c_price_of_m"] = check_c(); print("c done", round(time.time()-T0, 1))
    OUT["d_ski_rental"] = check_d(); print("d", OUT["d_ski_rental"], round(time.time()-T0, 1))
    OUT["sim"] = sim(); print(json.dumps(OUT["sim"], indent=1), round(time.time()-T0, 1))
    OUT["edv0_budget"] = edv0_table(); OUT["wall_s"] = round(time.time()-T0, 2)
    json.dump(OUT, open(__file__.replace("growth_sim.py", "results.json"), "w"), indent=1, default=str)
    print("wrote results.json", OUT["wall_s"])
