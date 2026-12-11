#!/usr/bin/env python3
"""PDM study runner (plan: step10/PDM_PLAN.md sha 6b13425f). Report-only, dev, R/D as labelled in the plan. Standalone: not imported by the loop.
usage: pdm_run.py EDV0 OUTDIR. One run per arm (CONTROL, PDM-DEPTH, PDM-FULL) in one process; the run directory with mutant bytes stays out of any shared report.
Setup (the D0 tree, the R2 guard set, the never-reached guards, the function-entry probes, the neutrality check) is the GUARD_CENSUS runner's."""
import collections, concurrent.futures as cf, difflib, hashlib, json, os, re, subprocess, sys, tempfile, time
edv0, outd = sys.argv[1:3]
R2 = "/mnt/project-files/edv0/triage_plan/step10/r2"
DET = "/mnt/project-files/edv0/triage_plan/step8/harness/out/ref_details/h_dk5_f10ae235_supplied.detail.json"
sys.path.insert(0, edv0); os.chdir(edv0)
sys.path.insert(0, os.path.join(edv0, "study"))
import probe_directed as PD   # noqa
from adapter.protocol import adapter as A, clone as CL, frames as FR, observe as OB   # noqa
from run import threshold as TS, floor_acquire as FA   # noqa
os.makedirs(outd, exist_ok=True)
T0 = time.time()
LEDGER = os.path.join(outd, "ledger.jsonl")
def led(**k):
    with open(LEDGER, "a") as f:
        f.write(json.dumps(dict(k, t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")
led(event="start", edv0_sha8=hashlib.sha256(open(os.path.join(edv0, "run/threshold.py"), "rb").read()).hexdigest()[:8])
cfg = [s for s in json.load(open(R2 + "/config.json"))["sets"] if s["name"] == "dk5"][0]
prev = json.load(open(R2 + "/dk5.json"))
w = os.path.join(outd, "work"); os.makedirs(w, exist_ok=True)
clone = os.path.join(w, "clone")
if not os.path.exists(clone):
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
assert len(gs) == len(prev["guards"]) == 13
never = [g for g in gs if TS.probe_id(g) not in prev["values"]]
assert len(never) == 3, len(never)
# gap labels by the recorded sites of the three R2 gaps (g01, g02, g03 = the order of config gaps = ko-5-3, ko-5-5, ko-5-2)
det = json.load(open(DET))
site_by_gap = {}
for k in det["knockouts"]:
    for g in k["gaps"]:
        site_by_gap.setdefault(g["gap_id"], g["sites"])
def gap_of(g):
    for lab in ("g01", "g02", "g03"):
        for s in site_by_gap.get(lab, []):
            p, rng = s.split()[0].rsplit(":", 1); a, b = map(int, rng.split("-"))
            if p == g["path"] and a <= g["line"] <= b:
                return lab
    return "g?"
FUNC_RE = re.compile(r"^func (?:\([^)]*\) )?(\w+)\(")
def funcs(text):
    ls = text.split("\n"); out = []
    for i, ln in enumerate(ls):
        m = FUNC_RE.match(ln)
        if not m:
            continue
        j = i
        while j < len(ls) and not ls[j].rstrip().endswith("{"):
            j += 1
        end = next((k for k in range(j + 1, len(ls)) if ls[k] == "}"), None)
        out.append({"name": m.group(1), "start": i + 1, "body": j + 2, "end": (end + 1) if end is not None else None, "oneline": ls[i].rstrip().endswith("}")})
    return out
for g in never:
    g["gap"] = gap_of(g)
    fs = [f for f in funcs(files[g["path"]]) if f["end"] and f["start"] <= g["line"] <= f["end"]]
    g["fn"] = fs[0] if fs else None
# ---- Q1 (static)
def classify(g):
    ls = files[g["path"]].split("\n"); lhs = g["lhs"].strip(); fn = g["fn"]
    body = ls[fn["start"]:g["line"] - 1] if fn else []
    idx = re.compile(r"^\w+\[\d+\]$")
    def assigned_from_index(name):
        return any(re.search(r"\b%s\b[^:=]*:?=.*\w+\[\d+\]" % re.escape(name), b) for b in body)
    def assigned(name):
        return any(re.search(r"\b%s\b[^:=]*:?=" % re.escape(name), b) for b in body)
    if re.match(r"^len\(", lhs):
        return 1
    if idx.match(lhs) or (re.match(r"^\w+$", lhs) and assigned_from_index(lhs)):
        return 2
    ids = re.findall(r"[A-Za-z_]\w*", re.sub(r"\"[^\"]*\"", "", lhs))
    if re.search(r"[-+*/%&|<>^(]", lhs) and ids and (any(assigned(i) for i in ids) or "len(" in lhs):
        return 3
    if re.match(r"^\w+(\.\w+)*$", lhs) and not assigned(lhs.split(".")[0]):
        return 4
    return 5
def path_number(g):
    if not g["fn"]:
        return None
    ls = files[g["path"]].split("\n"); n = 0; ind = len(g["indent"].replace("\t", "    "))
    for i in range(g["fn"]["start"], g["line"] - 1):
        m = TS.IF_RE.match(ls[i].split("//", 1)[0].rstrip())
        if m and i + 1 < len(ls) and TS.REJECT_RE.search(ls[i + 1]) and len(m.group(1).replace("\t", "    ")) <= ind:
            n += 1
    return n
for g in never:
    g["class"], g["path_no"] = classify(g), path_number(g)
# enclosing functions (shared), direct callers (same directory, by name, <= 8)
fkeys = {}
for g in never:
    key = (g["path"], g["fn"]["start"]) if g["fn"] else (g["path"], "none")
    fkeys.setdefault(key, []).append(g)
pkg_cache = {}
def pkg_funcs(path):
    d = os.path.dirname(path)
    if d not in pkg_cache:
        out = {}
        for fn_ in sorted(os.listdir(os.path.join(clone, d))):
            if fn_.endswith(".go") and not fn_.endswith("_test.go"):
                rel = os.path.join(d, fn_); out[rel] = (ad.file_text(rel) if rel in files else open(os.path.join(clone, rel)).read())
        pkg_cache[d] = out
    return pkg_cache[d]
probe_fns = {}   # (path, start) -> {"name", "kind": "encl"/"caller", "id"}
for (pth, st), lst in fkeys.items():
    if st == "none":
        continue
    fn = lst[0]["fn"]; probe_fns[(pth, st)] = {"name": fn["name"], "kind": "encl"}
    callers = []
    for rel, txt in pkg_funcs(pth).items():
        for f2 in funcs(txt):
            if f2["end"] and (rel, f2["start"]) != (pth, st) and re.search(r"\b%s\(" % re.escape(fn["name"]), "\n".join(txt.split("\n")[f2["body"] - 1:f2["end"] - 1])):
                callers.append((rel, f2))
    for g in lst:
        g["callers"] = [(rel, f2["start"]) for rel, f2 in callers[:8]]
    for rel, f2 in callers[:8]:
        probe_fns.setdefault((rel, f2["start"]), {"name": f2["name"], "kind": "caller"})
for i, k in enumerate(sorted(probe_fns)):
    probe_fns[k]["id"] = i
def build_texts(with_entry):
    """texts of every file with the R2 guard probes (and, if with_entry, the function-entry lines); callers may be in other files."""
    paths = sorted(set(files) | {p for p, _ in probe_fns})
    base = {p: (files[p] if p in files else pkg_funcs(p)[p]) for p in paths}
    new = dict(base); new.update(TS.probe_edits(files, gs))
    if not with_entry:
        return base, new
    out = {}
    for p in paths:
        orig_f = [f for f in funcs(base[p]) if (p, f["start"]) in probe_fns]
        if not orig_f:
            out[p] = new[p]; continue
        new_f = funcs(new[p]); all_orig = funcs(base[p])
        ls = new[p].split("\n"); ins = []
        for f in orig_f:
            k = [x["start"] for x in all_orig].index(f["start"])
            nf = new_f[k]
            assert nf["name"] == f["name"]
            if f["oneline"]:
                continue
            ins.append((nf["body"] - 1, "println(\"EVOFN%d\")" % probe_fns[(p, f["start"])]["id"]))
        for pos, stmt in sorted(ins, reverse=True):
            ls.insert(pos, "\t" + stmt)
        out[p] = "\n".join(ls)
    return base, out
def uni(p, a, b):
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + p, "b/" + p))
def build(with_entry):
    base, new = build_texts(with_entry)
    diff = "".join(uni(p, base[p], new[p]) for p in sorted(new) if new[p] != base[p])
    b = ad.build(diff); assert b.get("ok"), (b.get("error") or "")[-400:]
    return b
EVO_FN = re.compile(r"EVOFN(\d+)")
def replay_items(artifact, items, status):
    """{id: stderr} replaying each (id, bytes) alone; status filled like TS.replay_stderr (hit = a guard probe line printed)."""
    out = {}
    with open(OB.content_for(artifact), "rb") as f:
        pack = f.read()
    with tempfile.TemporaryDirectory(prefix="evo_gc_") as tmp:
        with open(os.path.join(tmp, "content.json"), "wb") as f:
            f.write(pack)
        for iid, data in items:
            c = FR.to_session_case(iid, data)
            if c is None:
                continue
            cp = os.path.join(tmp, "cases.json")
            with open(cp, "w") as f:
                json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": [c]}, f)
            try:
                p = subprocess.run([artifact, "replay", "--cases", cp, "--out", os.path.join(tmp, "r.json")], capture_output=True, text=True, timeout=60, check=False)
                out[iid] = p.stderr
                status[iid] = "hit" if TS.parse_hits(p.stderr) else ("CRASH" if p.returncode != 0 else "no-hit")
            except subprocess.TimeoutExpired:
                out[iid] = ""; status[iid] = "TIMEOUT"
    return out
def replay_all(artifact, items):
    chunks = [items[i::3] for i in range(3)]; sts = [dict() for _ in chunks]
    with cf.ThreadPoolExecutor(3) as ex:
        parts = list(ex.map(lambda ci: replay_items(artifact, chunks[ci], sts[ci]), range(3)))
    errs, st = {}, {}
    for p in parts: errs.update(p)
    for x in sts: st.update(x)
    return errs, st
ids = sorted(ad.by_id); items = [(i, ad._input_bytes(i)) for i in ids]
# ---- baseline (guard-only probe) and neutrality (with entry lines)
b0 = build(False); led(event="build_guard_only", artifact=b0.get("artifact_sha256"))
e0, s0 = replay_all(b0["artifact"], items); led(event="replay_guard_only", n=len(items))
b1 = build(True); led(event="build_with_entry", artifact=b1.get("artifact_sha256"))
e1, s1 = replay_all(b1["artifact"], items); led(event="replay_with_entry", n=len(items))
c0 = TS.status_counts(s0)
n_diff_status = sum(1 for i in ids if s0.get(i) != s1.get(i))
vals = lambda e: {i: {k: sorted(v) for k, v in TS.parse_hits(e.get(i) or "").items()} for i in ids}
v0, v1 = vals(e0), vals(e1)
n_diff_vals = sum(1 for i in ids if v0[i] != v1[i])
neutral = {"inputs": len(ids), "differing_status": n_diff_status, "differing_guard_values": n_diff_vals, "guard_only_counts": c0,
           "with_entry_counts": TS.status_counts(s1), "void": bool(n_diff_status or n_diff_vals)}
res = {"label": "R, dev, DK5 D0; gap labels only; counts only", "neutrality": neutral, "tree_sha8": tree[:8],
       "probe_tree_note": "probe builds are the D0 tree plus guard-probe lines (R2) and, for the second build, function-entry lines"}
if neutral["void"]:
    json.dump(res, open(os.path.join(outd, "summary.json"), "w"), indent=1, sort_keys=True); led(event="VOID"); print("VOID", neutral); sys.exit(3)
# ---- Q2
reach = lambda e: {i: set(int(x) for x in EVO_FN.findall(e.get(i) or "")) for i in ids}
r1 = reach(e1)
unres = sum(1 for i in ids if s1.get(i) in ("TIMEOUT", "CRASH"))
def n_reach(fid):
    return sum(1 for i in ids if fid in r1[i])
guards_out = []; seeds_by_fn = {}
for g in never:
    fk = (g["path"], g["fn"]["start"]) if g["fn"] else None
    fid = probe_fns[fk]["id"] if fk else None
    callers = [probe_fns[c]["id"] for c in g.get("callers", [])] if fk else []
    g["fid"] = fid
    g["q2"] = {"function_probed": fid is not None, "inputs_reaching_function": n_reach(fid) if fid is not None else None,
               "direct_callers": len(callers), "direct_callers_reached": sum(1 for c in callers if n_reach(c) > 0),
               "unresolved_inputs": unres}
    if fid is not None:
        seeds_by_fn[fid] = [i for i in ids if fid in r1[i]][:8]

# ---- arms (PDM_PLAN.md): one run per arm per function; control gate first
fn_pids = {}
for g in never:
    if g["fid"] is None:
        continue
    fn_pids.setdefault(g["fid"], {"guards": [], "pids": set(), "src": None, "never": []})
for g in gs:
    for fid, e in fn_pids.items():
        k = [kk for kk, v in probe_fns.items() if v["id"] == fid][0]
        f = [x for x in funcs(files[k[0]]) if x["start"] == k[1]][0]
        if g["path"] == k[0] and f["start"] <= g["line"] <= f["end"]:
            e["pids"].add(TS.probe_id(g))
            e["src"] = "\n".join(files[k[0]].split("\n")[f["start"] - 1:f["end"]])
for g in never:
    if g["fid"] is not None:
        fn_pids[g["fid"]]["never"].append(TS.probe_id(g))
def make_replay(artifact):
    def rp(items):
        chunks = [items[i::3] for i in range(3)]; sts = [dict() for _ in chunks]
        with cf.ThreadPoolExecutor(3) as ex:
            parts = list(ex.map(lambda ci: replay_items(artifact, chunks[ci], sts[ci]), range(3)))
        out = {}
        for p in parts: out.update(p)
        rp.status.update({k: v for x in sts for k, v in x.items()})
        return out
    rp.status = {}
    return rp
arms_out = {}
for arm in PD.ARMS:
    t_arm = time.time(); per_fn = {}
    for fid in sorted(fn_pids):
        seeds = [(i, ad._input_bytes(i)) for i in seeds_by_fn.get(fid, [])]
        cuts = PD.cut_to_values(fn_pids[fid]["src"]) if arm == "PDM-FULL" else []
        rp = make_replay(b1["artifact"])
        r = PD.search(arm, seeds, rp, sorted(fn_pids[fid]["pids"]), sorted(fn_pids[fid]["never"]), cuts)
        st = TS.status_counts(rp.status)
        per_fn[fid] = {"seeds": len(seeds), "n_cut_constants": len(cuts), "replays": r["replays"], "rounds": [{"mutants": x["mutants"], "best_depth": x["best_depth"], "mutants_reaching_guards": sorted(x["reach"].values())} for x in r["rounds"]], "reach": r["reach"],
                       "timeout": st["TIMEOUT"], "crash": st["CRASH"], "lower_bound": (st["TIMEOUT"] + st["CRASH"]) > 0}
        led(event="arm_function", arm=arm, replays=r["replays"])
    arms_out[arm] = per_fn
    led(event="arm_done", arm=arm, seconds=round(time.time() - t_arm, 1))
    if arm == "CONTROL":
        total = sum(v["replays"] for v in per_fn.values())
        n_never_reached = sum(sum(1 for p, c in v["reach"].items() if c) for v in per_fn.values())
        res["control_gate"] = {"mutants_distinct_total": total, "guards_reached": n_never_reached, "expected": "294 distinct mutants (233 + 61), 0 guards reached", "pass": (n_never_reached == 0 and total == 294)}
        if not res["control_gate"]["pass"]:
            res["arms"] = arms_out
            json.dump(res, open(os.path.join(outd, "summary.json"), "w"), indent=1, sort_keys=True); led(event="CONTROL_GATE_FAILED"); print("CONTROL GATE FAILED", res["control_gate"]); sys.exit(4)
# name-blind summary: function labels F1, F2 by order; guards listed by gap label and index
fl = {fid: "F%d" % (k + 1) for k, fid in enumerate(sorted(fn_pids))}
summ = {}
for arm, per_fn in arms_out.items():
    summ[arm] = {fl[fid]: {k: v for k, v in d.items() if k != "reach"} | {"guards_reached": sum(1 for c in d["reach"].values() if c), "n_guards": len(d["reach"]),
                 "mutants_reaching_guards": sorted(d["reach"].values())} for fid, d in per_fn.items()}
res["arms"] = summ
res["label"] = "R-assisted, dev (feedback and cut_to constants R; operators D); n = 3 guards in 2 functions; counts only"
res["note"] = "a mutant that prints a guard line says nothing about gate admission or correctness under criterion v2; no claim about reachability in the detector"
json.dump(res, open(os.path.join(outd, "summary.json"), "w"), indent=1, sort_keys=True)
led(event="end", seconds=round(time.time() - T0, 1))
print(json.dumps(res, sort_keys=True)[:3500])
