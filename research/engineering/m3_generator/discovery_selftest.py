#!/usr/bin/env python3
"""Self-tests of the discovery variant for PREREG_M1_SYNTH section 8 item 7 (development tasks only; V7 is the generator's own and is not re-run: discover.py
uses generate.draw unchanged, so the (key, recipe) draw and the built engines are those of selftest V7).

  python3 discovery_selftest.py [--n 200] [--beta 0.02] [--traffic-n 2000] [--only V1,V4,V5,V11] [--out report.json]

V1  determinism: the same parameters give byte-identical bundles and keys over repeats and under different PYTHONHASHSEED values.
V4  no key leak by a trace scan: no bundle file other than engine.py names a recipe, rule, key, gap, symptom or oracle; no source line that exists only in the oracle
    appears in any file; no gap input of the traffic appears in the tests or in ordinary.jsonl; SPEC.md lists every oracle kind uniformly and marks none.
V5  a surface classifier (dispatch style, layout, naming, size) cannot predict the gap site's construct key above the mode share + 5 points (train F_S, test F_H).
    Keys 1, 2 and 6 are bound to dispatch styles by the generator's family constraint, so dispatch carries information about the key; the Bayes-optimal accuracy from the
    tables is reported next to it, as in selftest V5.
V12 surface separation: see v12. V11 no-reference floor: a traffic-only arm that never reads the engine (group the traffic by its first two bytes, propose the smallest group of at least 5 messages as the
    gap cluster) has recall on the gap cluster at most its chance level (the group's share of the traffic) + 5 points, per stratum; the relabel stratum is the one the
    prereg binds. Abstain-stratum recall is reported without a bound: the engine's abstentions are a legitimate signal there."""
import argparse
import collections
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate as G  # noqa: E402
import discover as D  # noqa: E402
import m3_common as C  # noqa: E402
from selftest import result  # noqa: E402
import m3_task as T  # noqa: E402

CFG = {"relabel": 0.4, "decorrelate": True, "independent": False, "offset": 0}


def dev_tasks(n, cond="E1", part="D", offset=0, stage=1, beta=None):
    """Development tasks drawn the way the discovery variant draws them (relabel share and decorrelated key); part H is the burned public set, opted in for self-tests only."""
    if part == "H":
        C.allow_burned_public_h(True)
    out, i = [], offset + CFG["offset"]
    while len(out) < n:
        try:
            out.append(G.draw(cond, stage, i, 11, part, relabel_share=CFG["relabel"], decorrelate_dispatch=CFG["decorrelate"],
                              kind_share_beta=(beta if CFG["independent"] else None)))
        except T.Infeasible:
            pass
        i += 1
    return out


FORBIDDEN = re.compile(r"add-literal|add-arm|widen-bound|raise-limit|clear-mask-bit|reorder-rules|add-version-branch|add-table-entry|v-spec|v-next|v-sibling|v-mode|v-extreme|v-doc|"
                       r"\bgap\b|symptom|oracle|knock|hidden|beta_est|stratum", re.I)


SITE_ID = re.compile(r"\bk\d+\.[tg]\d*\b")


def _bundle(t, beta, n, labels=True, spec=False):
    out = os.path.join(tempfile.mkdtemp(), "b")
    info = D.write_discovery_bundle(t, out, beta, n, labels, spec, 64 if labels else None)  # n_L = 64 (prereg); the harness fixes it, never the arm
    with open(out + ".hidden/key.json") as f:
        key = json.load(f)
    return out, key, info


def _read(p):
    with open(p) as f:
        return f.read()


