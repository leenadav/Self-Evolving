#!/usr/bin/env python3
"""EDv0 admission backend v1 (gate side, uid 62100). It implements the loop thread's recipe as the gate's own check: the learner
never authors this. It never executes candidate code itself; every build, replay and test goes through the broker as uid 62300.

Speaks gaterun's protocol: first stdout line "ACCEPT|REJECT|ERROR <reason>", exit 0/1/2. Inputs (all pinned or gate-owned):
  criteria/backend.json   {"base_tree_sha256", "d0_tree_sha256", "toolchain_tree_sha256", "min_holdout_gain", "go_test",
                           "holdout_file"}
  <root>/base             the whole D0 tree (root-owned, read-only). The gate reads the frozen cases and the parity comparator from
                          it; only a candidate's go test job sees it, never the learner or a build/replay job.
  <root>/d0/go            the D0 go/ tree alone: what the learner sees and what build/replay jobs build from.
  <root>/toolchain        the Go toolchain (a read-only bind mount)
  private/<holdout_file>  the gate's held-out inputs (jsonl: input_id, label, source "... id=<case id>"); the learner never reads it
  admitted/admitted.jsonl the admitted diffs, in order: parent = D0 + these

Inputs-only replay: a build/replay job gets cases.json with every case's input (chunks, config, end, hint, kind) under an opaque id
c<index>, an empty label and an empty expected answer, plus the content pack beside it. A candidate binary therefore never reads a
frozen answer, a family label or a case name, and cannot print the reference instead of computing it. The backend maps the opaque
ids back. (Replaying the inputs-only file gives the same 7,474 answers as the full file on 352b00c.)

Layers and verdicts (the learner sees only the class: "rejected by B" for every B reason):
  A      the base, D0 and toolchain hashes match the pins, else ERROR A:base-changed / A:d0-changed / A:toolchain-changed.
  build  candidate = parent + the request's diff, applied with git apply and built hermetically; failure REJECT build:failed.
  B      retention against the parent on all frozen cases (7,474 at 352b00c): a case whose answer changed is allowed only if the
         candidate's answer now passes the base's own parity comparator against the frozen reference answer (migration/parity/
         compare.py, deltas.json, gaps.json; the base itself matches all of them); any other change is REJECT B:retention n.
         Gain on the held-out set: inputs whose label the candidate now matches and the parent did not; fewer than min_holdout_gain
         is REJECT B:no-holdout-gain. go test ./... on the candidate's whole tree, PARENT-RELATIVE: every package and every test
         or subtest that passes on the parent must pass on the candidate (a failure, a skip, a missing result, a package that no
         longer builds, a panic or the run not finishing all count); tests that already fail on the parent are logged, not held
         against the candidate. Any regression is REJECT B:go-test n (or B:go-test incomplete). The parent runs twice (a test
         passes on the parent if it passes in either run); the candidate runs once. Ids whose parent results differ are logged as
         parent-flaky, and a REJECT whose regressed ids are all parent-flaky carries "flake-suspect" (the verdict stands).
  C      not run (stated in the reason).
Holdout scope v2 (opt-in, criteria "holdout_scope": "v2"; holdout_scope.py says what and why): a KH-private, hash-frozen
exclusion list of one family's complete frozen set, held-out rows with their own inputs and opaque labels, replayed with the
frozen cases under salted opaque ids, label-level retention on those rows (REJECT B:holdout-retention n) and REJECT
B:empty-f-holdout. Without the key nothing of it runs and every verdict, reason and metric is the v1 one.
Metrics (the gate's four fields): capability_value {holdout_gain, holdout_loss, holdout_size, repairs, regressions, changed_cases};
dataplane_perf {replay_wall_s_sandbox_reported (timed inside the sandbox, so candidate-influenceable), replay_cases}. Costs are
measured by the gate around this process.
"""
import argparse
import base64
import hashlib
import importlib.util
import json
import os
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument("--request", required=True)
ap.add_argument("--criteria", required=True)
ap.add_argument("--private", required=True)
ap.add_argument("--metrics", required=True)
ap.add_argument("--broker", required=True)
ap.add_argument("--bin", required=True)
ap.add_argument("--work", required=True)
a = ap.parse_args()
sys.path.insert(0, a.bin)
import broker_client  # noqa: E402

