"""Arms parity for --replay-timeout-budget, the 6 remaining arms on DK5 (plan REMAINING_ARMS_PLAN fb39f9c8, part B; CF-cleared
11 Dec 23:19Z with 5 conditions). Widened from arms_dk5_runs.py ac018e1e; every change against it is listed in CHANGES at the
end of this docstring. Original text follows: the DK5 compared run (plan ARMS_PARITY_PLAN_RTB 98d14e61 section 3 and
Addendum 1). Dev only, R, stub gate, no counted use, no lever chosen. SELECTED-ON: N = 3 and DK5 were chosen after run 6.
Needs #443 (budget, census) AND #444 (--knockout-patch, --base, --expect-d0-tree) on the worktree's main.

  python3 -B arms_dk5_runs.py off --wt WT --scratch DIR [--reason TEXT]
  python3 -B arms_dk5_runs.py n3  --wt WT --scratch DIR [--reason TEXT]   (only after `off`; runs only the eligible arms)

Setting (fixed here, before any run): the DK5 harness spec (traffic, holdout passed by path only, repo, base e5c0f90, the 6
knockout patches), --expect-d0-tree 0b52fb427a60c8b8 (DK5 run 6 D0; a different D0 refuses the run = VOID), labels
supplied, --arm-localize both, cap = cand-cap = 64, m2-max-candidates 200, salt e2e1-dev-salt-0, seed 0, the e5c0f90
PROTOCOLS.md, dev state = the d10 dev_logs.json + the three d10 ledgers, --record-replay-timeouts. Arms: CONVENTIONAL and
STATIC-SYSTEM-ORDER. Custody as the set-1 runner: `unshare -r -m` mask_exec.py (pinned MASK_LIST) + audit_wrap.py, detached,
wall cap 480 min per mode (hit -> VOID, never repaired), ps survivor check, one ledger line per mode, --reason for a rerun.

off: per arm and gap, three timeout counts, all reported: (1) PRIMARY replay_timeouts_by_item (the stop's own test, taken
at each dev check); (2) dev events UNKNOWN and not submittable; (3) adapter `replay` cost entries >= 290 s (run total only,
not per gap). ELIGIBLE for n3: an arm with a gap whose PRIMARY count is >= 3. The rule is fixed: no other arm is substituted
after the counts are seen; an arm with none is "not exercised".

n3: the eligible arms only, same setting + --replay-timeout-budget 3. Per arm, against its OFF ledger (seq dropped):
  P1 every item up to and including the first stopped item: identical, except a stopped item = OFF events cut right after
     its 3rd timed-out dev event, then timeout_budget and abstain(timeout_budget). The OFF ledger has no per-event flag, so
     the position is the 3rd UNKNOWN-and-not-submittable dev event, used only where that count equals the PRIMARY count on
     the item (else the item is NOT DETERMINED and counts as the first stop). A mismatch is reported with
     the first differing index and key.
  P2 closures: the admitted items of OFF and N3; an OFF closure missing in N3 is reported as the lever's cost.
  P3 items after the first stopped item (Addendum 1 point 1): counts of items whose LIST (per_gap pre_truncation_sha256)
     and whose ORDER (the sequence of dev/build edits) are identical OFF vs N3; a difference is a lever effect.
  P4 descriptive: per-gap PRIMARY counts next to SYSTEM's run-6 g05 count of 13.
Wall times are not claimed (unequal load).

CHANGES against ac018e1e (fixed before any run of this file):
  1. ARMS = the 6 remaining searching arms; --arms (required) picks the batch: at most 2 for off, and for n3 only arms
     ELIGIBLE in an earlier non-VOID off6 record. Separate ledger ledger6.jsonl (modes dk5off6, dk5n3_6), so the earlier
     DK5 records are never read as this run's OFF. An arm that already ran in a mode on this head is refused without --reason.
  2. Per-arm arguments: as before for every arm; RECHECK-WITNESS additionally gets --witnesses d10/witnesses.json. The d10
     inputs are checked against the arms freeze v7 dev_state shas before launch.
  3. P1' (P1_PREFIX_RULE.md bbf0dcbf, text unchanged) is evaluated per arm in n3, next to compare()'s output, unchanged:
     for the first stopped item, the n3 events minus their last two (which must be timeout_budget with replay_timeouts 3
     and abstain) equal the OFF item's first events of that length, with seq, cpu_s, elapsed_s and gate_cpu_s dropped; the
     n3 PRIMARY count on it is 3; every item before it is identical. Else the first differing index. A second reading,
     P1'-t, also drops acquisition_cpu_s; it is DECLARED HERE, before any off6 run (after DK5 showed that key moves), and
     is reported next to P1', never instead of it.
  4. The off launch refuses unless P1_PREFIX_RULE.md has sha bbf0dcbf and an mtime earlier than the launch; both, and
     the clock times, go into the ledger line.
  5. Load: os.getloadavg() at launch and at each run's exit, per run, with the clock time."""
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
LEDGER = os.path.join(HERE, "ledger6.jsonl")
P1_RULE = os.path.join(HERE, "P1_PREFIX_RULE.md")
P1_RULE_SHA = "bbf0dcbf"
SPEC = os.path.join(H, "specs", "dk5.json")
D10 = "/mnt/project-files/e2e1_arms_dev/dev_84cab5c_localized/d10"
PROTO_MD = "/mnt/project-files/cf_specs/supplied/PROTOCOLS_e5c0f90.md"
D0_TREE_RUN6 = "0b52fb427a60c8b8"
ARMS = ("FRESH-M2", "SPEC-FRESH", "FRESH-STRONG", "CONVENTIONAL-0u", "CONVENTIONAL-FLAT", "RECHECK-WITNESS")
D10_SHA = {"dev_logs.json": "d39adce14c669ed7", "witnesses.json": "aed03c9501915fb9", "FRESH-M2.ledger.json": "4eb143a963e9f307",
           "SPEC-FRESH.ledger.json": "50d5703891426f1c", "FRESH-STRONG.ledger.json": "f4486093c4f80b2a"}   # arms freeze v7 dev_state
