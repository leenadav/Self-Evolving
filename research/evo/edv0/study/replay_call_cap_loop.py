"""Replay-call-cap dev A/B (copy of the cleared PR B wrapper loop_ab.py af1c6dcf; the ONLY changes are the arm table, this docstring and the
record label): two EDv0 loops (dev_run.py, supplied arm, the harness's loop settings) on ONE merged tree and the DK5 dev set, started together
(equal concurrent load, as in PR B): arm OFF (no flag) and arm CAP20 (--replay-call-cap 20, C fixed by M0). SELECTED-ON (idea from the g05
census, one gap), dev, R. Dev only, no counted use, no gate change, no classifier.

Custody = the DK5 harness's, reusing its own functions (harness.py imported read-only; its sha is logged):
  - refuse unless >= 40 GB free on scratch, the pinned mask list sha, 0 matching-but-unmasked folders, a passing dk5 preflight
    for this tree (b6 = b6d) and a clean edv0 tree; each loop runs inside `unshare -r -m` mask_exec.py + audit_wrap.py,
    detached (start_new_session), wall cap 240 min for BOTH together (hit -> both killed, both VOID); after the wait a ps
    survivor check (any dev_run of this run still alive -> VOID)
  - tree check: each loop's run_start tree must equal the recorded DK5 D0 tree (run 6: 0b52fb427a60c8b8...), else VOID
  - one ledger line (clock start/end, rc, void reasons, forbidden opens, holdout opened by our own process: must be 0
    outside the loop's stub gate) appended to LEDGER; a second run needs --reason
usage: python3 -B loop_ab.py --edv0 EDV0_DIR --scratch DIR [--reason TEXT]"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

H = "/mnt/project-files/edv0/triage_plan/step8/harness"
sys.path.insert(0, H)
import harness as HS  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "ledger.jsonl")
SPEC = os.path.join(H, "specs", "dk5.json")
D0_TREE_RUN6 = "0b52fb427a60c8b8"
ARMS = {"off": [], "cap20": ["--replay-call-cap", "20"]}
CAP_MIN = 240


def main(a):
    sp = HS.load_spec(SPEC)
    if not HS.disk_ok(a.scratch):
        raise SystemExit("refused: less than %d GB free" % HS.MIN_FREE_GB)
    head, tree, dirty = HS.tree_of(a.edv0)
    if dirty:
        raise SystemExit("refused: edv0 tree dirty")
    pf = os.path.join(HS.STATE, "preflight_dk5_%s.json" % tree[:12])
    if not os.path.exists(pf) or not json.load(open(pf)).get("ok"):
        raise SystemExit("refused: no passing dk5 preflight (b6 = b6d) for this tree")
    prior = [json.loads(x) for x in open(LEDGER)] if os.path.exists(LEDGER) else []
    if any(r["edv0_tree"] == tree for r in prior) and not a.reason:
        raise SystemExit("refused: already ran on this tree; a second run needs --reason")
    if HS.sha_file(HS.MASK_LIST) != HS.MASK_SHA:
        raise SystemExit("refused: mask list sha")
    lst = HS.mask_listing()
    if lst["n_matching_not_masked"]:
        raise SystemExit("refused: unmasked matching folders")
    ko, _ = HS.ko_args(sp, a.edv0)
    env = dict(os.environ, PYTHONHASHSEED="0", GOPROXY="off", GOTOOLCHAIN="local")
    need = [sp["traffic"], sp["holdout"], a.edv0, sp["repo"], a.scratch, os.path.expanduser("~/go/pkg/mod/golang.org"), sys.executable] + list(sp["patches"])
    menv = dict(env, MASK_NEED=os.pathsep.join(need))
    rec = {"set": "dk5", "head": head, "edv0_tree": tree, "reason": a.reason, "label": "SELECTED-ON (idea from the g05 census, one gap), dev, R, no counted use",
           "harness_sha256": HS.sha_file(os.path.join(H, "harness.py")), "wrapper_sha256": HS.sha_file(os.path.abspath(__file__)),
           "mask_sha": HS.MASK_SHA, "mask_listing": lst, "free_gb_start": round(shutil.disk_usage(a.scratch).free / 1e9, 1),
           "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cap_min": CAP_MIN, "arms": {}}
    procs = []
    for arm, extra in ARMS.items():
        w = os.path.join(a.scratch, "ab_dk5_%s_%s" % (tree[:8], arm))
        subprocess.run(["rm", "-rf", w, w + "_dev"])
        cmd = HS.loop_cmd(a, sp, w, "supplied", ko) + extra
        mask = [shutil.which("unshare"), "-r", "-m", sys.executable, "-B", os.path.join(H, "mask_exec.py"), HS.MASK_LIST, HS.MASK_SHA, w + "_dev.mask.json", "--"]
        procs.append((arm, w, subprocess.Popen(mask + cmd, cwd=a.edv0, env=menv, stdout=open(w + "_dev.log", "w"), stderr=subprocess.STDOUT,
                                               start_new_session=True)))
    rcs = HS.wait_all([p for _, _, p in procs], 60.0 * CAP_MIN)
    rec["end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    time.sleep(5)
    ps = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True).stdout.splitlines()
    rec["survivors"] = sum(1 for line in ps if "dev_run.py" in line and ("ab_dk5_%s_" % tree[:8]) in line)   # any survivor -> VOID
    for (arm, w, _), rc in zip(procs, rcs):
        rj = os.path.join(w + "_dev", "run.jsonl")
        r = {"rc": rc, "run_jsonl": rj, "void": HS.void_reason(rj) if os.path.exists(rj) else "no ledger"}
        try:
            with open(rj) as f:
                lt = (json.loads(f.readline()).get("payload") or {}).get("tree") or ""
            r["tree_check"] = "equal" if lt.startswith(D0_TREE_RUN6) else "VOID: loop tree %s != run 6 D0 %s" % (lt[:16], D0_TREE_RUN6)
        except (OSError, ValueError) as e:
            r["tree_check"] = "VOID: not checkable (%s)" % type(e).__name__
        hits = [json.loads(x)["path"] for x in open(w + "_dev.paths.jsonl")] if os.path.exists(w + "_dev.paths.jsonl") else []
        r["opened"], r["forbidden"] = len(hits), sum(1 for h in hits if HS.bad_path(h))
        mj = w + "_dev.mask.json"
        r["mask"] = json.load(open(mj)) if os.path.exists(mj) else "NO MASK STATUS"
        rec["arms"][arm] = r
    rec["void"] = (["survivors"] if rec["survivors"] else []) + [k for k, v in rec["arms"].items() if v["rc"] != 0 or v["void"] or not str(v["tree_check"]).startswith("equal") or v["forbidden"]]
    rec["void"] = rec["void"] or None
    rec["free_gb_end"] = round(shutil.disk_usage(a.scratch).free / 1e9, 1)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    print(json.dumps(rec, sort_keys=True))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--edv0", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--reason")
    main(ap.parse_args())
