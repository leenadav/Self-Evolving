#!/usr/bin/env python3
"""HANG-1 run driver (rules HANG_RULES.md). Report-only, dev. INTERNAL-ONLY outputs (input ids, dumps) stay in OUT.
usage: hang_run.py EDV0 TOOLS WORK OUT K
  K = 0: regenerate the 13 g05 candidates (the g05 census regen.py) and check 13 of 13 rebuilt
  K = 1..13: one candidate cell (build, 5 s pass, probes on 3 hanging inputs, classes, pre-screen columns)"""
import concurrent.futures as cf
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

edv0, tools, w, outd, K = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
LEDGER_IN = "/mnt/project-files/edv0/build_sprint1/prB/ab_off_run.jsonl"
REGEN = "/mnt/project-files/edv0/triage_plan/step10/g05_timeout_census/regen.py"
R2 = "/mnt/project-files/edv0/triage_plan/step10/r2"
G = "G6e9b0d4c78768505"
CAP, TERM_CAP, BUILD_CAP, MIN_GB = 5, 50, 600, 40
SAMPLES = (6, 12, 24)
os.makedirs(os.path.join(outd, "dumps"), exist_ok=True)


def free_gb():
    st = os.statvfs("/")
    return st.f_bavail * st.f_frsize // (1 << 30)


def led(**k):
    with open(os.path.join(outd, "ledger.jsonl"), "a") as f:
        f.write(json.dumps(dict(k, t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), load=round(os.getloadavg()[0], 2))) + "\n")


if K == 0:
    p = subprocess.run([sys.executable, "-B", REGEN, edv0, LEDGER_IN, w, os.path.join(outd, "regen.json")], capture_output=True, text=True)
    led(event="regen", rc=p.returncode, out=p.stdout[-400:], err=p.stderr[-400:])
    r = json.load(open(os.path.join(outd, "regen.json")))
    assert r["timeouts_recorded"] == 13 and r["timeouts_rebuilt"] == 13, r
    sys.exit(0)

gb = free_gb()
cell = "c%02d" % K
cpath = os.path.join(outd, cell + ".json")
if gb < MIN_GB:
    json.dump({"cell": cell, "refused": "free GB %d < %d" % (gb, MIN_GB), "free_gb_start": gb}, open(cpath, "w"))
    led(event="refused", cell=cell, free_gb=gb)
    sys.exit(4)
led(event="cell_start", cell=cell, free_gb=gb)

sys.path.insert(0, tools)
import hang_census as H   # noqa: E402
sys.path.insert(0, edv0)
os.chdir(edv0)
from adapter.protocol import adapter as A, frames as FR, observe as OB   # noqa: E402

cfg = [s for s in json.load(open(R2 + "/config.json"))["sets"] if s["name"] == "dk5"][0]
ad = A.ProtocolAdapter(os.path.join(w, "clone"), os.path.join(w, "adapter"), [cfg["traffic"]], m1_arm="R-label")
assert ad.tree_id().startswith(cfg["tree"])
tids = sorted(f[:-5] for f in os.listdir(os.path.join(w, "diffs")))
assert len(tids) == 13
tid = tids[K - 1]
diff = open(os.path.join(w, "diffs", tid + ".diff")).read()
ops = {}
for line in open(LEDGER_IN):
    pl = json.loads(line).get("payload") or {}
    if pl.get("stage") == "order" and pl.get("gap") == G:
        ops = {e[0]: e[1] for e in pl["order"]}
operator = ops.get(tid)

# the edit: path, D0 line, old and new line (one-line replace)
path = re.search(r"^\+\+\+ b/(\S+)", diff, re.M).group(1)
hunk = re.search(r"^@@ -(\d+)", diff, re.M)
n_old, old_line, new_line = int(hunk.group(1)), None, None
for dl in diff.split("\n@@", 1)[1].splitlines()[1:]:
    if dl.startswith("-") and old_line is None:
        old_line = dl[1:]
        break
    if dl.startswith(" ") or dl == "":
        n_old += 1
for dl in diff.splitlines():
    if dl.startswith("+") and not dl.startswith("+++"):
        new_line = dl[1:]
        break
src = open(os.path.join(w, "clone", path)).read()
assert src.splitlines()[n_old - 1] == old_line, "edit line mismatch"
fr = H.enclosing_func(src, n_old)
pre = H.prescreen(src, n_old, old_line, new_line)
edited_file = path[3:] if path.startswith("go/") else path

t0 = time.monotonic()
b = ad.build(diff)
build_s = round(time.monotonic() - t0, 1)
build_ok = bool(b.get("ok")) and build_s <= BUILD_CAP
row = {"cell": cell, "id8": hashlib.sha256(tid.encode()).hexdigest()[:8], "operator": operator, "offset": pre["offset"],
       "L1": pre["L1"], "L2": pre["L2"], "L3": pre["L3"], "build_ok": build_ok, "build_s": build_s, "free_gb_start": gb}
internal = {"cell": cell, "tid": tid, "path": path, "line": n_old, "func": fr}
if not build_ok:
    row.update({"class": "H4", "votes": {}, "evidence": "build failed or over %d s" % BUILD_CAP})
    json.dump(row, open(cpath, "w"), indent=1)
    led(event="cell_end", cell=cell, cls="H4")
    sys.exit(0)

art, base_art = b["artifact"], ad.current_build()
ids = [m["input_id"] for m in ad.meta]
usable = [(i, c) for i, c in ((i, FR.to_session_case(i, ad._input_bytes(i))) for i in ids) if c is not None]


