#!/usr/bin/env python3
"""Value-source meter runner (rule: build_sprint1/VALUE_SOURCE_RULE.md incl. Amendments 2). Report-only, dev, standalone: not
imported by the loop, harness or adapter. usage: value_source_run.py EDV0 OUTDIR. One run (run-once ledger); counts only in summary.json.
The run directory (clones, adapters) stays out of any shared report. Setup follows study/pdm_run.py and the R2 runner."""
import collections, concurrent.futures as cf, difflib, hashlib, json, os, subprocess, sys, time
edv0, outd = sys.argv[1:3]
R2 = "/mnt/project-files/edv0/triage_plan/step10/r2"
DET = "/mnt/project-files/edv0/triage_plan/step8/harness/out/ref_details/h_dk5_f10ae235_supplied.detail.json"
sys.path.insert(0, edv0); os.chdir(edv0)
sys.path.insert(0, os.path.join(edv0, "study"))
import value_source as VS   # noqa
from adapter.protocol import adapter as A, clone as CL   # noqa
from run import threshold as TS, operators as OP, edv0 as E   # noqa
os.makedirs(outd, exist_ok=True)
T0 = time.time()
LEDGER = os.path.join(outd, "ledger.jsonl")
def led(**k):
    with open(LEDGER, "a") as f:
        f.write(json.dumps(dict(k, t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")
def sha8(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:8]
led(event="start", script_sha8=sha8(os.path.join(edv0, "study/value_source.py")), runner_sha8=sha8(__file__), threshold_sha8=sha8(os.path.join(edv0, "run/threshold.py")),
    operators_sha8=sha8(os.path.join(edv0, "run/operators.py")))
def uni(p, a, b):
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + p, "b/" + p))
det = json.load(open(DET))
site_by_gap = {}
for k in det["knockouts"]:
    for g in k["gaps"]:
        site_by_gap.setdefault(g["gap_id"], g["sites"])
def parse_site(s):
    p, rng = s.split()[0].rsplit(":", 1); a, b = map(int, rng.split("-"))
    return p, a, b
def gap_of(g):
    for lab in ("g01", "g02", "g03"):
        for s in site_by_gap.get(lab, []):
            p, a, b = parse_site(s)
            if p == g["path"] and a <= g["line"] <= b:
                return lab
    return "g?"
cfgs = {s["name"]: s for s in json.load(open(R2 + "/config.json"))["sets"]}
out = {"label": "D counts: LIB_COMPAT, LIB_EMIT; R-assisted dev: OBS and partition (R2 guard probes, dev traffic). KNOW dropped, ledger absent. Counts only.",
       "sets": {}}
for name in ("dk5", "dk3"):
    cfg = cfgs[name]; prev = json.load(open("%s/%s.json" % (R2, name)))
    w = os.path.join(outd, "work_" + name); os.makedirs(w, exist_ok=True)
    clone = os.path.join(w, "clone")
    CL.materialize(clone, cfg["repo"], cfg["base"])
    for pf in cfg["patches"]:
        r = subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", pf], capture_output=True, text=True)
        assert r.returncode == 0, pf
    ad = A.ProtocolAdapter(clone, os.path.join(w, "adapter"), [cfg["traffic"]], m1_arm="R-label")
    tree = ad.tree_id(); assert tree.startswith(cfg["tree"]), "tree mismatch"
    files = {p: ad.file_text(p) for p in sorted({g["path"] for g in prev["guards"]})}
    want = {(g["path"], g["line"], g["term"]) for g in prev["guards"]}
    gs = []
    for pth in sorted(files):
        ls = files[pth].split("\n")
        gs += [x for x in TS.guards(pth, ls, range(1, len(ls) + 1)) if (x["path"], x["line"], x["term"]) in want]
    assert len(gs) == len(prev["guards"]), (len(gs), len(prev["guards"]))
    # one probe build (R2 guard-only), every dev input replayed alone
    new = TS.probe_edits(files, gs)
    b = ad.build("".join(uni(p, files[p], new[p]) for p in sorted(new))); assert b.get("ok"), (b.get("error") or "")[-300:]
    led(event="build", set=name, artifact=b.get("artifact_sha256"), recorded=prev.get("probe_artifact_sha256"))
    ids = sorted(ad.by_id); chunks = [ids[i::3] for i in range(3)]; sts = [dict() for _ in chunks]
    with cf.ThreadPoolExecutor(3) as ex:
        parts = list(ex.map(lambda ci: TS.replay_stderr(ad, b["artifact"], chunks[ci], status=sts[ci]), range(3)))
    errs, st = {}, {}
    for p in parts: errs.update(p)
    for x in sts: st.update(x)
    led(event="replay", set=name, n=len(ids))
    counts = collections.defaultdict(collections.Counter)
    for i in ids:
        for pid, xs in TS.parse_hits(errs.get(i) or "").items():
            for v in xs: counts[pid][v] += 1
    sc = TS.status_counts(st)
    lib_files = E.library_files(ad)
    lib = OP.library(lib_files)
    lib_hash = hashlib.sha256(json.dumps(sorted((p, hashlib.sha256(t.encode()).hexdigest()) for p, t in lib_files.items())).encode()).hexdigest()[:8]
    rows = []
    for g in gs:
        pid = TS.probe_id(g)
        row = VS.meter_literal(g["path"], files[g["path"]].split("\n"), g, lib, sorted(counts.get(pid, {})))
        row["gap"] = gap_of(g) if name == "dk5" else "pooled"
        rec = dict((v, c) for v, c in prev["values"].get(pid, []))
        row["recorded_distinct"] = len(rec)
        row["differs_from_recorded"] = len(rec) != row["obs"]
        row["reached"] = pid in counts
        rows.append(row)
    rows.sort(key=lambda r: (r["gap"], -r["obs"]))   # no file/line in the shared output; per-gap literal index by this order
    per = collections.defaultdict(list)
    for r in rows: per[r["gap"]].append(r)
    keys = ("lib_compat", "lib_emit", "obs", "obs_current", "obs_other", "a", "b", "c", "c1")
    summ = {}
    for gap, rs in sorted(per.items()):
        summ[gap] = {"literals": len(rs), "sum": {k: sum(r[k] for r in rs) for k in keys},
                     "literals_with_obs_in_b_or_c": sum(1 for r in rs if r["b"] or r["c"]),
                     "literals_never_reached": sum(1 for r in rs if not r["reached"]),
                     "per_literal": [{k: r[k] for k in keys} for r in rs],
                     "checks_all_pass": all(all(r["checks"].values()) for r in rs)}
    d = {"tree_sha8": tree[:8], "guards": len(gs), "reached": sum(1 for g in gs if TS.probe_id(g) in counts), "never_reached": sum(1 for g in gs if TS.probe_id(g) not in counts),
         "inputs": len(ids), "status_counts": sc, "recorded_status_note": "R2/GUARD_CENSUS counts for DK5: 269 hit / 2,035 no-hit / 0 TIMEOUT / 0 CRASH",
         "n_literals_differing_distinct_count_vs_r2": sum(1 for r in rows if r["differs_from_recorded"]),
         "library_files": len(lib_files), "library_files_hash8": lib_hash,
         "lib_label": "LIB counts describe the library of the REBUILT D0 tree; operator regeneration UNVERIFIED against the loop's recorded ids" if name == "dk3" else "LIB counts describe the library of the REBUILT D0 tree",
         "obs_lower_bound": True, "timeout_or_crash": sc["TIMEOUT"] + sc["CRASH"], "units": summ}
    if name == "dk5":   # control (i) self-check: operator on the g03 sites, no knowledge values
        n_lib = n_all = 0
        for s in site_by_gap.get("g03", []):
            p, a, bb = parse_site(s)
            es = OP.one_atom_replace(p, ad.file_text(p).split("\n"), range(a, bb + 1), [], lib, 8)
            n_lib += sum(1 for e in es if e["value_source"] == "library"); n_all += len(es)
        d["control_i_selfcheck_g03"] = {"library_edits_no_knowledge": n_lib, "recorded_one_atom_replace_total_S3": 2075,
                                        "note": "the recorded total includes knowledge-valued edits (ledger absent): the library-source edits are a part of 2,075, so the check is library_edits <= 2,075"}
    out["sets"][name] = d
    led(event="set_done", set=name, seconds=round(time.time() - T0, 1))
    subprocess.run(["rm", "-rf", w])   # disk is tight; the clone and adapter are scratch
json.dump(out, open(os.path.join(outd, "summary.json"), "w"), indent=1, sort_keys=True)
led(event="end", seconds=round(time.time() - T0, 1))
print(json.dumps(out, sort_keys=True)[:6000])
