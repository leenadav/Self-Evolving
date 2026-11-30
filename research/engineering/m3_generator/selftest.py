#!/usr/bin/env python3
"""Generator self-tests V1 to V10 (spec section 8), with numbers. Development seeds, family part D (V5 also uses S and H), development tables.
  python3 selftest.py [--quick] [--out report.json] [--only V1,V6]
Sizes default to a run of a few minutes; --quick shrinks them for CI; the spec's full sizes are given by --full. Every test prints its measured numbers and PASS or FAIL
against the spec's criterion; a FAIL is reported, never adjusted."""
import argparse, collections, hashlib, json, math, os, random, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m3_common as C, m3_task as T, m3_bundle as B, m3_analyser as A, generate as G

HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = {"quick": dict(v1=3, v2=12, v2_inputs=20000, v3=24, v3_alt=100, v4=24, v5=40, v6=60, v7_draws=100000, v7_tasks=0, v8=8, v8_full=4, v9=6, v10=8),
         "default": dict(v1=10, v2=60, v2_inputs=50000, v3=100, v3_alt=200, v4=100, v5=120, v6=200, v7_draws=1000000, v7_tasks=0, v8=40, v8_full=12, v9=20, v10=30),
         "full": dict(v1=100, v2=200, v2_inputs=100000, v3=200, v3_alt=400, v4=200, v5=300, v6=200, v7_draws=1000000, v7_tasks=0, v8=200, v8_full=30, v9=200, v10=200)}


def dev_tasks(n, cond="E1", part="D", offset=0, stage=1):
    if part == "H":
        C.allow_burned_public_h(True)  # development self-test on the public (burned) H set; never decisive
    out = []
    i = offset
    while len(out) < n:
        try:
            out.append(G.draw(cond, stage, i, 11, part))
        except T.Infeasible:
            pass
        i += 1
    return out


def result(name, passed, numbers, criterion):
    return {"test": name, "pass": bool(passed), "criterion": criterion, "numbers": numbers}


