#!/usr/bin/env python3
"""Independent audit of the E-CUM guard (independently agent-authored, not human-authored; written without reading the
kprior interleave code). Public M3 development seeds only; no sealed data, no LLM.

Property A (worst case): for every public M3 dev task and for several COLD orders, a worst-case store (the true fix LAST in
the store's order) is interleaved with the COLD order; the cost (number of candidates tried until the true fix) must satisfy
  store-first interleave: cost <= 2r        cold-first interleave: cost <= 2r - 1        (r = the true fix's COLD rank)
Both are reported; the asserted bound is the exact one for each variant. (Store-first gives 2r, not 2r-1: the PI's "2*cold - 1"
holds for COLD-first.) Margin = bound - cost; the worst task's cost in bits is log2(cost / r).
Property B (best case) and C (random stores) are reported as diagnostics.
Null-store test: for each candidate representation (factorised layers, joint recipe table, tag counts) built from NO fixes, the
interleave must cost exactly r on every task (an empty store is the COLD order, ties broken by COLD position).

  python3 -B audit.py --self-test              (synthetic, no generator)
  python3 -B audit.py --seed 5 --out audit_seed5.json        (public M3 dev tasks, via m3_generator)
"""
import argparse, hashlib, json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "..", "..", "..", "engineering", "m3_generator")

def interleave(cold, store, store_first):
    """The trial order: alternate the two lists, skipping anything already tried. Returns the full order."""
    seen, order = set(), []
    a, b = (store, cold) if store_first else (cold, store)
    ia = ib = 0
    while ia < len(a) or ib < len(b):
        for lst, idx in ((a, 0), (b, 1)):
            while True:
                i = ia if idx == 0 else ib
                if i >= len(lst):
                    break
                x = lst[i]
                if idx == 0: ia += 1
                else: ib += 1
                if x not in seen:
                    seen.add(x); order.append(x)
                    break
    return order

def cost(order, fix):
    return order.index(fix) + 1

def worst_store(cold, fix, rng):
    """A store whose order puts the true fix last (other candidates in a seeded random order)."""
    rest = [c for c in cold if c != fix]; rng.shuffle(rest)
    return rest + [fix]

def best_store(cold, fix):
    return [fix] + [c for c in cold if c != fix]

# ---- candidate representations of a store, built from a list of (features) of accepted fixes; features are
#      (key, kind, vrule, off) of a candidate
def feat(c):
    return c  # a candidate is the tuple (site_key, kind, vrule, off, site_id)

REPS = ("factorised", "joint", "tagcount")

def score_fn(rep, fixes):
    """Returns f(candidate) -> score (higher first). With no fixes every score is 0, so ties give the COLD order."""
    from collections import Counter
    if rep == "factorised":
        k, kd, vr, of = Counter(), Counter(), Counter(), Counter()
        for f in fixes:
            k[f[0]] += 1; kd[(f[0], f[1])] += 1; vr[(f[0], f[2])] += 1; of[f[3]] += 1
        return lambda c: math.log1p(k[c[0]]) + math.log1p(kd[(c[0], c[1])]) + math.log1p(vr[(c[0], c[2])]) + math.log1p(of[c[3]])
    if rep == "joint":
        j = Counter((f[0], f[1], f[2]) for f in fixes)
        return lambda c: j[(c[0], c[1], c[2])]
    t = Counter()
    for f in fixes:
        for tag in (("k", f[0]), ("kind", f[1]), ("vr", f[2]), ("off", f[3])):
            t[tag] += 1
    return lambda c: sum(t[x] for x in (("k", c[0]), ("kind", c[1]), ("vr", c[2]), ("off", c[3])))

def store_order(cold, rep, fixes):
    f = score_fn(rep, fixes); pos = {c: i for i, c in enumerate(cold)}
    return sorted(cold, key=lambda c: (-f(c), pos[c]))

def audit_task(cands, fix, rng, orders=("gen", "shuf", "rev")):
    out = []
    for oname in orders:
        cold = list(cands)
        if oname == "shuf": random.Random("cold:" + oname).shuffle(cold)
        if oname == "rev": cold.reverse()
        r = cold.index(fix) + 1
        row = {"order": oname, "r": r}
        for sf, name in ((True, "store_first"), (False, "cold_first")):
            w = cost(interleave(cold, worst_store(cold, fix, rng), sf), fix)
            b = cost(interleave(cold, best_store(cold, fix), sf), fix)
            bound = 2 * r if sf else 2 * r - 1
            row[name] = {"worst": w, "bound": bound, "margin": bound - w, "best": b}
        # null stores
        row["null"] = {rep: cost(interleave(cold, store_order(cold, rep, []), True), fix) for rep in REPS}
        out.append(row)
    return out

