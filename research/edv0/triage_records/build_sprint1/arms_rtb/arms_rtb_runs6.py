"""Arms parity for --replay-timeout-budget, the 6 remaining arms (plan REMAINING_ARMS_PLAN fb39f9c8, part A; CF-cleared 11 Dec
23:19Z with 5 conditions). Widened from arms_rtb_runs.py 5173c28d; every change against it is listed in CHANGES below.
Original text follows: the real flag-off identity on dev set 1. Dev only, R, stub gate, no counted use, no lever chosen.

  python3 -B arms_rtb_runs6.py set1id --old WT_OLD --new WT_NEW --scratch DIR --arms A,B,.. [--reason TEXT]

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
normalised whole file. One ledger line goes to ledger.jsonl here; a second run needs --reason.

CHANGES against 5173c28d (fixed before any run of this file):
  1. ARMS = the 6 remaining searching arms; --arms (required) picks a batch of at most 2 arms (2 x 2 heads = 4 runs, 4 cores). A batch whose
     arms already ran on these heads is refused without --reason. Ledger mode "set1id6".
  2. Per-arm arguments: every arm gets the same arguments as before. RECHECK-WITNESS additionally gets
     --witnesses d10/witnesses.json (the arms freeze v7 dev_state witnesses); without it the arm runs with no witnesses.
     The d10 inputs are checked against the v7 dev_state shas before launch (refused on a mismatch).
  3. Two normalisations, both reported per arm: "as_cleared" is the rule above (SET1ID's, which drops every key containing
     "cpu" or "elapsed", so acquisition_cpu_s too); "strict" drops only cpu_s, elapsed_s and gate_cpu_s (plan fb39f9c8:
     acquisition_cpu_s is NOT dropped). Both readings go side by side; there is no single "PASS". Strict gives "IDENTICAL",
     or "differs only on acquisition CPU timing keys" (every differing leaf key contains acquisition_cpu_s) together with
     the as_cleared result, or "NOT identical" with the first differing event index and every differing leaf key (not
     repaired). Measured before any run: SET1ID's own outs read "differs only on acquisition CPU timing keys; as_cleared
     equal" for both arms.
  4. Load: os.getloadavg() at launch and at each run's exit, per run, with the clock time.
  5. The misnamed "timeouts_in_ledger" (it counted UNKNOWN verdicts) is now "unknown_verdicts"; real timeouts are not
     recorded in set1id (no --record-replay-timeouts, which would change the command against the old head).
  6. (CF 23:23Z, option b) NEW is current main. The edv0 trees may differ only when every path of
     `git diff --name-only OLD NEW -- research/evo/edv0` is under study/ or tests/ (else refused). The ledger line logs
     both heads, both edv0 trees, those paths, the arms-code diff paths, and whether NEW is origin/main. Each run's
     d0_tree (out.json gate_setting) is logged, and compare reports it OLD vs NEW per arm (the direct check of #444's
     build_d0 refactor on set 1)."""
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
ARMS = ("FRESH-M2", "SPEC-FRESH", "FRESH-STRONG", "CONVENTIONAL-0u", "CONVENTIONAL-FLAT", "RECHECK-WITNESS")
D10_SHA = {"dev_logs.json": "d39adce14c669ed7", "witnesses.json": "aed03c9501915fb9", "FRESH-M2.ledger.json": "4eb143a963e9f307",
           "SPEC-FRESH.ledger.json": "50d5703891426f1c", "FRESH-STRONG.ledger.json": "f4486093c4f80b2a"}   # arms freeze v7 dev_state
STRICT = ("cpu_s", "elapsed_s", "gate_cpu_s")
CAP = 64
CAP_MIN = 240
REPO = "/home/user/protocol-detector"
ARMS_REL = "research/baselines/agent_authored/e2e1_arms"


def git(wt, *args):
    return subprocess.run(["git", "-C", wt] + list(args), capture_output=True, text=True, check=True).stdout.strip()


def norm(x, w, strict=False):
    if isinstance(x, dict):
        return {k: norm(v, w, strict) for k, v in x.items()
                if not (k in STRICT or (not strict and ("cpu" in k or "elapsed" in k)))}
    if isinstance(x, list):
        return [norm(v, w, strict) for v in x]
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
    wit = ["--witnesses", os.path.join(D10, "witnesses.json")] if arm == "RECHECK-WITNESS" else []
    return [sys.executable, "-B", os.path.join(H, "audit_wrap.py"), w + ".paths.jsonl", os.path.join(wt, ARMS_REL, "dev_run.py"),
            "--arm", arm, "--edv0", edv0, "--repo", REPO, "--traffic", HS.B6_TRAFFIC, "--holdout", HS.B6_HOLDOUT, "--gate", "stub",
            "--work", w, "--cap", str(CAP), "--cand-cap", str(CAP), "--m2-max-candidates", "200", "--salt", "e2e1-dev-salt-0",
            "--seed", "0", "--labels", "supplied", "--arm-localize", "both", "--e2e1-protocols-md", PROTO_MD,
            "--dev-logs", os.path.join(D10, "dev_logs.json")] + wit + ["--dev-ledgers"] + led + ["--out", w + ".out.json"]