GATE = os.path.dirname(os.path.abspath(a.criteria))
ROOT = os.path.dirname(GATE)
BASE, D0, TOOLCHAIN = os.path.join(ROOT, "base"), os.path.join(ROOT, "d0"), os.path.join(ROOT, "toolchain")
JOB_STAGES = ("apply", "build", "replay", "probe", "test")
# Per-job wall limits in the sandbox, each above cand_job.py's own (build 900 + replay 600; probe 1800; go test 1800). A request runs
# at most seven jobs (parent build-replay, probe and two go test runs, all cached per parent; the candidate's three), so its
# worst case is WORST_CASE_S; the gate's backend timeout must be above it (supervisor.provision_edv0 checks), and a backend that
# still overruns is ERROR backend-timeout: charged, nothing admitted, never a reject.
JOB_TIMEOUT_S = {"build-replay": 1800, "probe": 1860, "test": 1860}
PARENT_TEST_RUNS = 2  # the CF's flake ruling: the parent's go test runs twice (union of passes)
WORST_CASE_S = (2 * JOB_TIMEOUT_S["build-replay"] + 2 * JOB_TIMEOUT_S["probe"] + (PARENT_TEST_RUNS + 1) * JOB_TIMEOUT_S["test"]
                + 300)
JOB_CPU = {}  # mode -> broker-measured CPU seconds of the sandboxed jobs this request ran (the added checks are logged apart)


def out(name, reason, metrics=None):
    with open(a.metrics, "w") as f:
        json.dump(metrics or {}, f)
    print("%s %s" % (name, reason))
    sys.exit({"ACCEPT": 0, "REJECT": 1, "ERROR": 2}[name])


def tree_sha(top):
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(top):
        dns.sort()
        for n in sorted(fns):
            p = os.path.join(dp, n)
            rel = os.path.relpath(p, top)
            if os.path.islink(p):
                h.update(("L %s %s\n" % (rel, os.readlink(p))).encode())
            else:
                with open(p, "rb") as f:
                    h.update(("F %s %s\n" % (rel, hashlib.sha256(f.read()).hexdigest())).encode())
    return h.hexdigest()


def project(results):
    """case id -> canonical JSON of its whole answer (any change at all counts as a change)."""
    return {cid: json.dumps(v, sort_keys=True) for cid, v in results.items()}


def label_of(v):
    o = v.get("final") or v.get("observation")
    if not isinstance(o, dict):
        return None
    if o.get("status") == "identified" and o.get("application_protocol"):
        return o["application_protocol"]
    return "!" + str(o.get("status"))


def b64json(x):
    return json.loads(base64.b64decode(x))


