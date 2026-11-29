#!/usr/bin/env python3
"""M1 pipeline, stages 1 to 3 (extract, discover, localise and name). One pipeline; --llm off is the deterministic-only system.
  python3 m1.py --interface interface.json --out OUTDIR --run-id ID --system-id ID --arm R-none --seed 0 [--llm off]
Reads only the interface manifest and the paths it lists; writes only OUTDIR. Emits report.json (m1-report/1) and provenance_read.jsonl."""
import argparse, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m1_common as C
from extract import load_inputs, project_all, source_constants, abstention_values
from discover import discover, load_reference_map
from localise import localise_cluster, llm_name

ARMS = {"R-none": [], "R-label": ["labels"], "R-spec": ["spec"], "R-diff": ["second_implementation"], "R-all": ["labels", "spec", "second_implementation", "tests_docs"]}


def hexs(v):
    return "0x%02x" % v


def make_gap(i, cl, info, sites, proj, arm_refs, inv_n):
    kind, rname, tv, exp = cl["reason"]
    f = cl["feature"]
    fdesc = "inputs sharing byte feature %s" % (str(f),) if f else "inputs not covered by one byte feature"
    ess = info["essential"]
    now = "projected as '%s'" % tv
    if kind == "reference_disagreement":
        expected = "projected as '%s' (as the %s reference says)" % (exp, rname)
        stmt = "%s are projected as '%s' where the %s reference implies '%s'." % (fdesc, tv, rname, exp)
        ek = {"need": "the correct projection for %s" % fdesc, "source": "labels" if rname == "labels" else "second_implementation", "acquired": True}
        ev = {"kind": "reference_disagreement", "reference": rname, "detail": "%d inputs disagree with the %s reference (target '%s', reference-implied '%s')." % (len(cl["ids"]), rname, tv, exp)}
    else:
        expected = "projected as a specific class rather than '%s'" % tv
        stmt = "%s receive the abstention-like projection '%s'; a capability to handle them is missing or narrower than the inputs." % (fdesc, tv)
        ek = {"need": "what class these inputs belong to and which bytes decide it", "source": "other", "acquired": False}
        ev = {"kind": "abstention_cluster", "reference": "none", "detail": "%d inputs share abstention-like projection '%s' and byte feature %s." % (len(cl["ids"]), tv, str(f))}
    if ess:
        stmt += " Delta debugging against the nearest differently-projected input '%s' narrows the decisive bytes to positions %s." % (info["contrast"], ess)
    qs = ["Which behaviour should inputs with %s have, and where in the target is that decided?" % fdesc]
    if not sites:
        sites_out = None
    else:
        sites_out = [{"file": s[1], "start_line": s[2], "end_line": s[3], "role": s[4], "confidence": round(min(0.9, s[0] / 6.0), 3)} for s in sites]
    conf = round(min(0.9, 0.2 + 0.1 * len(ess) + (0.2 if kind == "reference_disagreement" else 0.0) + (0.1 if sites else 0.0)), 3)
    return {"gap_id": "g%02d" % i, "rank": i, "estimated_mass": {"value": round(cl["mass"], 6), "method": "share of interface inputs in the cluster (uniform over the inputs index)"},
            "input_cluster": {"input_ids": cl["ids"], "definition": fdesc},
            "evidence": [ev], "claimed_missing_capability": {"statement": stmt[:2000], "behaviour_now": now, "behaviour_expected": expected, "pattern": str(f) if f else ""},
            "sites": sites_out, "required_knowledge": [ek], "research_questions": qs, "confidence": conf}


def run(a):
    C.PROV.clear()
    iface = json.loads(C.read_logged(a.interface, "r"))
    iface["_path"] = os.path.abspath(a.interface)
    os.makedirs(a.out, exist_ok=True)
    budget = C.Budget(iface.get("budget"))
    inputs = load_inputs(iface)
    data = {iid: C.read_logged(p) for iid, p in inputs}
    proj = project_all(iface, inputs, budget)
    refs = {}
    allowed = ARMS[a.arm]
    base = os.path.dirname(iface["_path"])
    for name, path in (iface.get("references") or {}).items():
        if name in allowed and name in ("labels", "second_implementation"):
            p = path if os.path.isabs(path) else os.path.join(base, path)
            refs[name] = load_reference_map(p)
    src = iface["target_source"] if os.path.isabs(iface["target_source"]) else os.path.join(base, iface["target_source"])
    inv = source_constants(src)
    clusters = discover(iface, inputs, proj, data, refs, budget)
    gaps = []
    work = tempfile.mkdtemp(prefix="m1work_", dir=a.out)
    for cl in clusters[:50]:
        if budget.left() <= 0:
            break
        info, sites, _ = localise_cluster(iface, cl, data, proj, inv, work)
        g = make_gap(len(gaps) + 1, cl, info, sites, proj, refs, len(inv))
        if g["sites"] is None:
            continue
        llm_name(g, enabled=(a.llm != "off"))
        gaps.append(g)
    named, vals = abstention_values(iface, proj)
    art_dir = os.path.join(a.out, "artifacts"); os.makedirs(art_dir, exist_ok=True)
    summ = {"projection_counts": dict(sorted(vals.items())), "abstention_like_values": sorted(named), "inputs": len(inputs), "source_files_scanned": len(inv)}
    ap = os.path.join(art_dir, "behaviour_summary.json"); open(ap, "w").write(json.dumps(summ, indent=1, sort_keys=True))
    rep = {"schema": "m1-report/1",
           "run": {"run_id": a.run_id, "system_id": a.system_id, "reference_arm": a.arm, "seed": a.seed, "pipeline_sha256": C.pipeline_sha256(),
                   "interface_manifest_sha256": C.sha256_bytes(open(a.interface, "rb").read())},
           "capability_model": {"summary": "Projection value counts over %d inputs; %d abstention-like value(s); %d source file(s) scanned for numeric literals; %d reference(s) used: %s." % (len(inputs), len(named), len(inv), len(refs), ",".join(sorted(refs)) or "none"),
                                "artifacts": [{"path": "artifacts/behaviour_summary.json", "sha256": C.sha256_bytes(open(ap, "rb").read()), "kind": "behaviour_summary"}]},
           "gaps": gaps,
           "self_reported_cost": {"wall_seconds": round(C.time.time() - budget.t0, 2), "reference_queries": 0, "active_queries": 0}}
    import shutil; shutil.rmtree(work, ignore_errors=True)
    json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), indent=1, sort_keys=True)
    with open(os.path.join(a.out, "provenance_read.jsonl"), "w") as f:
        for p, h in C.PROV:
            f.write(json.dumps({"path": p, "sha256": h}) + "\n")
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interface", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--run-id", default="run0"); ap.add_argument("--system-id", default="m1-deterministic")
    ap.add_argument("--arm", default="R-none", choices=sorted(ARMS)); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--llm", default="off", choices=["off", "on"])
    a = ap.parse_args()
    rep = run(a)
    print(json.dumps({"gaps": len(rep["gaps"]), "pipeline_sha256": rep["run"]["pipeline_sha256"]}))


if __name__ == "__main__":
    main()
