"""Arms parity for --replay-timeout-budget (PR #443; plan ARMS_PARITY_PLAN_RTB 98d14e61, section 2 step 2): the real flag-off
identity on dev set 1. Dev only, R, stub gate, no counted use, no lever chosen.

  python3 -B arms_rtb_runs.py set1id --old WT_OLD --new WT_NEW --scratch DIR [--reason TEXT]

WT_OLD / WT_NEW: worktrees at the arms code before (e391f2c4) and after (#443 head) the change. The edv0 tree of the two must
be identical (only arms files change); the runner refuses otherwise. Arms: CONVENTIONAL and STATIC-SYSTEM-ORDER (the two arms
of the DK5 compared run), each at both heads, flag OFF (no --replay-timeout-budget): 4 runs, started together.

Setting (fixed here, before any run): builtin dev set 1 (traffic_dev / traffic_holdout, passed by path), labels supplied,
--arm-localize both, cap = cand-cap = 64 (the harness's loop cap), m2-max-candidates 200, salt e2e1-dev-salt-0, seed 0,
--e2e1-protocols-md PROTOCOLS_e5c0f90.md, dev state = the d10 dev_logs.json and the three d10 ledgers (FRESH-M2,
SPEC-FRESH, FRESH-STRONG). Each run inside `unshare -r -m` mask_exec.py (pinned MASK_LIST) + audit_wrap.py, detached; wall
cap 240 min for all four (hit -> VOID); a ps survivor check (any survivor -> VOID).

Pass condition (fixed here): per arm, OLD and NEW out.json are equal after this normalisation only:
  - drop top-level keys: code (the code shas differ by design), wall_s, adapter_costs (timing);
  - in ledger.events and every nested dict: drop keys cpu_s, elapsed_s, gate_cpu_s, and any key containing "cpu" or "elapsed";
  - replace the run's own work directory string by "<W>".
The primary rows reported are the stripped ledger events and search_log (equal or the first differing index), then the
normalised whole file. One ledger line goes to ledger.jsonl here; a second run needs --reason."""
import argparse
import hashlib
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
D10 = "/mnt/project-files/e2e1_arms_dev/dev_84cab5c_localized/d10"
PROTO_MD = "/mnt/project-files/cf_specs/supplied/PROTOCOLS_e5c0f90.md"
ARMS = ("CONVENTIONAL", "STATIC-SYSTEM-ORDER")
CAP = 64
CAP_MIN = 240
REPO = "/home/user/protocol-detector"
ARMS_REL = "research/baselines/agent_authored/e2e1_arms"


def git(wt, *args):
    return subprocess.run(["git", "-C", wt] + list(args), capture_output=True, text=True, check=True).stdout.strip()


def norm(x, w):
    if isinstance(x, dict):
        return {k: norm(v, w) for k, v in x.items() if not (k in ("cpu_s", "elapsed_s", "gate_cpu_s") or "cpu" in k or "elapsed" in k)}
    if isinstance(x, list):
        return [norm(v, w) for v in x]
    if isinstance(x, str):
        return x.replace(w, "<W>")
    return x


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return None if len(a) == len(b) else min(len(a), len(b))


def cmd(wt, arm, w):
    edv0 = os.path.join(wt, "research", "evo", "edv0")
    led = [os.path.join(D10, n) for n in ("FRESH-M2.ledger.json", "SPEC-FRESH.ledger.json", "FRESH-STRONG.ledger.json")]
    return [sys.executable, "-B", os.path.join(H, "audit_wrap.py"), w + ".paths.jsonl", os.path.join(wt, ARMS_REL, "dev_run.py"),
            "--arm", arm, "--edv0", edv0, "--repo", REPO, "--traffic", HS.B6_TRAFFIC, "--holdout", HS.B6_HOLDOUT, "--gate", "stub",
            "--work", w, "--cap", str(CAP), "--cand-cap", str(CAP), "--m2-max-candidates", "200", "--salt", "e2e1-dev-salt-0",
            "--seed", "0", "--labels", "supplied", "--arm-localize", "both", "--e2e1-protocols-md", PROTO_MD,
            "--dev-logs", os.path.join(D10, "dev_logs.json"), "--dev-ledgers"] + led + ["--out", w + ".out.json"]


