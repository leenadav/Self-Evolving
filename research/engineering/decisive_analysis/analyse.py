"""Post-draw scoring analysis for the decisive G-KO runs (prereg rev 7, sections 4, 5.3 and 8.4). Python 3.9, stdlib.

  python3 -I -B analyse.py --scores SCORES.json --ledger LEDGER.json --runs RUNS_DIR --config PINNED_CONFIG.json \
      --out result.json --md result.md

Inputs are only what the key holder (protocol falsifier) releases after the draw, plus the arms' own public outputs:

- SCORES.json (`decisive-scores/1`, README): the blind per-tree M1 scores for each arm (recall at 10, site, precision,
  D, matched gap id, stratum), the A0 reference-arm scores for H-M1-ref (LLM off), the abstention-count baseline,
  and optional ablation-lattice cells.
- LEDGER.json (`gate-ledger-counts/1`): word counts per (tree, system, gap). Counts only, no candidate or input.
- RUNS_DIR/<tree>/<arm>/: the harness log directory of each arm run: summary.json, out/driver_check.json,
  out/m1/report.json and out/m2/spaces/*.json. Nothing else is opened.
- PINNED_CONFIG.json: the config pin_config.py wrote; only its arm names and `_omitted` list are read.

The tool never reads keys, E0, the sealed data or any scoring code: every score is a released number. It refuses an
input path that names a custody location. Seeds are fixed (SEED below), so the output is a pure function of the inputs.
"""
import argparse
import importlib.util
import json
import math
import os
import random
import sys

SEED = 20261129          # bootstrap seed, fixed before the draw; each statistic draws from Random("SEED:name")
RESAMPLES = 10000        # sections 4 and 8.4
LEVEL_M1 = 0.95          # section 4
LEVEL_A2 = 0.975         # section 8.4 (Bonferroni over H-A2-1 and H-A2-2); read as applying to all of 8.4
SUPPLY_MIN = 15          # section 4, supply rule
MAX_QUERIES = 20         # section 5.3, per (gap, system)
NI_MARGIN = -0.05        # H-A2-1 and H-A2-2 non-inferiority margins
ARMS = ("A0", "A1", "A2", "A2-P", "A2-L")
M1_SCHEMA = {"A0": "m1-report/1", "A1": "m1-report/1", "A2": "m1-report/2", "A2-P": "m1-report/2", "A2-L": "m1-report/2"}
M2_SCHEMA = {"A0": "m2-space/1", "A1": "m2-space/1", "A2": "m2-space/2", "A2-P": "m2-space/2", "A2-L": "m2-space/2"}
SWITCHES = ("ledger", "grammar", "precedence", "tests")   # section 8.1 ablation lattice, 2^4 = 16 cells
WORDS = ("ACCEPT", "REJECT", "ERROR", "CLOSED", "CAP")
FORBIDDEN_PATH_PARTS = ("sealed", "k_control", "baseline_prompts", "held_out", "companion", ".hidden", "gate_bit")
HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = os.path.join(os.path.dirname(os.path.dirname(HERE)), "experiments", "m1_discovery",
                      "PREREG_M1_M2_OUTPUT_AND_SCOPE.md")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
R9 = 9                   # prereg revision 9 (#210): the H-A2-1 D-falsification clause needs mean D(A0) > 0


class InputError(Exception):
    pass


