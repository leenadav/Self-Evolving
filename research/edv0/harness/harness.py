#!/usr/bin/env python3
"""DK5 harness (PLAN_DK5_HARNESS.md rev 1, CF-cleared with 6 conditions): one reviewed command per dev knockout set. Dev, R, record-only.

  harness.py preflight --edv0 DIR --set SPEC.json --scratch DIR        refuse unless head recorded, b6 = b6d, patches apply+invert, paths ok
  harness.py run       --edv0 DIR --set SPEC.json --scratch DIR [--reason TEXT]   classifier (full) + stub dev_run, both arms, ONCE per (set, tree)
  harness.py records   --edv0 DIR --set SPEC.json --scratch DIR        per-knockout rows (STAGE_TABLE schema), labels only
  harness.py append    --rows ROWS.json                               append a block to STAGE_TABLE_POOLED.json (old rows never edited)
  harness.py tally                                                    counts per column; prints the lever rule; never chooses
  harness.py --self-test

SPEC.json: {"name", "traffic", "holdout", "repo", "base", "patches": [paths] | "builtin": [names in label order]}. Knockouts are labelled
<name>:k<i> in the given order (builtin: every dev_gaps/knockouts.py knockout, listed in the order of the earlier tables).
Every row: "R, dev, burned families, not blind for any hidden use; knockout identity used offline"."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
STEP7 = os.path.join(os.path.dirname(os.path.dirname(HERE)), "step7", "STAGE_TABLE.json")
STEP7_SHA = "6d5f71762436f274071c8971c6dd45dd49622bd02a2edaf7b5475d1b0fa3f8a1"
POOLED = os.path.join(os.path.dirname(HERE), "STAGE_TABLE_POOLED.json")
RULE = os.path.join(os.path.dirname(HERE), "LEVER_RULE_rule_only.md")
SOURCES = os.path.join(os.path.dirname(HERE), "TALLY_SOURCES.json")   # which rows the tally reads (retire pointer + mapped rows)


def addendum_of(sources):
    """(path, label, sha256) of the lever-rule addendum the tally reads, COMPUTED from TALLY_SOURCES.json's "addendum" field (build
    sprint 1, PR D: the label and sha were constants and printed a stale "rev 4"). Refuses if the field or the file is missing."""
    src = json.load(open(sources))
    name = src.get("addendum")
    if not name:
        raise SystemExit("refused: %s names no addendum" % sources)
    p = os.path.join(os.path.dirname(sources), name)
    if not os.path.exists(p):
        raise SystemExit("refused: addendum %s missing" % name)
    m = re.search(r"_rev(\d+)\.md$", name)
    return p, ("addendum rev %s" % m.group(1)) if m else ("addendum %s" % name), sha_file(p)
B6D = "1296350260199aec53211715718ae61e9e7a414ab5a222fb7a3d9d656f444f9d"
B6_TRAFFIC = "/mnt/project-files/edv0/dev_traffic/traffic_dev.jsonl"
B6_HOLDOUT = "/mnt/project-files/edv0/dev_traffic/traffic_holdout.jsonl"
STATE = os.path.join(HERE, "state")
LISTING_ROOT = "/mnt/project-files"
LISTING_RE = re.compile(r"sealed|hidden|custody|e2e1_hidden_|prereg|operator_only|keyholder|heldout|falsifier", re.I)
COVERAGE = ("the mask covers file reads through the mount namespace for the listed directories; NOT CHECKED: network, /proc tricks, "
            "and any path outside the listed directories (a new hidden folder created after the listing, or a copy elsewhere)")


def mask_listing():
    """Re-taken at every run start (CF condition 4): names-only listing of LISTING_ROOT; every matching name must be on the list."""
    names = sorted(os.listdir(LISTING_ROOT))
    want = sorted(os.path.join(LISTING_ROOT, n) for n in names if LISTING_RE.search(n) or any(f in n for f in FORBIDDEN if "/" not in f))
    have = set(x.strip() for x in open(MASK_LIST) if x.startswith("/"))
    return {"listing_sha256": hashlib.sha256("\n".join(names).encode()).hexdigest(), "n_matching": len(want),
            "n_matching_not_masked": sum(1 for w in want if w not in have)}
MASK_LIST = os.path.join(HERE, "MASK_LIST.txt")
MIN_FREE_GB = 40   # DK5 run 1 was VOID on ENOSPC (7 Dec 01:2xZ); refuse to start below this


def disk_ok(scratch):
    p = os.path.abspath(scratch)
    while not os.path.exists(p):   # a scratch dir not yet created: measure the filesystem it will live on
        p = os.path.dirname(p)
    return shutil.disk_usage(p).free >= MIN_FREE_GB * 10 ** 9
MASK_SHA = "7275647f7efda90dbb3035ef008b772ad14a891d68fc5d437320549310b93708"   # pinned; a changed list is a reviewed change
LABEL = "R, dev, burned families, not blind for any hidden use; knockout identity used offline"
from harness_paths import FORBIDDEN  # noqa: E402  (shared with strace_filter.py)
OPT_KEYS_ABSENT = ("route_search", "typed_admission", "typed_exact_builds", "config_hint", "meters", "triage_group", "floor_acquire")
STAGE_MAP = {"S2": "S2 localization", "S3": "S3 operator", "S4a": "budget/cap", "S4b": "budget/cap", "S4a-sys": "budget/cap",
             "S5": "dev check", "IN-dev": "true fix in reach", "ERR": "ERR"}


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def tree_of(edv0):
    root = subprocess.run(["git", "-C", edv0, "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
    head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    tree = subprocess.run(["git", "-C", root, "rev-parse", "HEAD:research/evo/edv0"], capture_output=True, text=True, check=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", root, "status", "--porcelain", "research/evo/edv0"], capture_output=True, text=True).stdout.strip()
    return head, tree, bool(dirty)


def bad_path(p):
    s = os.path.abspath(p)
    return next((f for f in FORBIDDEN if f in s), None)


def load_spec(path):
    with open(path) as f:
        sp = json.load(f)
    for k in ("name", "traffic", "holdout", "repo", "base"):
        if k not in sp:
            raise SystemExit("spec misses " + k)
    if not sp.get("patches") and not sp.get("builtin"):
        raise SystemExit("spec needs patches or builtin")
    return sp


def ko_args(sp, edv0):
    if sp.get("patches"):
        return [x for p in sp["patches"] for x in ("--knockout-patch", p)], []
    sys.path.insert(0, edv0)
    from dev_gaps.knockouts import KNOCKOUTS
    names = list(sp["builtin"])                   # the spec's order = the labels' order (k1, k2, ...); dev_run applies all of them
    if sorted(names) != sorted(KNOCKOUTS):
        raise SystemExit("builtin list must name every dev_gaps/knockouts.py knockout (dev_run applies all of them)")
    return [x for n in names for x in ("--builtin-knockout", n)], []


# ------------------------------------------------------------------ preflight
def preflight(a, run_b6=True):
    sp = load_spec(a.set)
    head, tree, dirty = tree_of(a.edv0)
    out = {"set": sp["name"], "head": head, "edv0_tree": tree, "dirty": dirty, "checks": {}}
    fails = []
    if not disk_ok(a.scratch):
        fails.append("less than %d GB free on scratch" % MIN_FREE_GB)
    if dirty:
        fails.append("edv0 tree has uncommitted changes")
    for k in ("traffic", "holdout"):
        if bad_path(sp[k]):
            fails.append("forbidden path: %s" % k)
        if not os.path.isfile(sp[k]):
            fails.append("missing %s" % k)
    for p in sp.get("patches") or []:
        if bad_path(p):
            fails.append("forbidden patch path")
        chk = subprocess.run(["bash", "-c", 'set -e; t=$(mktemp -d); git -C "$1" archive "$2" | tar -x -C "$t"; '
                              'patch -p1 --forward --batch -s -d "$t" -i "$3"; patch -p1 -R --batch -s -d "$t" -i "$3"; '
                              'git -C "$1" archive "$2" | (u=$(mktemp -d); tar -x -C "$u"; diff -rq "$t" "$u" >/dev/null); rm -rf "$t"',
                              "x", sp["repo"], sp["base"], os.path.abspath(p)], capture_output=True, text=True)
        out["checks"]["patch:%s" % sha_file(p)[:12]] = chk.returncode == 0
        if chk.returncode:
            fails.append("a patch does not apply and invert cleanly on the base")
    if sp.get("builtin"):
        sys.path.insert(0, a.edv0)
        from dev_gaps.knockouts import KNOCKOUTS
        for n, k in sorted(KNOCKOUTS.items()):
            src = subprocess.run(["git", "-C", sp["repo"], "show", "%s:%s" % (sp["base"], k["file"])], capture_output=True, text=True).stdout
            ok = src.count(k["old"]) == 1
            out["checks"]["builtin:%d" % sorted(KNOCKOUTS).index(n)] = ok
            if not ok:
                fails.append("a builtin knockout does not apply once on the base")
    cache = os.path.join(STATE, "b6_%s.json" % tree)
    if os.path.exists(cache):
        out["b6"] = json.load(open(cache))
    elif run_b6:
        w = os.path.join(a.scratch, "hb6_%s" % tree[:12])
        subprocess.run(["rm", "-rf", w])
        env = dict(os.environ, PYTHONHASHSEED="0", GOPROXY="off", GOTOOLCHAIN="local")
        r = subprocess.run([sys.executable, "-B", "run/dev_run.py", "--work", w, "--traffic", B6_TRAFFIC, "--holdout", B6_HOLDOUT,
                            "--cand-cap", "200", "--expect-cand-cap", "200", "--expect-m1-arm", "R-label", "--repo", sp["repo"], "--base", "e5c0f90"],
                           cwd=a.edv0, env=env, capture_output=True, text=True)
        norm = os.path.join(a.scratch, "hb6_%s.norm.json" % tree[:12])
        with open(norm, "w") as f:
            subprocess.run([sys.executable, "-B", "dev_gaps/ledger_norm.py", os.path.join(w, "run.jsonl"), w], cwd=a.edv0, stdout=f)
        out["b6"] = {"rc": r.returncode, "norm_sha256": sha_file(norm), "equal_b6d": sha_file(norm) == B6D}
        os.makedirs(STATE, exist_ok=True)
        json.dump(out["b6"], open(cache, "w"), sort_keys=True)
    if not (out.get("b6") or {}).get("equal_b6d"):
        fails.append("flag-off b6 != b6d on this tree")
    out["ok"] = not fails
    out["fails"] = fails
    os.makedirs(STATE, exist_ok=True)
    json.dump(out, open(os.path.join(STATE, "preflight_%s_%s.json" % (sp["name"], tree[:12])), "w"), indent=1, sort_keys=True)
    print(json.dumps(out, sort_keys=True))
    return out


# ------------------------------------------------------------------ run
def wait_all(procs, cap_s=None):
    """Wait for every process; with a wall-clock cap (seconds from now), kill each process group still running at the cap and
    give it rc "wall_cap" (a known cost for a hang; the run is then VOID, never repaired). Returns the rcs in order."""
    import signal
    deadline = None if cap_s is None else time.time() + cap_s
    out = []
    for p in procs:
        try:
            out.append(p.wait(timeout=None if deadline is None else max(deadline - time.time(), 0.001)))
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            out.append("wall_cap")
    return out


def loop_cmd(a, sp, w, arm, ko):
    """The stub dev_run command of one arm. A patch set's knockouts MUST reach the loop (else dev_run applies the builtin set)."""
    return [sys.executable, "-B", os.path.join(HERE, "audit_wrap.py"), w + "_dev.paths.jsonl", os.path.join(a.edv0, "run", "dev_run.py"),
            "--work", w + "_dev", "--traffic", sp["traffic"], "--holdout", sp["holdout"], "--labels", arm, "--cand-cap", "64",
            "--expect-cand-cap", "64", "--need", "99", "--repo", sp["repo"], "--base", sp["base"]] + (ko if sp.get("patches") else [])   # --need 99: try every gap (scorecard setting). BUG until 7 Dec: this "+ ko" sat inside the comment, so every patch set's loop ran on the builtin (set1) knockouts