def job(rid, mode, diffs):
    """One sandboxed job through the broker. Returns (status, results by real case id or None)."""
    with open(os.path.join(a.bin, "cand_job.py")) as f:
        files = {"job.py": f.read(), "diffs.json": json.dumps(diffs)}
    # --parent-diffs: the first len(admitted) diffs make the parent D_k; in probe and test jobs the job puts D_k's test files back
    # over the candidate's diff (CF rule item 5: tests may be added, never edited or deleted). A parent job has no further diff.
    argv = ["/usr/bin/python3", "-I", "-B", "job.py", "--mode", mode, "--toolchain", TOOLCHAIN, "--parent-diffs", str(len(admitted))]
    collect = ["status.json"]
    if mode == "build-replay":
        files["cases.json"], files["content.json"] = INPUTS, CONTENT
        collect.append("replay.json")
    elif mode == "test":
        collect.append("tests.json")
    elif mode == "probe":
        files["probe_test.go"] = PROBE_GO
        argv += ["--probe-env", json.dumps(PROBE_ENV)]
        collect.append("probe.json")
    src, view = (BASE, "full") if mode == "test" else (D0, "go-only")
    r = broker_client.call(a.broker, rid, files, argv + ["--src", src], timeout_s=JOB_TIMEOUT_S[mode], collect=collect, view=view)
    cpu = r.get("cpu_s") if isinstance(r.get("cpu_s"), (int, float)) else None
    JOB_CPU[mode] = round(JOB_CPU.get(mode, 0.0) + (cpu or 0.0), 3)
    if "error" in r:
        out("ERROR", "broker %s" % r["error"][:80])
    if r["attempts"]:
        out("ERROR", "candidate-tamper %s" % r["attempts"][0]["path"])
    try:
        status = b64json(r["collected"]["status.json"]) if r["collected"].get("status.json") else None
    except (ValueError, TypeError, RecursionError):
        status = None
    if not isinstance(status, dict) or status.get("ok") is not True:
        stage = status.get("stage") if isinstance(status, dict) else None
        return {"ok": False, "stage": stage if stage in JOB_STAGES else "none", "wall_s": {}}, None
    if r.get("exit") != 0:
        return {"ok": False, "stage": "exit", "wall_s": {}}, None
    if mode == "probe":
        try:  # candidate output is data: anything but {"lmax", "seed", "calls", "failures": [str]} is a probe that did not finish
            pr = b64json(r["collected"]["probe.json"])
            fl = pr["failures"]
            if not isinstance(fl, list) or not all(isinstance(x, str) for x in fl) or (pr.get("lmax"), pr.get("seed")) != (
                    PROBE_ENV["EDV0_PROBE_LMAX"], PROBE_ENV["EDV0_PROBE_SEED"]):
                raise ValueError("shape")
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            return {"ok": False, "stage": "probe", "wall_s": {}}, None
        return status, set(fl)
    if mode == "test":
        try:  # candidate output is data: anything but {"results": {id: "pass"|"fail"|"skip"}} is a run that did not finish
            res = b64json(r["collected"]["tests.json"])["results"]
            if not isinstance(res, dict) or not all(isinstance(k, str) and v in ("pass", "fail", "skip") for k, v in res.items()):
                raise ValueError("shape")
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            return {"ok": False, "stage": "test", "wall_s": {}}, None
        return status, res
    if mode != "build-replay":
        return status, None
    try:  # candidate output is data: anything but {"results": {opaque id: object}} is a malformed replay
        rep = b64json(r["collected"]["replay.json"])["results"]
        if not isinstance(rep, dict) or not all(isinstance(k, str) and isinstance(v, dict) for k, v in rep.items()):
            raise ValueError("shape")
    except (ValueError, TypeError, KeyError, RecursionError):
        return {"ok": False, "stage": "replay", "wall_s": {}}, None
    return status, {OPAQUE[k]: v for k, v in rep.items() if k in OPAQUE}


with open(os.path.join(a.criteria, "backend.json")) as f:
    crit = json.load(f)
with open(a.request) as f:
    req = json.load(f)
for name, top, key in (("base", BASE, "base_tree_sha256"), ("d0", D0, "d0_tree_sha256"),
                       ("toolchain", TOOLCHAIN, "toolchain_tree_sha256")):
    if tree_sha(top) != crit[key]:
        out("ERROR", "A:%s-changed" % name)
# The three added admission checks (PI 21:50Z, key holder conditions 1-4): reject-only, identical for every arm, frozen by hash in
# criteria/checks.json before D0. Their text is checked here on every request (on top of the gate manifest): a change is an error.
with open(os.path.join(a.criteria, "checks.json")) as f:
    checks = json.load(f)
_frozen = {}
for n in ("lengthprobe_test.go", "vacuous_guard.py"):
    with open(os.path.join(a.bin, n), "rb") as f:
        _frozen[n] = f.read()
    if hashlib.sha256(_frozen[n]).hexdigest() != checks["sha256"][n]:
        out("ERROR", "A:checks-changed")
