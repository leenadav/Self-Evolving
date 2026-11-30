"""ACQ-2 verdict (PREREG_ACQ2 §4): a pure function of the key holder's released per-seed scores (score_acq2.py output).

  python3 -B verdict_acq2.py --scores scores_s21.json scores_s22.json scores_s23.json --out verdict.json
  python3 -B verdict_acq2.py --self-test

It reads only the release: per task, valid, k_t and per-arm calls and censoring. It needs no key.

Rules (rev 2):
- Primary: the paired sign test, PRIMARY (A-learned) vs P. Its calls are rounded up to P's schedule GRID ∪ {k_t}, and
  censored counts as above the cap. Ties, including both censored, are dropped. The test is exact one-sided at α 0.05.
- Supported needs all of:
  - p(A-learned) < α;
  - at least MIN_NONTIED non-tied tasks;
  - A-learned's wins minus P's wins ≥ 0 in every seed;
  - on exact calls, A-learned's strict wins over A-rand ≥ A-rand's strict wins over A-learned.
- Falsified: p(P) < α. Otherwise Inconclusive.
- Invalid records. The release blanks every arm of an invalid task (H3), so the verdict is computed twice:
  - (i) "censored for its own arm", applied as the worst case for the invalid arm in each comparison that involves
    it: if A-learned is the invalid arm it loses the primary and the placebo comparison, and if any other arm is
    invalid that task is a tie in every comparison;
  - (ii) every task with an invalid record is dropped.
  If (i) and (ii) differ, the verdict is Inconclusive.
- Release completeness (rev 3.1): the seed set must be exactly {21, 22, 23}, each seed must have exactly 30 rows,
  invalid rows included, and task ids must be unique within each seed. Otherwise the verdict is Inconclusive with
  the reason "incomplete release"."""
import argparse
import json
import math
import sys

PRIMARY = "A-learned"  # the active arm of the primary: the Q-M-27 learned prior (rev 3; the hand prior A-pool is secondary)
ALPHA = 0.05
MIN_NONTIED = 20
CAP = 128
L5_CAP = 64
GRID = (1, 2, 4, 8, 16, 32, 64, 128)
INF = float("inf")
SEEDS = (21, 22, 23)
N_PER_SEED = 30


def tail(n, b):
    """P(X >= b), X ~ Bin(n, 1/2): the exact one-sided sign-test p."""
    return sum(math.comb(n, i) for i in range(b, n + 1)) / 2 ** n if n else 1.0


def exact(arm):
    """An arm's exact calls, with censored as infinity."""
    r = arm[0]
    return INF if r["censored"] else r["calls"]


def aligned(calls, kt):
    """Calls rounded up to P's schedule for the task (GRID ∪ {k_t})."""
    up = [k for k in sorted(set(GRID) | {kt}) if k >= calls]
    return up[0] if up else INF


def cut(calls, c=L5_CAP):
    """min(calls, 64) for comparisons with L5: anything found after call 64 counts as censored."""
    return INF if calls > c else calls


def sign(pairs):
    """pairs of (x, y), smaller is better: wins, losses, ties, p for x, p for y."""
    w = sum(x < y for x, y in pairs)
    lo = sum(y < x for x, y in pairs)
    n = w + lo
    return {"wins": w, "losses": lo, "ties": len(pairs) - n, "p_first": tail(n, w), "p_second": tail(n, lo)}


def mcnemar(pairs):
    """pairs of (hit_x, hit_y): b, c and the exact one-sided p in x's favour."""
    b = sum(x and not y for x, y in pairs)
    c = sum(y and not x for x, y in pairs)
    return {"b": b, "c": c, "p": tail(b + c, b)}


def comparisons(rows, mode):
    """The primary pairs and placebo pairs, per seed, under invalid-record mode 'i' or 'ii'."""
    prim, plac = {}, []
    for seed, r in rows:
        if not r["valid"]:
            if mode == "ii":
                continue
            if r.get("invalid_arm") == PRIMARY:
                prim.setdefault(seed, []).append((INF, 0))   # A-learned loses the primary
                plac.append((INF, 0))                         # and loses the placebo comparison
            else:
                prim.setdefault(seed, []).append((0, 0))     # a tie in every comparison
                plac.append((0, 0))
            continue
        a, kt = r["arms"], r["k_t"]
        prim.setdefault(seed, []).append((aligned(exact(a[PRIMARY]), kt), exact(a["P"])))
        plac.append((exact(a[PRIMARY]), exact(a["A-rand"])))
    return prim, plac