def loop_tree_mismatch(w):
    """None if the loop (w_dev/run.jsonl run_start tree) started on the classifier's D0 (w.detail.json d0_tree), else the reason."""
    try:
        d0 = json.load(open(w + ".detail.json")).get("d0_tree") or ""
        with open(os.path.join(w + "_dev", "run.jsonl")) as f:
            lt = ((json.loads(f.readline()).get("payload") or {}).get("tree")) or ""
    except (OSError, ValueError) as e:
        return "tree not checkable (%s)" % type(e).__name__
    if not d0 or not lt:
        return "tree not recorded (classifier %r, loop %r)" % (d0[:16], lt[:16])
    n = min(len(d0), len(lt))
    return None if d0[:n] == lt[:n] else "loop D0 tree %s != classifier D0 tree %s (different knockouts)" % (lt[:16], d0[:16])


def void_reason(run_jsonl):
    with open(run_jsonl) as f:
        first = json.loads(f.readline())
    p = first.get("payload") or {}
    if p.get("stage") != "run_start":
        return "no run_start"
    if p.get("threshold_search") or p.get("probe_triage"):
        return "threshold_search/probe_triage on"
    on = [k for k in OPT_KEYS_ABSENT if k in p]
    if on:
        return "opt-in keys present: %s" % on
    if p.get("cand_cap") != 64:
        return "cand_cap %r != 64" % p.get("cand_cap")
    if "stub" not in str(p.get("gate")):
        return "gate is not the stub"
    return None