CAP = 64
CAP_MIN = 480
N = 3
ARMS_REL = "research/baselines/agent_authored/e2e1_arms"


def git(wt, *args):
    return subprocess.run(["git", "-C", wt] + list(args), capture_output=True, text=True, check=True).stdout.strip()


def cmd(wt, sp, arm, w, extra):
    led = [os.path.join(D10, n) for n in ("FRESH-M2.ledger.json", "SPEC-FRESH.ledger.json", "FRESH-STRONG.ledger.json")]
    ko = ["--witnesses", os.path.join(D10, "witnesses.json")] if arm == "RECHECK-WITNESS" else []
    for p in sp["patches"]:
        ko += ["--knockout-patch", p]
    return [sys.executable, "-B", os.path.join(H, "audit_wrap.py"), w + ".paths.jsonl", os.path.join(wt, ARMS_REL, "dev_run.py"),
            "--arm", arm, "--edv0", os.path.join(wt, "research", "evo", "edv0"), "--repo", sp["repo"], "--base", sp["base"],
            "--expect-d0-tree", D0_TREE_RUN6, "--traffic", sp["traffic"], "--holdout", sp["holdout"], "--gate", "stub",
            "--work", w, "--cap", str(CAP), "--cand-cap", str(CAP), "--m2-max-candidates", "200", "--salt", "e2e1-dev-salt-0",
            "--seed", "0", "--labels", "supplied", "--arm-localize", "both", "--e2e1-protocols-md", PROTO_MD,
            "--dev-logs", os.path.join(D10, "dev_logs.json"), "--record-replay-timeouts"] + ko + ["--dev-ledgers"] + led + \
        ["--out", w + ".out.json"] + extra


def wdir(a, mode, arm):
    return os.path.join(a.scratch, "dk5%s6_%s" % (mode, arm))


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


def by_item(events):
    out, order = {}, []
    for e in ({k: v for k, v in x.items() if k not in ("seq", "cpu_s", "elapsed_s", "gate_cpu_s")} for x in events):
        if e["item"] not in out:
            order.append(e["item"])
        out.setdefault(e["item"], []).append(e)
    return order, out


def counts(d):
    prim = d.get("replay_timeouts_by_item") or {}
    alt = {}
    for e in d["ledger"]["events"]:
        if e["op"] == "dev" and e.get("verdict") == "UNKNOWN" and not e.get("submittable"):
            alt[e["item"]] = alt.get(e["item"], 0) + 1
    long_replays = sum(1 for c in d.get("adapter_costs") or [] if c.get("stage") == "replay" and c.get("wall_s", 0) >= 290)
    return {"primary": prim, "unknown_not_submittable": alt, "replay_cost_ge_290s_total": long_replays}