def load():
    return [round(x, 2) for x in os.getloadavg()]


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def wait_logged(procs, cap_s, runs):
    """Like harness.wait_all (wall cap -> kill the group, rc "wall_cap"), polling, and logging the clock and load average
    at each run's exit into runs[name]."""
    import signal
    deadline, left = time.time() + cap_s, dict(procs)
    rcs = {}
    while left:
        for name, p in list(left.items()):
            rc = p.poll()
            if rc is not None:
                rcs[name] = rc
                runs.setdefault(name, {}).update(end=now(), load_end=load())
                del left[name]
        if left and time.time() >= deadline:
            for name, p in left.items():
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
                rcs[name] = "wall_cap"
                runs.setdefault(name, {}).update(end=now(), load_end=load())
            left = {}
        time.sleep(15)
    return rcs


def set1id(a):
    arms = [x for x in a.arms.split(",") if x]
    if not arms or len(arms) > 2 or len(set(arms)) != len(arms) or any(x not in ARMS for x in arms):
        raise SystemExit("refused: --arms must be 1 or 2 distinct arms of %s (2 arms x 2 heads = 4 runs, 4 cores)" % (ARMS,))
    for n, want in D10_SHA.items():
        if HS.sha_file(os.path.join(D10, n))[:16] != want:
            raise SystemExit("refused: d10 %s sha is not the v7 dev_state sha" % n)
    if not HS.disk_ok(a.scratch):
        raise SystemExit("refused: less than %d GB free" % HS.MIN_FREE_GB)
    heads = {k: git(wt, "rev-parse", "HEAD") for k, wt in (("old", a.old), ("new", a.new))}
    trees = {k: git(wt, "rev-parse", "HEAD:research/evo/edv0") for k, wt in (("old", a.old), ("new", a.new))}
    edv0_paths = git(a.new, "diff", "--name-only", heads["old"], heads["new"], "--", "research/evo/edv0").split()
    bad = [x for x in edv0_paths if not x.startswith(("research/evo/edv0/study/", "research/evo/edv0/tests/"))]
    if bad:
        raise SystemExit("refused: edv0 differs outside study/ and tests/: %s" % bad)
    arms_paths = git(a.new, "diff", "--name-only", heads["old"], heads["new"], "--", ARMS_REL).split()
    origin_main = git(a.new, "rev-parse", "origin/main")
    for wt in (a.old, a.new):
        if git(wt, "status", "--porcelain"):
            raise SystemExit("refused: %s dirty" % wt)
    prior = [json.loads(x) for x in open(LEDGER)] if os.path.exists(LEDGER) else []
    if any(r.get("mode") == "set1id6" and r.get("heads") == heads and set(r.get("arms_run", ())) & set(arms) for r in prior) \
            and not a.reason:
        raise SystemExit("refused: an arm of this batch already ran on these heads; a second run needs --reason")
    if HS.sha_file(HS.MASK_LIST) != HS.MASK_SHA:
        raise SystemExit("refused: mask list sha")
    lst = HS.mask_listing()
    if lst["n_matching_not_masked"]:
        raise SystemExit("refused: unmasked matching folders")
    env = dict(os.environ, PYTHONHASHSEED="0", GOPROXY="off", GOTOOLCHAIN="local")
    need = [HS.B6_TRAFFIC, HS.B6_HOLDOUT, a.old, a.new, REPO, a.scratch, D10, PROTO_MD, os.path.expanduser("~/go/pkg/mod/golang.org"), sys.executable]
    menv = dict(env, MASK_NEED=os.pathsep.join(need))
    rec = {"mode": "set1id6", "arms_run": arms, "heads": heads, "edv0_trees": trees, "edv0_diff_paths": edv0_paths,
           "arms_diff_paths": arms_paths, "new_is_origin_main": heads["new"] == origin_main, "origin_main": origin_main, "reason": a.reason, "label": "dev, R, flag off, no counted use",
           "runner_sha256": HS.sha_file(os.path.abspath(__file__)), "harness_sha256": HS.sha_file(os.path.join(H, "harness.py")),
           "mask_sha": HS.MASK_SHA, "mask_listing": lst, "free_gb_start": round(shutil.disk_usage(a.scratch).free / 1e9, 1),
           "start": now(), "cap_min": CAP_MIN, "runs": {}, "compare": {}}
    procs = []
    for arm in arms:
        for k, wt in (("old", a.old), ("new", a.new)):
            w = os.path.join(a.scratch, "s1id_%s_%s" % (arm, k))
            subprocess.run(["rm", "-rf", w, w + ".out.json", w + ".paths.jsonl", w + ".log", w + ".mask.json"])
            mask = [shutil.which("unshare"), "-r", "-m", sys.executable, "-B", os.path.join(H, "mask_exec.py"), HS.MASK_LIST, HS.MASK_SHA,
                    w + ".mask.json", "--"]
            rec["runs"]["%s/%s" % (arm, k)] = {"start": now(), "load_start": load()}
            procs.append(((arm, k), w, subprocess.Popen(mask + cmd(wt, arm, w), cwd=os.path.join(wt, ARMS_REL), env=menv,
                                                         stdout=open(w + ".log", "w"), stderr=subprocess.STDOUT, start_new_session=True)))
    rcmap = wait_logged([("%s/%s" % key, p) for key, _, p in procs], 60.0 * CAP_MIN, rec["runs"])
    rcs = [rcmap["%s/%s" % key] for key, _, _ in procs]
    rec["end"] = now()
    time.sleep(5)
    ps = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True).stdout.splitlines()
    rec["survivors"] = sum(1 for line in ps if "dev_run.py" in line and "s1id_" in line)
    outs, strict = {}, {}
    for ((arm, k), w, _), rc in zip(procs, rcs):
        hits = [json.loads(x)["path"] for x in open(w + ".paths.jsonl")] if os.path.exists(w + ".paths.jsonl") else []
        r = {"rc": rc, "opened": len(hits), "forbidden": sum(1 for h in hits if HS.bad_path(h)),
             "mask": json.load(open(w + ".mask.json")) if os.path.exists(w + ".mask.json") else "NO MASK STATUS"}
        if os.path.exists(w + ".out.json"):
            d = json.load(open(w + ".out.json"))
            r["status"] = d.get("status")
            r["out_sha256"] = HS.sha_file(w + ".out.json")
            r["d0_tree"] = (d.get("gate_setting") or {}).get("d0_tree")
            top = {x: y for x, y in d.items() if x not in ("code", "wall_s", "adapter_costs")}
            outs[(arm, k)] = norm(top, w)
            strict[(arm, k)] = norm(top, w, strict=True)
        rec["runs"]["%s/%s" % (arm, k)].update(r)
    for arm in arms:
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
            "unknown_verdicts": sum(1 for e in eo if e["op"] == "dev" and e.get("verdict") == "UNKNOWN")}
        d0 = [rec["runs"]["%s/%s" % (arm, k)].get("d0_tree") for k in ("old", "new")]
        rec["compare"][arm]["d0_tree"] = "equal (%s)" % (d0[0] or "")[:16] if d0[0] and d0[0] == d0[1] else "DIFFER %s" % d0
        rec["compare"][arm].update(strict_compare(strict[(arm, "old")], strict[(arm, "new")], o == n))
    rec["void"] = (["survivors"] if rec["survivors"] else []) + [k for k, v in rec["runs"].items() if v["rc"] != 0 or v["forbidden"]]
    rec["void"] = rec["void"] or None
    rec["free_gb_end"] = round(shutil.disk_usage(a.scratch).free / 1e9, 1)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    print(json.dumps(rec, sort_keys=True))


