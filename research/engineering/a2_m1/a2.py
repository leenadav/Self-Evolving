"""[CORE] The A2 pipeline, M1 side: the frozen A0 stages (imported, unchanged) plus the typed host graph (lifter) and the intent ledger (stage 1b).
`python3 -I a2.py --interface I --out DIR --arm R-label [--system-id A2] [--ablate ledger,grammar,precedence,tests] [--placebo P|L]`
Writes report.json (m1-report/2), artifacts/host_graph.json, artifacts/ledger_findings.json and provenance_read.jsonl."""
import argparse, json, os, shutil, sys, tempfile

import a2_common as A
sys.path.insert(0, A.A0_DIR)
import m1_common as C                                   # noqa: E402  (A0, frozen)
import m1 as M1                                         # noqa: E402
from extract import load_inputs, project_all, source_constants, abstention_values  # noqa: E402
from discover import discover, load_reference_map       # noqa: E402
from localise import localise_cluster, llm_name         # noqa: E402
import go_lift                                          # noqa: E402
import host_graph as H                                  # noqa: E402
from ledger import Ledger                               # noqa: E402

MAX_CLUSTERS = 120   # clusters localised and tagged; the report keeps at most 50 gaps, undeclared first


def switches_of(ablate):
    off = set(x for x in (ablate or "").split(",") if x)
    bad = off - set(A.SWITCHES)
    if bad:
        raise SystemExit("unknown switch(es): %s" % ",".join(sorted(bad)))
    return {k: (k not in off) for k in A.SWITCHES}