def summarise(rows):
    s = {"n_task_orders": len(rows)}
    for name in ("store_first", "cold_first"):
        ws = [x[name] for x in rows]
        s[name] = {"violations": sum(1 for x in ws if x["worst"] > x["bound"]), "min_margin": min(x["margin"] for x in ws),
                   "max_worst_bits": max(math.log2(x["worst"] / r["r"]) for x, r in zip(ws, rows)),
                   "mean_best_bits": sum(math.log2(x["best"] / r["r"]) for x, r in zip(ws, rows)) / len(rows)}
    s["null_store_exact_r"] = {rep: sum(1 for r in rows if r["null"][rep] == r["r"]) for rep in REPS}
    return s

def tasks_from_generator(seed, conds, stages, idxs):
    sys.path.insert(0, GEN)
    import generate as G
    res = []
    for c in conds:
        for st in stages:
            for i in idxs:
                try:
                    t = G.draw(c, st, i, seed, "D")
                except Exception:
                    continue
                sp = t.space(); cands = []
                for tp in sp["templates"]:
                    kind = tp["id"].split(".", 1)[1]; key = int(tp["id"].split(".")[0][1:])
                    for s in tp["slots"]["site"]:
                        for vr in tp["slots"]["vrule"]:
                            for of in tp["slots"]["off"]:
                                cands.append((key, kind, vr["v"], int(of), s["v"]))
                fx = t.true_fix().split()
                fix = next((c2 for c2 in cands if c2[4] == fx[0] and c2[1] == fx[1] and c2[2] == fx[2] and c2[3] == int(fx[3])), None)
                if fix is not None:
                    res.append(((c, st, i), cands, fix))
    return res

def run_tasks(tasks, seed=0):
    rng = random.Random("ecum-audit:%d" % seed); rows = []
    for ident, cands, fix in tasks:
        for r in audit_task(cands, fix, rng):
            r["task"] = list(ident); rows.append(r)
    return rows

def trained_eval(tasks, train_cond="E1", seed=0):
    """Stores trained on the true fixes of the train_cond tasks (TRUE), the same fixes with every feature column permuted across
    fixes (SHUFFLED, structured but uninformative) and no fixes (NULL), tested store-first on all other tasks. Reports the mean
    gain in bits, log2(r / cost) (positive = cheaper than COLD), and the worst task's cost in bits above COLD."""
    rng = random.Random("trained:%d" % seed)
    tr = [fix for (ident, cands, fix) in tasks if ident[0] == train_cond]
    cols = list(zip(*[(f[0], f[1], f[2], f[3]) for f in tr]))
    shuf = [list(c) for c in cols]
    for c in shuf: rng.shuffle(c)
    shuffled = [tuple(x) + ("",) for x in zip(*shuf)]
    out = {}
    for rep in REPS:
        for name, fixes in (("TRUE", tr), ("SHUFFLED", shuffled), ("NULL", [])):
            gains = []; worst = -9.0
            for ident, cands, fix in tasks:
                if ident[0] == train_cond:
                    continue
                r = cands.index(fix) + 1
                c = cost(interleave(cands, store_order(cands, rep, fixes), True), fix)
                gains.append(math.log2(r / c)); worst = max(worst, math.log2(c / r))
            out["%s/%s" % (rep, name)] = {"n_tasks": len(gains), "mean_gain_bits": round(sum(gains) / len(gains), 4), "worst_cost_above_cold_bits": round(worst, 4)}
    return out

# ======================= v2: production orders, adversarial stores, multi-accept, real-builder nulls =======================
KP = os.path.join(HERE, "..", "..", "..", "rnd", "knowledge_store", "kprior")

def alt_interleave(cold, store, store_first):
    """A second, independent formulation of the interleave: flatten the zipped lists and de-duplicate keeping first occurrences."""
    import itertools
    a, b = (store, cold) if store_first else (cold, store)
    return list(dict.fromkeys(x for pair in itertools.zip_longest(a, b) for x in pair if x is not None))

def load_kp():
    sys.path.insert(0, KP); sys.path.insert(0, GEN)
    import kp_common as K
    return K