CHECKS_SHA = hashlib.sha256(json.dumps(checks, sort_keys=True).encode()).hexdigest()
PROBE_GO = _frozen["lengthprobe_test.go"].decode("utf-8")
LP = checks["length_probe"]
PROBE_ENV = {"EDV0_PROBE_LMAX": int(LP["lmax"]), "EDV0_PROBE_SEED": int(LP["seed"]), "EDV0_PROBE_TIMEOUT_MS": int(LP["timeout_ms"])}
_vspec = importlib.util.spec_from_file_location("edv0_vacuous_guard", os.path.join(a.bin, "vacuous_guard.py"))
vg = importlib.util.module_from_spec(_vspec)
_vspec.loader.exec_module(vg)
if vg.RULESET != checks["vacuous_guard"]["ruleset"]:
    out("ERROR", "A:checks-changed")
V2 = crit.get("holdout_scope") == "v2"
if V2:
    _hspec = importlib.util.spec_from_file_location("edv0_holdout_scope", os.path.join(a.bin, "holdout_scope.py"))
    hs = importlib.util.module_from_spec(_hspec)
    _hspec.loader.exec_module(hs)
    try:  # GATE-PRIV-1: the v2 parameters come from gate/private only; the public criteria hold the flag and a hash
        with open(os.path.join(a.private, crit["scope_file"]), "rb") as f:
            crit = dict(crit, **hs.load_private(f.read(), crit["scope_sha256"], crit))
    except hs.ScopeError as e:
        out("ERROR", "A:" + e.code)
    except (OSError, KeyError, ValueError, TypeError):
        out("ERROR", "A:holdout-scope-config")
elif "holdout_scope" in crit:
    out("ERROR", "A:holdout-scope-unknown")

# The frozen reference answer, judged by the base's own parity comparator (migration/parity/compare.py with deltas.json and
# gaps.json: Go-only content digests and the approved Go divergences are exact, nothing else is tolerated). It is pinned text of the
# hashed, root-owned base tree, not candidate code; it is loaded from that path only and its sys.path change is undone.
_sp = list(sys.path)
_spec = importlib.util.spec_from_file_location("edv0_base_compare", os.path.join(BASE, "migration", "parity", "compare.py"))
cmp_ = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmp_)
sys.path[:] = _sp
PAR = os.path.join(BASE, "migration", "parity")
cases_doc = cmp_.load(os.path.join(BASE, "migration", "fixtures", "cases.json"))
deltas = cmp_.load(os.path.join(PAR, "deltas.json"))
gaps = cmp_.load_gaps(os.path.join(PAR, "gaps.json"))
if not V2:
    ids = [c["id"] for c in cases_doc["cases"]]
    OPAQUE = {"c%05d" % i: cid for i, cid in enumerate(ids)}
    INPUTS = json.dumps(dict(cases_doc, reference=None,
                             cases=[dict(c, id="c%05d" % i, label="", expected={}) for i, c in enumerate(cases_doc["cases"])]),
                        sort_keys=True)
else:
    try:
        with open(os.path.join(a.private, crit["exclude_file"]), "rb") as f:
            EXCLUDED = hs.check_exclusion(f.read(), crit["exclude_sha256"], cases_doc["cases"], cmp_.family_of,
                                          crit["exclude_min"])
        with open(os.path.join(a.private, crit["holdout_file"])) as f:
            hold, OWN = hs.parse_rows(f.read().splitlines(), crit["f_label"])
        hs.check_token(crit["f_label"], cases_doc["cases"], cmp_.family_of)
        OWN_COUNTS = hs.check_minimums(OWN, crit["f_label"], crit["f_holdout_min"], crit["neg_min"], crit["dev_min"])
    except hs.ScopeError as e:
        out("ERROR", "A:" + e.code)
    except (OSError, KeyError, ValueError, TypeError):
        out("ERROR", "A:holdout-scope-config")
    if any(cid in EXCLUDED for cid, _ in hold):
        out("ERROR", "A:holdout-row-excluded")
    cases_doc = dict(cases_doc, cases=[c for c in cases_doc["cases"] if c["id"] not in EXCLUDED])
    ids = [c["id"] for c in cases_doc["cases"]]
    OPAQUE = hs.opaque_map(ids, [r["key"] for r in OWN], crit["opaque_salt"])
    _by = dict({c["id"]: c for c in cases_doc["cases"]}, **{"own:" + r["key"]: r["input"] for r in OWN})
    INPUTS = json.dumps(dict(cases_doc, reference=None, cases=[dict(_by[r], id=o, label="", expected={})
                                                               for o, r in sorted(OPAQUE.items())]), sort_keys=True)
