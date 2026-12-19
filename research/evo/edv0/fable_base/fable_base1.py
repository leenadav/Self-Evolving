#!/usr/bin/env python3
"""FABLE-BASE-1 driver (dev, NOT COUNTED). Regenerates the frozen learner's fold rules at one operating point (as
nested._outer_fo, picked configuration from the committed result.json; counts must equal it), maps every rule to profile/1
(fable_adapter.py), runs compile.canonical, and compares compile.matches with Fable's own rule evaluation on every row of the
universe (and on the fold's test rows, the rows Fable scores). Counts and opaque family tokens only.
  python3 fable_base1.py --fable-dev DIR --repo REPO --traffic T --out DIR [--point balanced]
  python3 fable_base1.py --fable-dev DIR --repo REPO --b0-dir B0 --out DIR [--point balanced]
With --b0-dir (a fable_b0.py design output), the rules are those of fable-b0 (SPLIT.md §2.4: prior and inner tables on
SEL-DESIGN only), the universe is fable-b0's design universe (SEL-FINAL rows refused at load; the file's sha must equal
the manifest's), and only the 15 SEL-DESIGN families are scored."""
import argparse
import collections
import hashlib
import json
import os
import sys


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    for k in ("--fable-dev", "--repo", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--traffic")
    ap.add_argument("--b0-dir")
    ap.add_argument("--point", default="balanced")
    a = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import fable_adapter as FA
    sys.path.insert(0, os.path.join(a.repo, "research", "evo", "edv0", "profile1"))
    import compile as C
    sys.path.insert(0, a.fable_dev)
    import fdata
    import harness
    import nested as N
    from fdata import tok
    from harness import Bench
    if (a.traffic is None) == (a.b0_dir is None):
        raise SystemExit("give exactly one of --traffic (committed rules, all 22) or --b0-dir (fable-b0, SEL-DESIGN)")
    if a.b0_dir:
        import fable_b0
        man = [json.loads(x) for x in open(os.path.join(a.b0_dir, "manifest.jsonl")) if x.strip()]
        man = [m for m in man if m["mode"] == "design"][-1]
        traffic, result_path = os.path.join(a.b0_dir, "traffic_design.jsonl"), os.path.join(a.b0_dir, "result.json")
        if sha(traffic) != man["design_input_sha256"] or sha(result_path) != man["output_sha256"]:
            raise SystemExit("fable-b0 design files differ from its manifest: refused")
        fdata.TARGET_TOKENS = harness.TARGET_TOKENS = list(fable_b0.SEL_DESIGN)
        B = Bench(traffic, check_sha=False)
    else:
        traffic, result_path = a.traffic, os.path.join(a.fable_dev, "result.json")
        B = Bench(traffic, check_sha=True)
    res = json.load(open(result_path))["conservative"]["result"]
    N._W["B"], N._W["E"] = B, {}
    U = B.U
    rows_out, fam_out = [], {}
    kinds = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    for fo in B.targets:
        t = tok(fo)
        e, c, ta, u = res["picks"][a.point][t]
        E = N.engine(e)
        prior = E.prior(exclude=(fo,), removed=B.related(fo))
        r = B.cv(fo, N.make_learner(E, ta, c, u), removed=0, ctx=prior, detail=True)
        want = res["outer"][a.point][t]
        if any(r[k] != want[k] for k in N.KEYS):
            raise SystemExit("regenerated counts differ from the committed result.json for %s: refused" % t)
        posm, bang = B.label_mask[fo], B.bang
        folds = B.fold_masks(fo)
        fam = {"cfg": [e, c, ta, u], "folds": []}
        for k, rule in enumerate(r["rules"]):
            doc, log = FA.to_profile("fam-" + t, rule)
            for x in log:
                kinds[x["kind"]][x["status"]] += 1
            st = collections.Counter(x["status"] for x in log)
            prof, why = None, None
            if not rule:
                why = "fable abstains"
            elif not doc["clauses"]:
                why = "no clause expressible"
            else:
                try:
                    prof = C.canonical(doc)
                except C.ProfileError as ex:
                    why = "canonical refused: %s" % ex
            fm = U.rule_mask(rule) if rule else 0
            test = folds[k]
            d = {"fold": k, "fable_rule": bool(rule), "atoms": len(log), "status": dict(st), "exact": bool(rule) and FA.exact(log),
                 "compiled": prof is not None, "why": why,
                 "profile_sha256": C.sha256_profile(prof) if prof else None}
            agree = {"test": collections.Counter(), "all": collections.Counter()}
            for i in range(U.n):
                fv = bool(fm >> i & 1)
                pv = bool(prof is not None and C.matches(prof, U.trs[i], U.msgs[i]))
                cls = "pos" if posm >> i & 1 else ("bang" if bang >> i & 1 else "other")
                for scope in ("all", "test") if test >> i & 1 else ("all",):
                    agree[scope]["%s_fable%d_prof%d" % (cls, fv, pv)] += 1
                if test >> i & 1:
                    rows_out.append({"family": t, "fold": k, "row": i, "class": cls, "fable": fv, "profile": pv})
            d["agree"] = {s: dict(v) for s, v in agree.items()}
            d["disagree_test"] = sum(v for kk, v in agree["test"].items() if kk.endswith(("fable1_prof0", "fable0_prof1")))
            d["disagree_all"] = sum(v for kk, v in agree["all"].items() if kk.endswith(("fable1_prof0", "fable0_prof1")))
            fam["folds"].append(d)
            tot["rules"] += bool(rule)
            tot["exact"] += d["exact"]
            tot["compiled"] += d["compiled"]
        fam_out[t] = fam
        print(t, [(x["exact"], x["compiled"], x["disagree_test"]) for x in fam["folds"]], flush=True)
    # pooled test-row counts, Fable vs profile
    pool = {"fable": collections.Counter(), "profile": collections.Counter()}
    for x in rows_out:
        for arm in ("fable", "profile"):
            if x[arm]:
                pool[arm]["tp" if x["class"] == "pos" else ("fp_bang" if x["class"] == "bang" else "fp_other")] += 1
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "rows_test.jsonl"), "w") as f:
        for x in rows_out:
            f.write(json.dumps(x, sort_keys=True) + "\n")
    rec = {"tool": "fable_base1.py", "tool_sha256": sha(__file__), "adapter_sha256": sha(os.path.join(here, "fable_adapter.py")),
           "compile_sha256": sha(C.__file__), "fable_result_sha256": sha(result_path),
           "traffic_sha256": sha(traffic), "arm": "fable-b0 (SEL-DESIGN)" if a.b0_dir else "committed result.json (all 22)", "point": a.point, "totals": dict(tot),
           "atom_status_by_kind": {k: dict(v) for k, v in sorted(kinds.items())},
           "pooled_test": {k: dict(v) for k, v in pool.items()}, "families": fam_out,
           "rows_test_sha256": sha(os.path.join(a.out, "rows_test.jsonl")), "status": "dev, SELECTED-ON, NOT COUNTED"}
    with open(os.path.join(a.out, "mapping.json"), "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    print(json.dumps({"totals": tot, "pooled_test": rec["pooled_test"]}, default=dict))


if __name__ == "__main__":
    main()
