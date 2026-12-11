"""Pre-flight / run / builder refusal tests (CF condition list). Uses a temp state dir; never touches the real ledger.
usage: python3 -B refusal_tests.py EDV0_DIR SCRATCH"""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as Hn

edv0, scratch = sys.argv[1], sys.argv[2]
tmp = tempfile.mkdtemp()
real_state = Hn.STATE
Hn.STATE = os.path.join(tmp, "state")
os.makedirs(Hn.STATE)
head, tree, dirty = Hn.tree_of(edv0)
shutil.copy(os.path.join(real_state, "b6_%s.json" % tree), Hn.STATE)   # the cached passing b6 of this tree
spec = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "specs", "dk4.json")))
A = type("A", (), {})
res = {}


def pf(sp, **mon):
    p = os.path.join(tmp, "spec.json")
    json.dump(sp, open(p, "w"))
    a = A(); a.edv0, a.set, a.scratch, a.reason = edv0, p, scratch, None
    saved = {}
    for k, v in mon.items():
        saved[k] = getattr(Hn, k); setattr(Hn, k, v)
    try:
        return Hn.preflight(a, run_b6=False)
    finally:
        for k, v in saved.items():
            setattr(Hn, k, v)

res["baseline_ok"] = pf(dict(spec))["ok"]
res["refuse_forbidden_traffic"] = not pf(dict(spec, traffic="/mnt/project-files/e2e1_hidden_0000000000/x.jsonl"))["ok"]
bad = os.path.join(tmp, "bad.patch")
open(bad, "w").write("--- a/go/nonexistent.go\n+++ b/go/nonexistent.go\n@@ -1 +1 @@\n-x\n+y\n")
res["refuse_bad_patch"] = not pf(dict(spec, patches=[bad]))["ok"]
res["refuse_dirty_tree"] = not pf(dict(spec), tree_of=lambda e: (head, tree, True))["ok"]
json.dump({"equal_b6d": False, "norm_sha256": "0" * 64, "rc": 0}, open(os.path.join(Hn.STATE, "b6_FAKE.json"), "w"))
res["refuse_b6_mismatch"] = not pf(dict(spec), tree_of=lambda e: (head, "FAKE", False))["ok"]
# run refuses without a passing preflight (new name, no preflight file)
a = A(); a.edv0, a.scratch, a.reason = edv0, scratch, None
p = os.path.join(tmp, "spec2.json"); json.dump(dict(spec, name="nopf"), open(p, "w")); a.set = p
try:
    Hn.run(a); res["refuse_run_without_preflight"] = False
except SystemExit:
    res["refuse_run_without_preflight"] = True
# run refuses a second run on the same set and tree without a reason
p = os.path.join(tmp, "spec3.json"); json.dump(dict(spec, name="twice"), open(p, "w")); a.set = p
json.dump({"ok": True}, open(os.path.join(Hn.STATE, "preflight_twice_%s.json" % tree[:12]), "w"))
open(os.path.join(Hn.STATE, "runs.jsonl"), "w").write(json.dumps({"set": "twice", "edv0_tree": tree}) + "\n")
try:
    Hn.run(a); res["refuse_second_run_without_reason"] = False
except SystemExit:
    res["refuse_second_run_without_reason"] = True
# builder refuses an edited old block
Hn.POOLED = os.path.join(tmp, "pooled.json")
pool = Hn.load_pooled(); pool["blocks"][0]["rows"][0]["main"] = "EDITED"; json.dump(pool, open(Hn.POOLED, "w"))
r = os.path.join(tmp, "rows.json"); json.dump({"set": "x", "edv0_tree": "0" * 40, "head": "h", "notes": {}, "s3_note": "", "rows": []}, open(r, "w"))
a.rows = r
try:
    Hn.append(a); res["refuse_edited_old_row"] = False
except SystemExit:
    res["refuse_edited_old_row"] = True