def diff_keys(x, y, out):
    """The names of every leaf key whose values differ between x and y (a list length change counts as its parent key)."""
    if isinstance(x, dict) and isinstance(y, dict):
        for k in set(x) | set(y):
            if x.get(k) != y.get(k):
                if isinstance(x.get(k), (dict, list)) and isinstance(y.get(k), (dict, list)):
                    diff_keys(x.get(k), y.get(k), out)
                else:
                    out.add(k)
    elif isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
        for u, v in zip(x, y):
            if u != v:
                diff_keys(u, v, out)
    else:
        out.add("<structure>")
    return out


def strict_compare(o, n, as_cleared_equal):
    """CHANGES 3: the strict normalisation (acquisition_cpu_s kept). Measured on the SET1ID outs before any run of this
    file: CONVENTIONAL and STATIC-SYSTEM-ORDER differ under strict only in acquisition_cpu_s (events) and
    per_item_acquisition_cpu_s / items[].acquisition_cpu_s (readout), i.e. the acquisition CPU timing keys."""
    if o == n:
        return {"strict": "equal", "result": "IDENTICAL"}
    eo, en = o["ledger"]["events"], n["ledger"]["events"]
    j = first_diff(eo, en)
    keys = sorted(diff_keys(o, n, set()))
    only_acq = all("acquisition_cpu_s" in k for k in keys)
    return {"strict": "DIFFER; events first index %s; every differing leaf key %s" % (j, keys),
            "result": ("strict differs only on acquisition CPU timing keys; as_cleared %s" % ("equal" if as_cleared_equal else "DIFFERS"))
            if only_acq else "NOT identical"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["set1id"])
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--reason")
    a = ap.parse_args()
    set1id(a)