def run(a):
    C.PROV.clear()
    iface = json.loads(C.read_logged(a.interface, "r"))
    iface["_path"] = os.path.abspath(a.interface)
    os.makedirs(a.out, exist_ok=True)
    sw = switches_of(a.ablate)
    budget = C.Budget(iface.get("budget"))
    inputs = load_inputs(iface)
    data = {iid: C.read_logged(p) for iid, p in inputs}
    proj = project_all(iface, inputs, budget)
    refs, labels = {}, None
    allowed = M1.ARMS[a.arm]
    base = os.path.dirname(iface["_path"])
    for name, path in (iface.get("references") or {}).items():
        if name in allowed and name in ("labels", "second_implementation"):
            p = path if os.path.isabs(path) else os.path.join(base, path)
            refs[name] = load_reference_map(p)
    labels = refs.get("labels")
    src = iface["target_source"] if os.path.isabs(iface["target_source"]) else os.path.join(base, iface["target_source"])
    inv = source_constants(src)
    # the host graph, from target_source only
    graph = go_lift.lift(src, C.read_logged, sw)
    if a.placebo == "P":
        H.placebo_p(graph, A.placebo_seed("P", [f["path"] for f in graph.files]))
    elif a.placebo == "L":
        H.placebo_l(graph, A.placebo_seed("L", [f["path"] for f in graph.files]))
    led = Ledger(graph, sw)
    clusters = discover(iface, inputs, proj, data, refs, budget)
    work = tempfile.mkdtemp(prefix="a2work_", dir=a.out)
    rows = []
    for order, cl in enumerate(clusters[:MAX_CLUSTERS]):
        if budget.left() <= 0:
            break
        info, sites, _ = localise_cluster(iface, cl, data, proj, inv, work)
        g = M1.make_gap(0, cl, info, sites, proj, refs, len(inv))
        if g["sites"] is None:
            continue
        modal = max(sorted({proj[i] for i in cl["ids"]}), key=lambda v: sum(1 for i in cl["ids"] if proj[i] == v))
        t = led.tag(modal, cl["ids"], decisive_offsets=info.get("essential") or (), labels=labels)
        rows.append((order, g, t))
    # undeclared clusters rank first, in A0's order; declared ones follow, tagged (prereg 8.2)
    rows.sort(key=lambda r: (r[2]["tag"] != "undeclared", r[0]))
    gaps = []
    for k, (order, g, t) in enumerate(rows[:50], 1):
        g["gap_id"] = "g%02d" % k
        g["rank"] = k
        decl = {"tag": t["tag"]}
        if t["outcome_class"]:
            decl["outcome_class"] = t["outcome_class"]
        if t["declaration_sites"]:
            decl["declaration_sites"] = t["declaration_sites"]
        g["declaration"] = decl
        llm_name(g, enabled=(a.llm != "off"))
        gaps.append(g)
    named, vals = abstention_values(iface, proj)
    art_dir = os.path.join(a.out, "artifacts"); os.makedirs(art_dir, exist_ok=True)
    summ = {"projection_counts": dict(sorted(vals.items())), "abstention_like_values": sorted(named), "inputs": len(inputs), "source_files_scanned": len(inv),
            "tags": {k: sum(1 for r in rows if r[2]["tag"] == k) for k in A.TAGS}}
    ap = os.path.join(art_dir, "behaviour_summary.json"); open(ap, "w").write(json.dumps(summ, indent=1, sort_keys=True))
    gp = os.path.join(art_dir, "host_graph.json"); graph.dump(gp)
    fp = os.path.join(art_dir, "ledger_findings.json")
    open(fp, "w").write(json.dumps({"schema": A.FINDINGS_SCHEMA, "findings": led.findings(), "cluster_tags": [
        {"gap_id": g["gap_id"], "tag": t["tag"], "outcome_class": t["outcome_class"], "reason": t["reason"], "terminal_sites": t["terminal_sites"]} for (_, g, t) in rows[:50]]}, indent=1, sort_keys=True))
    sha = C.sha256_bytes
    rep = {"schema": A.REPORT_SCHEMA,
           "run": {"run_id": a.run_id, "system_id": a.system_id, "reference_arm": a.arm, "seed": a.seed, "pipeline_sha256": A.a2_sha256(),
                   "interface_manifest_sha256": sha(open(a.interface, "rb").read())},
           "capability_model": {"summary": "Projection value counts over %d inputs; %d abstention-like value(s); %d source file(s) scanned; host graph of %d nodes; %d reference(s): %s; ledger tags %s."
                                % (len(inputs), len(named), len(inv), len(graph.nodes), len(refs), ",".join(sorted(refs)) or "none", json.dumps(summ["tags"], sort_keys=True)),
                                "artifacts": [{"path": "artifacts/behaviour_summary.json", "sha256": sha(open(ap, "rb").read()), "kind": "behaviour_summary"},
                                              {"path": "artifacts/host_graph.json", "sha256": sha(open(gp, "rb").read()), "kind": "host_graph"},
                                              {"path": "artifacts/ledger_findings.json", "sha256": sha(open(fp, "rb").read()), "kind": "ledger_findings"}]},
           "gaps": gaps,
           "self_reported_cost": {"wall_seconds": round(C.time.time() - budget.t0, 2), "reference_queries": 0, "active_queries": 0}}
    shutil.rmtree(work, ignore_errors=True)
    json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), indent=1, sort_keys=True)
    with open(os.path.join(a.out, "provenance_read.jsonl"), "w") as f:
        for p, h in C.PROV:
            f.write(json.dumps({"path": p, "sha256": h}) + "\n")
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--interface"); ap.add_argument("--out")
    ap.add_argument("--run-id", default="run0"); ap.add_argument("--system-id", default=A.SYSTEM_ID)
    ap.add_argument("--arm", default="R-none", choices=sorted(M1.ARMS)); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--llm", default="off", choices=["off", "on"])
    ap.add_argument("--ablate", default="", help="comma list of switches to turn off: %s" % ",".join(A.SWITCHES))
    ap.add_argument("--placebo", default="", choices=["", "P", "L"])
    a = ap.parse_args()
    if a.self_test:
        import unittest
        r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.discover(os.path.join(A.HERE, "tests")))
        sys.exit(0 if r.wasSuccessful() else 1)
    if not a.interface or not a.out:
        ap.error("--interface and --out are required")
    rep = run(a)
    print(json.dumps({"gaps": len(rep["gaps"]), "pipeline_sha256": rep["run"]["pipeline_sha256"], "tags": [g["declaration"]["tag"] for g in rep["gaps"]]}))


if __name__ == "__main__":
    main()
