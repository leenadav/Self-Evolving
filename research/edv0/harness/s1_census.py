"""S1 loss census (TRIAGE-1 step 3, report-only, dev, R). Reads the --detail records of s1_census_cls.py (the MS-1 stage classifier,
TRI_ONLY, plus label COUNTS per gap) and writes pooled reason counts. No names: knockouts are labelled <set>:k<n> by patch order.

RULE (fixed before any census output was read; pooled, no gap- or family-specific choices):
  A knockout is LOST at S1 when no M1 gap holding one of its changed inputs triages missing_capability.
  Per gap, the BLOCKER SET is every condition (not only the first rule that fired) that keeps it from missing_capability:
    FLOOR      n_samples < floor (8)
    CONFLICT   conflicting labels (would be 'ambiguous')
    SPEC       spec_supports false; sub-reason (first that applies):
                 no_hint        triage sees no supplied label (withheld arm, or zero labelled inputs in the gap)
                 no_structure   has_structure false
                 minority       the top supplied label covers <= half the gap
                 other
    OTHER      documented exclusion, or an encrypted label, or no blocker found yet not missing_capability
  NO_COVER: the knockout has no gap holding a changed input.
  Single-lever: reason X is single-lever for a knockout if some gap of it has blocker set == {X}.
  Lever order: the reason that is single-lever for the most lost knockouts goes first; tie -> the reason present (in any blocker
  set) for the most lost knockouts; still tied -> reported as a tie for the PI.
  The unit is (label arm, set, knockout); flag off (main default) is primary, flag on is reported beside it.
  Oracle bound (reporting only, uses the knockout's identity the loop does not have): n_changed_inputs < 8 means no grouping of
  this knockout's own inputs can reach the floor."""
import glob, json, os, sys

FLOOR = 8
ORDER = ["FLOOR", "SPEC", "CONFLICT", "OTHER", "NO_COVER"]


def blockers(g):
    ev, c = g["ev"], g.get("census") or {}
    n = ev.get("n_samples") or 0
    floor = ev.get("min_samples") or FLOOR
    b, sub = set(), None
    if n < floor:
        b.add("FLOOR")
    if ev.get("conflicting"):
        b.add("CONFLICT")
    if not ev.get("spec_supports"):
        b.add("SPEC")
        if not c.get("hint_visible_to_triage") or c.get("n_labelled", 0) == 0:
            sub = "no_hint"
        elif not ev.get("has_structure"):
            sub = "no_structure"
        elif c.get("top_label_count", 0) * 2 <= n:
            sub = "minority"
        else:
            sub = "other"
    if ev.get("documented_exclusion") or g.get("triage") == "encrypted":
        b.add("OTHER")
    if not b and g.get("triage") != "missing_capability":
        b.add("OTHER")
    return b, sub


def census(paths):
    cells, units = {}, []
    for p in sorted(paths):
        base = os.path.basename(p)[len("cen_"):-len(".detail.json")]
        st, mode, arm = base.split("_")
        d = json.load(open(p))
        lost = 0
        for ki, k in enumerate(d["knockouts"], 1):
            if k["best"]["stage"] != "S1":
                continue
            lost += 1
            gaps = []
            for g in k["gaps"]:
                b, sub = blockers(g)
                c = g.get("census") or {}
                gaps.append({"n": g["ev"].get("n_samples"), "changed_in_gap": g["changed_in_gap"], "blockers": sorted(b), "spec_sub": sub,
                             "has_structure": g["ev"].get("has_structure"), "n_labelled": c.get("n_labelled"),
                             "n_distinct_labels": c.get("n_distinct_labels"), "top_label_count": c.get("top_label_count")})
            single = sorted({gg["blockers"][0] for gg in gaps if len(gg["blockers"]) == 1})
            present = sorted({x for gg in gaps for x in gg["blockers"]}) if gaps else ["NO_COVER"]
            if not gaps:
                single = ["NO_COVER"]
            units.append({"arm": arm, "mode": mode, "set": st, "knockout": "%s:k%d" % (st, ki), "n_changed_inputs": k["n_changed_inputs"],
                          "n_changed_in_any_gap": k["n_changed_in_any_gap"], "oracle_under_floor": k["n_changed_inputs"] < FLOOR,
                          "gaps": gaps, "single_lever": single, "present": present,
                          "spec_subs": sorted({gg["spec_sub"] for gg in gaps if gg["spec_sub"]})})
        cells["%s/%s/%s" % (arm, mode, st)] = {"knockouts": len(d["knockouts"]), "lost_s1": lost}
    return cells, units


def tally(units):
    t = {}
    for x in ORDER:
        t[x] = {"single_lever": sum(1 for u in units if x in u["single_lever"]), "present": sum(1 for u in units if x in u["present"])}
    subs = {}
    for u in units:
        for s in u["spec_subs"]:
            subs[s] = subs.get(s, 0) + 1
    rank = sorted(ORDER, key=lambda x: (-t[x]["single_lever"], -t[x]["present"]))
    tie = t[rank[0]] == t[rank[1]]
    return {"lost": len(units), "by_reason": t, "spec_sub_knockouts": subs, "no_single_lever": sum(1 for u in units if not u["single_lever"]),
            "oracle_under_floor": sum(1 for u in units if u["oracle_under_floor"]),
            "partial_cover": sum(1 for u in units if u["n_changed_in_any_gap"] < u["n_changed_inputs"]),
            "first_lever": None if tie else rank[0], "tie": tie, "rank": rank}


def main(src, out):
    cells, units = census(glob.glob(os.path.join(src, "cen_*.detail.json")))
    res = {"tool": "s1_census/1", "rule": __doc__.split("RULE")[1].strip(), "cells": cells, "units": units, "tally": {}}
    for mode in ("off", "on"):
        for arm in ("supplied", "withheld", "both"):
            us = [u for u in units if u["mode"] == mode and (arm == "both" or u["arm"] == arm)]
            res["tally"]["%s/%s" % (mode, arm)] = tally(us)
    with open(out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    for k, v in res["tally"].items():
        print(k, json.dumps({"lost": v["lost"], "first": v["first_lever"], "tie": v["tie"],
                             "by": {x: v["by_reason"][x] for x in ORDER if v["by_reason"][x]["present"]}, "subs": v["spec_sub_knockouts"],
                             "no_single": v["no_single_lever"], "oracle<8": v["oracle_under_floor"], "partial_cover": v["partial_cover"]}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