def run(a):
    sp = load_spec(a.set)
    if not disk_ok(a.scratch):
        raise SystemExit("refused: less than %d GB free on scratch" % MIN_FREE_GB)
    head, tree, dirty = tree_of(a.edv0)
    pf = os.path.join(STATE, "preflight_%s_%s.json" % (sp["name"], tree[:12]))
    if not os.path.exists(pf) or not json.load(open(pf)).get("ok"):
        raise SystemExit("refused: no passing preflight for this set and tree")
    led = os.path.join(STATE, "runs.jsonl")
    prior = [json.loads(x) for x in open(led)] if os.path.exists(led) else []
    if any(r["set"] == sp["name"] and r["edv0_tree"] == tree for r in prior) and not a.reason:
        raise SystemExit("refused: this set already ran on this tree; a second run needs --reason (logged)")
    ko, _ = ko_args(sp, a.edv0)
    env = dict(os.environ, PYTHONHASHSEED="0", GOPROXY="off", GOTOOLCHAIN="local")
    rec = {"set": sp["name"], "head": head, "edv0_tree": tree, "reason": a.reason, "runs": {}}
    procs = []
    # custody by prevention (PI 22:24Z): every process runs in a private mount namespace with the mask list hidden; fail closed
    if sha_file(MASK_LIST) != MASK_SHA:
        raise SystemExit("refused: MASK_LIST.txt changed without a pinned sha (a list change needs a logged reason)")
    lst = mask_listing()
    if lst["n_matching_not_masked"]:
        raise SystemExit("refused: %d matching folder(s) in the listing are not on the mask list (a list change needs a logged reason)"
                         % lst["n_matching_not_masked"])
    gor = os.path.expanduser("~/go/pkg/mod/golang.org")
    need = [sp["traffic"], sp["holdout"], a.edv0, sp["repo"], a.scratch, gor, sys.executable] + list(sp.get("patches") or [])
    menv = dict(env, MASK_NEED=os.pathsep.join(need))

    def mask(tag):
        return [shutil.which("unshare") or "unshare", "-r", "-m", sys.executable, "-B", os.path.join(HERE, "mask_exec.py"), MASK_LIST, MASK_SHA,
                tag, "--"]
    probe = os.path.join(a.scratch, "h_%s_%s_maskprobe.json" % (sp["name"], tree[:8]))
    if subprocess.run(mask(probe) + ["true"], env=menv).returncode != 0:
        raise SystemExit("refused: the mask cannot be applied (missing path, mount failure, canary readable, sha mismatch or a needed path masked)")
    rec["subprocess_check"] = "masked: unshare -r -m + read-only tmpfs over the mask list"
    rec["mask_sha"] = MASK_SHA
    rec["mask_n"] = sum(1 for x in open(MASK_LIST) if x.startswith("/"))
    rec["mask_listing"] = lst
    rec["mask_coverage"] = COVERAGE
    rec["scratch_free_gb_at_start"] = round(shutil.disk_usage(a.scratch).free / 10 ** 9, 1)
    st = shutil.which("strace") if os.environ.get("HARNESS_STRACE") == "1" else None   # optional smoke only (it killed a tracee in dry run 3)

    def wrap(cmd, tag):
        if st:
            flt = "%s -B %s %s %s" % (sys.executable, os.path.join(HERE, "strace_filter.py"), tag, sp["holdout"])
            cmd = [st, "-f", "-qq", "-e", "trace=open,openat,execve", "-o", "|" + flt] + cmd
        return mask(tag.replace(".strace.json", ".mask.json")) + cmd
    for arm in ("supplied", "withheld"):
        w = os.path.join(a.scratch, "h_%s_%s_%s" % (sp["name"], tree[:8], arm))
        subprocess.run(["rm", "-rf", w, w + "_dev"])
        cls = [sys.executable, "-B", os.path.join(HERE, "audit_wrap.py"), w + ".paths.jsonl", os.path.join(HERE, "hc_cls.py"),
               "--edv0", a.edv0, "--work", w, "--repo", sp["repo"], "--base", sp["base"], "--traffic", sp["traffic"], "--labels", arm,
               "--cand-cap", "64", "--out", w + ".hist.json", "--detail", w + ".detail.json"] + ko
        dev = loop_cmd(a, sp, w, arm, ko)
        cls, dev = wrap(cls, w + ".strace.json"), wrap(dev, w + "_dev.strace.json")
        procs.append((arm, "classifier", subprocess.Popen(cls, cwd=a.edv0, env=dict(menv, PYTHONPATH=a.edv0), stdout=open(w + ".log", "w"), stderr=subprocess.STDOUT, start_new_session=True)))
        procs.append((arm, "dev_run", subprocess.Popen(dev, cwd=a.edv0, env=menv, stdout=open(w + "_dev.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)))
    cap_s = 60.0 * a.wall_cap_min if getattr(a, "wall_cap_min", None) else None
    rec["wall_cap_min"] = getattr(a, "wall_cap_min", None)
    for (arm, kind, p), rc in zip(procs, wait_all([p for _, _, p in procs], cap_s)):
        rec["runs"]["%s/%s" % (arm, kind)] = {"rc": rc}   # rc "wall_cap" (killed at the cap) is non-zero: the run is VOID
    for arm in ("supplied", "withheld"):
        w = os.path.join(a.scratch, "h_%s_%s_%s" % (sp["name"], tree[:8], arm))
        rj = os.path.join(w + "_dev", "run.jsonl")
        rec["runs"]["%s/dev_run" % arm]["void"] = void_reason(rj) if os.path.exists(rj) else "no ledger"
        for suf in (".paths.jsonl", "_dev.paths.jsonl"):
            hits = [json.loads(x)["path"] for x in open(w + suf)] if os.path.exists(w + suf) else []
            rec["runs"].setdefault("paths", {})["%s%s" % (arm, suf)] = {
                "opened": len(hits), "forbidden": sum(1 for h in hits if bad_path(h)),
                "holdout_opened": sum(1 for h in hits if os.path.abspath(h) == os.path.abspath(sp["holdout"]))}
            mj = w + suf.replace(".paths.jsonl", ".mask.json")
            rec["runs"].setdefault("mask", {})["%s%s" % (arm, suf.replace(".paths.jsonl", ""))] = (
                json.load(open(mj)) if os.path.exists(mj) else "NO MASK STATUS (mask not confirmed)")
            sj = w + suf.replace(".paths.jsonl", ".strace.json")
            rec["runs"].setdefault("strace", {})["%s%s" % (arm, suf.replace(".paths.jsonl", ""))] = (
                json.load(open(sj))["counts"] if os.path.exists(sj) else "not checked for subprocesses")
    tv = []
    for arm in ("supplied", "withheld"):
        w = os.path.join(a.scratch, "h_%s_%s_%s" % (sp["name"], tree[:8], arm))
        m = loop_tree_mismatch(w)
        if m:
            tv.append("%s: %s" % (arm, m))
    rec["tree_void"] = tv or None   # the loop must start on the classifier's D0 (same knockouts); else VOID (reported, never repaired)
    bad_rc = sorted(k for k, v in rec["runs"].items() if isinstance(v, dict) and "rc" in v and v["rc"] != 0)
    rec["rc_void"] = bad_rc or None   # any non-zero rc -> the run is VOID (reported, never repaired); a killed tracee also leaves a custody gap
    if st:
        ev = strace_void(rec["runs"].get("strace", {}))
        rec["strace_void"] = ev or None   # non-empty -> the run is VOID for custody (reported, never repaired)
    with open(led, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    print(json.dumps(rec, sort_keys=True))
    return rec


# ------------------------------------------------------------------ records
def s1_kind(gaps):
    sys.path.insert(0, HERE)
    import s1_census as C
    if not gaps:
        return "S1 no gap"
    single = set()
    for g in gaps:
        b, _ = C.blockers(g)
        if len(b) == 1:
            single |= b
    if "FLOOR" in single:
        return "S1 floor"
    if "SPEC" in single:
        return "S1 spec"
    return "S1 other"


def closures(edv0, devwork, changed):
    """{knockout index: [intersection sizes]} for admitted gaps, mapped by input sets."""
    sys.path.insert(0, edv0)
    from run import edv0 as E
    reps = []
    for dp, _, fs in os.walk(os.path.join(devwork, "adapter", "m1")):
        if "report.json" in fs:
            reps.append(json.load(open(os.path.join(dp, "report.json"))))
    by_key = {}
    for r in reps:
        for g in r.get("gaps", []):
            by_key[E.gap_key(g)] = set((g.get("input_cluster") or {}).get("input_ids") or [])
    out, unmapped, multi = {}, 0, 0
    for x in open(os.path.join(devwork, "run.jsonl")):
        p = (json.loads(x).get("payload") or {})
        if p.get("stage") == "attempt" and p.get("admitted"):
            ids = by_key.get(p.get("gap"))
            if ids is None:
                unmapped += 1
                continue
            hit = 0
            for i, c in enumerate(changed):
                n = len(ids & set(c))
                if n:
                    out.setdefault(i, []).append(n)
                    hit += 1
            multi += hit >= 2
    return out, unmapped, multi


def records(a):
    sp = load_spec(a.set)
    head, tree, _ = tree_of(a.edv0)
    rows, notes = {}, {"closures_on_1_input": 0, "gaps_closing_2_knockouts": 0, "unmapped_admissions": 0}
    for arm, col in (("supplied", "main"), ("withheld", "withheld")):
        w = os.path.join(a.scratch, "h_%s_%s_%s" % (sp["name"], tree[:8], arm))
        det = json.load(open(w + ".detail.json"))
        kos = det["knockouts"]
        changed = [k.get("changed_ids") or [] for k in kos]
        tm = loop_tree_mismatch(w)
        if tm:   # a loop on other knockouts cannot close these: the closed column is NOT MEASURED, never "0 closures"
            cl, un, mu = {}, 0, 0
            notes.setdefault("closures_not_measured", {})[col] = tm
        else:
            cl, un, mu = closures(a.edv0, w + "_dev", changed)
        notes["unmapped_admissions"] += un
        notes["gaps_closing_2_knockouts"] += mu
        for i, k in enumerate(kos):
            lab = "%s:k%d" % (sp["name"], i + 1)
            st = "ERR" if k.get("error") else ((k.get("best") or {}).get("stage") or "S1")
            stage = s1_kind([g for g in k.get("gaps", [])]) if st == "S1" else STAGE_MAP.get(st, st)
            if i in cl:
                stage = "closed"
                notes["closures_on_1_input"] += sum(1 for n in cl[i] if n == 1)
            rows.setdefault(lab, {"knockout": lab, "augmented": None})[col] = stage
            rows[lab].setdefault("classifier_stage", {})[col] = st
    led = os.path.join(STATE, "runs.jsonl")
    last = [r for r in ([json.loads(x) for x in open(led)] if os.path.exists(led) else []) if r["set"] == sp["name"] and r["edv0_tree"] == tree]
    out = {"set": sp["name"], "head": head, "edv0_tree": tree, "label": LABEL, "rows": [rows[k] for k in sorted(rows)], "notes": notes,
           "custody": custody(last[-1] if last else None),
           "s3_note": "S3 operator is a new stage value: older sets were not scored with it, so S3 counts are not comparable with earlier tables"}
    p = os.path.join(HERE, "out", "%s_%s_rows.json" % (sp["name"], tree[:8]))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(out, open(p, "w"), indent=1, sort_keys=True)
    print(json.dumps(out, sort_keys=True))
    return out


def custody(rec):
    """Every report says what the path check covered (CF requirement D)."""
    if not rec:
        return "no run record"
    bad = sorted(k for k, v in rec["runs"].items() if isinstance(v, dict) and "rc" in v and v["rc"] != 0)
    if rec.get("tree_void"):
        return "VOID (loop not on the classifier's D0: %s). " % "; ".join(rec["tree_void"]) + custody(dict(rec, tree_void=None))
    if bad:
        return "VOID (non-zero rc: %s). " % ", ".join(bad) + custody(dict(rec, runs={k: v for k, v in rec["runs"].items() if k not in bad}))
    py = sum(v["forbidden"] for v in rec["runs"].get("paths", {}).values())
    stv = rec["runs"].get("strace")
    if rec.get("mask_sha"):
        ms = rec["runs"].get("mask") or {}
        ok = ms and all(isinstance(v, dict) and v.get("canary") == "unreadable" and set(v.get("per_path", [])) == {"unreadable"}
                        and v.get("list_sha256") == rec["mask_sha"] for v in ms.values())
        return ("%sscratch free at start %s GB (min %d). custody by prevention: %d masked dirs (list sha %s), confirmed in %d of %d processes (canary unreadable, every masked "
                "path unreadable); listing sha %s, matching not masked %d; Python audit hook forbidden opens %d; strace %s. Coverage: %s" % (
                    "" if ok else "VOID (mask not confirmed in every process). ", rec.get("scratch_free_gb_at_start", "not recorded"), MIN_FREE_GB,
                    rec.get("mask_n", -1), rec["mask_sha"][:12],
                    sum(1 for v in ms.values() if isinstance(v, dict)), len(ms), rec["mask_listing"]["listing_sha256"][:12],
                    rec["mask_listing"]["n_matching_not_masked"], py, "smoke on" if stv and any(isinstance(v, dict) for v in stv.values()) else "not used", COVERAGE))
    if not stv:
        return "forbidden opens (Python audit hook only): %d; NOT CHECKED FOR SUBPROCESSES (Go builds etc.)" % py
    empty = strace_void(stv)
    per = "; ".join("%s: execs %s, opens %s, forbidden %s" % (k, v.get("execve"), v.get("open"), v.get("forbidden")) if isinstance(v, dict)
                    else "%s: %s" % (k, v) for k, v in sorted(stv.items()))
    head_ = ("VOID (empty strace capture: %s). " % ", ".join(empty)) if empty else ""
    return head_ + "forbidden opens: Python audit hook %d; all subprocesses via strace -f %d (opens %d, execs %d). Per process: %s" % (
        py, sum(v["forbidden"] for v in stv.values() if isinstance(v, dict)), sum(v["open"] for v in stv.values() if isinstance(v, dict)),
        sum(v["execve"] for v in stv.values() if isinstance(v, dict)), per)


def strace_void(stv):
    """CF requirement 2: a capture with 0 execs or 0 opens is a failed capture, not a pass. Returns the empty ones."""
    return sorted(k for k, v in stv.items() if not isinstance(v, dict) or not v.get("execve") or not v.get("open"))


STEP7_NOTE = ("set1 (CF 6 Dec, requirement B): step 7 said 'set1: 2 of 3 closed'. The count still holds under input-set mapping "
              "(harness dry run 2), but the attribution moved: k1 and k2 are closed, k3 is budget/cap (step 7 had k2 and k3 closed, k1 S2). "
              "The step 7 rows are kept unedited.")


def show_stage(r):
    """Classifier-stage column (CF requirement A): what the closure override hides."""
    cs = (r.get("classifier_stage") or {}).get("main")
    if cs is None:
        return r.get("main") if r.get("main") != "closed" else "not recorded (closed)"
    if cs == "S1":
        return r.get("main") if str(r.get("main", "")).startswith("S1") else "S1"
    if cs.startswith("S4"):
        return "budget/cap (%s)" % cs     # CF 03:03Z point 3: S4a-sys and S4a are different losses
    if cs == "ERR":
        return "ERR (unscored)"
    return STAGE_MAP.get(cs, cs)


def gaps(a):
    """Gap annotation for a block (CF 03:03Z point 2): knockout -> ids of the M1 gaps holding its changed inputs (supplied arm), read from
    the classifier detail. Written beside the rows; the rows themselves are never edited."""
    det = json.load(open(a.detail))
    rows = json.load(open(a.rows))
    kos = det["knockouts"]
    out = {"set": rows["set"], "edv0_tree": rows["edv0_tree"], "gaps": {}}
    for i, k in enumerate(kos):
        out["gaps"]["%s:k%d" % (rows["set"], i + 1)] = sorted(g["gap_id"] for g in k.get("gaps", []) if g.get("changed_in_gap"))
    p = os.path.join(HERE, "out", "%s_%s_gaps.json" % (rows["set"], rows["edv0_tree"][:8]))
    json.dump(out, open(p, "w"), indent=1, sort_keys=True)
    print(json.dumps(out, sort_keys=True))


# ------------------------------------------------------------------ pooled table
def load_pooled():
    if os.path.exists(POOLED):
        return json.load(open(POOLED))
    if sha_file(STEP7) != STEP7_SHA:
        raise SystemExit("step7 STAGE_TABLE.json changed: refuse")
    old = json.load(open(STEP7))
    return {"label": LABEL, "blocks": [{"name": "step7 (set1, dk2, dk3, dk4)", "source_sha256": STEP7_SHA, "notes": {"attribution": STEP7_NOTE},
                                        "rows_sha256": hashlib.sha256(json.dumps(old["rows"], sort_keys=True).encode()).hexdigest(), "rows": old["rows"]}]}


def append(a):
    pool = load_pooled()
    for b in pool["blocks"]:
        if hashlib.sha256(json.dumps(b["rows"], sort_keys=True).encode()).hexdigest() != b["rows_sha256"]:
            raise SystemExit("an old block was edited: refuse")
    new = json.load(open(a.rows))
    if any(b["name"] == new["set"] + "@" + new["edv0_tree"][:8] for b in pool["blocks"]):
        raise SystemExit("this block is already in the table: refuse")
    rows = [dict(r) for r in new["rows"]]   # classifier_stage kept (CF requirement A)
    pool["blocks"].append({"name": new["set"] + "@" + new["edv0_tree"][:8], "head": new["head"], "notes": new["notes"], "s3_note": new["s3_note"],
                           "custody": new.get("custody", "NOT CHECKED FOR SUBPROCESSES"),
                           "rows_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(), "rows": rows})
    json.dump(pool, open(POOLED, "w"), indent=1, sort_keys=True)
    print("appended", pool["blocks"][-1]["name"], len(rows))


def effective_blocks(pool, sources):
    """Pooled blocks minus the retired rows (never edited, only skipped, with a pointer) plus the harness-mapped rows.
    Returns [(name, rows, gap map)] and the pointer text. Refuses if a mapped rows file is missing (retired rows would vanish)."""
    src = json.load(open(sources)) if sources and os.path.exists(sources) else {"retire": {}, "mapped": []}
    base = os.path.dirname(HERE)
    out, ptr = [], []
    for b in pool["blocks"]:
        ret = set(src["retire"].get(b["name"], []))
        rows = [r for r in b["rows"] if r["knockout"] not in ret]
        # the augmented column has no harness-mapped source (FLOOR-1 is not a harness arm): a retired row keeps only its augmented value
        rows += [{"knockout": r["knockout"], "augmented": r["augmented"]} for r in b["rows"] if r["knockout"] in ret and r.get("augmented")]
        gp = os.path.join(HERE, "out", "%s_gaps.json" % b["name"].replace("@", "_"))
        out.append((b["name"], rows, json.load(open(gp))["gaps"] if os.path.exists(gp) else {}))
        if ret:
            ptr.append("%s: %d rows retired from the tally (kept unedited)" % (b["name"], len(ret)))
            for k in sorted(ret):
                ptr.append("    %s -> replaced by the mapped rows of set %s" % (k, k.split(":")[0]))
    for m in src["mapped"]:
        p = os.path.join(base, m)
        if not os.path.exists(p):
            raise SystemExit("refused: mapped rows file missing: %s (retired rows would have no replacement)" % m)
        d = json.load(open(p))
        gp = p.replace("_rows.json", "_gaps.json")
        out.append(("%s@%s (mapped, %s)" % (d["set"], d["edv0_tree"][:8], m), d["rows"], json.load(open(gp))["gaps"] if os.path.exists(gp) else {}))
        ptr.append("reads mapped rows: %s (sha %s)" % (m, sha_file(p)[:8]))
    return out, ptr


def components(sets):
    """Independent units (CF 03:03Z point 2): knockouts of one stage value that share any M1 gap count once (connected components)."""
    comps = []
    for s_ in sets:
        merged = set(s_)
        rest = []
        for c in comps:
            if c & merged:
                merged |= c
            else:
                rest.append(c)
        comps = rest + [merged]
    return len(comps)


def tally(a):
    pool = load_pooled()
    blocks, ptr = effective_blocks(pool, SOURCES)
    t, by_gap, unscored, ann = {}, {}, {}, {}
    for bname, brows, gmap in blocks:
        b = {"name": bname, "rows": brows}
        ann[b["name"]] = "gap ids recorded" if gmap else "no gap ids (counted per knockout; never cite as by gap)"
        for r in b["rows"]:
            for col, v in (("main", r.get("main")), ("main_classifier_stage", show_stage(r)), ("withheld", r.get("withheld")),
                           ("augmented", r.get("augmented"))):
                if not v:
                    continue
                if str(v).startswith("ERR"):     # CF 03:03Z point 4: ERR is unscored, never a loss at any stage
                    unscored.setdefault(col, {})[v] = unscored.setdefault(col, {}).get(v, 0) + 1
                    continue
                t.setdefault(col, {})[v] = t.setdefault(col, {}).get(v, 0) + 1
                gs = frozenset((b["name"].split("@")[0], g) for g in gmap.get(r["knockout"], []))
                by_gap.setdefault(col, {}).setdefault(v, []).append(gs or frozenset([(b["name"], r["knockout"])]))
    by_gap = {c: {v: components(u) for v, u in d.items()} for c, d in by_gap.items()}
    print("MAIN, two columns side by side (CF requirement A):")
    print("  %-28s %-28s %s" % ("knockout", "main (closure override)", "main_classifier_stage"))
    for bname, brows, _ in blocks:
        for r in brows:
            if "main" not in r:
                continue
            mv = r.get("main")
            if mv == "closed" and (r.get("classifier_stage") or {}).get("main"):
                mv = "closed (classifier stage %s)" % r["classifier_stage"]["main"]   # CF 03:08Z point 2
            print("  %-36s %-36s %s" % (r["knockout"], mv, show_stage(r)))
    add_path, add_label, add_sha = addendum_of(SOURCES)
    print("Rows read (%s, %s sha %s; sources sha %s):" % (add_label, os.path.basename(add_path), add_sha[:8], sha_file(SOURCES)[:8]))
    for x in ptr:
        print("  " + x)
    print("ERR rows (excluded from every count): %s" % (", ".join(r["knockout"] for _, br, _ in blocks for r in br
                                                                 if str(r.get("main", "")).startswith("ERR")) or "none"))
    print("The lever rule is read on the 'main' (closure-override) column, as written. 'main_classifier_stage' is shown so a reader sees "
          "the stage a closure hid. If the two columns give different picks, the PI decides with the CF's review.")
    print(json.dumps({"label": LABEL, "tally": t, "tally_by_gap": by_gap,
                      "tally_by_gap_definition": "connected units: rows with the same stage value that share any M1 gap count once; applies "
                                                 "only to blocks with gap ids; rows of blocks without gap ids count one per knockout", "unscored": unscored, "gap_annotation": ann, "block_notes": {b["name"]: b.get("notes") for b in pool["blocks"]},
                      "custody": {b["name"]: b.get("custody", "step 7: not checked for subprocesses") for b in pool["blocks"]},
                      "lever_rule_sha256": sha_file(RULE),
                      "addendum": os.path.basename(add_path), "addendum_sha256": add_sha}, indent=1, sort_keys=True))
    print(open(RULE).read())
    print("This tool prints counts only. It does not choose a lever.")


def self_test():
    import tempfile
    assert bad_path("/mnt/project-files/e2e1_hidden_0000000000/x") and not bad_path("/x/dk4.jsonl")
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "run.jsonl")
        base = {"stage": "run_start", "threshold_search": False, "probe_triage": False, "cand_cap": 64, "gate": "gate: stub (not isolated)"}
        for extra, want in (({}, None), ({"meters": True}, "opt"), ({"cand_cap": 200}, "cand_cap"), ({"threshold_search": True}, "threshold")):
            with open(p, "w") as f:
                f.write(json.dumps({"payload": dict(base, **extra)}) + "\n")
            v = void_reason(p)
            assert (v is None) if want is None else (v and want in v), (extra, v)
    # s1 split on planted gaps
    floor_gap = {"ev": {"n_samples": 3, "spec_supports": True, "has_structure": True}, "census": {"n_labelled": 3, "top_label_count": 3}}
    spec_gap = {"ev": {"n_samples": 30, "spec_supports": False, "has_structure": True}, "census": {"n_labelled": 0}}
    assert s1_kind([floor_gap]) == "S1 floor" and s1_kind([spec_gap]) == "S1 spec" and s1_kind([]) == "S1 no gap"
    assert s1_kind([spec_gap, floor_gap]) == "S1 floor"
    assert strace_void({"a": {"execve": 0, "open": 5, "forbidden": 0}, "b": {"execve": 3, "open": 9, "forbidden": 0}, "c": "x"}) == ["a", "c"]
    assert custody({"runs": {"paths": {}, "strace": {"a": {"execve": 0, "open": 0, "forbidden": 0}}}}).startswith("VOID")
    # PR D: the tally's addendum label and sha are computed from the sources file
    with tempfile.TemporaryDirectory() as d:
        sp = os.path.join(d, "TALLY_SOURCES.json")
        with open(os.path.join(d, "LEVER_RULE_addendum_rev7.md"), "w") as f:
            f.write("x\n")
        json.dump({"addendum": "LEVER_RULE_addendum_rev7.md"}, open(sp, "w"))
        ap_, lab, sh = addendum_of(sp)
        assert lab == "addendum rev 7" and sh == hashlib.sha256(b"x\n").hexdigest(), (lab, sh)
        json.dump({}, open(sp, "w"))
        try:
            addendum_of(sp)
            raise AssertionError("no addendum field must refuse")
        except SystemExit:
            pass
    print("self-test ok: forbidden paths, void rules, S1 split, empty strace capture voids, computed addendum label")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--edv0")
    ap.add_argument("--set")
    ap.add_argument("--scratch")
    ap.add_argument("--reason")
    ap.add_argument("--wall-cap-min", type=float, help="run: wall-clock cap in minutes; processes still running are killed and the run is VOID")
    ap.add_argument("--rows")
    ap.add_argument("--detail")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    {"preflight": preflight, "run": run, "records": records, "append": append, "tally": tally, "gaps": gaps}[a.cmd](a)


if __name__ == "__main__":
    main()