def kp_tasks(K, seed, conds, stages, idxs, accept_cap=4000):
    """Public M3 dev tasks via kprior's public interface: draw -> candidates (cold order = order_cold) and the accept set (check and submit)."""
    out = []
    sys.path.insert(0, GEN); import generate as G
    for c in conds:
        for st in stages:
            for i in idxs:
                try:
                    t = G.draw(c, st, i, seed, "D")
                except Exception:
                    continue
                cands = K.candidates(t.space()); cold = K.order_cold(cands)
                texts = [x["text"] for x in cands]; fix = t.true_fix()
                if fix not in texts:
                    continue
                accept = None
                if len(cands) <= accept_cap:
                    accept = [j for j, x in enumerate(texts) if t.check(x) and t.submit(x, {})]
                out.append({"ident": [c, st, i], "t": t, "cands": cands, "cold": cold, "fix": texts.index(fix), "accept": accept})
    return out

def kp_store_order(K, rep, cands, cold, fixes):
    """Order (list of indices into cands) of a store built from the candidate dicts `fixes`. kprior = the production builder."""
    if rep == "kprior":
        cn = K.empty_counts()
        for f in fixes: K.add_accept(cn, f)
        return K.order_prior(cands, cn)
    fs = [(f["shape"], f["kind"], f["vrule"], f["off"]) for f in fixes]
    sc = score_fn(rep, fs); pos = {j: p for p, j in enumerate(cold)}
    feat_ = [(c["shape"], c["kind"], c["vrule"], c["off"]) for c in cands]
    return sorted(range(len(cands)), key=lambda j: (-sc(feat_[j]), pos[j]))

KREPS = ("kprior", "joint", "tagcount")

def adversarial_fixes(K, rep, task, rng, trials=15, copies=20):
    """The fix set (copies of one decoy accepted fix) after which `rep` ranks the true fix lowest among `trials` seeded decoys."""
    cands, cold, fix = task["cands"], task["cold"], task["fix"]; best = None
    fc = cands[fix]
    disjoint = [j for j, c in enumerate(cands) if j != fix and c["template"] != fc["template"] and c["vrule"] != fc["vrule"] and c["off"] != fc["off"]]
    pool_ = disjoint or [j for j in range(len(cands)) if j != fix]       # decoys sharing no factor value with the true fix, if any
    for j in rng.sample(pool_, min(trials, len(pool_))):
        if j == fix: continue
        so = kp_store_order(K, rep, cands, cold, [cands[j]] * copies)
        rank = so.index(fix) + 1
        if best is None or rank > best[0]:
            best = (rank, j)
    return [cands[best[1]]] * copies, best[0]

def cover_all_fixes(task, cap=400):
    """The extreme adversary for count stores: one accepted fix for every candidate that shares no template, vrule or offset with
    the true fix, so every factor value except the true fix's gets positive count and the true fix scores lowest."""
    cands, fix = task["cands"], task["fix"]; fc = cands[fix]
    dis = [c for j, c in enumerate(cands) if j != fix and c["template"] != fc["template"] and c["vrule"] != fc["vrule"] and c["off"] != fc["off"]]
    return dis[:cap] if dis else [c for j, c in enumerate(cands) if j != fix][:cap]