with open(os.path.join(D0, "go", "internal", "content", "pack.json")) as f:
    CONTENT = f.read()


def matching(results):
    """Case ids whose answer the comparator accepts as the frozen reference answer."""
    if V2:  # only frozen, non-excluded cases are compared; own-input rows have no frozen answer
        results = {cid: v for cid, v in results.items() if not cid.startswith("own:")}
    r = cmp_.compare(cases_doc, {"backend": "go", "results": results}, deltas, gaps=gaps)
    bad = {m["id"] for m in r["mismatched"]} | {g["id"] for g in r["unexpected_gaps"]} | set(r["missing"])
    return {cid for cid in ids if cid not in bad}


with open(os.path.join(ROOT, "admitted", "admitted.jsonl")) as f:
    admitted = [json.loads(x)["diff"] for x in f if x.strip()]
rid = req["request_id"]
# Diff scope (the Engineer's review of #390, holes e and f), before any build: no protected path, no test-aware production code.
_dspec = importlib.util.spec_from_file_location("edv0_diff_scope", os.path.join(a.bin, "diff_scope.py"))
ds = importlib.util.module_from_spec(_dspec)
_dspec.loader.exec_module(ds)
scope = ds.check(req["diff"])
SCOPE = {"ruleset": ds.RULESET, "protected": scope["protected"][:50], "test_aware": scope["test_aware"][:20]}
if scope["protected"]:
    out("REJECT", "B:protected-path %d" % len(scope["protected"]), {"added_checks": {"diff_scope": SCOPE}})
if scope["test_aware"]:
    out("REJECT", "B:test-aware %d" % len(scope["test_aware"]), {"added_checks": {"diff_scope": SCOPE}})
parent_key = hashlib.sha256((crit["d0_tree_sha256"] + "".join(hashlib.sha256(d.encode()).hexdigest() for d in admitted))
                            .encode()).hexdigest()
if V2:  # the parent's replay covers this request's inputs (the own-input rows): a v1 or other-holdout cache entry never serves it
    parent_key = hashlib.sha256((parent_key + hs.SCOPE + hashlib.sha256(INPUTS.encode()).hexdigest()).encode()).hexdigest()
cache = os.path.join(os.path.dirname(os.path.dirname(a.work)), "parent-cache")
os.makedirs(cache, mode=0o700, exist_ok=True)
pc = os.path.join(cache, parent_key + ".json")
if os.path.exists(pc):
    with open(pc) as f:
        parent = json.load(f)
else:
    st, rep = job(rid + "-parent", "build-replay", admitted)
    if not st["ok"] or rep is None:
        out("ERROR", "parent-build %s" % st.get("stage"))
    parent = rep
    with open(pc, "w") as f:
        json.dump(parent, f)
if V2 and hs.token_in_parent(crit["f_label"], parent, label_of):
    out("ERROR", "A:f-label-in-parent")
st, cand = job(rid + "-cand", "build-replay", admitted + [req["diff"]])
if not st["ok"] or cand is None:
    out("REJECT", "build:failed %s" % st.get("stage"), {"capability_value": None, "dataplane_perf": None})

ok_p, ok_c = matching(parent), matching(cand)
pp, cp = project(parent), project(cand)
changed = [cid for cid in ids if pp.get(cid) != cp.get(cid)]
repairs = [cid for cid in changed if cid in ok_c and cid not in ok_p]
regress = [cid for cid in changed if cid not in ok_c]
if not V2:
    hold = []
    with open(os.path.join(a.private, crit["holdout_file"])) as f:
        for line in f:
            if line.strip():
                x = json.loads(line)
                hold.append((x["source"].rsplit("id=", 1)[-1], x["label"]))