# CF requirement D: a forbidden open made by a SUBPROCESS is invisible to the Python audit hook but caught by the strace layer
import subprocess as _sp
fk = os.path.join(tmp, "task_source_sealed_7c3e_probe")   # a temp file whose name matches a forbidden fragment (not the real folder)
open(fk, "w").write("x")
hook_log, st_out = os.path.join(tmp, "hook.jsonl"), os.path.join(tmp, "st.json")
script = os.path.join(tmp, "child.py"); open(script, "w").write("import subprocess,sys\nsubprocess.run(['cat', sys.argv[1]], stdout=subprocess.DEVNULL)\n")
flt = "%s -B %s %s %s" % (sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "strace_filter.py"), st_out, "/nonexistent/holdout.jsonl")
_sp.run(["strace", "-f", "-qq", "-e", "trace=open,openat,execve", "-o", "|" + flt, sys.executable, "-B",
         os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit_wrap.py"), hook_log, script, fk], check=True)
import time as _t
for _ in range(50):
    if os.path.exists(st_out):
        break
    _t.sleep(0.1)
hook_hits = [json.loads(x)["path"] for x in open(hook_log)] if os.path.exists(hook_log) else []
hook_sees = any(Hn.bad_path(h) for h in hook_hits if h.startswith("/"))
st = json.load(open(st_out))["counts"]
res["hook_misses_subprocess_open"] = not hook_sees
res["strace_catches_subprocess_open"] = st["forbidden"] >= 1
# refuse a run with too little free scratch space (DK5 run 1 VOID on ENOSPC)
p = os.path.join(tmp, "spec4.json"); json.dump(dict(spec, name="lowdisk"), open(p, "w")); a.set = p
json.dump({"ok": True}, open(os.path.join(Hn.STATE, "preflight_lowdisk_%s.json" % tree[:12]), "w"))
saved = Hn.MIN_FREE_GB
Hn.MIN_FREE_GB = 10 ** 6
try:
    Hn.run(a); res["refuse_low_disk"] = False
except SystemExit as e:
    res["refuse_low_disk"] = "GB free" in str(e)
finally:
    Hn.MIN_FREE_GB = saved
# a patch set's knockouts reach the loop (bug until 7 Dec: the loop of every patch set ran on the builtin set1 knockouts)
ko, _ = Hn.ko_args(spec, edv0)
cmd = Hn.loop_cmd(a, spec, os.path.join(tmp, "w"), "supplied", ko)
res["loop_gets_patches"] = [cmd[i + 1] for i, x in enumerate(cmd) if x == "--knockout-patch"] == list(spec["patches"])
# the run is VOID when the loop's D0 tree differs from the classifier's D0 tree
tw = os.path.join(tmp, "tw"); os.makedirs(tw + "_dev")
json.dump({"d0_tree": "a" * 64}, open(tw + ".detail.json", "w"))
open(os.path.join(tw + "_dev", "run.jsonl"), "w").write(json.dumps({"payload": {"stage": "run_start", "tree": "b" * 64}}) + "\n")
mm = Hn.loop_tree_mismatch(tw)
open(os.path.join(tw + "_dev", "run.jsonl"), "w").write(json.dumps({"payload": {"stage": "run_start", "tree": "a" * 64}}) + "\n")
res["void_on_loop_tree_mismatch"] = bool(mm) and Hn.loop_tree_mismatch(tw) is None and "VOID" in Hn.custody({"tree_void": ["supplied: " + mm], "runs": {}, "mask_sha": None})
# CF condition 7: a non-vacuous closed column for a PATCH set. A planted ledger where an admitted gap holds knockout k2's
# changed inputs must give "closed" for k2 only; with the loop on another D0 tree, nothing closes and it reads "not measured".
sys.path.insert(0, edv0)
from run import edv0 as _E
def plant(loop_tree):
    sc = tempfile.mkdtemp(dir=tmp)
    ps = dict(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "specs", "dk3.json"))), name="plant")
    sp_p = os.path.join(sc, "plant.json"); json.dump(ps, open(sp_p, "w"))
    g = {"gap_id": "g1", "input_cluster": {"input_ids": ["c3", "x9"]}, "claimed_missing_capability": {"behaviour_now": "b"}}
    for arm in ("supplied", "withheld"):
        w = os.path.join(sc, "h_plant_%s_%s" % (tree[:8], arm))
        json.dump({"d0_tree": "a" * 64, "knockouts": [{"changed_ids": ["c1", "c2"], "best": {"stage": "S3"}, "gaps": []},
                                                       {"changed_ids": ["c3"], "best": {"stage": "S3"}, "gaps": []}]}, open(w + ".detail.json", "w"))
        os.makedirs(os.path.join(w + "_dev", "adapter", "m1", "run_p"))
        json.dump({"gaps": [g]}, open(os.path.join(w + "_dev", "adapter", "m1", "run_p", "report.json"), "w"))
        with open(os.path.join(w + "_dev", "run.jsonl"), "w") as f:
            f.write(json.dumps({"payload": {"stage": "run_start", "tree": loop_tree}}) + "\n")
            f.write(json.dumps({"payload": {"stage": "attempt", "admitted": True, "gap": _E.gap_key(g)}}) + "\n")
    b = A(); b.edv0, b.set, b.scratch = edv0, sp_p, sc
    saved_here = Hn.HERE
    Hn.HERE = sc
    try:
        return Hn.records(b)
    finally:
        Hn.HERE = saved_here
o = plant("a" * 64)
rw = {r["knockout"]: r for r in o["rows"]}
res["planted_closure_patch_set"] = (rw["plant:k2"]["main"] == "closed" and rw["plant:k2"]["withheld"] == "closed"
                                    and rw["plant:k1"]["main"] != "closed" and "closures_not_measured" not in o["notes"])
o2 = plant("b" * 64)
res["planted_closure_not_measured_on_tree_mismatch"] = (all(r["main"] != "closed" for r in o2["rows"])
                                                        and set(o2["notes"].get("closures_not_measured", {})) == {"main", "withheld"})
# CF 07:58Z point 6: a wall-clock cap gives a hang a known cost; the killed process gets rc "wall_cap" (non-zero -> VOID)
import subprocess as _sp2, time as _t2
t0 = _t2.time()
pp = [_sp2.Popen(["sh", "-c", "sleep 30 & sleep 30"], start_new_session=True), _sp2.Popen(["true"], start_new_session=True)]
rcs = Hn.wait_all(pp, cap_s=1)
res["wall_cap_kills_and_voids"] = rcs[0] == "wall_cap" and rcs[1] == 0 and _t2.time() - t0 < 10 and "VOID" in Hn.custody(
    {"runs": {"supplied/dev_run": {"rc": rcs[0]}}, "mask_sha": None})
print(json.dumps(res, sort_keys=True))
shutil.rmtree(tmp)
sys.exit(0 if all(res.values()) else 1)