def verdict_one(rows, mode):
    prim, plac = comparisons(rows, mode)
    pooled = sign([p for s in sorted(prim) for p in prim[s]])
    per_seed = {s: sign(prim[s]) for s in sorted(prim)}
    pl = sign(plac)
    nontied = pooled["wins"] + pooled["losses"]
    checks = {"p_apool_lt_alpha": pooled["p_first"] < ALPHA, "nontied_ge_min": nontied >= MIN_NONTIED,
              "every_seed_nonnegative": all(v["wins"] - v["losses"] >= 0 for v in per_seed.values()),
              "placebo": pl["wins"] >= pl["losses"]}
    if all(checks.values()):
        v = "SUPPORTED"
    elif pooled["p_second"] < ALPHA:
        v = "FALSIFIED"
    else:
        v = "INCONCLUSIVE"
    return {"verdict": v, "primary": pooled, "per_seed": per_seed, "placebo": pl, "checks": checks,
            "nontied": nontied}


def secondaries(rows):
    """Rev 3 order: McNemar at k = 64 for each active arm vs P; the learned vs the hand prior; A-pool vs A-rand
    (underpowered, exploratory); L5 at min(calls, 64); and McNemar at k_t (exploratory)."""
    ok = [r for _, r in rows if r["valid"]]
    out = {}

    def both(*arms):
        return [r for r in ok if all(a in r["arms"] for a in arms)]
    for arm in (PRIMARY, "A-pool", "A-rand"):
        rs = both(arm, "P")
        if rs:
            out["mcnemar_k64_%s_vs_P" % arm] = mcnemar([(exact(r["arms"][arm]) <= 64, exact(r["arms"]["P"]) <= 64)
                                                        for r in rs])
    for x, y in ((PRIMARY, "A-rand"), (PRIMARY, "A-pool"), ("A-pool", "A-rand")):
        rs = both(x, y)
        if rs:
            out["sign_%s_vs_%s" % (x, y)] = sign([(exact(r["arms"][x]), exact(r["arms"][y])) for r in rs])
    for l5 in ("L5-A", "L5-L", "L5-M"):
        rs = both(PRIMARY, l5)
        if rs:
            out["sign_%s_vs_%s_min64" % (PRIMARY, l5)] = sign([(cut(exact(r["arms"][PRIMARY])), cut(exact(r["arms"][l5])))
                                                               for r in rs])
    rs = both("L5-A", "P")
    if rs:
        out["sign_L5-A_vs_P_min64"] = sign([(cut(aligned(exact(r["arms"]["L5-A"]), r["k_t"])), cut(exact(r["arms"]["P"])))
                                            for r in rs])
    for arm in (PRIMARY, "A-pool", "A-rand"):
        rs = both(arm, "P")
        if rs:
            out["exploratory_mcnemar_kt_%s_vs_P" % arm] = mcnemar([(exact(r["arms"][arm]) <= r["k_t"],
                                                                     exact(r["arms"]["P"]) <= r["k_t"]) for r in rs])
    desc = {}
    for arm in sorted({a for r in ok for a in r["arms"]}):
        cs = [exact(r["arms"][arm]) for r in ok if arm in r["arms"]]
        cap = L5_CAP if arm.startswith("L5-") else CAP
        desc[arm] = {"n": len(cs), "found": sum(c != INF for c in cs),
                     "within": {str(k): sum(c <= k for c in cs) for k in GRID if k <= cap},
                     "within_kt": sum(exact(r["arms"][arm]) <= r["k_t"] for r in ok if arm in r["arms"]),
                     "mean_censored_at_cap": sum(min(c, cap) for c in cs) / len(cs) if cs else None}
    out["descriptives"] = desc
    return out


def release_problems(rows):
    """Why the release is incomplete, or [] if it is complete: the seed set must be exactly SEEDS, each seed must
    have exactly N_PER_SEED rows (invalid rows included), and task ids must be unique within each seed."""
    out = []
    by = {}
    for s, r in rows:
        by.setdefault(s, []).append(r.get("task"))
    if sorted(by, key=str) != sorted(SEEDS, key=str):
        out.append("seed set %s, not %s" % (sorted(by, key=str), list(SEEDS)))
    for s in sorted(by, key=str):
        if len(by[s]) != N_PER_SEED:
            out.append("seed %s has %d rows, not %d" % (s, len(by[s]), N_PER_SEED))
        if len(set(by[s])) != len(by[s]):
            out.append("seed %s has duplicate task ids" % s)
    return out