def launch(a, mode, arms, extra):
    sp = HS.load_spec(SPEC)
    for n, want in D10_SHA.items():
        if HS.sha_file(os.path.join(D10, n))[:16] != want:
            raise SystemExit("refused: d10 %s sha is not the v7 dev_state sha" % n)
    rule = {"sha256": HS.sha_file(P1_RULE)[:8], "mtime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(os.path.getmtime(P1_RULE)))}
    if rule["sha256"] != P1_RULE_SHA or os.path.getmtime(P1_RULE) >= time.time():
        raise SystemExit("refused: P1' rule file %r is not bbf0dcbf or is not older than this launch" % rule)
    if not HS.disk_ok(a.scratch):
        raise SystemExit("refused: less than %d GB free" % HS.MIN_FREE_GB)
    head = git(a.wt, "rev-parse", "HEAD")
    if git(a.wt, "status", "--porcelain"):
        raise SystemExit("refused: worktree dirty")
    src = open(os.path.join(a.wt, ARMS_REL, "dev_run.py")).read()
    for need in ("--knockout-patch", "--expect-d0-tree", "--record-replay-timeouts", "--replay-timeout-budget"):
        if need not in src:
            raise SystemExit("refused: this worktree's arms dev_run has no %s (#443 and #444 both needed)" % need)
    prior = [json.loads(x) for x in open(LEDGER)] if os.path.exists(LEDGER) else []
    if any(r.get("mode") == "dk5%s6" % mode and r.get("head") == head and set(r.get("arms_run", ())) & set(arms)
           for r in prior) and not a.reason:
        raise SystemExit("refused: an arm of this batch already ran in this mode on this head; a second run needs --reason")
    if HS.sha_file(HS.MASK_LIST) != HS.MASK_SHA:
        raise SystemExit("refused: mask list sha")
    lst = HS.mask_listing()
    if lst["n_matching_not_masked"]:
        raise SystemExit("refused: unmasked matching folders")
    env = dict(os.environ, PYTHONHASHSEED="0", GOPROXY="off", GOTOOLCHAIN="local")
    need = [sp["traffic"], sp["holdout"], a.wt, sp["repo"], a.scratch, D10, PROTO_MD, os.path.expanduser("~/go/pkg/mod/golang.org"),
            sys.executable] + list(sp["patches"])
    menv = dict(env, MASK_NEED=os.pathsep.join(need))
    rec = {"mode": "dk5%s6" % mode, "p1_rule": rule, "head": head, "edv0_tree": git(a.wt, "rev-parse", "HEAD:research/evo/edv0"), "reason": a.reason,
           "label": "SELECTED-ON (N=3, DK5 chosen after run 6), dev, R, no counted use",
           "state_label": "dev-derived state, in-sample (set 1's state, DK5 dev), R", "arms_run": list(arms),
           "runner_sha256": HS.sha_file(os.path.abspath(__file__)), "harness_sha256": HS.sha_file(os.path.join(H, "harness.py")),
           "mask_sha": HS.MASK_SHA, "mask_listing": lst, "free_gb_start": round(shutil.disk_usage(a.scratch).free / 1e9, 1),
           "start": now(), "cap_min": CAP_MIN, "runs": {}}
    procs = []
    for arm in arms:
        w = wdir(a, mode, arm)
        subprocess.run(["rm", "-rf", w, w + ".out.json", w + ".paths.jsonl", w + ".log", w + ".mask.json"])
        mask = [shutil.which("unshare"), "-r", "-m", sys.executable, "-B", os.path.join(H, "mask_exec.py"), HS.MASK_LIST, HS.MASK_SHA,
                w + ".mask.json", "--"]
        rec["runs"][arm] = {"start": now(), "load_start": load()}
        procs.append((arm, w, subprocess.Popen(mask + cmd(a.wt, sp, arm, w, extra), cwd=os.path.join(a.wt, ARMS_REL), env=menv,
                                               stdout=open(w + ".log", "w"), stderr=subprocess.STDOUT, start_new_session=True)))
    rcmap = wait_logged([(arm, p) for arm, _, p in procs], 60.0 * CAP_MIN, rec["runs"])
    rcs = [rcmap[arm] for arm, _, _ in procs]
    rec["end"] = now()
    time.sleep(5)
    ps = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True).stdout.splitlines()
    rec["survivors"] = sum(1 for line in ps if "dev_run.py" in line and ("dk5%s6_" % mode) in line)
    outs = {}
    for (arm, w, _), rc in zip(procs, rcs):
        hits = [json.loads(x)["path"] for x in open(w + ".paths.jsonl")] if os.path.exists(w + ".paths.jsonl") else []
        r = {"rc": rc, "opened": len(hits), "forbidden": sum(1 for h in hits if HS.bad_path(h)),
             "mask": json.load(open(w + ".mask.json")) if os.path.exists(w + ".mask.json") else "NO MASK STATUS"}
        if os.path.exists(w + ".out.json"):
            d = json.load(open(w + ".out.json"))
            outs[arm] = d
            d0 = (d.get("gate_setting") or {}).get("d0_tree") or ""
            r.update(status=d.get("status"), out_sha256=HS.sha_file(w + ".out.json"), wall_s=d.get("wall_s"),
                     tree_check="equal" if d0.startswith(D0_TREE_RUN6) else "VOID: arms D0 %s != run 6 D0 %s" % (d0[:16], D0_TREE_RUN6),
                     counts=counts(d), admitted=[g for g, _ in (d.get("readout") or {}).get("1.0", {}).get("admitted", [])])
        else:
            r["tree_check"] = "VOID: no output"
        rec["runs"][arm].update(r)
    rec["void"] = (["survivors"] if rec["survivors"] else []) + [
        k for k, v in rec["runs"].items() if v["rc"] != 0 or v["forbidden"] or not str(v.get("tree_check")).startswith("equal")]
    rec["void"] = rec["void"] or None
    rec["free_gb_end"] = round(shutil.disk_usage(a.scratch).free / 1e9, 1)
    return rec, outs