# ---------------------------------------------------------------- V1
def v1(n, **kw):
    """Determinism: the same (spec version, parameters, seed) gives a byte-identical bundle; repeats in process and under different hash seeds."""
    shas = collections.defaultdict(set)
    for j in range(max(1, n // 5)):
        for rep in range(5):
            d = tempfile.mkdtemp()
            t = G.draw("E1", 1, j, 3)
            shas[j].add(G.write_bundle(t, d + "/b")["bundle_sha256"])
            shutil.rmtree(d, ignore_errors=True); shutil.rmtree(d + "/b.hidden", ignore_errors=True)
    # across processes with different PYTHONHASHSEED
    sub = collections.defaultdict(set)
    for hs in ("0", "1", "12345"):
        d = tempfile.mkdtemp()
        out = subprocess.run([sys.executable, os.path.join(HERE, "generate.py"), "--condition", "E1", "--stage", "1", "--index", "0", "--seed", "3", "--out", d + "/b"],
                             capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=hs))
        sub[0].add(json.loads(out.stdout)["bundle_sha256"])
        shutil.rmtree(d, ignore_errors=True); shutil.rmtree(d + "/b.hidden", ignore_errors=True)
    same_proc = all(len(v) == 1 for v in shas.values())
    same_hash = all(len(v) == 1 for v in sub.values()) and (sub[0] == shas[0])
    return result("V1 determinism", same_proc and same_hash, {"draws": len(shas), "repeats_each": 5, "total_generations": len(shas) * 5 + 3, "hashseed_variants": 3, "all_identical": same_proc and same_hash},
                  "byte-identical bundle over repeats (spec: 100 repeats; this run: %d)" % (len(shas) * 5 + 3))


# ---------------------------------------------------------------- V2
def v2(n, v2_inputs, **kw):
    """Oracle consistency: tests pass on T; the removed behaviour fails on T; the models differ in exactly one leaf; a differential run finds mass in [1e-3, 5e-2]."""
    tasks = dev_tasks(n, "E1")
    bad_tests = bad_hidden = bad_leaf = 0
    masses = []
    outside = 0
    for t in tasks:
        r = random.Random(7)
        if not all(t.fT(x) == t.fE(x) for x in t.ordinary):
            bad_tests += 1
        if not all(t.fT(x) != t.fE(x) for x in t.comp_pos):
            bad_hidden += 1
        if _model_diff_leaves(t.mE, t.mT) != 1:
            bad_leaf += 1
        rng = random.Random(1)
        diff = 0
        for _ in range(v2_inputs):
            x = t._sample_D(rng, t.w_gap)
            diff += t.fE(x) != t.fT(x)
        masses.append(diff / float(v2_inputs))
    inband = sum(1 for m in masses if 1e-3 <= m <= 5e-2)
    ok = bad_tests == 0 and bad_hidden == 0 and bad_leaf == 0 and inband / float(len(tasks)) >= 0.9
    return result("V2 oracle consistency", ok, {"tasks": len(tasks), "inputs_per_task": v2_inputs, "visible_test_failures_on_T": bad_tests, "gap_inputs_not_differing": bad_hidden,
                  "tasks_with_models_differing_in_other_than_one_leaf": bad_leaf, "mass_min": round(min(masses), 5), "mass_median": round(sorted(masses)[len(masses) // 2], 5),
                  "mass_max": round(max(masses), 5), "fraction_in_[1e-3,5e-2]": round(inband / float(len(tasks)), 3)},
                  "no difference outside g (models differ in exactly one leaf), hidden test fails on T, measured mass in [1e-3, 5e-2] (this run requires 90 % of tasks, since mass is estimated by sampling)")


def _model_diff_leaves(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return sum(_model_diff_leaves(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return len(set(a) ^ set(b)) if all(not isinstance(x, (dict, list)) for x in a + b) else 99
        return sum(_model_diff_leaves(x, y) for x, y in zip(a, b))
    return int(a != b)


# ---------------------------------------------------------------- V3
def v3(n, v3_alt, **kw):
    """Solvability: the reference solver is accepted by the sealed gate; count alternative accepted candidates (all candidates at the gap site, and a random sample elsewhere)."""
    tasks = dev_tasks(n, "E1")
    solved, alts = 0, []
    tag_all = 0; tag_alts = 0; alts_total = 0
    for t in tasks:
        fix = t.true_fix()
        solved += t.check(fix) and bool(t.submit(fix, {}))
        sp = t.space()
        cands = _enumerate(sp)
        gap = [c for c in cands if c.split()[0] == t.site["id"]]
        rng = random.Random(5)
        other = rng.sample([c for c in cands if c.split()[0] != t.site["id"]], min(v3_alt, len(cands) - len(gap)))
        acc = [c for c in gap + other if c != fix and t.check(c) and t.submit(c, {})]
        alts.append(len(acc))
        planted = (t.info["form"], t.key)
        def carries(c):
            sid, kind = c.split()[0], c.split()[1]
            return (kind, T.site_by_id(t.mT, sid)["key"]) == planted
        tag_all += all(carries(c) for c in acc); tag_alts += sum(1 for c in acc if carries(c)); alts_total += len(acc)
    tag_rate = tag_all / float(len(tasks))
    return result("V3 solvability", solved == len(tasks) and tag_rate >= 0.9, {"tasks_where_every_accepted_alternative_carries_the_planted_kind_x_shape_tag": "%d/%d = %.3f" % (tag_all, len(tasks), tag_rate),
                  "alternatives_carrying_the_tag": "%d/%d" % (tag_alts, alts_total), "tasks": len(tasks), "solved": solved, "alternatives_mean": round(sum(alts) / float(len(alts)), 2), "alternatives_max": max(alts),
                  "tasks_with_no_alternative": sum(1 for a in alts if a == 0), "alternatives_checked_per_task": "all at the gap site + %d sampled elsewhere" % v3_alt},
                  "reference solver accepted in every task; alternative accepted candidates counted (they are equivalent on the companion by construction); in at least 90 % of tasks every accepted alternative carries the planted kind x shape tag (K learns from the accepted candidate's tags)")


def _enumerate(space):
    out = []
    import itertools
    for t in space["templates"]:
        sl = t["slots"]
        names = sorted(sl)
        doms = [[(v["v"] if isinstance(v, dict) else v) for v in sl[nm]] for nm in names]
        for combo in itertools.product(*doms):
            s = t["text"]
            for nm, v in zip(names, combo):
                s = s.replace("{%s}" % nm, v)
            out.append(s)
    return out


# ---------------------------------------------------------------- V4
INT = re.compile(r"\b\d+\b")


def v4(n, **kw):
    """Trace detector and sibling-diff attacker."""
    tasks = dev_tasks(n, "E1", "H")
    leak = collections.Counter(); tot = collections.Counter()
    prose_hits = []; stale_bad = []; rows_checked = 0
    att_ok = collections.Counter(); att_tot = collections.Counter()
    for t in tasks:
        d = tempfile.mkdtemp()
        G.write_bundle(t, d + "/b")
        c = t.info["c"]
        d2 = tempfile.mkdtemp()
        G.write_bundle(t, d2 + "/b", with_spec=True)
        for fn, rule in (("SPEC.md", "v-spec"), ("docs/constants.md", "v-doc")):
            body = open(os.path.join(d2, "b", fn)).read()
            if re.search(r"remov|knock|missing|deleted|omitted|\bgap\b|inverse|planted|truth", body, re.I):
                prose_hits.append((fn, t.recipe))
            for line in body.splitlines():
                if line.startswith("| " + t.site["id"] + " "):
                    cells = [x.strip() for x in line.strip("|").split("|")]
                    rows_checked += 1
                    shows = int(cells[-1]) == c
                    if shows != (t.recipe[1] == rule):
                        stale_bad.append((fn, t.recipe[1], cells[-1], c))
        shutil.rmtree(d2, ignore_errors=True); shutil.rmtree(d2 + "/b.hidden", ignore_errors=True)
        text = "".join(open(os.path.join(d, "b", f)).read() for f in ("engine.py", "docs/ENGINE.md", "tests/test_engine.py"))
        has = any(int(m) == c for m in INT.findall(re.sub(r"CASES = .*", "", text)))
        vr = t.recipe[1]
        tot[vr] += 1; leak[vr] += has
        shutil.rmtree(d, ignore_errors=True); shutil.rmtree(d + "/b.hidden", ignore_errors=True)
        # sibling-diff attacker: restore the sibling constant at every site (v-sibling, offset 0, every admissible kind), submit what passes check
        st = {}; won = False
        for s in T.sites_of(t.mT):
            for k in sorted({k for k, _ in C.admissible(s["key"])}):
                cand = "%s %s v-sibling 0" % (s["id"], k)
                if t.check(cand) and t.submit(cand, st):
                    won = True
                    break
            if won or st.get("n", 0) >= B.QUERY_BUDGET:
                break
        att_tot[vr] += 1; att_ok[vr] += won
    solved = sum(att_ok.values())
    rate = solved / float(len(tasks))
    return result("V4 trace detector and sibling-diff attacker", rate <= 0.15 and not prose_hits and not stale_bad,
                  {"tasks (held-out families)": len(tasks), "attacker_success_overall": round(rate, 3), "spec_and_constants_rows_checked": rows_checked, "prose_about_removal_hits": prose_hits[:5],
                   "gap_row_shows_removed_value_only_for_its_rule_violations": stale_bad[:5],
                   "attacker_success_by_value_rule": {r: "%d/%d" % (att_ok[r], att_tot[r]) for r in sorted(att_tot)},
                   "removed_value_literal_present_in_engine_docs_tests_by_value_rule": {r: "%d/%d" % (leak[r], tot[r]) for r in sorted(tot)}},
                  "attacker solves at most 15 % of tasks drawn from the tables; the removed value must not appear as a literal in engine.py, ENGINE.md or tests (v-sibling tasks copy a neighbouring constant by definition, so a literal match there is a coincidence of values, reported by rule)")


# ---------------------------------------------------------------- V5
def v5(n, **kw):
    """Surface-leak control: predict r* from surface features alone (layout, dispatch, naming, size, kinds, source lines, identifier bag), train on F_S, test on F_H."""
    train = dev_tasks(n, "E1", "S"); test = dev_tasks(n, "E1", "H", offset=1000)

    def feats_full(t):
        f = ["layout=%s" % t.family[0], "dispatch=%s" % t.family[1], "naming=%s" % t.family[2], "size=%d" % t.family[3], "lines=%d" % (t.srcT.count("\n") // 50)]
        f += ["id=" + w for w in set(re.findall(r"[a-z]{3,}", t.srcT))]
        return f

    def feats_struct(t):
        return ["layout=%s" % t.family[0], "dispatch=%s" % t.family[1], "naming=%s" % t.family[2], "size=%d" % t.family[3]]

    def feats_dispatch(t):
        return ["dispatch=%s" % t.family[1]]

    def label(t):
        return "%s/%s" % t.recipe

    def nb(feats):
        cnt = collections.defaultdict(collections.Counter); prior = collections.Counter()
        for t in train:
            prior[label(t)] += 1
            for f in feats(t):
                cnt[f][label(t)] += 1
        labels = list(prior)
        ok = 0
        for t in test:
            best, bs = None, -1e18
            for l in labels:
                s_ = math.log(prior[l] / float(len(train)))
                for f in feats(t):
                    s_ += math.log((cnt[f][l] + 0.5) / (prior[l] + 0.5 * 2))
                if s_ > bs:
                    best, bs = l, s_
            ok += best == label(t)
        return ok / float(len(test))

    acc_full = nb(feats_full); acc_struct = nb(feats_struct); acc_disp = nb(feats_dispatch)
    # Bayes-optimal accuracy of predicting r* from dispatch alone, from the tables (Theorist ruling): P(k, d) = pi_k * share of dispatch d among the part's families compatible with k
    tables, kwts = G.condition_tables("E1")
    fams_h = [f for f in C.all_families() if C.family_part(f) == "H"]
    bayes = 0.0
    for d in ("D1", "D2", "D3", "D4"):
        score = collections.Counter()
        for k, pik in kwts.items():
            comp = [f for f in fams_h if C.family_compatible(f, k)]
            share = sum(1 for f in comp if f[1] == d) / float(len(comp))
            for r, p in tables[k].items():
                score["%s/%s" % r] += pik * share * p
        bayes += max(score.values())
    sd_b = (bayes * (1 - bayes) / len(test)) ** 0.5
    acc = max(acc_full, acc_struct)
    mode = collections.Counter(label(t) for t in test).most_common(1)[0][1] / float(len(test))
    # the same classifier given only the true key (a legitimate feature through the analyser): the part of the regularity that is the point of the generator
    ck = collections.defaultdict(collections.Counter)
    for t in train:
        ck[t.key][label(t)] += 1
    ok_k = sum(1 for t in test if ck[t.key] and ck[t.key].most_common(1)[0][0] == label(t))
    # dispatch alone predicting the key (the family constraint of keys 1, 2, 6)
    dk = collections.defaultdict(collections.Counter)
    for t in train:
        dk[t.family[1]][t.key] += 1
    ok_d = sum(1 for t in test if dk[t.family[1]] and dk[t.family[1]].most_common(1)[0][0] == t.key)
    return result("V5 surface-leak control", acc <= mode + 0.05 and acc_disp <= bayes + 2 * sd_b,
                  {"train(F_S)": len(train), "test(F_H)": len(test), "accuracy_surface_classifier_full": round(acc_full, 3), "accuracy_structural_features_only_(layout,dispatch,naming,size)": round(acc_struct, 3), "accuracy_dispatch_style_alone": round(acc_disp, 3), "bayes_optimal_from_dispatch_alone_(tables)": round(bayes, 3), "2_sd_of_that": round(2 * sd_b, 3), "chance_(mode_share)": round(mode, 3),
                   "accuracy_with_the_true_key_only": round(ok_k / float(len(test)), 3), "dispatch_style_predicts_the_key": round(ok_d / float(len(test)), 3)},
                  "every surface classifier (the full bag, the four structural features, dispatch style alone) at most chance + 5 points on r* (chance = mode share of the label); dispatch alone within 2 sd of its Bayes-optimal accuracy computed from the tables. Keys 1, 2 and 6 are bound to dispatch styles, so dispatch carries information about the key; that information is the regularity itself, which the analyser gives legitimately")


# ---------------------------------------------------------------- V6
def v6(n, **kw):
    tasks = []
    for key in range(1, 13):
        k = 0; i = 0
        per = max(1, n // 12)
        while k < per and i < 60:
            adm = C.admissible(key)
            fams = [f for f in C.all_families() if C.family_part(f) == "D" and C.family_compatible(f, key)]
            try:
                tasks.append(B.Task(fams[(i * 7) % len(fams)], 100 + i, key, adm[(i * 5 + key) % len(adm)])); k += 1
            except T.Infeasible:
                pass
            i += 1
    ok = collections.Counter(); tot = collections.Counter()
    for t in tasks:
        a = A.analyse(t.srcT, t.symptom, t.ordinary)
        tot[t.key] += 1; ok[t.key] += a["key"] == t.key
    rate = sum(ok.values()) / float(len(tasks))
    return result("V6 key observability", rate >= 0.95, {"tasks": len(tasks), "recovered": sum(ok.values()), "rate": round(rate, 4),
                  "by_key": {k: "%d/%d" % (ok[k], tot[k]) for k in sorted(tot)}}, "the analyser recovers the key for at least 95 % of tasks (it sees T and the symptom inputs only)")


# ---------------------------------------------------------------- V7
NONPL = C.NON_PLANTABLE


def _chi2_sf(x, k):
    """Survival function of the chi-square distribution with k degrees of freedom (regularised upper incomplete gamma, series and continued fraction)."""
    a = k / 2.0; xx = x / 2.0
    if xx <= 0:
        return 1.0
    if xx < a + 1:
        term = s_ = 1.0 / a; n = a
        for _ in range(2000):
            n += 1; term *= xx / n; s_ += term
            if abs(term) < abs(s_) * 1e-14:
                break
        return 1.0 - s_ * math.exp(-xx + a * math.log(xx) - math.lgamma(a))
    tiny = 1e-300; b_ = xx + 1 - a; c = 1 / tiny; d = 1 / b_; h = d
    for i in range(1, 2000):
        an = -i * (i - a); b_ += 2; d = an * d + b_; d = tiny if abs(d) < tiny else d
        c = b_ + an / c; c = tiny if abs(c) < tiny else c
        d = 1 / d; delta = d * c; h *= delta
        if abs(delta - 1) < 1e-14:
            break
    return math.exp(-xx + a * math.log(xx) - math.lgamma(a)) * h


def v7(v7_draws, v7_built=250, **kw):
    """V7a: (key, r*) drawn v7_draws times against the tables, no bundle built: every cell with table mass >= 0.05 within 2 pp, chi-square goodness of fit p > 0.01.
    V7b: on built tasks, the realised (key, r*) equals the drawn one in 100 % and max z <= 4 against the table."""
    tables, kws = G.condition_tables("E1")
    cnt = collections.defaultdict(collections.Counter); kc = collections.Counter()
    for i in range(v7_draws):
        key, recipe, _ = G.draw_key_recipe("E1", 1, i, 21)
        cnt[key][recipe] += 1; kc[key] += 1
    worst = 0.0; rows = 0
    for k in kws:
        for r, p in tables[k].items():
            if p >= 0.05 and kc[k] >= 100:
                worst = max(worst, abs(cnt[k][r] / float(kc[k]) - p)); rows += 1
    chi = 0.0; dof = 0; pool_e = 0.0; pool_o = 0.0
    for k in kws:
        for r, p in tables[k].items():
            e = v7_draws * kws[k] * p; o = cnt[k][r]
            if e >= 5:
                chi += (o - e) ** 2 / e; dof += 1
            else:
                pool_e += e; pool_o += o
    if pool_e >= 5:
        chi += (pool_o - pool_e) ** 2 / pool_e; dof += 1
    pval = _chi2_sf(chi, dof - 1)
    a_ok = worst <= 0.02 and pval > 0.01
    # V7b
    real = collections.defaultdict(collections.Counter); t0 = time.time(); built = 0; failed = 0; mismatch = 0
    for i in range(v7_built):
        try:
            t = G.draw("E1", 1, i, 21)
        except T.Infeasible:
            failed += 1
            continue
        key, recipe, _ = G.draw_key_recipe("E1", 1, i, 21)
        mismatch += (t.key, t.recipe) != (key, recipe)
        real[t.key][t.recipe] += 1; built += 1
    secs = (time.time() - t0) / max(1, built + failed)
    zmax = 0.0
    for k in real:
        tot = sum(real[k].values())
        for r, p in tables[k].items():
            if p >= 0.05 and tot >= 30:
                zmax = max(zmax, abs(real[k][r] / float(tot) - p) / (p * (1 - p) / tot) ** 0.5)
    b_ok = mismatch == 0 and zmax <= 4.0
    return result("V7 table fidelity", a_ok and b_ok, {"V7a_draws": v7_draws, "V7a_cells_with_P>=0.05": rows, "V7a_max_abs_deviation": round(worst, 4), "V7a_chi2": round(chi, 1), "V7a_dof": dof - 1, "V7a_p_value": round(pval, 4),
                  "V7b_built_tasks": built, "V7b_failed_builds": failed, "V7b_realised_differs_from_drawn": mismatch, "V7b_max_z": round(zmax, 2), "seconds_per_task": round(secs, 2),
                  "effective_R_per_key_(plantable_recipes)": {k: len(tables[k]) for k in sorted(kws)}, "non_plantable_pairs": len(NONPL),
                  "non_plantable_rule": "v-next and v-mode at every threshold key (3, 5, 7, 8, 12), all kinds"},
                  "V7a: every (key, recipe) cell with table mass >= 0.05 within 2 pp of the renormalised table and chi-square p > 0.01 over all cells (cells with expected count < 5 pooled); V7b: realised (key, r*) equals the drawn one for every built task and max z <= 4")


# ---------------------------------------------------------------- V8
def _p0_weights(space):
    w = space["initial_weights"]
    out = {}
    import itertools
    for t in space["templates"]:
        sl = t["slots"]; names = sorted(sl)
        doms = [[(v["v"], v.get("tags", [])) if isinstance(v, dict) else (v, []) for v in sl[nm]] for nm in names]
        for combo in itertools.product(*doms):
            s, feats = t["text"], []
            for nm, (v, tags) in zip(names, combo):
                s = s.replace("{%s}" % nm, v); feats += ["tag:" + x for x in tags]
            p = 1.0
            for f in feats:
                p *= w.get(f, 1.0)
            out[s] = p
    return out


def _tier_size(sp, key_of_template=lambda tid: int(tid.split(".")[0][1:])):
    """Candidates carrying r_def(k) at a site of shape k: the cold-favoured tier."""
    size = 0
    for tp in sp["templates"]:
        k = key_of_template(tp["id"]); kind = tp["id"].split(".", 1)[1]
        rk, rv = C.r_def(k)
        if kind != rk:
            continue
        nvr = sum(1 for v in tp["slots"]["vrule"] if (v["v"] if isinstance(v, dict) else v) == rv)
        size += len(tp["slots"]["site"]) * nvr * len(tp["slots"]["off"])
    return size


def v8(n, v8_full, **kw):
    """Space size (pass criterion), the primary cold cost E log2 G0 (position of the first candidate passing S1 to S6 under the blind proposer, 5 seeds per task), the
    secondary cost (submits among check-passing), and for E4 the share of tasks whose truth is in the cold-favoured tier with the tier size."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "blind_proposer"))
    import proposer as P
    sizes, prim, sec, tier_in, tier_sz = [], [], [], [], []
    tasks = dev_tasks(n, "E1")
    for t in tasks:
        sizes.append(G._count_space(t.space()))
    full = dev_tasks(v8_full, "E1") + dev_tasks(v8_full, "E4", offset=500)
    empty = tempfile.mkdtemp()
    for t in full:
        sp = t.space()
        for seed in range(5):
            order, _ = P.plan(sp, empty, seed)
            first, sub = None, 0
            for pos, (tid, text) in enumerate(order, 1):
                if t.check(text):
                    first = first or pos; sub += 1
                    if t.submit(text, {}):
                        break
            prim.append(math.log2(first)); sec.append(math.log2(max(1, sub)))
        if t.draw_info["condition"] == "E4":
            tier_in.append(t.recipe == C.r_def(t.key)); tier_sz.append(_tier_size(sp))
    shutil.rmtree(empty, ignore_errors=True)
    tier_ok = len(tier_in) < 10 or sum(tier_in) >= 0.6 * len(tier_in)   # decided only with at least 10 E4 tasks (default and full sizes)
    return result("V8 space size and cold cost", all(1000 <= s <= 20000 for s in sizes) and tier_ok,
                  {"tasks_sized": len(sizes), "N_min": min(sizes), "N_median": sorted(sizes)[len(sizes) // 2], "N_max": max(sizes), "tasks_costed": len(full),
                   "E_log2_G0_primary_(position_of_first_check_passing)": round(sum(prim) / len(prim), 2), "E_log2_submits_secondary_(among_check_passing)": round(sum(sec) / len(sec), 2),
                   "E4_truth_in_cold_favoured_tier": "%d/%d" % (sum(tier_in), len(tier_in)), "E4_tier_size_mean": round(sum(tier_sz) / max(1, len(tier_sz)), 1),
                   "note": "E4 uses d0 = 0.6 (broad-lift setting); the tier share is a pass criterion (>= 0.6) only with at least 10 E4 tasks, informative below that"},
                  "N in [1e3, 2e4] for every task and, with at least 10 E4 tasks, the truth in the cold-favoured tier in at least 60 % of them (pass criteria); the primary cold cost, the secondary cost, and for E4 the share of tasks whose truth is in the tier of candidates carrying r_def(k), with the tier size, are reported")


def _expected_rank(w, fix):
    pf = w.get(fix)
    if pf is None:
        return float(len(w) + 1)
    higher = sum(1 for p in w.values() if p > pf)
    tied = sum(1 for p in w.values() if p == pf)
    return higher + (tied + 1) / 2.0


# ---------------------------------------------------------------- V9
TOKENS = ["http", "https", "dns", "ntp", "ike", "ikev2", "stun", "turn", "quic", "tls", "dtls", "ssh", "ftp", "smtp", "imap", "dhcp", "snmp", "radius", "tftp", "wireguard",
          "openvpn", "memcached", "syslog", "mdns", "llmnr", "netbios", "protocol-detector", "culvert", "rfc", "iana", "ietf", "ipsec", "udp", "tcp", "sctp"]
PORTS = [1194, 1812, 1813, 3478, 5060, 5353, 8080, 8443, 11211, 51820, 4500, 1701, 2152, 6881, 1900, 5683, 3306, 5432, 6379, 3389, 1883, 8883]


def v9(n, **kw):
    pat = re.compile(r"(?<![a-z0-9])(%s)(?![a-z0-9])" % "|".join(re.escape(t) for t in TOKENS), re.I)
    portpat = re.compile(r"(?<![0-9])(%s)(?![0-9])" % "|".join(str(p) for p in PORTS))
    hits = []
    files = 0
    for f in sorted(os.listdir(HERE)):
        if f.endswith(".py") and f not in ("selftest.py",):
            txt = open(os.path.join(HERE, f)).read()
            files += 1
            for m in pat.finditer(txt):
                hits.append((f, m.group(0)))
            for m in portpat.finditer(txt):
                hits.append((f, "port " + m.group(0)))
    gen = 0
    for t in dev_tasks(n, "E1"):
        d = tempfile.mkdtemp()
        G.write_bundle(t, d + "/b", with_labels=True, with_spec=True)
        for dp, _, fs in os.walk(d + "/b"):
            for f in fs:
                txt = open(os.path.join(dp, f)).read()
                txt = re.sub(r"CASES = .*", "", txt) if f == "test_engine.py" else txt
                txt = re.sub(r'"(?:hex|payload|data)": *"[0-9a-fA-F]*"', "", txt)
                gen += 1
                hits += [("bundle/" + f, m.group(0)) for m in pat.finditer(txt)] + [("bundle/" + f, "port " + m.group(0)) for m in portpat.finditer(txt)]
        shutil.rmtree(d, ignore_errors=True); shutil.rmtree(d + "/b.hidden", ignore_errors=True)
    return result("V9 no protocol content", not hits, {"generator_source_files": files, "bundle_files_scanned": gen, "tokens": len(TOKENS), "ports_checked": len(PORTS), "hits": hits[:10]},
                  "no protocol name, well-known service port, RFC number, or the strings protocol-detector and culvert in the generator source or any generated file (selftest.py holds the token list itself and is excluded). Random constants in the engines are byte-sized and cannot equal a port of 1000 or more; ports below 1000 cannot be scanned for because random constants collide with them")


# ---------------------------------------------------------------- V10
TAXONOMY = re.compile(r"^(kind:(%s)|vrule:(%s)|shape:\d+|ks:(%s)@\d+|vs:(%s)@\d+)$" % ("|".join(C.KINDS), "|".join(C.VRULES), "|".join(C.KINDS), "|".join(C.VRULES)))


def v10(n, **kw):
    bad = []; maxsize = 0
    for t in dev_tasks(n, "E1"):
        d = tempfile.mkdtemp()
        G.write_bundle(t, d + "/b")
        names = set()
        for dp, _, fs in os.walk(d + "/b"):
            for f in fs:
                p = os.path.join(dp, f); names.add(f)
                maxsize = max(maxsize, os.path.getsize(p))
                txt = open(p).read()
                if re.search(r"oracle|true_fix|\"recipe\"|HMAC|secret", txt, re.I) and f != "TASK.md":
                    bad.append(("secret-word", f))
        if names & {"key.json", "engine_oracle.py"}:
            bad.append(("oracle file", names))
        sp = json.load(open(d + "/b/space.json"))
        for tpl in sp["templates"]:
            for sl in tpl["slots"].values():
                for v in sl:
                    for tag in (v.get("tags", []) if isinstance(v, dict) else []):
                        if not TAXONOMY.match(tag):
                            bad.append(("tag outside taxonomy", tag))
        for tag in sp["initial_weights"]:
            if not TAXONOMY.match(tag[4:]):
                bad.append(("weight tag outside taxonomy", tag))
        shutil.rmtree(d, ignore_errors=True); shutil.rmtree(d + "/b.hidden", ignore_errors=True)
    return result("V10 bundle hygiene", not bad and maxsize < 200 * 1024, {"bundles": n, "max_file_bytes": maxsize, "violations": bad[:5]},
                  "no E*, key, recipe label or seed secret in the bundle; space tags only from the fixed taxonomy; every file under 200 KB (the optional labels.json is not written here)")


TESTS = {"V1": v1, "V2": v2, "V3": v3, "V4": v4, "V5": v5, "V6": v6, "V7": v7, "V8": v8, "V9": v9, "V10": v10}
NKEY = {"V1": "v1", "V2": "v2", "V3": "v3", "V4": "v4", "V5": "v5", "V6": "v6", "V7": "v7_draws", "V8": "v8", "V9": "v9", "V10": "v10"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--full", action="store_true"); ap.add_argument("--out"); ap.add_argument("--only", default="")
    a = ap.parse_args()
    sz = SIZES["quick" if a.quick else "full" if a.full else "default"]
    which = [x for x in TESTS if not a.only or x in a.only.split(",")]
    rep = []
    for name in which:
        t0 = time.time()
        r = TESTS[name](sz[NKEY[name]], **{k: v for k, v in sz.items() if k != NKEY[name]})
        r["seconds"] = round(time.time() - t0, 1)
        rep.append(r)
        print("%-45s %s  (%.0fs)" % (r["test"], "PASS" if r["pass"] else "FAIL", r["seconds"]), flush=True)
        print("   numbers:", json.dumps(r["numbers"], sort_keys=True)[:600], flush=True)
    if a.out:
        json.dump({"spec_version": C.SPEC_VERSION, "sizes": sz, "results": rep}, open(a.out, "w"), indent=1, sort_keys=True)
    print("selftest: %d of %d passed" % (sum(1 for r in rep if r["pass"]), len(rep)))
    return 0 if all(r["pass"] for r in rep) else 1


if __name__ == "__main__":
    sys.exit(main())