def audit_v2(K, tasks, seed=0):
    rng = random.Random("ecum-audit2:%d" % seed)
    rows = []; viol = []; cross_mismatch = 0; multi = []; mism_by_store = {}
    for task in tasks:
        n = len(task["cands"]); cold_g = task["cold"]; fix = task["fix"]
        for oname in ("gen", "shuf", "rev"):
            cold = list(cold_g)
            if oname == "shuf": random.Random("cold2:" + oname).shuffle(cold)
            if oname == "rev": cold.reverse()
            r = cold.index(fix) + 1
            stores = {"synthetic_worst": worst_store(cold, fix, rng)}
            for rep in KREPS:
                fx, srank = adversarial_fixes(K, rep, dict(task, cold=cold), rng)
                stores["adv/" + rep] = kp_store_order(K, rep, task["cands"], cold, fx)
                stores["cover/" + rep] = kp_store_order(K, rep, task["cands"], cold, cover_all_fixes(dict(task, cold=cold)))
            for sname, st in stores.items():
                for sf, vname in ((True, "store_first"), (False, "cold_first")):
                    o1 = interleave(cold, st, sf); o2 = alt_interleave(cold, st, sf)
                    if o1 != o2:
                        cross_mismatch += 1; mism_by_store[sname] = mism_by_store.get(sname, 0) + 1
                    c = o1.index(fix) + 1; c2 = o2.index(fix) + 1; bound = 2 * r if sf else 2 * r - 1
                    rows.append({"task": task["ident"], "order": oname, "store": sname, "variant": vname, "r": r, "cost": c, "cost_zip": c2,
                                 "bound": bound, "store_rank_of_fix": st.index(fix) + 1, "n": n})
                    if c > bound or c2 > bound: viol.append(rows[-1])
            # multi-accept: every accepting candidate last in the store
            acc = task["accept"]
            if acc and len(acc) >= 2 and oname == "gen":
                pos = {j: p for p, j in enumerate(cold)}; r1 = min(pos[j] for j in acc) + 1
                st = [j for j in cold if j not in set(acc)] + list(acc)
                for sf, vname in ((True, "store_first"), (False, "cold_first")):
                    o = interleave(cold, st, sf); first = min(o.index(j) for j in acc) + 1
                    b = 2 * r1 if sf else 2 * r1 - 1
                    multi.append({"task": task["ident"], "variant": vname, "n_accept": len(acc), "r1": r1, "first_accept_cost": first, "bound": b})
    s = {"rows": len(rows), "violations": len(viol), "interleave_cross_check_mismatches": cross_mismatch, "mismatches_by_store": mism_by_store,
         "min_margin": min(x["bound"] - x["cost"] for x in rows),
         "adversarial_mean_fix_store_rank_over_n": {pre + rep: round(sum(x["store_rank_of_fix"] / x["n"] for x in rows if x["store"] == pre + rep) / max(1, sum(1 for x in rows if x["store"] == pre + rep)), 3) for pre in ("adv/", "cover/") for rep in KREPS},
         "multi_accept_tasks": len({tuple(m["task"]) for m in multi}), "multi_accept_violations": sum(1 for m in multi if m["first_accept_cost"] > m["bound"]),
         "multi_accept_min_margin": min([m["bound"] - m["first_accept_cost"] for m in multi], default=None)}
    return s, rows, viol, multi

def null_tests(K, tasks, seed=0, train_cond="E1"):
    """Real K-builder from an EMPTY log: its order must equal COLD exactly on every task; SHUFFLED-label store (the production
    shuffled_counts of a store trained on the train_cond fixes) measured for harm; TRUE-trained store for contrast."""
    empty_equal = sum(1 for t in tasks if K.order_prior(t["cands"], K.empty_counts()) == list(t["cold"]))
    fixes = [t["cands"][t["fix"]] for t in tasks if t["ident"][0] == train_cond]
    cn = K.empty_counts()
    for f in fixes: K.add_accept(cn, f)
    sh = K.shuffled_counts(cn, 20261129)
    res = {"empty_log_order_equals_cold": "%d of %d" % (empty_equal, len(tasks)), "n_train_fixes": len(fixes)}
    eo = [K.order_prior(t["cands"], K.empty_counts()) for t in tasks]
    res["empty_log_fix_rank_vs_cold_mean_bits"] = round(sum(math.log2((o.index(t["fix"]) + 1) / (list(t["cold"]).index(t["fix"]) + 1)) for o, t in zip(eo, tasks)) / len(tasks), 4)
    for name, counts in (("TRUE", cn), ("SHUFFLED", sh), ("EMPTY", K.empty_counts())):
        g = []; worst = -9.0
        for t in tasks:
            if t["ident"][0] == train_cond: continue
            cold = list(t["cold"]); so = K.order_prior(t["cands"], counts); r = cold.index(t["fix"]) + 1
            c = interleave(cold, so, True).index(t["fix"]) + 1
            g.append(math.log2(r / c)); worst = max(worst, math.log2(c / r))
        if not g:
            res[name] = None; continue
        res[name] = {"n_tasks": len(g), "mean_gain_bits": round(sum(g) / len(g), 4), "worst_cost_above_cold_bits": round(worst, 4)}
    return res

# ======================= production wiring: research/rnd/ecum (black box, frozen hash) =======================
ECUM = os.path.join(HERE, "..", "..", "..", "rnd", "ecum")
# interleave.py, frozen by the IE. 7ebb6882... (first version: an empty store was not the COLD order) is superseded by 3eeb0668... then 70447cb0... (PR #272, docstring and self-test only), then 6a0f711c... (PR #273: an early return for empty bytes and a docstring; orders unchanged).
PROD_SHA = os.environ.get("ECUM_PROD_SHA", "6a0f711cd97516b6edfa32e59816c5f30cf86af1859dd1903f9c6bc77bf381df")
ECUM = os.environ.get("ECUM_DIR", ECUM)
TEST_KEY = b"audit-test-key-not-a-secret-0000"