def eligible(off_rec):
    return [arm for arm, r in off_rec["runs"].items()
            if not off_rec["void"] and any(v >= N for v in ((r.get("counts") or {}).get("primary") or {}).values())]


def p1prime(off, on, drop=()):
    """CHANGES 3: P1' (bbf0dcbf), per arm; drop=("acquisition_cpu_s",) gives P1'-t."""
    strip = lambda ev: [{k: v for k, v in e.items() if k not in drop} for e in ev]   # noqa: E731
    o_order, o_items = by_item(off["ledger"]["events"])
    n_order, n_items = by_item(on["ledger"]["events"])
    for it in o_order:
        oe, ne = strip(o_items[it]), strip(n_items.get(it, []))
        tb = [e for e in ne if e["op"] == "timeout_budget"]
        if not tb:
            if oe != ne:
                j = next((x for x, (p, q) in enumerate(zip(oe, ne)) if p != q), min(len(oe), len(ne)))
                return {"result": "NOT PASS", "item": it, "first_index": j, "where": "before the stopped item"}
            continue
        prim = (on.get("replay_timeouts_by_item") or {}).get(it)
        tail_ok = len(ne) >= 2 and ne[-2]["op"] == "timeout_budget" and ne[-2].get("replay_timeouts") == N and \
            ne[-1]["op"] == "abstain" and ne[-1].get("reason") == "timeout_budget"
        pre = ne[:-2]
        j = next((x for x, (p, q) in enumerate(zip(oe, pre)) if p != q), None if len(oe) >= len(pre) else len(oe))
        ok = tail_ok and prim == N and j is None
        return {"result": "PASS" if ok else "NOT PASS", "item": it, "n3_primary": prim, "tail_ok": tail_ok,
                "prefix_len": len(pre), "first_index": j}
    return {"result": "NO STOP in n3 (every item compared identical)" }