def v1(n, beta, tn):
    same = True
    runs = 0
    for j in range(max(1, n // 20)):
        shas = set()
        for _ in range(3):
            out, key, info = _bundle(G.draw("E1", 1, j, 3, relabel_share=CFG["relabel"], decorrelate_dispatch=CFG["decorrelate"], kind_share_beta=(beta if CFG["independent"] else None)), beta, tn)
            shas.add((info["bundle_sha256"], json.dumps(key, sort_keys=True)))
            runs += 1
            shutil.rmtree(os.path.dirname(out), ignore_errors=True)
        same &= len(shas) == 1
    sub = set()
    for hs in ("0", "1", "12345"):
        d = tempfile.mkdtemp()
        o = subprocess.run([sys.executable, os.path.join(HERE, "discover.py"), "--condition", "E1", "--stage", "1", "--index", "0", "--seed", "3", "--beta", repr(beta),
                            "--traffic-n", str(tn), "--with-labels", "--n-labels", "100", "--with-spec", "--out", d + "/b"],
                           capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=hs))
        sub.add(json.loads(o.stdout)["bundle_sha256"])
        runs += 1
    return result("V1 determinism", same and len(sub) == 1, {"tasks": max(1, n // 20), "generations": runs, "hashseed_variants": 3},
                  "byte-identical bundle and key over repeats and PYTHONHASHSEED")


def v4(n, beta, tn):
    bad = []
    scanned = 0
    for t in dev_tasks(n, beta=beta):
        out, key, _ = _bundle(t, beta, tn)  # the default bundle: traffic, ordinary, tests, ENGINE.md and the L reference; no S reference
        t_lines = set(t.srcT.splitlines())
        oracle_only = [l.strip() for l in t.srcE.splitlines() if l not in t_lines and len(l.strip()) > 8]
        rows = [json.loads(x) for x in _read(out + "/inputs/traffic.jsonl").splitlines()]
        gap_hex = {r["hex"] for r in rows if t.fE(bytes.fromhex(r["hex"])) != t.fT(bytes.fromhex(r["hex"]))}
        idx = t.draw_info["index"]
        for root, _, names in os.walk(out):
            for nm in names:
                rel = os.path.relpath(os.path.join(root, nm), out)
                text = _read(os.path.join(root, nm))
                scanned += 1
                m = FORBIDDEN.search(text)
                if rel != "engine.py" and m:
                    bad.append((idx, rel, "forbidden word " + m.group(0)))
                if any(l in text for l in oracle_only):
                    bad.append((idx, rel, "oracle-only source line"))
                if rel in ("tests/test_engine.py", "inputs/ordinary.jsonl") and any(h in text for h in gap_hex):
                    bad.append((idx, rel, "gap input"))
                if rel == "docs/constants.md":
                    bad.append((idx, rel, "constants.md present in a bundle built without --with-spec"))
                if SITE_ID.search(text) and rel not in ("SPEC.md",):
                    bad.append((idx, rel, "site id"))
                gap_kind = t.mE["kinds"][t.site["kind_i"]]["label"]
                if re.search(r"\b%s\b" % re.escape(gap_kind), text) and rel not in ("labels.json", "SPEC.md", "engine.py") and gap_kind not in t.srcT:  # a kind T never mentions
                    bad.append((idx, rel, "unhandled kind name"))
                if rel == "SPEC.md" and len([x for x in text.splitlines() if x.startswith("- `")]) != len(t.mE["kinds"]):
                    bad.append((idx, rel, "spec rows differ from oracle kinds"))
        shutil.rmtree(os.path.dirname(out), ignore_errors=True)
    return result("V4 no key leak (trace scan)", not bad, {"tasks": n, "files_scanned": scanned, "findings": bad[:10], "n_findings": len(bad)},
                  "no forbidden word outside engine.py, no oracle-only source line anywhere, no gap input in tests or ordinary, spec rows = oracle kinds")


def v5(n):
    """Exact: the Bayes accuracy of predicting the planted key from dispatch style, from the tables and the draw (P(k, d) = pi_k * share of style d among the families compatible with k),
    must be at most the largest key marginal + 0.05. Reported for the decorrelated draw (the variant's) and for the public draw (generate.py's). Plus an empirical sanity check: a
    classifier on dispatch/layout/naming/size trained on F_S and tested on F_H tasks (n each)."""
    tables, kw = G.condition_tables("E1")
    fams = C.all_families()

    def exact(kws):
        z = sum(kws.values())
        pk = {k: w / z for k, w in kws.items()}
        joint = {}
        for k, p in pk.items():
            comp = [f for f in fams if C.family_compatible(f, k)]
            for d in ("D1", "D2", "D3", "D4"):
                joint[(k, d)] = p * sum(1 for f in comp if f[1] == d) / float(len(comp))
        bayes = sum(max(joint[(k, d)] for k in pk) for d in ("D1", "D2", "D3", "D4"))
        return {"bayes_from_dispatch": round(bayes, 4), "largest_key_marginal": round(max(pk.values()), 4), "keys": sorted(pk)}

    ok = set(G.unbound_keys())
    dec = exact({k: w for k, w in kw.items() if k in ok})
    pub = exact(dict(kw))
    train = dev_tasks(n, "E1", "S")
    test = dev_tasks(n, "E1", "H", offset=1000)

    def feats(t):
        return ["layout=%s" % t.family[0], "dispatch=%s" % t.family[1], "naming=%s" % t.family[2], "size=%d" % t.family[3]]

    cnt = collections.defaultdict(collections.Counter)
    prior = collections.Counter()
    for t in train:
        prior[t.key] += 1
        for f in feats(t):
            cnt[f][t.key] += 1
    hits = 0
    for t in test:
        best = max(prior, key=lambda l: math.log(prior[l] / float(len(train))) + sum(math.log((cnt[f][l] + 0.5) / (prior[l] + 1.0)) for f in feats(t)))
        hits += best == t.key
    acc = hits / float(len(test))
    mode = collections.Counter(t.key for t in test).most_common(1)[0][1] / float(len(test))
    passed = dec["bayes_from_dispatch"] <= dec["largest_key_marginal"] + 0.05
    return result("V5 key vs dispatch style (exact, from the tables)", passed,
                  {"decorrelated_draw": dec, "public_draw_(generate.py)": pub, "empirical_n": len(test), "empirical_accuracy": round(acc, 3), "empirical_mode_share": round(mode, 3)},
                  "exact Bayes accuracy of predicting the key from dispatch style at most the largest key marginal + 0.05; empirical classifier reported as a sanity check")


def _agn(x):
    return ["len=%d" % (len(x) // 8), "sum=%d" % (sum(x) % 256 // 32), "distinct=%d" % (len(set(x)) // 3), "last=%d" % (x[-1] // 32 if x else -1)]


def _full(x):
    return _agn(x) + ["b0=%d" % x[0], "b1=%d" % (x[1] if len(x) > 1 else -1)]


def _balanced_accuracy(pos, neg, fe):
    """Naive Bayes, first half of each class trains, second half tests: mean of the two class accuracies."""
    hp, hn = len(pos) // 2, len(neg) // 2
    cnt = {0: collections.Counter(), 1: collections.Counter()}
    tot = {0: hn, 1: hp}
    for x in neg[:hn]:
        cnt[0].update(fe(x))
    for x in pos[:hp]:
        cnt[1].update(fe(x))
    hit = {0: 0, 1: 0}
    for y, xs_ in ((1, pos[hp:]), (0, neg[hn:])):
        for x in xs_:
            sc = {c: sum(math.log((cnt[c][f] + 0.5) / (tot[c] + 1.0)) for f in fe(x)) for c in (0, 1)}
            hit[y] += (1 if sc[1] > sc[0] else 0) == y
    return (hit[1] / float(max(1, len(pos) - hp)) + hit[0] / float(max(1, len(neg) - hn))) / 2.0


def v12(n, beta, tn):
    """Relative control (contract falsifier). Per development task, the same naive Bayes classifier with the same features, n and split separates (a) the gap inputs from the
    ordinary inputs, (b) each non-gap kind whose traffic mass is within a factor of 2 of the gap's, from the rest. d = A_gap - median(A_control). Passes when mean(d) <= 0.03 and the
    95 % upper bound of the mean (mean + 1.96 sd / sqrt(tasks)) <= 0.05. Run twice: type-agnostic features and features with the type bytes. The traffic is drawn at beta 0.05 with
    4 times the traffic size so that the gap has examples to learn from; tasks with no control kind are counted and skipped."""
    from m3_bundle import _parse
    b12 = max(beta, 0.05)
    res = {"agnostic": [], "all": []}
    skipped = 0
    for t in dev_tasks(n, beta=b12):
        xs, gap_idx = D.traffic_for(t, b12, tn * 4)
        g = set(gap_idx)
        kind_of = {tc: kd["i"] for kd in t.mE["kinds"] for tc in kd["types"]}
        by_kind = collections.defaultdict(list)
        ordinary = []
        for i, x in enumerate(xs):
            if i in g:
                continue
            ordinary.append(x)
            r = _parse(t.L, x)
            if r is not None and r[0] in kind_of:
                by_kind[kind_of[r[0]]].append(x)
        gap_kind = t.site["kind_i"]
        controls = [k for k, v in by_kind.items() if k != gap_kind and b12 / 2.0 <= len(v) / float(len(xs)) <= b12 * 2.0 and len(v) >= 100]
        pos_g = [xs[i] for i in gap_idx]
        if not controls or len(pos_g) < 100:
            skipped += 1
            continue
        N = min([len(pos_g)] + [len(by_kind[k]) for k in controls])
        for name, fe in (("agnostic", _agn), ("all", _full)):
            a_gap = _balanced_accuracy(pos_g[:N], ordinary[:N], fe)
            a_ctl = []
            for k in controls:
                rest = [x for kk, v in by_kind.items() if kk != k for x in v][:N]
                a_ctl.append(_balanced_accuracy(by_kind[k][:N], rest, fe))
            a_ctl.sort()
            med = a_ctl[len(a_ctl) // 2] if len(a_ctl) % 2 else (a_ctl[len(a_ctl) // 2 - 1] + a_ctl[len(a_ctl) // 2]) / 2.0
            res[name].append((a_gap, med))
    num, ok = {}, True
    for name, rows in res.items():
        if not rows:
            num[name] = {"tasks": 0}
            ok = False
            continue
        d = [a - m for a, m in rows]
        mean = sum(d) / len(d)
        sd = (sum((x - mean) ** 2 for x in d) / max(1, len(d) - 1)) ** 0.5
        ub = mean + 1.96 * sd / math.sqrt(len(d))
        num[name] = {"tasks": len(d), "mean_A_gap": round(sum(a for a, _ in rows) / len(rows), 3), "mean_median_A_control": round(sum(m for _, m in rows) / len(rows), 3),
                     "mean_diff": round(mean, 4), "upper_95": round(ub, 4), "pass": mean <= 0.03 and ub <= 0.05}
        ok &= num[name]["pass"]
    num["tasks_without_control"] = skipped
    return result("V12 gap inputs vs controls (relative)", ok, num, "mean(A_gap - median A_control) <= 0.03 and its 95% upper bound <= 0.05, type-agnostic and with type bytes")


def v13(n, beta, tn):
    """The abstain / relabel split on development tasks, at relabel share 0 (today's behaviour) and at the configured share."""
    out = {}
    for share in (0.0, CFG["relabel"]):
        c = collections.Counter()
        i = 0
        built = 0
        while built < n:
            try:
                t = G.draw("E1", 1, i, 11, "D", relabel_share=share, decorrelate_dispatch=CFG["decorrelate"])
                c[D.stratum(t)] += 1
                built += 1
            except T.Infeasible:
                pass
            i += 1
        out["share_%s" % share] = dict(c)
    ok = out["share_0.0"].get("relabel", 0) == 0 and out["share_%s" % CFG["relabel"]].get("relabel", 0) > 0
    return result("V13 abstain / relabel split", ok, out, "share 0 gives abstain only; a positive share gives relabel tasks")


def v11(n, beta, tn):
    per = collections.defaultdict(list)
    for t in dev_tasks(n, beta=beta):
        xs, gap_idx = D.traffic_for(t, beta, tn)
        if not gap_idx:
            continue
        groups = collections.defaultdict(list)
        for i, x in enumerate(xs):
            groups[x[:2]].append(i)
        cand = [g for g in groups.values() if len(g) >= 5]
        if not cand:
            continue
        g = min(cand, key=len)
        per[D.stratum(t)].append((len(set(g) & set(gap_idx)) / float(len(gap_idx)), len(g) / float(tn)))
    num = {}
    for st, rows in per.items():
        num[st] = {"tasks": len(rows), "mean_recall": round(sum(r for r, _ in rows) / len(rows), 3), "mean_chance": round(sum(c for _, c in rows) / len(rows), 4)}
    rel = num.get("relabel")
    ok = rel is None or rel["mean_recall"] <= rel["mean_chance"] + 0.05
    return result("V11 no-reference floor", ok, {"strata": num, "relabel_stratum_present": rel is not None},
                  "traffic-only rarity arm: mean recall on the relabel stratum at most its chance level + 5 points (abstain and mixed reported)")


# ---- V14 and V15: the kind-share leak (PR for the V11 failure; alpha and rules stated in results/KIND_SHARE_PLAN.md before the first run)
N_NEW_TESTS = 9                  # V14 (4 cells) + V15 (1) + V16 (4 cells); Bonferroni over the new tests, fixed before the first run
ALPHA = 0.05 / N_NEW_TESTS       # per-test level, 0.005556: every V14/V16 cell uses the (1 - ALPHA) family bootstrap interval, V15 uses p > ALPHA
ALPHA_KS = ALPHA
BOOT = 4000                      # family-cluster bootstrap resamples


def _mass_rank_tasks(n, beta, tn, independent):
    """Tasks (built in the given mode) with, for each, the gap kind's share rank among all kinds and the site-level kind-prior ranking from the traffic."""
    old = CFG["independent"]
    CFG["independent"] = independent
    try:
        rows = []
        for t in dev_tasks(n, beta=beta):
            xs, gap_idx = D.traffic_for(t, beta, tn)
            masses = D.site_masses(t, xs)           # {site id: empirical traffic share of the site's kind}
            rows.append((t, masses))
        return rows
    finally:
        CFG["independent"] = old


def _expected_hit(masses, gap_id, k, ascending):
    """P(gap site within the first k) for the kind-prior-only ranker (sites ordered by the traffic share of their kind, ties broken uniformly at random)."""
    order = sorted(masses.items(), key=lambda kv: kv[1], reverse=not ascending)
    m = masses[gap_id]
    ahead = sum(1 for _, v in order if (v < m if ascending else v > m))
    tie = sum(1 for _, v in order if v == m)
    return max(0.0, min(1.0, (k - ahead) / float(tie)))


def _boot_ci(vals_by_family, rng):
    fams = sorted(vals_by_family)
    means = []
    for _ in range(BOOT):
        pick = [fams[rng.randrange(len(fams))] for _ in fams]
        xs = [x for f in pick for x in vals_by_family[f]]
        means.append(sum(xs) / float(len(xs)))
    means.sort()
    return means[int(BOOT * ALPHA / 2.0)], means[min(BOOT - 1, int(math.ceil(BOOT * (1.0 - ALPHA / 2.0))))]


def _kind_prior_excess(rows, ks, ascending):
    import random
    by_fam = collections.defaultdict(list)
    for t, masses in rows:
        by_fam[t.family].append(_expected_hit(masses, t.site["id"], ks, ascending) - min(1.0, ks / float(len(masses))))
    allv = [x for v in by_fam.values() for x in v]
    mean = sum(allv) / float(len(allv))
    lo, hi = _boot_ci(by_fam, random.Random(1400 + ks))
    return {"tasks": len(allv), "excess": round(mean, 4), "ci": [round(lo, 4), round(hi, 4)], "contains_zero": lo <= 0.0 <= hi}


def v14(n, beta, tn):
    """The kind-prior-only ranker (sites ordered by the traffic share of their kind, ascending = rarest first, and descending as the control) must sit at the g-site chance level:
    mean over tasks of (P(hit at k) - k/M) with a family-cluster bootstrap 95 % interval that contains 0, for k = 1 and k = 10, in both directions. The same ranker on the legacy
    sampler is reported (not part of the verdict): it is the leak this mode removes."""
    rows = _mass_rank_tasks(n, beta, tn, True)
    legacy = _mass_rank_tasks(n, beta, tn, False)
    res, ok = {}, True
    for name, rr in (("independent", rows), ("legacy_reported", legacy)):
        res[name] = {"%s_k%d" % (d, k): _kind_prior_excess(rr, k, d == "ascending") for d in ("ascending", "descending") for k in (1, 10)}
    for v in res["independent"].values():
        ok &= v["contains_zero"]
    return result("V14 kind-prior-only ranker at chance", ok, res, "independent mode: bootstrap (1 - alpha) CI of (hit - chance) contains 0 at k=1 and k=10, ascending and descending")


def _ks_p(u):
    """One-sample Kolmogorov-Smirnov p-value against U(0,1) (asymptotic series)."""
    n = len(u)
    u = sorted(u)
    d = max(max((i + 1) / float(n) - x, x - i / float(n)) for i, x in enumerate(u))
    lam = (math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n)) * d
    p = 2.0 * sum((-1) ** (j - 1) * math.exp(-2.0 * j * j * lam * lam) for j in range(1, 101))
    return d, max(0.0, min(1.0, p))


def _profile(rows):
    if not rows:
        return {"n": 0}
    return {"n": len(rows), "mean_min_share": round(sum(r["min_share"] for r in rows) / len(rows), 4), "mean_max_share": round(sum(r["max_share"] for r in rows) / len(rows), 4),
            "mean_n_kinds": round(sum(r["n_kinds"] for r in rows) / float(len(rows)), 2)}


def v15(n, beta, tn):
    """Uniformity of the gap kind's share rank among all kinds: the randomised probability-integral transform u = (rank - 1 + U) / S of the gap kind's share rank
    (rank 1 = smallest share; U seeded) must pass a Kolmogorov-Smirnov test against U(0,1) at alpha = 0.05/9 (ALPHA). Also reports the accepted and refused share profiles and the refusal rate."""
    import random
    old = CFG["independent"]
    CFG["independent"] = True
    try:
        tasks = dev_tasks(n, beta=beta)
    finally:
        CFG["independent"] = old
    rng = random.Random(1500)
    u, rep, ref = [], [], []
    for t in tasks:
        sh = t.kind_share["shares"]
        g = t.kind_share["gap_kind_share"]
        rank = 1 + sum(1 for x in sh if x < g)
        u.append((rank - 1 + rng.random()) / float(len(sh)))
        rep.append(0)
        ref.append(t.draw_info["kind_share_refusals"])
    d, p = _ks_p(u)
    num = {"tasks": len(u), "ks_D": round(d, 4), "ks_p": round(p, 4), "alpha": ALPHA_KS, "accepted_profile": _profile([{"min_share": t.kind_share["min_share"], "max_share": t.kind_share["max_share"], "n_kinds": t.kind_share["n_kinds"]} for t in tasks]),
           "refused_profile": _profile([p for t in tasks for p in t.draw_info["kind_share_refused_profiles"]]),
           "refusals_total": sum(ref), "refusal_rate": round(sum(ref) / float(sum(ref) + len(ref)), 4)}
    return result("V15 gap-kind share rank uniform", p > ALPHA_KS, num, "KS p > alpha (0.05/9) on the randomised PIT of the gap kind's share rank; accepted and refused share profiles and the refusal rate reported")


def _site_specs(t):
    kinds = {kd["i"]: kd["types"] for kd in t.mE["kinds"]}
    return {"layout": t.family[0], "sites": [{"id": s["id"], "kind_i": s["kind_i"], "types": kinds[s["kind_i"]]} for s in T.sites_of(t.mE)]}


def _within_kind_feature_scores(t, xs):
    """B-V11's ten surface features (length class, byte histogram, zero shape: b_v11.surface), naive Bayes per kind fitted on the traffic by tag, with the kind PRIOR REMOVED
    (equal prior), so the score is the mean posterior mass of a kind from the within-kind feature likelihood alone. {site id: score}."""
    sys.path.insert(0, os.path.join(HERE, "..", "b_v11"))
    import b_v11 as B
    spec = _site_specs(t)
    pos = B.TAG_POS[spec["layout"]]
    kind_of_tag = {tg: s["kind_i"] for s in spec["sites"] for tg in s["types"]}
    kinds = sorted({s["kind_i"] for s in spec["sites"]})
    feats, tags = [B.surface(x) for x in xs], [kind_of_tag.get(x[pos]) if len(x) > pos else None for x in xs]
    n = {k: 0 for k in kinds}
    cnt = {k: [dict() for _ in B.DOMAIN] for k in kinds}
    for f, k in zip(feats, tags):
        if k is None:
            continue
        n[k] += 1
        for j, v in enumerate(f):
            cnt[k][j][v] = cnt[k][j].get(v, 0) + 1
    score = {k: 0.0 for k in kinds}
    for f in feats:
        ll = {k: sum(math.log((cnt[k][j].get(v, 0) + B.ALPHA) / (n[k] + B.ALPHA * B.DOMAIN[j])) for j, v in enumerate(f)) for k in kinds}
        m = max(ll.values())
        z = sum(math.exp(l - m) for l in ll.values())
        for k in kinds:
            score[k] += math.exp(ll[k] - m) / z
    return {s["id"]: round(score[s["kind_i"]] / len(xs), 12) for s in spec["sites"]}


def v16(n, beta, tn):
    """Within-kind feature ranker at the g-site level. The B-V11 surface features (length, byte histogram, zero shape), kind prior removed, rank the guard sites (".g" ids, the g-site leg of
    B-V11g) ascending and descending; excess over chance (1/G at k = 1, min(10, G)/G at k = 10) with a family-cluster bootstrap (1 - alpha) interval that must contain 0 in all four cells."""
    old = CFG["independent"]
    CFG["independent"] = True
    try:
        rows = []
        for t in dev_tasks(n, beta=beta):
            xs, _ = D.traffic_for(t, beta, tn)
            sc = _within_kind_feature_scores(t, xs)
            g = {sid: v for sid, v in sc.items() if ".g" in sid}
            if t.site["id"] in g:
                rows.append((t, g))
    finally:
        CFG["independent"] = old
    res, ok = {}, True
    for d in ("ascending", "descending"):
        for k in (1, 10):
            import random
            by_fam = collections.defaultdict(list)
            for t, g in rows:
                by_fam[t.family].append(_expected_hit(g, t.site["id"], k, d == "ascending") - min(1.0, k / float(len(g))))
            allv = [x for v in by_fam.values() for x in v]
            lo, hi = _boot_ci(by_fam, random.Random(1600 + k))
            cell = {"tasks": len(allv), "excess": round(sum(allv) / float(len(allv)), 4), "ci": [round(lo, 4), round(hi, 4)], "contains_zero": lo <= 0.0 <= hi}
            res["%s_k%d" % (d, k)] = cell
            ok &= cell["contains_zero"]
    res["tasks_drawn"] = n
    res["tasks_with_gap_at_a_guard_site"] = len(rows)
    return result("V16 within-kind feature ranker at chance (g-sites)", ok, res, "B-V11 surface features without the kind prior: (1 - alpha) bootstrap CI of (hit - chance) contains 0 at k=1 and k=10, both directions")


PLANT_PAD = (16, 32, 64)


def v16_power(n, beta, tn):
    """Power control for V16 (CF condition 3), run on the same tasks as V16: a leak is planted by lengthening every GAP input of the traffic by PAD zero bytes (a surface feature within the
    gap kind: the length class and the byte histogram move), and the same ranker must then detect it. The control passes iff, at PAD = 64, at least one of the four cells has an interval that
    excludes 0 (a detection); PAD = 16 and 32 are reported as graded points. Not part of V16's verdict and not a baseline."""
    import random
    old = CFG["independent"]
    CFG["independent"] = True
    try:
        tasks = dev_tasks(n, beta=beta)
        traffic = [(t, D.traffic_for(t, beta, tn)) for t in tasks]
    finally:
        CFG["independent"] = old
    out, detected = {}, False
    for pad in PLANT_PAD:
        rows = []
        for t, (xs, gap_idx) in traffic:
            gs = set(gap_idx)
            xp = [x + b"\x00" * pad if i in gs else x for i, x in enumerate(xs)]
            sc = _within_kind_feature_scores(t, xp)
            g = {sid: v for sid, v in sc.items() if ".g" in sid}
            if t.site["id"] in g:
                rows.append((t, g))
        cells = {}
        for d in ("ascending", "descending"):
            for k in (1, 10):
                by_fam = collections.defaultdict(list)
                for t, g in rows:
                    by_fam[t.family].append(_expected_hit(g, t.site["id"], k, d == "ascending") - min(1.0, k / float(len(g))))
                allv = [x for v in by_fam.values() for x in v]
                lo, hi = _boot_ci(by_fam, random.Random(1700 + k))
                cells["%s_k%d" % (d, k)] = {"tasks": len(allv), "excess": round(sum(allv) / float(len(allv)), 4), "ci": [round(lo, 4), round(hi, 4)], "detected": not (lo <= 0.0 <= hi)}
        out["pad_%d" % pad] = cells
        if pad == max(PLANT_PAD):
            detected = any(c["detected"] for c in cells.values())
    return result("V16P planted-leak power control", detected, out, "at PAD = 64 at least one cell's (1 - alpha) interval excludes 0")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--beta", type=float, default=0.02)
    ap.add_argument("--traffic-n", type=int, default=2000)
    ap.add_argument("--relabel-share", type=float, default=0.4)
    ap.add_argument("--only", default="V1,V4,V5,V11,V12,V13")
    ap.add_argument("--offset", type=int, default=0, help="index offset of the development tasks")
    ap.add_argument("--independent-kind-share", action="store_true", help="build every task in independent kind-share mode (the beta of each test is the task's traffic beta)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    CFG["relabel"] = a.relabel_share
    CFG["independent"] = a.independent_kind_share
    CFG["offset"] = a.offset
    run = {"V1": lambda: v1(a.n, a.beta, a.traffic_n), "V4": lambda: v4(a.n, a.beta, a.traffic_n), "V5": lambda: v5(a.n), "V11": lambda: v11(a.n, a.beta, a.traffic_n), "V12": lambda: v12(a.n, a.beta, a.traffic_n), "V13": lambda: v13(a.n, a.beta, a.traffic_n), "V14": lambda: v14(a.n, a.beta, a.traffic_n), "V15": lambda: v15(a.n, a.beta, a.traffic_n), "V16": lambda: v16(a.n, a.beta, a.traffic_n), "V16P": lambda: v16_power(a.n, a.beta, a.traffic_n), "V15R": lambda: v15(a.n, a.beta, a.traffic_n)}
    res = []
    for k in a.only.split(","):
        r = run[k]()
        res.append(r)
        print(json.dumps(r, sort_keys=True), flush=True)
    if a.out:
        with open(a.out, "w") as f:
            json.dump(res, f, indent=1)
    return 0 if all(r["pass"] for r in res) else 1


if __name__ == "__main__":
    sys.exit(main())