def verdict(rows):
    """rows: [(seed, released row)]. The verdict under both invalid-record modes, and the secondaries. An incomplete
    release (release_problems) is Inconclusive whatever the tests say."""
    vi, vii = verdict_one(rows, "i"), verdict_one(rows, "ii")
    final = vi["verdict"] if vi["verdict"] == vii["verdict"] else "INCONCLUSIVE"
    problems = release_problems(rows)
    if problems:
        final = "INCONCLUSIVE"
    return {"schema": "acq2-verdict/1", "verdict": final, "invalid_as_censored": vi, "invalid_dropped": vii,
            "release_complete": not problems, "release_problems": problems,
            "reason": "incomplete release" if problems else None,
            "modes_agree": vi["verdict"] == vii["verdict"],
            "invalid_tasks": [[s, r["task"], r.get("invalid_arm")] for s, r in rows if not r["valid"]],
            "secondaries": secondaries(rows)}


def load(paths):
    rows = []
    for p in paths:
        with open(p) as f:
            d = json.load(f)
        seed = d.get("seed", p)
        seed = int(seed) if isinstance(seed, str) and seed.isdigit() else seed
        rows += [(seed, r) for r in d["tasks"]]
    return rows


def _row(task, ap, p, ar=None, kt=64):
    def arm(c):
        return [{"calls": CAP, "censored": True}] if c is None else [{"calls": c, "censored": False}]
    return {"task": task, "valid": True, "k_t": kt,
            "arms": {PRIMARY: arm(ap), "P": arm(p), "A-rand": arm(ar if ar is not None else ap), "A-pool": arm(ar)}}