def compare(off, on):
    """P1-P3 for one arm (dicts are the out.json files)."""
    o_order, o_items = by_item(off["ledger"]["events"])
    n_order, n_items = by_item(on["ledger"]["events"])
    res = {"item_order_equal": o_order == n_order, "P1": [], "P3": {"after_first_stop": 0, "list_equal": 0, "order_equal": 0}}
    stopped = False
    for it in o_order:
        oe, ne = o_items[it], n_items.get(it, [])
        if stopped:
            res["P3"]["after_first_stop"] += 1
            po, pn = (off.get("per_gap") or {}).get(it, {}), (on.get("per_gap") or {}).get(it, {})
            res["P3"]["list_equal"] += 1 if po.get("pre_truncation_sha256") == pn.get("pre_truncation_sha256") else 0
            seq = lambda ev: [e.get("edit") for e in ev if e["op"] in ("build", "dev")]   # noqa: E731
            res["P3"]["order_equal"] += 1 if seq(oe) == seq(ne) else 0
            continue
        want = oe
        # the OFF ledger has no per-event timeout flag; the cut position is taken from the UNKNOWN-and-not-submittable dev
        # events, and only where their count on this item equals the PRIMARY count (else the item is NOT DETERMINED)
        tdevs = [i for i, e in enumerate(oe) if e["op"] == "dev" and e.get("verdict") == "UNKNOWN" and not e.get("submittable")]
        prim = ((off.get("replay_timeouts_by_item") or {}).get(it) or 0)
        if prim >= N and len(tdevs) != prim:
            res["P1"].append({"item": it, "result": "NOT DETERMINED", "primary": prim, "unknown_not_submittable": len(tdevs)})
            stopped = True
            continue
        if prim >= N:
            i = tdevs[N - 1]
            n = oe[i]["gap_checks"]
            want = oe[:i + 1] + [{"op": "timeout_budget", "item": it, "gap_checks": n, "status": "TIMEOUT_BUDGET", "replay_timeouts": N,
                                  "budget": N},
                                 {"op": "abstain", "item": it, "gap_checks": n, "reason": "timeout_budget"}]
            stopped = True
        if ne == want:
            res["P1"].append({"item": it, "result": "cut" if stopped else "identical"})
        else:
            j = next((x for x, (p, q) in enumerate(zip(want, ne)) if p != q), min(len(want), len(ne)))
            keys = sorted(x for x in set(want[j]) | set(ne[j]) if want[j].get(x) != ne[j].get(x)) if j < min(len(want), len(ne)) else "length"
            res["P1"].append({"item": it, "result": "DIFFER", "first_index": j, "keys": keys})
    adm = lambda d: sorted(g for g, _ in (d.get("readout") or {}).get("1.0", {}).get("admitted", []))   # noqa: E731
    res["P2"] = {"off_admitted": adm(off), "n3_admitted": adm(on), "lost_to_stop": sorted(set(adm(off)) - set(adm(on)))}
    return res


def main(a):
    arms = [x for x in a.arms.split(",") if x]
    if not arms or len(set(arms)) != len(arms) or any(x not in ARMS for x in arms) or len(arms) > 2:
        raise SystemExit("refused: --arms must be 1 or 2 distinct arms of %s" % (ARMS,))
    if a.mode == "off":
        rec, _ = launch(a, "off", arms, [])
        rec["eligible_for_n3"] = eligible(rec)
        rec["not_exercised"] = [x for x in arms if x not in rec["eligible_for_n3"]]
    else:
        prior = [json.loads(x) for x in open(LEDGER)] if os.path.exists(LEDGER) else []
        off_of = {}
        for r in prior:
            if r.get("mode") == "dk5off6":
                for arm in r.get("arms_run", ()):
                    off_of[arm] = r          # the latest off6 record of each arm
        bad = [x for x in arms if x not in off_of or off_of[x]["void"] or x not in eligible(off_of[x])]
        if bad:
            raise SystemExit("refused: not eligible for n3 (no non-VOID off6 record with a gap at >= %d): %s" % (N, bad))
        rec, outs = launch(a, "n3", arms, ["--replay-timeout-budget", str(N)])
        rec["off_record_start"] = {x: off_of[x]["start"] for x in arms}
        rec["p1prime"], rec["p1prime_t"] = {}, {}
        rec["compare"] = {}
        for arm in arms:
            w = wdir(a, "off", arm)
            if arm in outs and os.path.exists(w + ".out.json"):
                off_d = json.load(open(w + ".out.json"))
                rec["compare"][arm] = compare(off_d, outs[arm])
                rec["p1prime"][arm] = p1prime(off_d, outs[arm])
                rec["p1prime_t"][arm] = p1prime(off_d, outs[arm], ("acquisition_cpu_s",))
            else:
                rec["compare"][arm] = "NOT COMPARED: missing output"
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    print(json.dumps(rec, sort_keys=True))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["off", "n3"])
    ap.add_argument("--wt", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--reason")
    main(ap.parse_args())
