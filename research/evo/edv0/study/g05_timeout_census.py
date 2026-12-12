#!/usr/bin/env python3
"""g05 timeout census S2/S2b/S2c/S3/S4 (rule: G05_TIMEOUT_CENSUS_RULE.md sha 2aa35ca9). Report-only, dev. usage: census.py EDV0 WORKDIR OUTDIR
WORKDIR must hold the regenerated clone and diffs from regen.py. Counts only in summary.json; per-input data stays in OUTDIR/raw (not shared)."""
import concurrent.futures as cf, json, os, subprocess, sys, tempfile, time
edv0, w, outd = sys.argv[1:4]
R2 = "/mnt/project-files/edv0/triage_plan/step10/r2"
sys.path.insert(0, edv0); os.chdir(edv0)
from adapter.protocol import adapter as A, frames as FR, observe as OB   # noqa
os.makedirs(os.path.join(outd, "raw"), exist_ok=True)
LEDGER = os.path.join(outd, "ledger.jsonl")
def led(**k):
    with open(LEDGER, "a") as f:
        f.write(json.dumps(dict(k, t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), load=os.getloadavg()[0])) + "\n")
cfg = [s for s in json.load(open(R2 + "/config.json"))["sets"] if s["name"] == "dk5"][0]
ad = A.ProtocolAdapter(os.path.join(w, "clone"), os.path.join(w, "adapter"), [cfg["traffic"]], m1_arm="R-label")
assert ad.tree_id().startswith(cfg["tree"])
ids = [m["input_id"] for m in ad.meta]   # the loop's dev replay order (dev_verify iterates self.meta)
cases = []
for i in ids:
    c = FR.to_session_case(i, ad._input_bytes(i))
    cases.append(c)
usable = [(i, c) for i, c in zip(ids, cases) if c is not None]
CAP, PASSES = 5, 3
def one(artifact, pack_path, case, cap):
    with tempfile.TemporaryDirectory(prefix="g05c_") as tmp:
        with open(os.path.join(tmp, "content.json"), "wb") as f:
            f.write(open(pack_path, "rb").read())
        cp = os.path.join(tmp, "cases.json")
        json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": [case]}, open(cp, "w"))
        t = time.monotonic()
        try:
            p = subprocess.run([artifact, "replay", "--cases", cp, "--out", os.path.join(tmp, "r.json")], capture_output=True, timeout=cap, check=False, stdin=subprocess.DEVNULL)
            return (time.monotonic() - t, "CRASH" if p.returncode != 0 else "ok")
        except subprocess.TimeoutExpired:
            return (time.monotonic() - t, "CAP")
def sweep(artifact, items, cap):
    pack = OB.content_for(artifact)
    with cf.ThreadPoolExecutor(3) as ex:
        return list(ex.map(lambda ic: one(artifact, pack, ic[1], cap), items))
def chunk_call(artifact, chunk_cases, cap):
    pack = OB.content_for(artifact)
    with tempfile.TemporaryDirectory(prefix="g05k_") as tmp:
        open(os.path.join(tmp, "content.json"), "wb").write(open(pack, "rb").read())
        cp = os.path.join(tmp, "cases.json")
        json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": chunk_cases}, open(cp, "w"))
        t = time.monotonic()
        try:
            subprocess.run([artifact, "replay", "--cases", cp, "--out", os.path.join(tmp, "r.json")], capture_output=True, timeout=cap, check=False, stdin=subprocess.DEVNULL)
            return (time.monotonic() - t, False)
        except subprocess.TimeoutExpired:
            return (time.monotonic() - t, True)
def measure(name, artifact):
    passes = []
    for k in range(PASSES):
        passes.append(sweep(artifact, usable, CAP)); led(event="pass", name=name, k=k)
    n = len(usable)
    over = [[p[j][1] == "CAP" for j in range(n)] for p in passes]
    hang_all = [j for j in range(n) if all(o[j] for o in over)]
    some = [j for j in range(n) if any(o[j] for o in over) and j not in hang_all]
    others_max = max([max(p[j][0] for p in passes) for j in range(n) if j not in hang_all] or [0])
    total = sum(sum(x[0] for x in p) for p in passes) / PASSES
    crash = sum(1 for p in passes for x in p if x[1] == "CRASH") / PASSES
    json.dump({"hang_all": hang_all, "some": some, "walls_pass0": [x[0] for x in passes[0]]}, open(os.path.join(outd, "raw", name + ".json"), "w"))
    return {"hang_all_idx": hang_all, "n_hang_all": len(hang_all), "n_some": len(some), "others_max_s": round(others_max, 2), "total_wall_s": round(total, 1),
            "crash_per_pass": crash, "walls0": [x[0] for x in passes[0]]}
def cleanup():
    subprocess.run("rm -rf %s/cand/* %s/cand_extra" % (ad.workdir, ad.workdir), shell=True)
res = {"inputs": len(usable), "chunk": OB.CHUNK, "cap_s": CAP, "passes": PASSES, "candidates": {}}
bp = os.path.join(outd, "raw", "baseline_result.json")
if os.path.exists(bp):
    base = json.load(open(bp))