def self_test():
    def seeds(per_seed):
        return [(s, r) for s, rs in per_seed.items() for r in rs]
    win = lambda i: _row("w%d" % i, 10, None, 20)        # noqa: E731  A-learned found, P censored: an A-learned win
    loss = lambda i: _row("l%d" % i, None, 8, None)      # noqa: E731  P found, A-learned censored: a P win
    tie = lambda i: _row("t%d" % i, None, None, None)    # noqa: E731  both censored: a tie
    base = {21: [win(i) for i in range(8)] + [loss(0)] + [tie(i) for i in range(21)],
            22: [win(i) for i in range(8)] + [loss(1)] + [tie(i) for i in range(21)],
            23: [win(i) for i in range(8)] + [loss(2)] + [tie(i) for i in range(21)]}
    v = verdict(seeds(base))
    assert v["verdict"] == "SUPPORTED" and v["invalid_dropped"]["nontied"] == 27, v["invalid_dropped"]
    # CF mutation 1: 19 non-tied tasks, still p < 0.05, gives Inconclusive
    m1 = {21: [win(i) for i in range(7)] + [tie(i) for i in range(23)],
          22: [win(i) for i in range(6)] + [tie(i) for i in range(24)],
          23: [win(i) for i in range(6)] + [tie(i) for i in range(24)]}
    v1 = verdict(seeds(m1))
    assert v1["invalid_dropped"]["nontied"] == 19 and v1["invalid_dropped"]["primary"]["p_first"] < ALPHA, v1
    assert v1["verdict"] == "INCONCLUSIVE" and not v1["invalid_dropped"]["checks"]["nontied_ge_min"], v1
    # CF mutation 2: one seed negative, pooled still significant, gives Inconclusive
    m2 = dict(base)
    m2.update({23: [win(0)] + [loss(i) for i in range(2)] + [tie(i) for i in range(27)],
               21: [win(i) for i in range(14)] + [tie(i) for i in range(16)]})
    v2 = verdict(seeds(m2))
    assert v2["invalid_dropped"]["primary"]["p_first"] < ALPHA and v2["invalid_dropped"]["nontied"] >= 20, v2
    assert v2["verdict"] == "INCONCLUSIVE" and not v2["invalid_dropped"]["checks"]["every_seed_nonnegative"], v2
    # CF mutation 3: the two invalid-record modes differ, giving Inconclusive
    bad = [{"task": "x%d" % i, "valid": False, "invalid_arm": PRIMARY, "arms": {}} for i in range(9)]
    m3 = dict(base)
    m3[21] = base[21][:-9] + bad
    v3 = verdict(seeds(m3))
    assert v3["invalid_dropped"]["verdict"] == "SUPPORTED", v3["invalid_dropped"]
    assert v3["invalid_as_censored"]["verdict"] != "SUPPORTED" and not v3["modes_agree"], v3["invalid_as_censored"]
    assert v3["verdict"] == "INCONCLUSIVE" and len(v3["invalid_tasks"]) == 9, v3
    # an invalid record of another arm is a tie under (i), so both modes agree
    other = [{"task": "y%d" % i, "valid": False, "invalid_arm": "L5-A", "arms": {}} for i in range(3)]
    m6 = dict(base)
    m6[22] = base[22][:-3] + other
    assert verdict(seeds(m6))["verdict"] == "SUPPORTED"
    # the placebo clause: A-rand strictly better on more tasks gives Inconclusive
    m4 = {s: [_row("w%d" % i, 10, None, 5) for i in range(9)] + rs[9:] for s, rs in base.items()}
    v4 = verdict(seeds(m4))
    assert v4["verdict"] == "INCONCLUSIVE" and not v4["invalid_dropped"]["checks"]["placebo"], v4
    # Falsified: P wins the sign test
    m5 = {s: [loss(i) for i in range(9)] + [tie(i) for i in range(21)] for s in (21, 22, 23)}
    assert verdict(seeds(m5))["verdict"] == "FALSIFIED"
    # grid alignment: A-learned at 20 calls is rounded up to 32, a tie with P at 32; and to k_t = 20 when k_t is 20
    assert aligned(20, 64) == 32 and aligned(20, 20) == 20 and aligned(INF, 3) == INF and aligned(129, 3) == INF
    assert sign([(aligned(20, 64), 32)])["ties"] == 1 and sign([(aligned(20, 20), 32)])["wins"] == 1
    # L5 comparisons cut at 64 on both sides
    assert cut(70) == INF and cut(64) == 64 and sign([(cut(70), cut(INF))])["ties"] == 1
    assert abs(tail(5, 5) - 1 / 32) < 1e-12 and tail(0, 0) == 1.0
    # an invalid hand-prior arm (secondary) is a tie, not a primary loss
    hp = [{"task": "z%d" % i, "valid": False, "invalid_arm": "A-pool", "arms": {}} for i in range(9)]
    m7 = dict(base)
    m7[21] = base[21][:-9] + hp
    assert verdict(seeds(m7))["verdict"] == "SUPPORTED"
    # CF release mutations: each one gives Inconclusive with the reason "incomplete release"
    def incomplete(v):
        return v["verdict"] == "INCONCLUSIVE" and v["reason"] == "incomplete release" and not v["release_complete"]
    assert v["release_complete"] and v["reason"] is None
    m8 = {21: m2[21], 22: m2[22]}  # the negative seed 23 dropped: without the check this is SUPPORTED
    v8 = verdict(seeds(m8))
    assert v8["invalid_dropped"]["verdict"] == "SUPPORTED" and incomplete(v8), v8
    m9 = {s: rs + rs for s, rs in base.items()}  # every row duplicated: wins double
    v9 = verdict(seeds(m9))
    assert v9["invalid_dropped"]["primary"]["wins"] == 48 and incomplete(v9), v9["invalid_dropped"]["primary"]
    m10 = dict(base)
    m10[22] = base[22][:-1] + [base[22][0]]  # 30 rows, one task id twice
    assert incomplete(verdict(seeds(m10)))
    m11 = dict(base)
    m11[22] = base[22][:-1]  # 29 rows
    assert incomplete(verdict(seeds(m11)))
    m12 = {21: base[21], 22: base[22], 24: base[23]}  # wrong seed
    assert incomplete(verdict(seeds(m12)))
    assert not release_problems(seeds(m3))  # invalid rows count toward the 30
    sec = verdict(seeds(base))["secondaries"]
    assert sec["sign_A-learned_vs_A-rand"]["wins"] == 24 and sec["sign_A-learned_vs_A-rand"]["p_first"] < ALPHA, sec
    assert "mcnemar_k64_A-learned_vs_P" in sec and "sign_A-pool_vs_A-rand" in sec and "sign_A-learned_vs_A-pool" in sec
    print("verdict_acq2 self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    res = verdict(load(a.scores))
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True, default=lambda x: None)
    print(res["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
