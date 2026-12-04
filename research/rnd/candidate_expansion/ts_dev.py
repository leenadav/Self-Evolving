#!/usr/bin/env python3
"""Dev-only check of EDv0's threshold search (run/threshold.py) on open dev knockouts, without M2 or the full walk.

For one D0 (pinned base + the given knockout patches) and the true inverse diffs E: observe with M1, then for each gap
holding an input that E changes back, run the loop's own localisation and the threshold search, and report
  - eligible guards, probed hits, violated guard terms, the number of proposals,
  - whether E (by normalised text, the classifier's result_sig) is among the proposals and at which position,
  - the dev check (replay only, as the classifier's S5 / IN-dev) of the first proposal and of E's proposal.
Imports the CF-stamped classifier (stage_classify.py) only for D0 building and diff signatures. Open dev data only;
per-gap rows are printed for the operator and are not shared beyond counts.

  EVO_GOROOT=... python3 -B ts_dev.py --classifier stage_classify.py --edv0 EDV0 --work DIR --traffic T.jsonl \
      --knockout-patch KO.patch [...] --inverse E.diff [...] [--scope localized|tree]
"""
# ruff: noqa: UP031
import argparse
import importlib.util
import json
import os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--classifier", required=True)
    ap.add_argument("--edv0", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--repo", default="/home/user/protocol-detector")
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--base", default="e5c0f90")
    ap.add_argument("--knockout-patch", action="append", default=[])
    ap.add_argument("--inverse", action="append", default=[])
    ap.add_argument("--labels", default="supplied")
    ap.add_argument("--scope", default="localized", choices=["localized", "tree"])
    ap.add_argument("--out")
    a = ap.parse_args()
    os.environ["GOPROXY"], os.environ["GOTOOLCHAIN"] = "off", "local"
    spec = importlib.util.spec_from_file_location("stage_classify", a.classifier)
    sc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sc)
    A, CL, O, T, E, G, OP = sc.load_edv0(a.edv0)
    os.makedirs(a.work, exist_ok=True)
    clone = sc.build_d0(CL, a.work, a.repo, a.base, a.knockout_patch)
    arm = "R-label" if a.labels == "supplied" else "R-none"
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "ad"), [a.traffic], m1_arm=arm, **A.e2e1_kwargs(os.path.join(clone, "PROTOCOLS.md")))
    run = E.Run(ad, G.LocalGateStub(lambda r: (False, "never")), os.path.join(a.work, "run.jsonl"), cand_cap=64, labels=a.labels,
                threshold_search=True, threshold_scope=a.scope)
    read = ad.file_text
    proj0 = ad.projections(ad.current_build())
    gaps = ad.observe().get("gaps", [])
    lib = OP.library(E.library_files(ad))
    out = {"n_m1_gaps": len(gaps), "knockouts": []}
    for path in a.inverse:
        einv = open(path).read()
        bE = ad.build(einv)
        projE = ad.projections(bE["artifact"])
        cset = {i for i in proj0 if proj0.get(i) != projE.get(i)}
        sigE = sc.result_sig(read, einv)
        rec = {"inverse": os.path.basename(path), "changed_inputs": len(cset), "gaps": []}
        for g in gaps:
            ov = len(cset & set((g.get("input_cluster") or {}).get("input_ids") or []))
            if not ov:
                continue
            gid = E.gap_key(g)
            run.cur = {"gap": gid, "stage": None}
            run.checks = {}
            m1 = run.localize(g, gid)
            sites = m1.get("sites") or []
            label, _ = T.triage(run.evidence({"id": gid, "m1": m1}))
            gr = {"overlap": ov, "triage": label, "n_sites": len(sites), "site_rank_E": sc.covering_rank(sites, einv)}

            cands = run.threshold_candidates({"id": gid}, m1, lib, [])
            info = [r["payload"] for r in run.store.read() if r["payload"].get("stage") == "threshold_search"][-1]
            gr.update({k: info.get(k) for k in ("eligible", "positives", "violated", "probe_built", "hit_sites", "scope")})
            diffs = [c["diff"] for c in cands]
            gr["n_proposals"] = len(diffs)
            pos = next((k for k, d in enumerate(diffs) if sc.safe_sig(read, d) == sigE), None)
            gr["E_position"] = pos
            first_pass = None
            for k, d in enumerate(diffs[:8]):
                b = ad.build(d)
                if b.get("ok") and E.Run.submittable(ad.dev_verify(b["artifact"], m1, run_go_test=False)):
                    first_pass = k
                    break
            gr["first_dev_submittable"] = first_pass
            if pos is not None:
                b = ad.build(diffs[pos])
                gr["E_dev_submittable"] = bool(b.get("ok")) and E.Run.submittable(ad.dev_verify(b["artifact"], m1, run_go_test=False))
            rec["gaps"].append(gr)
        out["knockouts"].append(rec)
    s = json.dumps(out, indent=1, sort_keys=True)
    print(s)
    if a.out:
        with open(a.out, "w") as f:
            f.write(s)


if __name__ == "__main__":
    main()