def set1id(a):
    if not HS.disk_ok(a.scratch):
        raise SystemExit("refused: less than %d GB free" % HS.MIN_FREE_GB)
    heads = {k: git(wt, "rev-parse", "HEAD") for k, wt in (("old", a.old), ("new", a.new))}
    trees = {k: git(wt, "rev-parse", "HEAD:research/evo/edv0") for k, wt in (("old", a.old), ("new", a.new))}
    if trees["old"] != trees["new"]:
        raise SystemExit("refused: edv0 trees differ %r" % trees)
    for wt in (a.old, a.new):
        if git(wt, "status", "--porcelain"):
            raise SystemExit("refused: %s dirty" % wt)
    prior = [json.loads(x) for x in open(LEDGER)] if os.path.exists(LEDGER) else []
    if any(r.get("mode") == "set1id" and r.get("heads") == heads for r in prior) and not a.reason:
        raise SystemExit("refused: already ran on these heads; a second run needs --reason")
    if HS.sha_file(HS.MASK_LIST) != HS.MASK_SHA:
        raise SystemExit("refused: mask list sha")
    lst = HS.mask_listing()
    if lst["n_matching_not_masked"]:
        raise SystemExit("refused: unmasked matching folders")
    env = dict(os.environ, PYTHONHASHSEED="0", GOPROXY="off", GOTOOLCHAIN="local")
    need = [HS.B6_TRAFFIC, HS.B6_HOLDOUT, a.old, a.new, REPO, a.scratch, D10, PROTO_MD, os.path.expanduser("~/go/pkg/mod/golang.org"), sys.executable]
    menv = dict(env, MASK_NEED=os.pathsep.join(need))
    rec = {"mode": "set1id", "heads": heads, "edv0_tree": trees["new"], "reason": a.reason, "label": "dev, R, flag off, no counted use",
           "runner_sha256": HS.sha_file(os.path.abspath(__file__)), "harness_sha256": HS.sha_file(os.path.join(H, "harness.py")),
           "mask_sha": HS.MASK_SHA, "mask_listing": lst, "free_gb_start": round(shutil.disk_usage(a.scratch).free / 1e9, 1),
           "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cap_min": CAP_MIN, "runs": {}, "compare": {}}
    procs = []
    for arm in ARMS:
        for k, wt in (("old", a.old), ("new", a.new)):
            w = os.path.join(a.scratch, "s1id_%s_%s" % (arm, k))
            subprocess.run(["rm", "-rf", w, w + ".out.json", w + ".paths.jsonl", w + ".log", w + ".mask.json"])
            mask = [shutil.which("unshare"), "-r", "-m", sys.executable, "-B", os.path.join(H, "mask_exec.py"), HS.MASK_LIST, HS.MASK_SHA,
                    w + ".mask.json", "--"]
            procs.append(((arm, k), w, subprocess.Popen(mask + cmd(wt, arm, w), cwd=os.path.join(wt, ARMS_REL), env=menv,
                                                         stdout=open(w + ".log", "w"), stderr=subprocess.STDOUT, start_new_session=True)))
    rcs = HS.wait_all([p for _, _, p in procs], 60.0 * CAP_MIN)
    rec["end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    time.sleep(5)
    ps = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True).stdout.splitlines()
    rec["survivors"] = sum(1 for line in ps if "dev_run.py" in line and "s1id_" in line)
    outs = {}
    for ((arm, k), w, _), rc in zip(procs, rcs):
        hits = [json.loads(x)["path"] for x in open(w + ".paths.jsonl")] if os.path.exists(w + ".paths.jsonl") else []
        r = {"rc": rc, "opened": len(hits), "forbidden": sum(1 for h in hits if HS.bad_path(h)),
             "mask": json.load(open(w + ".mask.json")) if os.path.exists(w + ".mask.json") else "NO MASK STATUS"}
        if os.path.exists(w + ".out.json"):
            d = json.load(open(w + ".out.json"))
            r["status"] = d.get("status")
            r["out_sha256"] = HS.sha_file(w + ".out.json")
            outs[(arm, k)] = norm({x: y for x, y in d.items() if x not in ("code", "wall_s", "adapter_costs")}, w)
        rec["runs"]["%s/%s" % (arm, k)] = r
    for arm in ARMS:
        o, n = outs.get((arm, "old")), outs.get((arm, "new"))
        if o is None or n is None:
            rec["compare"][arm] = "NOT COMPARED: missing output"
            continue
        eo, en = o["ledger"]["events"], n["ledger"]["events"]
        so, sn = o.get("search_log"), n.get("search_log")
        rec["compare"][arm] = {
            "ledger_events": "equal (%d)" % len(eo) if eo == en else "DIFFER at %s" % first_diff(eo, en),
            "search_log": "equal" if so == sn else "DIFFER at %s" % first_diff(so or [], sn or []),
            "normalised_file": "equal" if o == n else "DIFFER in keys %s" % sorted(x for x in set(o) | set(n) if o.get(x) != n.get(x)),
            "normalised_sha256": [hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:16] for v in (o, n)],
            "timeouts_in_ledger": sum(1 for e in eo if e["op"] == "dev" and e.get("verdict") == "UNKNOWN")}
    rec["void"] = (["survivors"] if rec["survivors"] else []) + [k for k, v in rec["runs"].items() if v["rc"] != 0 or v["forbidden"]]
    rec["void"] = rec["void"] or None
    rec["free_gb_end"] = round(shutil.disk_usage(a.scratch).free / 1e9, 1)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    print(json.dumps(rec, sort_keys=True))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["set1id"])
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--reason")
    a = ap.parse_args()
    set1id(a)