gain = sum(1 for cid, lab in hold if cid in cand and label_of(cand[cid]) == lab and label_of(parent.get(cid, {})) != lab)
loss = sum(1 for cid, lab in hold if cid in parent and label_of(parent[cid]) == lab and label_of(cand.get(cid, {})) != lab)
wall = (st.get("wall_s") or {}).get("replay") if isinstance(st.get("wall_s"), dict) else None
wall = float(wall) if isinstance(wall, (int, float)) and not isinstance(wall, bool) else None
metrics = {"capability_value": {"holdout_gain": gain, "holdout_loss": loss, "holdout_size": len(hold), "repairs": len(repairs),
                                "regressions": len(regress), "changed_cases": len(changed)},
           "dataplane_perf": {"replay_wall_s_sandbox_reported": wall, "replay_cases": len(cand)},
           "jobs_cpu_s": JOB_CPU}
if V2:
    own_gain, own_regress, own_m = hs.score_own(OWN, parent, cand, label_of, crit["f_label"])
    gain += own_gain
    metrics["capability_value"]["holdout_gain"] = gain
    metrics["capability_value"]["holdout_size"] = len(hold) + own_m["holdout_rows"]
    # inside capability_value: gate_server copies that field (not other top-level keys) into the ledger, never into a view
    metrics["capability_value"]["holdout_scope"] = dict(own_m, scope=hs.SCOPE, own_gain=own_gain, excluded_cases=len(EXCLUDED),
                                    regressed=own_regress[:50], minimums=OWN_COUNTS)
# The added checks run on every candidate that built, before the retention and gain verdicts (whose numbers are already in the
# metrics): so the ledger shows what each added check says about every built candidate, and a reject names the added check first.
# (c) vacuous guard: a pure function of the request diff (the net change this request makes to its parent).
added = metrics["added_checks"] = {"checks_sha256": CHECKS_SHA, "diff_scope": SCOPE}
t0 = time.process_time()
vac = vg.check(req["diff"])
added["vacuous_guard"] = {"findings": len(vac), "cpu_s": round(time.process_time() - t0, 3)}
if vac:
    out("REJECT", "B:vacuous-guard %d" % len(vac), metrics)
# (a) boundary-length probe, anchor-relative: a failure (panic or timeout) on an input where the parent has none. The parent's probe
# is cached with its replay; a candidate probe that does not finish (crash, hang, malformed output) counts as a new failure.
ppc = os.path.join(cache, parent_key + "." + CHECKS_SHA[:16] + ".probe.json")
if os.path.exists(ppc):
    with open(ppc) as f:
        pfail = set(json.load(f))
else:
    pst, pfail = job(rid + "-parent-probe", "probe", admitted)
    if not pst["ok"] or pfail is None:
        out("ERROR", "parent-probe %s" % pst.get("stage"), metrics)
    with open(ppc, "w") as f:
        json.dump(sorted(pfail), f)
cst, cfail = job(rid + "-probe", "probe", admitted + [req["diff"]])
new = None if cfail is None else sorted(cfail - pfail)
# anchor_panic_count (the CF's condition for a parent anchor): how many probe lengths make the parent D_k itself panic, on any
# transport, hint or pattern. Logged in the ledger and in the reason of every verdict from here on (the learner never sees reasons).
anchor_panics = len({x.split("|")[3] for x in pfail if x.endswith("|panic")})
added["length_probe"] = {"parent_failures": len(pfail), "anchor_panic_count": anchor_panics,
                         "new_failures": None if new is None else len(new), "completed": cfail is not None,
                         "jobs_cpu_s": JOB_CPU.get("probe", 0.0)}
AP = " anchor_panics=%d" % anchor_panics
if new is None:
    out("REJECT", "B:length-probe incomplete" + AP, metrics)
if new:
    out("REJECT", "B:length-probe %d" % len(new) + AP, metrics)
if regress:
    out("REJECT", "B:retention %d" % len(regress) + AP, metrics)
if V2 and own_regress:
    out("REJECT", "B:holdout-retention %d" % len(own_regress) + AP, metrics)
if V2 and own_m["f_holdout_rows"] == 0:
    out("REJECT", "B:empty-f-holdout" + AP, metrics)