def case_dir(artifact, case):
    tmp = tempfile.mkdtemp(prefix="hang1_")
    shutil.copyfile(OB.content_for(artifact), os.path.join(tmp, "content.json"))
    cp = os.path.join(tmp, "cases.json")
    json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": [case]}, open(cp, "w"))
    return tmp, cp


def run_capped(artifact, case, cap):
    tmp, cp = case_dir(artifact, case)
    t = time.monotonic()
    try:
        p = subprocess.run([artifact, "replay", "--cases", cp, "--out", os.path.join(tmp, "r.json")], capture_output=True, timeout=cap,
                           stdin=subprocess.DEVNULL)
        return round(time.monotonic() - t, 2), ("ok" if p.returncode == 0 else "CRASH")
    except subprocess.TimeoutExpired:
        return round(time.monotonic() - t, 2), "CAP"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def cpu_s(pid):
    with open("/proc/%d/stat" % pid) as f:
        parts = f.read().rsplit(")", 1)[1].split()
    return (int(parts[11]) + int(parts[12])) / os.sysconf("SC_CLK_TCK")


def p_stack(artifact, case, tag):
    tmp, cp = case_dir(artifact, case)
    errp = os.path.join(outd, "dumps", "%s_%s.txt" % (cell, tag))
    env = dict(os.environ, GOTRACEBACK="all")
    with open(errp, "wb") as ef:
        p = subprocess.Popen([artifact, "replay", "--cases", cp, "--out", os.path.join(tmp, "r.json")], stdout=subprocess.DEVNULL,
                             stderr=ef, stdin=subprocess.DEVNULL, env=env)
        t0, cpu, exited = time.monotonic(), {}, None
        for s in SAMPLES:
            while time.monotonic() - t0 < s and p.poll() is None:
                time.sleep(0.05)
            if p.poll() is not None:
                exited = round(time.monotonic() - t0, 2)
                break
            cpu[s] = cpu_s(p.pid)
        if exited is None:
            p.send_signal(signal.SIGQUIT)
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
    shutil.rmtree(tmp, ignore_errors=True)
    share = round((cpu[24] - cpu[6]) / 18.0, 3) if exited is None else None
    dump = H.parse_dump(open(errp, errors="replace").read(), edited_file, fr[0], fr[1]) if exited is None else []
    return share, dump, exited


# S: one 5 s pass over the dev inputs
with cf.ThreadPoolExecutor(3) as ex:
    s_pass = list(ex.map(lambda ic: run_capped(art, ic[1], CAP), usable))
hang = [j for j, r in enumerate(s_pass) if r[1] == "CAP"]
row["n_hanging_5s"] = len(hang)
row["n_inputs"] = len(usable)
internal["hanging_idx"] = hang
led(event="s_pass", cell=cell, n_hang=len(hang))
picks = H.pick_inputs(hang)
classes, evid = [], []
for k, j in enumerate(picks):
    iid, case = usable[j]
    ctl = run_capped(base_art, case, CAP)
    if ctl[1] != "ok":
        evid.append({"pick": k, "control": "dropped (D0 %s)" % ctl[1]})
        continue
    term = run_capped(art, case, TERM_CAP)
    terminated = term[1] != "CAP"
    la0 = os.getloadavg()[0]
    share, dump, exited = p_stack(art, case, "p%d" % k)
    la1 = os.getloadavg()[0]
    affected = max(la0, la1) > H.LOAD_MAX
    rerun = None
    if affected:   # CF condition 5: rerun once after the load is down
        led(event="p_stack_rerun", cell=cell, pick=k, reason="load %.2f/%.2f > %.1f" % (la0, la1, H.LOAD_MAX))
        tw = time.monotonic()
        while os.getloadavg()[0] > H.LOAD_MAX and time.monotonic() - tw < 600:
            time.sleep(10)
        la0 = os.getloadavg()[0]
        share, dump, exited = p_stack(art, case, "p%dr" % k)
        la1 = os.getloadavg()[0]
        affected = max(la0, la1) > H.LOAD_MAX
        rerun = True
    led(event="p_stack", cell=cell, pick=k, load_start=round(la0, 2), load_end=round(la1, 2), load_affected=affected)
    c = H.classify_input(True, terminated, share, dump, load_affected=affected)
    classes.append(c)
    det = [g for g in dump if g["in_detector"]]
    where = []
    for g in det:
        fr0 = next(((p, n) for p, n in g["frames"] if "/go/internal/" in p), None)
        if fr0:
            off = (fr0[1] - fr[0]) if g["in_edited"] else None
            where.append({"state": g["state"], "file": os.path.basename(fr0[0]), "edited_fn": g["in_edited"], "offset": off})
    evid.append({"pick": k, "control_s": ctl[0], "term": "terminated %ss" % term[0] if terminated else "no exit in %d s" % TERM_CAP,
                 "cpu_share_6_24s": share, "load_start_end": [round(la0, 2), round(la1, 2)],
                 "load_affected": affected, "rerun_after_load": rerun, "exited_before_24s": exited, "n_goroutines": len(dump), "detector": where, "class": c})
    internal.setdefault("picks", []).append({"input_id": iid, "idx": j})
cls, votes = H.classify_candidate(True, classes)
row.update({"class": cls, "votes": votes, "n_valid_inputs": len(classes), "picks": len(picks), "evidence": evid})
json.dump(row, open(cpath, "w"), indent=1)
json.dump(internal, open(os.path.join(outd, cell + "_INTERNAL.json"), "w"), indent=1)
subprocess.run("rm -rf %s/cand/* %s/cand_extra" % (ad.workdir, ad.workdir), shell=True)
led(event="cell_end", cell=cell, cls=cls, free_gb=free_gb())
