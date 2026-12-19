#!/usr/bin/env python3
"""POST-HOC diagnostic, written AFTER the single outer pass. Not part of the registered pipeline; nothing is selected with it.

For one operating point of one menu it rebuilds, with the configurations that the registered run picked (read from the JSON
of `run.py --out`), the rule of every outer fold and says where the errors come from:

  missed positives   which invariants of the rule the held-out positive violates: ones trusted by the prior (q <= tau), ones
                     added by the cover, or both; how many; of which kind
  false positives    whether the row is a near-miss in a group of the family's own positives; whether some mined invariant
                     that the rule left out would have rejected it, and what adding the most reliable such invariant would
                     cost in held-out positives
  calibration        predicted against observed violation rate of the rule's invariants on held-out groups
  hindsight ceilings what a perfect CHOICE among the invariants that were mined from the training positives could reach;
                     "valid" is decided by looking at the held-out positives, so these are bounds, not results

It prints counts and opaque family tokens only: no atom, no payload byte, no label.

    python3 devscripts/outer_anatomy.py --traffic <path> --result result.json [--menu conservative] [--point balanced]
                                        [--groups g]     (at most g training groups per fold, as in the data-efficiency curve)
"""
import argparse, collections, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import harness, learn, nested                                                  # noqa: E402
from core import bits                                                          # noqa: E402
from fdata import tok                                                          # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--result", required=True)
    ap.add_argument("--menu", default="conservative")
    ap.add_argument("--point", default="balanced")
    ap.add_argument("--groups", type=int, default=0)
    ap.add_argument("--out")
    a = ap.parse_args()
    res = json.load(open(a.result))[a.menu]["result"]
    picks = res["picks"][a.point]
    B = harness.Bench(a.traffic)
    nested._W["B"] = B
    tot = collections.Counter()
    fn_cat, fn_nviol, fn_kind, fn_single = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    fp_cat, fp_cost, fp_q = collections.Counter(), collections.Counter(), []
    cal = collections.defaultdict(lambda: [0.0, 0, 0])     # part of the rule -> [sum of q, violated (atom, group) pairs, pairs]
    cal_size = collections.defaultdict(lambda: [0.0, 0, 0])   # (part, family has more than 8 groups) -> the same
    size = collections.Counter()
    per = {}
    for fo in B.targets:
        e, c, t, u = picks[tok(fo)]
        E = nested.engine(e)
        prior0 = E.prior(exclude=(fo,), removed=B.related(fo))
        own = getattr(E, "task_prior", None)
        posm, rel = B.label_mask[fo], B.related(fo)
        big = len({B.unit[i] for i in bits(posm)}) > 8
        f = collections.Counter()
        for k in range(harness.FOLDS):
            task, test = B.task(fo, k, 0, prior0)
            if a.groups:
                task, test = B.task(fo, k, 0, prior0, keep_units=nested.keep_first(a.groups)(B, task, k))
            if not task.pos or (u and len({task.unit[i] for i in bits(task.pos)}) < u):
                f["folds without a rule"] += 1
                continue
            prior = prior0 if own is None else own(prior0, task.pos)
            mined = E.mined(task.pos)
            conj, cm = learn.build(mined, prior, t, task.neg, E.U, nested.COVER_MODE.get(c, c), nested.COVER_CAP.get(c, 1.0))
            assert cm & test == B.U.rule_mask([tuple(conj)], test)
            inrule = set(conj)
            sc = [(prior.q(keys), at, m, meta["kind"]) for at, keys, m, meta, _ in mined]
            rule = [(q, at, m, kind, "trusted" if q <= t else "cover") for q, at, m, kind in sc if at in inrule]
            left = [(q, at, m, kind) for q, at, m, kind in sc if at not in inrule]
            assert len(rule) == len(inrule)
            size["rules"] += 1
            size["trusted invariants"] += sum(1 for r in rule if r[4] == "trusted")
            size["cover invariants"] += sum(1 for r in rule if r[4] == "cover")
            size["mined invariants left out"] += len(left)
            tpos, tb, to = test & posm, test & B.bang, test & ~B.bang & ~posm
            f["tp"] += (cm & tpos).bit_count()
            f["n"] += tpos.bit_count()
            f["fpb"] += (cm & tb).bit_count()
            f["fpo"] += (cm & to).bit_count()
            # ---- hindsight ceilings (they look at the held-out positives: bounds on what selection could reach)
            core = E.U.all
            for r in rule:
                if r[4] == "trusted":
                    core &= r[2]
            f["core tp"] += (core & tpos).bit_count()
            f["core fpb"] += (core & tb).bit_count()
            f["core fpo"] += (core & to).bit_count()
            for name, start, keep in (("ceil-core", core, core & tpos), ("ceil-rule", cm, cm & tpos), ("ceil-full", E.U.all, tpos)):
                x = start
                for q, at, m, kind in sc:
                    if not keep & ~m:                  # the invariant holds on every held-out positive that is to be kept
                        x &= m
                assert x & tpos == keep
                f[name + " tp"] += (x & tpos).bit_count()
                f[name + " fpb"] += (x & tb).bit_count()
                f[name + " fpo"] += (x & to).bit_count()
            # calibration on held-out groups of the family: one observation per (invariant of the rule, held-out group)
            groups = collections.defaultdict(int)
            for i in bits(tpos):
                groups[B.unit[i]] |= 1 << i
            for q, at, m, kind, part in rule:
                for g in groups.values():
                    for c_ in (cal[part], cal_size[(part, big)]):
                        c_[0] += q
                        c_[1] += 1 if g & ~m else 0
                        c_[2] += 1
            for i in bits(tpos & ~cm):                                           # a missed positive
                viol = [r for r in rule if not (r[2] >> i) & 1]
                parts = {r[4] for r in viol}
                fn_cat["violates only trusted invariants" if parts == {"trusted"} else
                       "violates only cover invariants" if parts == {"cover"} else "violates both"] += 1
                n = len(viol)
                fn_nviol["1" if n == 1 else "2" if n == 2 else "3-5" if n <= 5 else "6 or more"] += 1
                for kind in {r[3] for r in viol}:
                    fn_kind[kind] += 1
                if n == 1:
                    fn_single[(viol[0][3], viol[0][4])] += 1
                    f["missed by a single invariant"] += 1
                f["missed"] += 1
            for i in bits(cm & (tb | to)):                                       # a false positive
                where = ("\"!\" row in a group of the family's own positives" if (rel >> i) & 1 and (tb >> i) & 1 else
                         "other \"!\" row" if (tb >> i) & 1 else "row of another label")
                rej = [r for r in left if not (r[2] >> i) & 1]
                if not rej:
                    fp_cat[(where, "no mined invariant rejects it")] += 1
                    f["fp no invariant"] += 1
                    continue
                q, at, m, kind = min(rej, key=lambda r: r[0])
                lost = (cm & tpos & ~m).bit_count()
                fp_cat[(where, "a mined invariant left out of the rule rejects it")] += 1
                fp_cost["no held-out positive lost" if lost == 0 else "held-out positives lost"] += 1
                fp_q.append((round(q, 3), kind, lost))
                f["fp with invariant"] += 1
        per[tok(fo)] = dict(f)
        for key, v in f.items():
            tot[key] += v
    out = {"menu": a.menu, "point": a.point, "groups": a.groups or "all", "pooled": dict(tot), "per_family": per, "rule_size": dict(size),
           "missed_by_part": dict(fn_cat), "missed_by_number_violated": dict(fn_nviol), "missed_by_kind": dict(fn_kind),
           "missed_single": {"%s / %s" % k: v for k, v in fn_single.items()},
           "fp": {"%s / %s" % k: v for k, v in fp_cat.items()}, "fp_cost": dict(fp_cost), "fp_best_rejecting": fp_q,
           "calibration_by_family_size": {"%s / %s" % (p, "more than 8 groups" if big else "at most 8 groups"):
                                          {"mean_q": c[0] / c[2], "violated": c[1], "pairs": c[2]} for (p, big), c in cal_size.items()},
           "calibration": {p: {"mean_q": c[0] / c[2] if c[2] else None, "violated": c[1], "pairs": c[2]} for p, c in cal.items()}}
    print("menu %s, point %s, training groups %s: TP %d / %d, \"!\" FP %d, other FP %d, folds without a rule %d" % (
        a.menu, a.point, a.groups or "all", tot["tp"], tot["n"], tot["fpb"], tot["fpo"], tot["folds without a rule"]))
    r = size["rules"] or 1
    print("rules %d; per rule: %.1f trusted invariants, %.1f cover invariants, %.1f mined invariants left out" % (
        size["rules"], size["trusted invariants"] / r, size["cover invariants"] / r, size["mined invariants left out"] / r))
    print("\nmissed positives: %d" % tot["missed"])
    for name, cnt in (("by part of the rule", fn_cat), ("by number of violated invariants", fn_nviol),
                      ("by kind of a violated invariant (a positive counts once per kind)", fn_kind)):
        print("  " + name)
        for key, v in sorted(cnt.items(), key=lambda kv: -kv[1]):
            print("    %-40s %4d" % (key, v))
    print("  missed by exactly one invariant, by kind / part")
    for key, v in sorted(fn_single.items(), key=lambda kv: -kv[1]):
        print("    %-40s %4d" % ("%s / %s" % key, v))
    print("\nfalse positives: %d" % (tot["fpb"] + tot["fpo"]))
    for key, v in sorted(fp_cat.items(), key=lambda kv: -kv[1]):
        print("    %-90s %4d" % ("%s / %s" % key, v))
    print("  adding the most reliable rejecting invariant:", dict(fp_cost))
    print("  (q, kind, held-out positives lost) of that invariant:", sorted(fp_q))
    print("\ncalibration on held-out groups (one observation per invariant of a rule and held-out group)")
    for p, c in sorted(cal.items()):
        print("    %-8s predicted mean q %.3f   observed violation rate %.3f   (%d of %d)" % (p, c[0] / c[2], c[1] / c[2], c[1], c[2]))
    for (p, big), c in sorted(cal_size.items()):
        print("    %-8s families with %s groups: predicted %.3f   observed %.3f   (%d of %d)" % (
            p, "more than 8" if big else "at most 8", c[0] / c[2], c[1] / c[2], c[1], c[2]))
    print("\nper family: token  TP/n  \"!\"FP  otherFP  missed  missed by a single invariant  FP with / without a rejecting invariant")
    for t_, f in sorted(per.items()):
        print("    %s  %2d/%-2d  %2d  %2d  %3d  %3d  %2d / %2d" % (t_, f.get("tp", 0), f.get("n", 0), f.get("fpb", 0), f.get("fpo", 0),
              f.get("missed", 0), f.get("missed by a single invariant", 0), f.get("fp with invariant", 0), f.get("fp no invariant", 0)))
    print("\nhindsight ceilings, pooled (TP / \"!\" FP / other FP; families at recall >= 0.90 with no false positive)")
    for name, text in (("", "the registered rule"), ("core ", "trusted invariants only (no cover)"),
                       ("ceil-rule ", "the rule plus every mined invariant valid on the held-out positives it accepts"),
                       ("ceil-core ", "trusted invariants plus every mined invariant valid on the held-out positives they accept"),
                       ("ceil-full ", "every mined invariant valid on all held-out positives")):
        fam = sum(1 for f in per.values() if f.get("n") and f.get(name + "tp", 0) >= 0.9 * f["n"]
                  and not f.get(name + "fpb", 0) and not f.get(name + "fpo", 0))
        print("    %-92s %3d / %3d / %3d   families %2d" % (text, tot[name + "tp"], tot[name + "fpb"], tot[name + "fpo"], fam))
    print("  per family (TP/n and FP under: rule | trusted only | ceiling on trusted | ceiling at full recall)")
    for t_, f in sorted(per.items()):
        g = lambda k: f.get(k, 0)
        print("    %s  n %2d | %2d %2d | %2d %3d | %2d %2d | %2d %2d" % (t_, g("n"), g("tp"), g("fpb") + g("fpo"), g("core tp"), g("core fpb") + g("core fpo"),
              g("ceil-core tp"), g("ceil-core fpb") + g("ceil-core fpo"), g("ceil-full tp"), g("ceil-full fpb") + g("ceil-full fpo")))
    if a.out:
        json.dump(out, open(a.out, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