def load_prod():
    sha = hashlib.sha256(open(os.path.join(ECUM, "interleave.py"), "rb").read()).hexdigest()
    if sha != PROD_SHA:
        raise SystemExit("interleave.py hash %s is not the frozen %s" % (sha, PROD_SHA))
    sys.path.insert(0, ECUM)
    import interleave as IL, accept_log as AL, k_builder as KB
    return IL, AL, KB, sha

def prod_store(AL, KB, fixes, tmp):
    """The store bytes the real K-builder makes from an accept log holding `fixes` (candidate dicts), written through accept_log.append."""
    log = os.path.join(tmp, "accept.log")
    if os.path.exists(log): os.remove(log)
    rec = {"dev_gate": "accept", "precheck": "ok", "build": "ok", "tests": {"passed": 1, "failed": 0}}
    for i, f in enumerate(fixes):
        AL.append(log, TEST_KEY, 1, "t%d" % i, "SELF", f["template"], f["text"], rec)
    return KB.build(log, None)

def prod_audit(K, tasks, seed=0):
    import tempfile, shutil
    IL, AL, KB, sha = load_prod(); tmp = tempfile.mkdtemp(); rng = random.Random("prod:%d" % seed)
    rows = []; viol = []; not_identity = 0; non_prod_mismatch = 0; prod_vs_pointer = 0
    try:
        for task in tasks:
            cands, fix = task["cands"], task["fix"]
            fixes = {"decoy": adversarial_fixes(K, "kprior", task, rng)[0][:20], "cover": cover_all_fixes(task, cap=100)}
            stores = {k: prod_store(AL, KB, v, tmp) for k, v in fixes.items()}
            for oname in ("gen", "shuf", "rev"):
                cold = list(task["cold"])
                if oname == "shuf": random.Random("cold2:" + oname).shuffle(cold)
                if oname == "rev": cold.reverse()
                cc = [cands[j] for j in cold]; fpos = cold.index(fix); r = fpos + 1
                if IL.arm_order(cc, None) != list(range(len(cc))): not_identity += 1          # empty store = COLD exactly
                worst = [i for i in range(len(cc)) if i != fpos]; rng.shuffle(worst); worst.append(fpos)
                cases = [("synthetic_worst", IL.interleave(list(range(len(cc))), worst))]
                for sname, sb in stores.items():
                    o = IL.arm_order(cc, sb); cases.append(("prod/" + sname, o))
                    so = IL.store_order(cc, json.loads(sb))       # the store's own order (public function; the store bytes are JSON)
                    pointer = interleave(list(range(len(cc))), so, True)
                    if pointer != o: prod_vs_pointer += 1
                    if alt_interleave(list(range(len(cc))), so, True) != o: non_prod_mismatch += 1
                for sname, o in cases:
                    c = o.index(fpos) + 1
                    row = {"task": task["ident"], "order": oname, "store": sname, "r": r, "cost": c, "bound": 2 * r, "margin": 2 * r - c}
                    rows.append(row)
                    if c > 2 * r: viol.append(row)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # trained and shuffled nulls through the production function
    tmp = tempfile.mkdtemp(); null = {}
    try:
        tr = [t["cands"][t["fix"]] for t in tasks if t["ident"][0] == "E1"]
        trained = prod_store(AL, KB, tr, tmp)
        for name, sb in (("TRUE", trained), ("SHUFFLED", KB.shuffle(trained, 20261129)), ("EMPTY", None)):
            g = []; worst = 0; bad = 0
            for t in tasks:
                if t["ident"][0] == "E1": continue
                cc = [t["cands"][j] for j in t["cold"]]; fpos = list(t["cold"]).index(t["fix"]); r = fpos + 1
                c = IL.arm_order(cc, sb).index(fpos) + 1
                g.append(math.log2(r / c)); worst = max(worst, math.log2(c / r)); bad += c > 2 * r
            null[name] = {"n_tasks": len(g), "mean_gain_bits": round(sum(g) / len(g), 4) if g else None, "worst_cost_above_cold_bits": round(worst, 4), "violations_2r": bad}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    s = {"interleave_py_sha256": sha, "rows": len(rows), "violations": len(viol), "min_margin": min(x["margin"] for x in rows),
         "empty_store_not_identity_to_cold": not_identity, "production_vs_my_pointer_merge_mismatches": prod_vs_pointer,
         "production_vs_positional_merge_mismatches_NON_PRODUCTION": non_prod_mismatch, "tasks": len(tasks), "null": null,
         "empty_log_via_k_builder": "not applicable: k_builder.build refuses an absent/empty log; the empty store is None -> arm_order = COLD"}
    return s, rows, viol