def sha256_file(p):
    import hashlib
    with open(guard_path(p), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sidecar_sha256(path):
    """The sha256 the prereg's sidecar (same name, .sha256) records for it, or None."""
    side = os.path.splitext(path)[0] + ".sha256"
    try:
        with open(guard_path(side)) as f:
            for line in f:
                parts = line.split()
                if len(parts) == 2 and parts[1] == os.path.basename(path):
                    return parts[0]
    except OSError:
        pass
    return None


def prereg_revision(path=PREREG):
    """The highest "**Revision N**" heading of the prereg as it stands in this checkout, so rev 9's floor rule is
    applied only once #210 is merged."""
    import re
    with open(path) as f:
        revs = [int(m) for m in re.findall(r"^\*\*Revision (\d+)\*\*", f.read(), re.M)]
    return max(revs) if revs else 1


def binom_cdf(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p), summed in log space."""
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    lp, lq = math.log(p), math.log1p(-p)
    tot = 0.0
    for i in range(0, k + 1):
        tot += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, tot)


def clopper_pearson(k, n, level):
    """Exact two-sided Clopper-Pearson interval for k successes in n, by bisection on the binomial tails."""
    a = (1.0 - level) / 2.0

    def solve(f):  # f decreasing in p; the p where f(p) = a
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2.0
            if f(mid) > a:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2.0
    lower = 0.0 if k == 0 else _cp_lower(k, n, a)
    upper = 1.0 if k == n else solve(lambda p: binom_cdf(k, n, p))
    return lower, upper


def _cp_lower(k, n, a):
    """The p where P(X >= k | p) = a; P(X >= k) increases in p."""
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if 1.0 - binom_cdf(k - 1, n, mid) < a:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def cp_descriptive(values, level):
    """Clopper-Pearson beside the bootstrap, descriptive only, for a metric that is 0 or 1 on every tree where it is
    defined (recall, site, coverage). None when the values are not all 0/1 (for example seed-averaged)."""
    xs = [x for x in values if x is not None]
    if not xs or any(x not in (0, 1, True, False) for x in xs):
        return None
    k, n = int(sum(xs)), len(xs)
    lo, hi = clopper_pearson(k, n, level)
    return {"k": k, "n": n, "lo": rnd(lo), "hi": rnd(hi), "level": level, "descriptive": True}


def frozen_hashes():
    """The frozen (M1, M2) pipeline hashes per arm, read from the merged driver (decisive_template/run_arm.py)."""
    p = os.path.join(os.path.dirname(HERE), "decisive_template", "run_arm.py")
    spec = importlib.util.spec_from_file_location("_run_arm_frozen", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return dict(m.FROZEN)


def guard_path(p):
    low = os.path.abspath(p).lower()
    for part in FORBIDDEN_PATH_PARTS:
        if part in low:
            raise InputError("refused: input path %s names a custody location (%r)" % (p, part))
    return p


def load_json(p):
    with open(guard_path(p)) as f:
        return json.load(f)


# ---------------------------------------------------------------- statistics

def quantile(sorted_vals, q):
    """Linear interpolation between order statistics (Hyndman-Fan type 7, numpy's default)."""
    n = len(sorted_vals)
    h = (n - 1) * q
    lo = int(math.floor(h))
    hi = min(lo + 1, n - 1)
    return sorted_vals[lo] + (h - lo) * (sorted_vals[hi] - sorted_vals[lo])


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def median(xs):
    xs = sorted(x for x in xs if x is not None)
    n = len(xs)
    if not n:
        return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def bootstrap(trees, stat, name, level, resamples=None):
    """Percentile bootstrap over trees. stat(list of tree ids, repeats allowed) -> float or None. The same resampled
    tree list feeds every arm inside stat, so a difference is paired by tree. A resample whose stat is None (for
    example no tree covered by both arms) is left out and counted."""
    resamples = RESAMPLES if resamples is None else resamples
    trees = sorted(trees)
    point = stat(trees) if trees else None
    out = {"n_trees": len(trees), "point": rnd(point), "lo": None, "hi": None, "level": level,
           "resamples": resamples, "undefined_resamples": 0}
    if point is None:
        out["undefined_resamples"] = resamples
        return out
    r = random.Random("%d:%s" % (SEED, name))
    n = len(trees)
    vals = []
    for _ in range(resamples):
        v = stat([trees[r.randrange(n)] for _ in range(n)])
        if v is None:
            out["undefined_resamples"] += 1
        else:
            vals.append(v)
    vals.sort()
    a = (1.0 - level) / 2.0
    out["lo"], out["hi"] = rnd(quantile(vals, a)), rnd(quantile(vals, 1.0 - a))
    return out


def rnd(x):
    return None if x is None else round(x, 9)


def seed_mean(v):
    """Section 4: arms with several seeds are averaged over seeds within a tree first."""
    if isinstance(v, list):
        return mean(v)
    return v


# ---------------------------------------------------------------- inputs

def load_scores(p):
    s = load_json(p)
    if s.get("schema") != "decisive-scores/1":
        raise InputError("scores: schema %r is not decisive-scores/1" % s.get("schema"))
    if s.get("set") != "G-KO":
        raise InputError("scores: set %r; only G-KO is decisive" % s.get("set"))
    trees = s.get("trees") or {}
    for t, meta in trees.items():
        if meta.get("stratum") not in ("abstain", "relabel", "mixed"):
            raise InputError("scores: tree %s has stratum %r" % (t, meta.get("stratum")))
    for arm, per in (s.get("m1") or {}).items():
        missing = sorted(set(trees) - set(per))
        if missing:
            raise InputError("scores: arm %s has no M1 score for trees %s" % (arm, missing[:5]))
    return s


def m1_value(scores, arm, tree, key):
    e = scores["m1"][arm][tree]
    return seed_mean(e.get(key))


def load_ledger(p):
    led = load_json(p)
    if led.get("schema") != "gate-ledger-counts/1":
        raise InputError("ledger: schema %r is not gate-ledger-counts/1" % led.get("schema"))
    pairs = {}
    for row in led.get("pairs", []):
        k = (row["tree"], row["system"], row["gap"])
        if k in pairs:
            raise InputError("ledger: pair %s listed twice" % (k,))
        counts = {w: int(row.get(w, 0)) for w in WORDS}
        if row.get("first_accept_rank") is not None:
            counts["first_accept_rank"] = int(row["first_accept_rank"])
        if any(counts[w] < 0 for w in WORDS):
            raise InputError("ledger: negative count for %s" % (k,))
        pairs[k] = counts
    return pairs


def read_run(runs, tree, arm, frozen):
    """The public records of one (tree, arm) run. Returns (record, problems)."""
    d = os.path.join(runs, tree, arm)
    rec = {"tree": tree, "arm": arm, "present": os.path.isdir(guard_path(d)), "verdict": None, "valid": None,
           "spaces": {}, "diagnostic_spaces": 0, "policy_changes": 0}
    problems = []
    if not rec["present"]:
        return rec, ["%s/%s: no run directory" % (tree, arm)]
    where = "%s/%s" % (tree, arm)
    try:
        summ = load_json(os.path.join(d, "summary.json"))
        rec["verdict"], rec["valid"] = summ.get("verdict"), summ.get("valid")
        rec["wall_seconds"] = summ.get("wall_seconds")
        if summ.get("system_id") not in (None, arm):
            problems.append("%s: summary system_id %r" % (where, summ.get("system_id")))
        if rec["valid"] is not True:
            problems.append("%s: harness marked the run invalid: %s" % (where, summ.get("invalid_reasons")))
    except (OSError, ValueError):
        problems.append("%s: no readable summary.json" % where)
    m1_want, m2_want = frozen[arm]
    dc_path = os.path.join(d, "out", "driver_check.json")
    try:
        dc = load_json(dc_path)
        if dc.get("problems"):
            problems.append("%s: driver_check problems %s" % (where, dc["problems"]))
        if dc.get("arm") != arm or dc.get("m1_expected") != m1_want or dc.get("m2_expected") != m2_want:
            problems.append("%s: driver_check expects other hashes or arm" % where)
    except (OSError, ValueError):
        problems.append("%s: no readable out/driver_check.json" % where)
    try:
        rep = load_json(os.path.join(d, "out", "m1", "report.json"))
        run = rep.get("run") or {}
        if rep.get("schema") != M1_SCHEMA[arm]:
            problems.append("%s: M1 schema %r, want %s" % (where, rep.get("schema"), M1_SCHEMA[arm]))
        if run.get("system_id") != arm:
            problems.append("%s: M1 run.system_id %r" % (where, run.get("system_id")))
        if run.get("pipeline_sha256") != m1_want:
            problems.append("%s: M1 run.pipeline_sha256 %s != frozen %s" % (where, run.get("pipeline_sha256"), m1_want))
        rec["m1_gaps"] = len(rep.get("gaps") or [])
    except (OSError, ValueError):
        problems.append("%s: no readable M1 report" % where)
    sp = os.path.join(d, "out", "m2", "spaces")
    for fn in sorted(os.listdir(sp)) if os.path.isdir(sp) else []:
        if not fn.endswith(".json"):
            continue
        try:
            s = load_json(os.path.join(sp, fn))
        except (OSError, ValueError):
            problems.append("%s: unreadable space %s" % (where, fn))
            continue
        run, ref = s.get("run") or {}, s.get("gap_ref") or {}
        if s.get("schema") != M2_SCHEMA[arm]:
            problems.append("%s: %s schema %r, want %s" % (where, fn, s.get("schema"), M2_SCHEMA[arm]))
        if run.get("system_id") != arm:
            problems.append("%s: %s run.system_id %r" % (where, fn, run.get("system_id")))
        if run.get("pipeline_sha256") != m2_want:
            problems.append("%s: %s pipeline_sha256 %s != frozen %s" % (where, fn, run.get("pipeline_sha256"), m2_want))
        if ref.get("mode") != "end_to_end":
            rec["diagnostic_spaces"] += 1  # section 5.3: only end_to_end records count; labelled, never scored
            continue
        gid = ref.get("gap_id")
        if gid in rec["spaces"]:
            problems.append("%s: two end_to_end spaces for gap %s" % (where, gid))
        size = (s.get("space") or {}).get("size")
        if not isinstance(size, int) or size < 1:
            problems.append("%s: %s has no valid space.size" % (where, fn))
            size = None
        rec["spaces"][gid] = size
        if s.get("policy_changes"):
            rec["policy_changes"] += count_lines(os.path.join(d, "out", "m2"), s["policy_changes"].get("path"))
    return rec, problems


def count_lines(base, rel):
    if not rel or rel.startswith("/") or ".." in rel.split("/"):
        return 0
    try:
        with open(guard_path(os.path.join(base, rel))) as f:
            return sum(1 for line in f if line.strip())
    except OSError:
        return 0


# ---------------------------------------------------------------- per-tree M2 facts

def pair_facts(scores, ledger, records, arm, tree):
    """Coverage bit, space size and stop reason for the key gap of one tree under one arm (section 5.3).
    The key gap's pair is the arm's gap that the key holder matched to the key (`matched_gap_id`). Coverage counts
    every key gap, reported or not, so an unmatched key gap is uncovered."""
    gid = scores["m1"][arm][tree].get("matched_gap_id")
    rec = records.get((tree, arm)) or {}
    out = {"gap": gid, "accepted": False, "size": None, "submissions": 0, "first_accept_rank": None,
           "words": None, "stop": None}
    if gid is None:
        out["stop"] = "no_matched_gap"
        return out
    w = ledger.get((tree, arm, gid))
    out["size"] = (rec.get("spaces") or {}).get(gid)
    if w is None:
        out["stop"] = stop_without_queries(rec)
        return out
    out["words"] = w
    out["submissions"] = w["ACCEPT"] + w["REJECT"] + w["ERROR"]
    out["accepted"] = w["ACCEPT"] > 0
    if out["accepted"]:
        # the key holder's released rank in space.ordering; otherwise the submission count at the accept, which is
        # the same number when every submission is the next candidate of the ordering (section 5.3)
        out["first_accept_rank"] = w.get("first_accept_rank", out["submissions"])
        out["stop"] = "accept"
    elif w["CAP"] > 0 or out["submissions"] >= MAX_QUERIES:
        out["stop"] = "query_cap"
    else:
        out["stop"] = stop_without_queries(rec) if rec.get("verdict") != "finished" else "space_exhausted"
    return out


def stop_without_queries(rec):
    v = rec.get("verdict")
    return {"wall budget": "wall_time", "cpu budget": "cpu_time"}.get(v, "no_submission" if v == "finished" else
                                                                       "run_missing" if v is None else "run_" + str(v))


# ---------------------------------------------------------------- hypotheses, section 4

def m1_stats(scores, arm, trees, name, level=LEVEL_M1, metric_keys=("recall", "site", "precision"), undefined=None):
    """Macro-averages over trees. undefined=None leaves an undefined value (no matched gap for site, a zero
    denominator for precision) out of the mean; undefined=0.0 is the sensitivity reading that counts it as 0."""
    res = {}
    for k in metric_keys:
        def val(t, k=k):
            v = m1_value(scores, arm, t, k)
            return undefined if v is None else v
        b = bootstrap(trees, lambda ts, val=val: mean([val(t) for t in ts]), "%s:%s:%s" % (name, arm, k), level)
        b["n_defined"] = sum(1 for t in trees if m1_value(scores, arm, t, k) is not None)
        if undefined is None:  # recall and site are Bernoulli per tree; precision is a ratio and gets none
            b["clopper_pearson"] = None if k == "precision" else cp_descriptive(
                [m1_value(scores, arm, t, k) for t in trees], level)
        res[k] = b
    return res


def m1_a_entry(scores, trees, name, supplied=True):
    """H-M1-a on one tree set, with the sensitivity reading beside it (undefined site or precision counted as 0)."""
    stats = m1_stats(scores, "A0", trees, name)
    zero = m1_stats(scores, "A0", trees, name, metric_keys=("site", "precision"), undefined=0.0)
    zero["recall"] = stats["recall"]
    v, vz = h_m1_a_verdict(stats), h_m1_a_verdict(zero)
    return {"stats": stats, "verdict": v if supplied else "INCONCLUSIVE (supply)",
            "sensitivity_undefined_as_0": {"site": zero["site"], "precision": zero["precision"], "verdict": vz},
            "convention": "depends on convention" if v != vz else "same under both conventions"}


def h_m1_a_verdict(st):
    r, s, p = st["recall"], st["site"], st["precision"]
    if r["lo"] is not None and s["lo"] is not None and p["lo"] is not None and \
            r["lo"] >= 0.6 and s["lo"] >= 0.5 and p["lo"] >= 0.5:
        return "supported"
    if r["hi"] is not None and r["hi"] < 0.3:
        return "falsified"
    return "inconclusive"


def strata(scores):
    out = {"abstain": [], "relabel": [], "mixed": []}
    for t, meta in scores["trees"].items():
        out[meta["stratum"]].append(t)
    return {k: sorted(v) for k, v in out.items()}


def h_m1_a(scores):
    st = strata(scores)
    supply = {k: len(st[k]) >= SUPPLY_MIN for k in ("abstain", "relabel")}
    res = {"arm": "A0", "level": LEVEL_M1, "strata": {}, "supply": {k: len(v) for k, v in st.items()}}
    for k in ("abstain", "relabel"):
        res["strata"][k] = m1_a_entry(scores, st[k], "H-M1-a:" + k, supply[k])
    res["strata"]["mixed"] = dict(m1_a_entry(scores, st["mixed"], "H-M1-a:mixed"), decisive=False,
                                  note="mixed knockouts are reported separately and count only in the pooled result")
    decisive = supply["abstain"] and supply["relabel"]
    res["pooled"] = dict(m1_a_entry(scores, sorted(scores["trees"]), "H-M1-a:pooled"), decisive=decisive)
    if not decisive:
        res["pooled"]["note"] = "descriptive only: a stratum has fewer than %d knockouts" % SUPPLY_MIN
    res["verdict"] = res["pooled"]["verdict"] if decisive else "descriptive only"
    return res


def h_m1_ref(scores):
    st = strata(scores)
    refs = scores.get("m1_reference_arms") or {}
    res = {"level": LEVEL_M1, "comparison_arm": "R-all", "supply": {k: len(st[k]) for k in ("abstain", "relabel")}}
    if refs.get("llm") != "off":
        res["relabel"] = res["abstain"] = {"verdict": "not tested: no LLM-off reference-arm scores were released"}
        res["verdict"] = "not tested"
        return res
    have = {a: a in refs and set(st["relabel"] + st["abstain"]) <= set(refs[a]) for a in ("R-none", "R-all")}

    def rec(arm, trees, name):
        b = bootstrap(trees, lambda ts: mean([seed_mean(refs[arm][t].get("recall")) for t in ts]), name, LEVEL_M1)
        b["clopper_pearson"] = cp_descriptive([seed_mean(refs[arm][t].get("recall")) for t in trees], LEVEL_M1)
        return b

    # relabel stratum: the test of whether a reference is needed
    if len(st["relabel"]) < SUPPLY_MIN:
        res["relabel"] = {"verdict": "untested (supply): relabel stratum below %d" % SUPPLY_MIN}
    elif not (have["R-none"] and have["R-all"]):
        res["relabel"] = {"verdict": "not tested: R-none or R-all scores missing for the relabel stratum"}
    else:
        rn, ra = rec("R-none", st["relabel"], "H-M1-ref:relabel:R-none"), rec("R-all", st["relabel"],
                                                                                 "H-M1-ref:relabel:R-all")
        if rn["hi"] <= 0.2 and ra["lo"] >= 0.6:
            v = "supported"
        elif rn["lo"] > 0.2:
            v = "falsified"
        else:
            v = "inconclusive"
        res["relabel"] = {"R-none": rn, "R-all": ra, "verdict": v,
                          "others": {a: rec(a, st["relabel"], "H-M1-ref:relabel:" + a) for a in sorted(refs)
                                     if a not in ("R-none", "R-all", "llm") and set(st["relabel"]) <= set(refs[a])}}
    # abstain stratum: a check of M02 Corollary 1, reported beside the abstention-count baseline
    if len(st["abstain"]) < SUPPLY_MIN:
        res["abstain"] = {"verdict": "INCONCLUSIVE (supply)"}
    elif not have["R-none"]:
        res["abstain"] = {"verdict": "not tested: R-none scores missing for the abstain stratum"}
    else:
        rn = rec("R-none", st["abstain"], "H-M1-ref:abstain:R-none")
        base = scores.get("abstention_baseline") or {}
        b = None
        if set(st["abstain"]) <= set(base):
            b = bootstrap(st["abstain"], lambda ts: mean([seed_mean(base[t].get("recall")) for t in ts]),
                          "H-M1-ref:abstain:baseline", LEVEL_M1)
        res["abstain"] = {"R-none": rn, "abstention_baseline": b,
                          "verdict": "prediction met" if rn["lo"] >= 0.6 else "prediction not met"}
    res["mixed"] = {"n": len(st["mixed"]), "note": "reported separately, not part of either stratum test"}
    res["verdict"] = res["relabel"]["verdict"].split(":")[0]
    return res


# ---------------------------------------------------------------- hypotheses, section 8.4

def diff_mean(scores, a, b, key):
    return lambda ts: mean([m1_value(scores, a, t, key) - m1_value(scores, b, t, key) for t in ts])


def h_a2_1(scores, arms, revision):
    trees = sorted(scores["trees"])
    if not {"A0", "A2"} <= set(arms):
        return {"verdict": "not tested: arm missing", "arms": ["A2", "A0"]}
    rd = bootstrap(trees, diff_mean(scores, "A2", "A0", "recall"), "H-A2-1:recall", LEVEL_A2)
    dd = bootstrap(trees, diff_mean(scores, "A2", "A0", "D"), "H-A2-1:D", LEVEL_A2)
    floor = mean([m1_value(scores, "A0", t, "D") for t in trees]) == 0  # D(A0) is 0 on every tree
    rule = "rev 9" if revision >= R9 else "literal (rev %d)" % revision
    if revision >= R9 and floor:
        # [R9]: the mechanism check is "floor, not testable"; H-A2-1 is falsified only through its recall clause
        mechanism = "floor, not testable"
        v = "falsified" if rd["hi"] < NI_MARGIN else "inconclusive"
    else:
        mechanism = "tested"
        if rd["lo"] >= NI_MARGIN and dd["hi"] < 0:
            v = "supported"
        elif rd["hi"] < NI_MARGIN or dd["lo"] >= 0:
            v = "falsified"
        else:
            v = "inconclusive"
    return {"arms": ["A2", "A0"], "level": LEVEL_A2, "recall_diff": rd, "D_diff": dd, "verdict": v,
            "D_A0_floor": floor, "mechanism_check": mechanism, "rule": rule}


def log2_ratio_median(facts, a, b):
    def stat(ts):
        xs = []
        for t in ts:
            fa, fb = facts[(t, a)], facts[(t, b)]
            if fa["accepted"] and fb["accepted"] and fa["size"] and fb["size"]:
                xs.append(math.log2(fa["size"] / float(fb["size"])))
        return median(xs)
    return stat


def coverage_diff(facts, a, b):
    return lambda ts: mean([int(facts[(t, a)]["accepted"]) - int(facts[(t, b)]["accepted"]) for t in ts])


def h_a2_2(scores, facts, arms, omitted):
    trees = sorted(scores["trees"])
    if "A1" in omitted:
        return {"arms": ["A2", "A1"], "verdict": "not tested", "reason": omitted["A1"]}
    if not {"A1", "A2"} <= set(arms):
        return {"arms": ["A2", "A1"], "verdict": "not tested", "reason": "arm missing from the config"}
    cd = bootstrap(trees, coverage_diff(facts, "A2", "A1"), "H-A2-2:coverage", LEVEL_A2)
    md = bootstrap(trees, log2_ratio_median(facts, "A2", "A1"), "H-A2-2:log2size", LEVEL_A2)
    both = sum(1 for t in trees if facts[(t, "A2")]["accepted"] and facts[(t, "A1")]["accepted"])
    if md["point"] is None:
        v = "inconclusive"  # no gap covered by both arms: the size condition cannot be read
    elif cd["lo"] >= NI_MARGIN and md["hi"] < 0:
        v = "supported"
    elif md["lo"] >= 0:
        v = "falsified"
    else:
        v = "inconclusive"
    return {"arms": ["A2", "A1"], "level": LEVEL_A2, "coverage_diff": cd, "median_log2_size_ratio": md,
            "gaps_covered_by_both": both, "verdict": v}


def h_a2_4(scores, facts, arms, h1, h2):
    trees = sorted(scores["trees"])
    res = {"level": LEVEL_A2}
    if h1["verdict"] != "supported":
        res["vs_A2-L"] = {"verdict": "not tested: H-A2-1 not supported"}
    elif "A2-L" not in arms:
        res["vs_A2-L"] = {"verdict": "not tested: A2-L missing"}
    else:
        rd = bootstrap(trees, diff_mean(scores, "A2", "A2-L", "recall"), "H-A2-4:L:recall", LEVEL_A2)
        dd = bootstrap(trees, diff_mean(scores, "A2", "A2-L", "D"), "H-A2-4:L:D", LEVEL_A2)
        via_r, via_d = rd["lo"] > 0, dd["hi"] < 0
        route = "both" if via_r and via_d else "recall" if via_r else "D" if via_d else None
        res["vs_A2-L"] = {"recall_diff": rd, "D_diff": dd, "route": route, "verdict": "holds" if route else "fails"}
    if h2["verdict"] != "supported":
        res["vs_A2-P"] = {"verdict": "not tested: H-A2-2 not supported"}
    elif "A2-P" not in arms:
        res["vs_A2-P"] = {"verdict": "not tested: A2-P missing"}
    else:
        md = bootstrap(trees, log2_ratio_median(facts, "A2", "A2-P"), "H-A2-4:P:log2size", LEVEL_A2)
        res["vs_A2-P"] = {"median_log2_size_ratio": md,
                          "verdict": "holds" if md["hi"] is not None and md["hi"] < 0 else "fails"}
    return res


def kill(h1, h2, h4):
    supported = [h for h, x in (("H-A2-1", h1), ("H-A2-2", h2)) if x["verdict"] == "supported"]
    if not supported:
        return {"no_knowledge_gain": True, "reason": "neither H-A2-1 nor H-A2-2 is supported"}
    leg = {"H-A2-1": h4["vs_A2-L"], "H-A2-2": h4["vs_A2-P"]}
    if all(leg[h]["verdict"] == "fails" for h in supported):
        return {"no_knowledge_gain": True, "reason": "H-A2-4 fails for every supported hypothesis (%s)"
                % ", ".join(supported)}
    return {"no_knowledge_gain": False, "supported": supported}


# ---------------------------------------------------------------- descriptive parts

def lattice(scores):
    cells = scores.get("ablation") or {}
    want = {tuple(bool(i >> j & 1) for j in range(4)) for i in range(16)}
    seen, rows = set(), []
    for cid in sorted(cells):
        c = cells[cid]
        sw = tuple(bool(c["switches"][k]) for k in SWITCHES)
        seen.add(sw)
        per = c.get("trees") or {}
        acc = [seed_mean(v.get("accepted")) for v in per.values()]
        rows.append({"cell": cid, "switches": dict(zip(SWITCHES, sw)), "n_trees": len(per),
                     "recall": rnd(mean([seed_mean(v.get("recall")) for v in per.values()])),
                     "D": rnd(mean([seed_mean(v.get("D")) for v in per.values()])),
                     "coverage": rnd(mean([float(a) for a in acc if a is not None])),
                     "median_size_accepted": median([v.get("size") for v in per.values() if v.get("accepted")])})
    missing = sorted(want - seen)
    return {"descriptive": True, "note": "no hypothesis is read on a single ablation (section 8.1)", "cells": rows,
            "missing_cells": [dict(zip(SWITCHES, m)) for m in missing]}


def stop_table(facts):
    table = {}
    for (_t, arm), f in sorted(facts.items()):
        table.setdefault(arm, {}).setdefault(f["stop"], 0)
        table[arm][f["stop"]] += 1
    return table


# ---------------------------------------------------------------- main

def analyse(scores_p, ledger_p, runs_p, config_p, revision=None):
    scores = load_scores(scores_p)
    ledger = load_ledger(ledger_p)
    cfg = load_json(config_p)
    omitted = {o["arm"]: o.get("reason", "") for o in cfg.get("_omitted", [])}
    arms = [a["name"] for a in cfg.get("arms", []) if a["name"] not in omitted]
    unknown = [a for a in arms if a not in ARMS]
    if unknown:
        raise InputError("config: unknown arms %s" % unknown)
    for a in arms:
        if a not in (scores.get("m1") or {}):
            raise InputError("scores: no M1 scores for configured arm %s" % a)
    frozen = frozen_hashes()
    problems, records = [], {}
    for t in sorted(scores["trees"]):
        for a in arms:
            rec, pr = read_run(runs_p, t, a, frozen)
            records[(t, a)] = rec
            problems += pr
    facts = {(t, a): pair_facts(scores, ledger, records, a, t) for t in scores["trees"] for a in arms}
    for (t, a), f in facts.items():
        claimed = ((scores.get("m2") or {}).get(a) or {}).get(t, {}).get("accepted")
        if claimed is not None and bool(claimed) != f["accepted"]:
            problems.append("%s/%s: released accept bit %s disagrees with the ledger" % (t, a, claimed))
        if f["accepted"] and f["size"] is None:
            problems.append("%s/%s: accepted gap %s has no end_to_end space in the records" % (t, a, f["gap"]))
    known = {(t, a) for t in scores["trees"] for a in arms}
    for (t, s, g) in ledger:
        if (t, s) not in known:
            problems.append("ledger: pair (%s, %s, %s) is outside the configured runs" % (t, s, g))
    revision = prereg_revision() if revision is None else revision
    h1 = h_a2_1(scores, arms, revision)
    h2 = h_a2_2(scores, facts, arms, omitted)
    h4 = h_a2_4(scores, facts, arms, h1, h2)
    trees = sorted(scores["trees"])
    result = {
        "schema": "decisive-analysis/1", "set": "G-KO", "seed": SEED, "resamples": RESAMPLES,
        "prereg_revision": revision,
        "intervals": "two-sided percentile bootstrap over trees: 95 % uses the 2.5th and 97.5th percentiles, 97.5 % "
                     "the 1.25th and 98.75th; 97.5 % applies to H-A2-1, H-A2-2 and H-A2-4. Clopper-Pearson intervals "
                     "beside them are descriptive only.",
        "arms": arms, "omitted": omitted, "n_trees": len(trees),
        "hypotheses": {"H-M1-a": h_m1_a(scores), "H-M1-ref": h_m1_ref(scores), "H-A2-1": h1, "H-A2-2": h2,
                       "H-A2-3": {"verdict": "not tested on G-KO (registered for M3)"}, "H-A2-4": h4},
        "kill": kill(h1, h2, h4),
        "assumption": "U-D (declarations are truthful) is an assumption of every A2 result",
        "m2": {a: {"coverage": rnd(mean([int(facts[(t, a)]["accepted"]) for t in trees])),
                   "coverage_clopper_pearson": cp_descriptive([int(facts[(t, a)]["accepted"]) for t in trees],
                                                              LEVEL_A2),
                   "policy_changes": sum(records[(t, a)]["policy_changes"] for t in trees),
                   "diagnostic_spaces": sum(records[(t, a)]["diagnostic_spaces"] for t in trees),
                   "first_accept_rank_median": median([facts[(t, a)]["first_accept_rank"] for t in trees]),
                   "size_median_accepted": median([facts[(t, a)]["size"] for t in trees
                                                   if facts[(t, a)]["accepted"]])} for a in arms},
        "stop_reasons": stop_table(facts),
        "pairs": [dict(tree=t, arm=a, **{k: v for k, v in facts[(t, a)].items() if k != "words"},
                       words=facts[(t, a)]["words"], run_verdict=records[(t, a)]["verdict"])
                  for t in trees for a in arms],
        "ablation_lattice": lattice(scores),
        "problems": problems, "records_ok": not problems,
    }
    return result


def markdown(r):
    h = r["hypotheses"]
    lines = ["# Decisive G-KO analysis", ""] + ["**WARNING: %s**" % w for w in r.get("warnings", [])] + [
             "Prereg sha256 %s%s." % (r.get("prereg_sha256", "not recorded"),
                                      ", decisive mode" if r.get("decisive_mode") else ", not decisive mode"), "",
             "%d trees, arms %s, %d bootstrap resamples, seed %d. Records %s." % (
                 r["n_trees"], ", ".join(r["arms"]), r["resamples"], r["seed"],
                 "clean" if r["records_ok"] else "with %d problems (see result JSON)" % len(r["problems"])), "",
             "Prereg revision %s. %s" % (r["prereg_revision"], r["intervals"]), "",
             "| Hypothesis | Verdict | Interval(s) |", "| --- | --- | --- |"]

    def iv(b):
        if b is None or b.get("lo") is None:
            return "n/a"
        t = "%.3f [%.3f, %.3f]" % (b["point"], b["lo"], b["hi"])
        if "n_defined" in b:
            t += " n=%d" % b["n_defined"]
        cp = b.get("clopper_pearson")
        return t + (" (CP [%.3f, %.3f], descriptive)" % (cp["lo"], cp["hi"]) if cp else "")

    def m1a_row(label, s, suffix=""):
        z = s["sensitivity_undefined_as_0"]
        lines.append("| H-M1-a %s | %s%s | recall %s, site %s, precision %s; undefined as 0: %s, %s |" % (
            label, s["verdict"], suffix, iv(s["stats"]["recall"]), iv(s["stats"]["site"]),
            iv(s["stats"]["precision"]), z["verdict"], s["convention"]))
    a = h["H-M1-a"]
    for k in ("abstain", "relabel", "mixed"):
        m1a_row("%s (n=%d)" % (k, a["supply"][k]), a["strata"][k])
    p = a["pooled"]
    m1a_row("pooled", p, "" if p["decisive"] else " (descriptive)")
    ref = h["H-M1-ref"]
    rl = ref.get("relabel", {})
    lines.append("| H-M1-ref relabel | %s | R-none %s, R-all %s |" % (rl.get("verdict"), iv(rl.get("R-none")),
                                                                     iv(rl.get("R-all"))))
    ab = ref.get("abstain", {})
    lines.append("| H-M1-ref abstain | %s | R-none %s, baseline %s |" % (ab.get("verdict"), iv(ab.get("R-none")),
                                                                         iv(ab.get("abstention_baseline"))))
    h1 = h["H-A2-1"]
    lines.append("| H-A2-1 | %s | recall diff %s, D diff %s; mechanism check %s (%s) |" % (
        h1["verdict"], iv(h1.get("recall_diff")), iv(h1.get("D_diff")), h1.get("mechanism_check"), h1.get("rule")))
    h2 = h["H-A2-2"]
    lines.append("| H-A2-2 | %s | coverage diff %s, median log2 size %s |" % (
        h2["verdict"] + (" (%s)" % h2["reason"] if h2.get("reason") else ""), iv(h2.get("coverage_diff")),
        iv(h2.get("median_log2_size_ratio"))))
    for k in ("vs_A2-L", "vs_A2-P"):
        x = h["H-A2-4"][k]
        extra = ("route %s" % x.get("route")) if k == "vs_A2-L" and "route" in x else iv(x.get("median_log2_size_ratio"))
        lines.append("| H-A2-4 %s | %s | %s |" % (k, x["verdict"], extra))
    lines += ["", "Kill rule: %s (%s)." % ("no knowledge gain" if r["kill"]["no_knowledge_gain"] else "not triggered",
                                           r["kill"].get("reason") or ", ".join(r["kill"].get("supported", []))),
              "", "| Arm | Coverage | Size median (accepted) | " + " | ".join(
                  ("accept", "query_cap", "wall_time", "cpu_time", "space_exhausted", "no_matched_gap")) + " |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for arm in r["arms"]:
        m, st = r["m2"][arm], r["stop_reasons"].get(arm, {})
        lines.append("| %s | %s | %s | %s |" % (arm, m["coverage"], m["size_median_accepted"], " | ".join(
            str(st.get(k, 0)) for k in ("accept", "query_cap", "wall_time", "cpu_time", "space_exhausted",
                                        "no_matched_gap"))))
    lat = r["ablation_lattice"]
    lines += ["", "Ablation lattice (descriptive): %d cells reported, %d missing." % (len(lat["cells"]),
                                                                                    len(lat["missing_cells"])), ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scores", required=True)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", required=True)
    ap.add_argument("--prereg", default=PREREG, help="the prereg whose revision decides the [R9] floor rule")
    ap.add_argument("--decisive", action="store_true",
                    help="the decisive analysis: refused unless the prereg is the checked-in file at revision >= 9")
    a = ap.parse_args(argv)
    try:
        rev, sha = prereg_revision(guard_path(a.prereg)), sha256_file(a.prereg)
        warnings = []
        if a.decisive and os.path.realpath(a.prereg) != os.path.realpath(PREREG):
            raise InputError("refused: --decisive reads the checked-in prereg only (%s), not %s" % (PREREG, a.prereg))
        if a.decisive and sidecar_sha256(PREREG) != sha:
            raise InputError("refused: --decisive: the prereg's sha256 %s is not the one in its sidecar (%s)"
                             % (sha, sidecar_sha256(PREREG)))
        if rev < R9:
            if a.decisive:
                raise InputError("refused: --decisive needs prereg revision >= %d; the prereg read is revision %d"
                                 % (R9, rev))
            warnings.append("NOT DECISIVE: prereg revision %d < %d; no decisive analysis runs before rev 9 is in force"
                            % (rev, R9))
        r = analyse(a.scores, a.ledger, a.runs, a.config, rev)
        r.update(decisive_mode=a.decisive, prereg_path=os.path.relpath(os.path.realpath(a.prereg), REPO)
                 if os.path.realpath(a.prereg).startswith(REPO + os.sep) else a.prereg, prereg_sha256=sha,
                 warnings=warnings)
    except InputError as e:
        print(str(e), file=sys.stderr)
        return 2
    for w in warnings:
        print("WARNING: " + w, file=sys.stderr)
    with open(a.out, "w") as f:
        json.dump(r, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(a.md, "w") as f:
        f.write(markdown(r))
    print(json.dumps({k: (v.get("verdict") if isinstance(v, dict) else v) for k, v in r["hypotheses"].items()},
                     sort_keys=True))
    if not r["records_ok"]:
        print("%d record problems; see %s" % (len(r["problems"]), a.out), file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