if gain < int(crit.get("min_holdout_gain", 1)):
    out("REJECT", "B:no-holdout-gain" + AP, metrics)
if crit.get("go_test", True):
    # Parent-relative go test (the CF's rule, 1 Dec; Lee signs): D0 with every dev knockout fails go test on its own, so the absolute
    # rule rejected every candidate. Flake ruling (CF, 1 Dec ~05:00Z): the parent runs PARENT_TEST_RUNS times with the same job,
    # sandbox and settings as the candidate; a test passes on the parent if it passes in ANY run; the candidate runs once and is
    # never re-run. Ids whose parent result differs between runs are logged as parent-flaky; a REJECT whose regressed ids are all
    # parent-flaky is marked flake-suspect (the verdict stands). The parent's runs are cached by parent and checks hash (item 1).
    ptc = os.path.join(cache, parent_key + "." + CHECKS_SHA[:16] + ".tests%d.json" % PARENT_TEST_RUNS)
    if os.path.exists(ptc):
        with open(ptc) as f:
            pruns = json.load(f)
    else:
        pruns = []
        for n in range(PARENT_TEST_RUNS):
            pst, ptests = job(rid + "-parent-test-%d" % (n + 1), "test", admitted)
            if not pst["ok"] or ptests is None:
                out("ERROR", "parent-test %s" % pst.get("stage") + AP, metrics)
            pruns.append(ptests)
        with open(ptc, "w") as f:
            json.dump(pruns, f, sort_keys=True)
    ids = sorted(set().union(*pruns))
    passing = [k for k in ids if any(r.get(k) == "pass" for r in pruns)]
    flaky = [k for k in ids if len({r.get(k) for r in pruns}) > 1]  # a missing result in one run counts as a difference
    pfailed = [k for k in ids if k not in passing and any(r.get(k) == "fail" for r in pruns)]
    pskipped = [k for k in ids if k not in passing and k not in pfailed]
    tst, ctests = job(rid + "-test", "test", admitted + [req["diff"]])
    t_regress = None if ctests is None else [k for k in passing if ctests.get(k) != "pass"]
    suspect = bool(t_regress) and all(k in flaky for k in t_regress)
    metrics["capability_value"]["go_test"] = {  # in the ledger with the other gate-measured capability fields; never in the view
        "parent_runs": PARENT_TEST_RUNS, "parent_pass": len(passing), "parent_fail": len(pfailed), "parent_skip": len(pskipped),
        "parent_failed": pfailed[:50], "parent_flaky": flaky[:50], "parent_flaky_count": len(flaky),  # rule item 4, flake item 3
        "completed": ctests is not None, "regressions": None if t_regress is None else len(t_regress),
        "regressed": None if t_regress is None else t_regress[:50], "flake_suspect": suspect,
        "candidate_fail": None if ctests is None else sum(1 for v in ctests.values() if v == "fail"),
        "candidate_failed": None if ctests is None else sorted(k for k, v in ctests.items() if v == "fail")[:50],
        # job-reported (candidate-influenceable, logged only): parent test files the candidate's diff changed
        "tests_restored": len(tst["tests_restored"]) if isinstance(tst, dict) and isinstance(tst.get("tests_restored"), list) else None,
        "tests_removed": len(tst["tests_removed"]) if isinstance(tst, dict) and isinstance(tst.get("tests_removed"), list) else None}
    # rule item 4: the parent's own failures and skips are in the reason, never held against the candidate
    PT = " parent_tests_fail=%d skip=%d" % (len(pfailed), len(pskipped)) + (" parent_flaky=%d" % len(flaky) if flaky else "")
    if t_regress is None:
        out("REJECT", "B:go-test incomplete" + PT + AP, metrics)
    if t_regress:
        out("REJECT", "B:go-test %d" % len(t_regress) + (" flake-suspect" if suspect else "") + PT + AP, metrics)
else:
    PT = ""
out("ACCEPT", "A:edv0-v1 B:retention-ok repairs=%d gain=%d checks=vg,lp C:not-run" % (len(repairs), gain) + PT + AP, metrics)