def self_test():
    rng = random.Random(1); tasks = []
    for t in range(40):
        n = rng.randrange(5, 60)
        cands = [(rng.randrange(1, 6), rng.choice("abc"), rng.choice(("x", "y")), rng.randrange(3), "s%d" % i) for i in range(n)]
        cands = list(dict.fromkeys(cands)); tasks.append((("syn", 0, t), cands, rng.choice(cands)))
    rows = run_tasks(tasks, 3); s = summarise(rows)
    assert s["store_first"]["violations"] == 0 and s["cold_first"]["violations"] == 0, s
    assert all(v == len(rows) for v in s["null_store_exact_r"].values()), s["null_store_exact_r"]
    # the bounds are tight: some task attains them
    assert any(x["store_first"]["margin"] == 0 for x in rows) and any(x["cold_first"]["margin"] == 0 for x in rows)
    # a broken guard IS caught: a "score-sorted mixture" style order (store only first 1/4 then cold) can exceed 2r
    bad = False
    for ident, cands, fix in tasks:
        cold = list(cands); r = cold.index(fix) + 1; st = worst_store(cold, fix, rng)
        order = [x for x in st[:len(st) // 2]] + cold           # a store prefix of length n/2 before COLD: no interleave
        order = list(dict.fromkeys(order))
        bad = bad or cost(order, fix) > 2 * r
    assert bad, "the checker could not detect a non-interleaved store"
    # determinism
    assert json.dumps(summarise(run_tasks(tasks, 3)), sort_keys=True) == json.dumps(s, sort_keys=True)
    print("self-test ok:", json.dumps(s, sort_keys=True))
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=5); ap.add_argument("--out"); ap.add_argument("--self-test", action="store_true"); ap.add_argument("--v2", action="store_true"); ap.add_argument("--prod", action="store_true")
    ap.add_argument("--conds", default="E1,E2,E3,E4,E5"); ap.add_argument("--stages", default="1,2,3,4"); ap.add_argument("--idxs", default="0,1,2,3,4")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.prod:
        K = load_kp(); tasks = kp_tasks(K, a.seed, a.conds.split(","), [int(x) for x in a.stages.split(",")], [int(x) for x in a.idxs.split(",")], accept_cap=0)
        s, rows, viol = prod_audit(K, tasks, a.seed); s["seed"] = a.seed
        json.dump({"summary": s, "violations": viol, "rows": rows}, open(a.out, "w"), sort_keys=True)
        print(json.dumps(s, sort_keys=True))
        return 0 if not viol and s["empty_store_not_identity_to_cold"] == 0 and s["production_vs_my_pointer_merge_mismatches"] == 0 else 1
    if a.v2:
        K = load_kp(); tasks = kp_tasks(K, a.seed, a.conds.split(","), [int(x) for x in a.stages.split(",")], [int(x) for x in a.idxs.split(",")])
        s, rows, viol, multi = audit_v2(K, tasks, a.seed); s["tasks"] = len(tasks); s["seed"] = a.seed
        s["kprior_files_sha256"] = {f: hashlib.sha256(open(os.path.join(KP, f), "rb").read()).hexdigest() for f in ("kp_common.py",)}
        s["null"] = null_tests(K, tasks, a.seed)
        json.dump({"summary": s, "violations": viol, "multi_accept": multi, "rows": rows}, open(a.out, "w"), sort_keys=True)
        print(json.dumps(s, sort_keys=True))
        return 0 if not viol and s["multi_accept_violations"] == 0 else 1
    tasks = tasks_from_generator(a.seed, a.conds.split(","), [int(x) for x in a.stages.split(",")], [int(x) for x in a.idxs.split(",")])
    rows = run_tasks(tasks, a.seed); s = summarise(rows); s["tasks"] = len(tasks); s["seed"] = a.seed
    s["null_store_30_tasks"] = {rep: sum(1 for r in rows[:90] if r["null"][rep] == r["r"]) for rep in REPS}
    s["trained"] = trained_eval(tasks)
    json.dump({"summary": s, "rows": rows}, open(a.out, "w"), sort_keys=True)
    print(json.dumps(s, sort_keys=True))
    return 0 if s["store_first"]["violations"] == 0 and s["cold_first"]["violations"] == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