else:
    base = measure("baseline", ad.current_build()); json.dump(base, open(bp, "w"))
res["baseline"] = {k: v for k, v in base.items() if k not in ("walls0", "hang_all_idx")}
led(event="baseline", **res["baseline"])
if base["n_hang_all"] or base["n_some"]:
    res["C2"] = "FAIL: baseline has inputs over the 5 s cap"; json.dump(res, open(os.path.join(outd, "summary.json"), "w"), indent=1); sys.exit(3)
res["C2"] = "pass: 0 inputs over the 5 s cap on the unmodified D0 build"
tids = sorted(f[:-5] for f in os.listdir(os.path.join(w, "diffs")))
cls_counts = {}
for k, tid in enumerate(tids):
    cpath = os.path.join(outd, "raw", "cand_%02d_result.json" % (k + 1))
    if os.path.exists(cpath):
        cand = json.load(open(cpath)); res["candidates"]["c%02d" % (k + 1)] = cand; cls_counts[cand["class"]] = cls_counts.get(cand["class"], 0) + 1; continue
    diff = open(os.path.join(w, "diffs", tid + ".diff")).read()
    b = ad.build(diff)
    if not b.get("ok"):
        res["candidates"]["c%02d" % (k + 1)] = {"class": "NOT BUILT"}; led(event="notbuilt", k=k); continue
    mp = os.path.join(outd, "raw", "m_%02d.json" % (k + 1))
    if os.path.exists(mp):
        m = json.load(open(mp))
    else:
        m = measure("c%02d" % (k + 1), b["artifact"]); json.dump(m, open(mp, "w"))
    cand = {kk: v for kk, v in m.items() if kk not in ("walls0", "hang_all_idx")}
    # S3, first match wins
    if 1 <= m["n_hang_all"] <= 3 and m["n_some"] == 0 and m["others_max_s"] < 1:
        c = "HANG-ONE"
    elif m["n_hang_all"] >= 4:
        c = "HANG-MANY"
    elif m["n_hang_all"] == 0 and m["n_some"] == 0 and m["total_wall_s"] >= 10 * base["total_wall_s"]:
        c = "SLOW-ALL"
    elif m["n_some"] > 0:
        c = "INTERMITTENT"
    elif m["n_hang_all"] == 0:
        c = "NOT-REPRODUCED"
    else:
        c = "OTHER"
    cand["class"] = c
    # S2b: the always-hanging inputs once at 60 s
    if m["n_hang_all"]:
        pack = OB.content_for(b["artifact"])
        bp2 = os.path.join(outd, "raw", "s2b_%02d.json" % (k + 1))
        if os.path.exists(bp2):
            r60 = json.load(open(bp2))
        else:
            with cf.ThreadPoolExecutor(3) as ex:
                r60 = list(ex.map(lambda j: one(b["artifact"], pack, usable[j][1], 60), m["hang_all_idx"][:8]))
            json.dump(r60, open(bp2, "w"))
        cand["s2b_checked"] = len(r60); cand["s2b_over_60s"] = sum(1 for x in r60 if x[1] == "CAP")
        # S4 flag time: walls of the inputs before the first hanging input (pass 0), plus the 5 s cap
        j0 = m["hang_all_idx"][0]
        cand["s4_flag_time_s"] = round(sum(m["walls0"][:j0]) + CAP)
        # S2c: the first chunk (loop order, CHUNK cases) holding a hanging input, once at the loop's 300 s
        ck = (j0 // OB.CHUNK) * OB.CHUNK
        chunk = [c_ for _, c_ in usable[ck:ck + OB.CHUNK]]
        cand["_chunk_job"] = (ck, b["artifact"])
        kp = os.path.join(outd, "raw", "s2c_%02d.json" % (k + 1))
        if os.path.exists(kp):
            walls, hung = json.load(open(kp))
        else:
            walls, hung = chunk_call(b["artifact"], chunk, 300); json.dump([walls, hung], open(kp, "w"))
        cand["s2c_chunk_timed_out_at_300s"] = hung; cand["s2c_wall_s"] = round(walls)
        cand.pop("_chunk_job")
    cls_counts[c] = cls_counts.get(c, 0) + 1
    res["candidates"]["c%02d" % (k + 1)] = cand
    json.dump(cand, open(cpath, "w"))
    led(event="candidate", k=k, cls=c)
    cleanup()
res["class_counts"] = cls_counts
res["s2b_total_over_60s"] = sum(v.get("s2b_over_60s", 0) for v in res["candidates"].values())
res["s2c_timed_out"] = sum(1 for v in res["candidates"].values() if v.get("s2c_chunk_timed_out_at_300s"))
res["s4_flag_time_sum_s"] = sum(v.get("s4_flag_time_s", 0) for v in res["candidates"].values())
res["s4_recorded_time_sum_s"] = 300 * len(tids)
res["s4_flag_earlier"] = sum(1 for v in res["candidates"].values() if "s4_flag_time_s" in v and v["s4_flag_time_s"] < 300)
json.dump(res, open(os.path.join(outd, "summary.json"), "w"), indent=1, sort_keys=True)
led(event="end")
print(json.dumps(res, sort_keys=True)[:4000])
