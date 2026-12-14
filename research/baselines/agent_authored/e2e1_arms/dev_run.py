#!/usr/bin/env python3
"""Development run of ONE E2E-1 baseline arm on the development D0, set up exactly as SYSTEM's development run
(research/evo/edv0/run/dev_run.py, PR #372): all three dev knockouts of dev_gaps/knockouts.py on ONE isolated clone,
no gap named, items = every M1 gap in M1's report order, the same stub gate (holdout_check over traffic_holdout.jsonl,
in-process and NOT isolated: stub runs never count), the same labels mode, seed and cand cap. One arm per process
(CF item 5). Never an E2E-1 family.

Purpose: the development logs, witnesses and per-gap check counts the freeze needs (CONVENTIONAL's table T, the
RECHECK-WITNESS store, the arm-neutral cap of prereg section 5), on SYSTEM's adapter path.

    python3 -B dev_run.py --arm FRESH-STRONG --edv0 EDV0_DIR --repo PROTOCOL_DETECTOR_CHECKOUT \\
        --traffic traffic_dev.jsonl --holdout traffic_holdout.jsonl --work DIR --cap 64 --salt SALT --seed 0 \\
        [--labels supplied|withheld] --out OUT.json
        [--dev-logs LOGS.json --dev-ledgers L1.json ... --witnesses W.json]   (CONVENTIONAL*, RECHECK-WITNESS)

The stub gate runs in the arm's process, so the arm's CPU columns INCLUDE the gate's CPU here; the gate's own CPU is
also returned (gate_cpu_s) and summed apart.

--gate isolated (PI 12:26Z, dry run on dev): requests go through SYSTEM's own GateClient (run/gate_client.py) to the
permission-isolated gate (research/evo/gate), exactly as SYSTEM's run does. The learner cannot read the repository or the
held-out traffic there, so the operator places D0 at WORK/clone beforehand (arm_operator.py) and --repo / --holdout are
not used. --gate-timeout-s must be at least twice --gate-worst-case-s (the gate lane's measured worst case); a gate
timeout VOIDS the run (status INCONCLUSIVE), as SYSTEM's.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import accounting as A   # noqa: E402
import arm_runner as R   # noqa: E402
import evo_shim as S   # noqa: E402


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""):
            h.update(b)
    return h.hexdigest()


class TimedGate(object):
    """SYSTEM's LocalGateStub, unchanged, with the gate's own CPU returned beside the learner view."""

    def __init__(self, stub):
        self.stub, self.kind, self._cpu = stub, stub.kind, {}

    def submit(self, req):
        t0 = A._cpu()
        rid = self.stub.submit(req)
        self._cpu[rid] = round(A._cpu() - t0, 6)
        return rid

    def result(self, rid, timeout_s=0):
        r = self.stub.result(rid, timeout_s)
        return None if r is None else dict(r, gate_cpu_s=self._cpu.get(rid))


def hold_out(dev_logs, witnesses, gap):
    """Leave-one-gap-out (CF 08:00Z): drop `gap`'s search logs and witnesses from the dev-derived state. Returns
    (dev_logs, witnesses, record). With no gap, the inputs unchanged and {"gap": None}."""
    held = {"gap": gap or None}
    if not gap:
        return dev_logs, witnesses, held
    if dev_logs is not None:
        if any("item" not in lg for lg in dev_logs):
            raise SystemExit("--hold-out-gap needs dev logs that name their item")
        held["dev_logs_dropped"] = sum(1 for lg in dev_logs if lg["item"] == gap)
        dev_logs = [lg for lg in dev_logs if lg["item"] != gap]
    if witnesses is not None:
        held["witnesses_dropped"] = sum(1 for w in witnesses if w.get("gap") == gap)
        witnesses = [w for w in witnesses if w.get("gap") != gap]
    held["state_sha256"] = hashlib.sha256(json.dumps([dev_logs, witnesses], sort_keys=True).encode()).hexdigest()
    return dev_logs, witnesses, held


def call_cap_errors(cap):
    """SYSTEM's --replay-call-cap rule (run/edv0.py Run.__init__): None (off) or a positive int, never a bool."""
    if cap is not None and (not isinstance(cap, int) or isinstance(cap, bool) or cap < 1):
        return ["replay_call_cap must be a positive int or None"]
    return []


def apply_call_cap(proto, cap):
    """As SYSTEM's Run.__init__: set the shared adapter's replay_call_cap, which its dev_verify passes to both projections
    (anchor and candidate). None (off) leaves the adapter untouched."""
    if cap is not None:
        proto.replay_call_cap = cap


def gate_args_errors(a):
    """The gate setting, checked before anything runs: a stub run needs --repo and --holdout; an isolated run needs the
    gate root and a wait of at least twice the gate lane's measured worst case (as SYSTEM's Run), and must not be given
    the held-out traffic."""
    if a.gate == "stub":
        return [x for x, ok in (("--gate stub needs --repo", a.repo), ("--gate stub needs --holdout", a.holdout)) if not ok]
    errs = []
    if not a.gate_root:
        errs.append("--gate isolated needs --gate-root")
    if not a.gate_worst_case_s or a.gate_worst_case_s <= 0:
        errs.append("--gate isolated needs --gate-worst-case-s (the gate lane's measured worst case)")
    elif not a.gate_timeout_s or a.gate_timeout_s < 2 * a.gate_worst_case_s:
        errs.append("--gate-timeout-s %r is below twice the worst case %r" % (a.gate_timeout_s, a.gate_worst_case_s))
    if a.holdout:
        errs.append("--gate isolated: the learner must not be given the held-out traffic (--holdout)")
    return errs


def m2_errors(given, adapter_kwargs, adapter_value):
    """m2_max_candidates (SYSTEM's M2 list cap) is an explicit run input (prereg section 5): given, not carried by the adapter
    kwargs, and the value the adapter actually holds."""
    if given is None:
        return ["--m2-max-candidates is required"]
    errs = []
    if "m2_max_candidates" in adapter_kwargs:
        errs.append("m2_max_candidates comes from --m2-max-candidates, not the adapter kwargs")
    if adapter_value != given:
        errs.append("the adapter holds m2_max_candidates %r, not the given %r" % (adapter_value, given))
    return errs


def loc_widen_record(rule):
    """The out.json field for SYSTEM's --loc-widen rule: recorded only when on, so a "none" run is byte-identical to before."""
    return {} if rule == "none" else {"loc_widen": rule}


def per_gap(sh):
    """Per searched gap, for check_setup across arms (CF 01:58Z): the sha256 of SYSTEM's pre-truncation list as this arm got it
    (ids and diffs, in order) and the knowledge hash of the adapter's acquire(gap)."""
    out = {}
    for gid, lst in sh.system_list.items():
        info = sh.item_info.get(gid, {})
        out[str(gid)] = {"pre_truncation_sha256": hashlib.sha256(json.dumps(lst, sort_keys=True).encode()).hexdigest(),
                         "n_pre_truncation": len(lst), "knowledge_sha256": info.get("knowledge_sha256"),
                         "knowledge_sha256_fn": info.get("knowledge_sha256_fn"), "n_vacuous_last": info.get("n_vacuous_last"),
                         "tree_id": info.get("tree_id"), "supplied_knowledge_sha256": info.get("supplied_knowledge_sha256"),
                         "spec_records_sha256": info.get("spec_records_sha256"), "spec_constants": info.get("spec_constants"),
                         "localized": info.get("localized"), "n_family_sites": info.get("n_family_sites")}
    return out


def build_d0(clone, repo, knockouts, patches, materialize, base=None):
    """D0 for the stub gate, as SYSTEM's run/dev_run.py builds it: the pinned base, then EITHER every unified-diff knockout
    in `patches` (SYSTEM's --knockout-patch: `patch -p1 --forward --batch -s`, in the given order) OR, when none is given,
    every builtin dev knockout at once (the set-1 path, unchanged). `base`: SYSTEM's --base (a pinned base commit), passed to
    materialize the same way; None keeps the default pin (the call is then exactly as before)."""
    if base is None:
        materialize(clone, repo)
    else:
        materialize(clone, repo, base)
    if patches:
        import subprocess
        for pf in patches:
            r = subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", os.path.abspath(pf)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                raise SystemExit("%s does not apply: %s" % (pf, (r.stdout + r.stderr)[-300:]))
        return
    for ko, k in sorted(knockouts.items()):          # D0: every dev knockout at once, as SYSTEM's dev run
        p = os.path.join(clone, k["file"])
        with open(p) as f:
            src = f.read()
        if src.count(k["old"]) != 1:
            raise SystemExit("%s does not apply" % ko)
        with open(p, "w") as f:
            f.write(src.replace(k["old"], k["new"]))


def replay_timeouts_by_item(shim):
    """{item: n}: per item, the dev checks whose replay timed out, by shim.dev_timed_out read right after each check (the
    shim's dev_timeout_log), the very test the --replay-timeout-budget stop counts at that moment. Taken at the check, not
    recomputed after the run, so an edit dev-checked in two items keeps each item's own result (CF on #443 cb2795cb).
    Items with dev checks and none timed out are listed with 0."""
    out = {}
    for item, _, timed_out in shim.dev_timeout_log:
        out[item] = out.get(item, 0) + (1 if timed_out else 0)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=[a for a in R.ARMS if a != "NULL"])
    ap.add_argument("--edv0", required=True)
    ap.add_argument("--repo", help="the protocol-detector checkout D0 is built from (--gate stub only)")
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--holdout", help="held-out traffic of the stub gate (--gate stub only; never visible with --gate isolated)")
    ap.add_argument("--gate", default="stub", choices=["stub", "isolated"])
    ap.add_argument("--gate-root", help="--gate isolated: the gate root (spool and view), as SYSTEM's --gate-root")
    ap.add_argument("--gate-timeout-s", type=float, help="--gate isolated: wait per request; >= 2x --gate-worst-case-s")
    ap.add_argument("--gate-worst-case-s", type=float, help="--gate isolated: the gate lane's measured worst case per request")
    ap.add_argument("--work", required=True)
    ap.add_argument("--cap", type=int, required=True)
    ap.add_argument("--salt", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--labels", default="supplied", choices=["supplied", "withheld"])
    ap.add_argument("--arm-localize", default="both", choices=["supplied", "both", "off"],
                    help="give the arms SYSTEM's Run.localize family sites: in both label modes (default; SYSTEM's round localizes in "
                         "both, R-none via its own introspection: PI 05:28Z), in labels-supplied runs only, or never")
    ap.add_argument("--cand-cap", type=int, required=True, help="SYSTEM's CAND_CAP as the prereg fixes it (asserted)")
    ap.add_argument("--m2-max-candidates", type=int, required=True, help="SYSTEM's M2 list cap as the prereg fixes it (asserted)")
    ap.add_argument("--loc-widen", default="none", choices=list(S.LOC_WIDEN),
                    help="SYSTEM's --loc-widen rule (PR C), the same as SYSTEM's run: the arms get SYSTEM's widened sites")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev-logs")
    ap.add_argument("--dev-ledgers", nargs="*", default=[])
    ap.add_argument("--witnesses")
    ap.add_argument("--only-gaps", default="", help="comma list of SYSTEM gap ids: run only these items (leave-one-gap-out)")
    ap.add_argument("--hold-out-gap", default="", help="leave-one-gap-out (CF 08:00Z): drop this gap's search logs and witnesses "
                                                        "from the dev-derived state, so the arm is evaluated out-of-sample on it")
    ap.add_argument("--e2e1-protocols-md", help="the supplied PROTOCOLS.md: adapter kwargs from SYSTEM's shared helper "
                    "adapter.protocol.adapter.e2e1_kwargs(path) (the counted setting); excludes --adapter-kwargs")
    ap.add_argument("--adapter-kwargs", default="{}",
                    help="JSON kwargs for ProtocolAdapter, identical to SYSTEM's (E2E-1: go_only, local_go_test, "
                         "protocols_md); passed to the learner adapter only, recorded with run_meta")
    ap.add_argument("--knockout-patch", action="append", default=[],
                    help="--gate stub only: a unified-diff knockout for D0, as SYSTEM's dev_run --knockout-patch (repeatable); "
                         "given, it replaces the builtin dev knockouts; recorded in the output only when given")
    ap.add_argument("--base", help="--gate stub only: SYSTEM's --base (pinned base commit of D0), as the harness passes it; "
                                    "default: the pinned default base, as before")
    ap.add_argument("--expect-d0-tree", help="refuse the run unless D0's tree id starts with this (the recorded SYSTEM D0 of the "
                                             "set, e.g. DK5 run 6); the loop-vs-classifier tree lesson of 7 Dec")
    ap.add_argument("--replay-timeout-budget", type=int, default=None,
                    help="SYSTEM's --replay-timeout-budget N (opt-in, dev only): after N timed-out dev replays an item stops "
                         "(abstain reason timeout_budget); recorded in the output only when given")
    ap.add_argument("--record-replay-timeouts", action="store_true",
                    help="record-only: per item, the charged dev checks whose replay timed out, by the same test the budget "
                         "stop uses (EvoShim.dev_timed_out); written to the output only when given")
    ap.add_argument("--replay-call-cap", type=int, default=None,
                    help="--gate stub only: SYSTEM's --replay-call-cap S (opt-in, dev only): seconds per replay call of the shared "
                         "adapter's dev_verify (its anchor and candidate projections), set exactly as SYSTEM's Run sets it; "
                         "recorded in the output (replay_call_cap_s) only when given")
    a = ap.parse_args(argv)
    if (a.knockout_patch or a.base) and a.gate == "isolated":
        raise SystemExit("--knockout-patch and --base are for --gate stub (with --gate isolated the operator places D0)")
    if a.replay_call_cap is not None and a.gate == "isolated":
        raise SystemExit("--replay-call-cap is for --gate stub (no isolated-gate trace exists for the cap; CF on ARMS_CALL_CAP_PLAN)")
    if call_cap_errors(a.replay_call_cap):
        raise SystemExit("; ".join(call_cap_errors(a.replay_call_cap)))
    gate_errs = gate_args_errors(a)
    if gate_errs:
        raise SystemExit("; ".join(gate_errs))
    t_start = time.time()
    edv0 = os.path.abspath(a.edv0)
    sysd = S.load_system(edv0, seed=a.seed, expect_cand_cap=a.cand_cap, labels=a.labels, loc_widen=a.loc_widen)
    if sysd["cap_unit"] == "checks" and a.cap != a.cand_cap:      # one-budget rule: SYSTEM and the arms share one cap
        raise SystemExit("--cap %d differs from SYSTEM's per-gap cap %d (both are charged checks)" % (a.cap, a.cand_cap))
    from adapter.protocol import adapter as PA, clone as CL   # noqa: E402  (same edv0 tree, on sys.path)
    from dev_gaps.knockouts import KNOCKOUTS   # noqa: E402
    from run import dev_run as SYSDEV, gate_client as G   # noqa: E402
    os.makedirs(a.work, exist_ok=True)
    clone = os.path.join(a.work, "clone")
    if a.gate == "isolated":                         # D0 placed by the operator: the learner cannot read the repository
        if not os.path.isdir(clone):
            raise SystemExit("--gate isolated needs D0 at %s, placed by the operator (arm_operator.py provision)" % clone)
    else:
        shutil.rmtree(clone, ignore_errors=True)
        build_d0(clone, a.repo, KNOCKOUTS, a.knockout_patch, CL.materialize, a.base)
    d0_tree = CL.tree_id(clone) if callable(getattr(CL, "tree_id", None)) else None
    if a.expect_d0_tree and not str(d0_tree or "").startswith(a.expect_d0_tree):
        raise SystemExit("D0 tree %s is not the expected SYSTEM D0 %s: refused" % (d0_tree, a.expect_d0_tree))
    m1_arm = "R-label" if a.labels == "supplied" else "R-none"
    akw = json.loads(a.adapter_kwargs)
    if a.e2e1_protocols_md:
        if akw:
            raise SystemExit("give --e2e1-protocols-md or --adapter-kwargs, not both")
        if not callable(getattr(PA, "e2e1_kwargs", None)):
            raise SystemExit("this edv0 tree's adapter has no e2e1_kwargs helper")
        akw = PA.e2e1_kwargs(os.path.abspath(a.e2e1_protocols_md))
    if "m1_arm" in akw:
        raise SystemExit("m1_arm comes from --labels, not --adapter-kwargs")
    errs = m2_errors(a.m2_max_candidates, akw, a.m2_max_candidates)
    if errs:
        raise SystemExit("; ".join(errs))
    proto = PA.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [os.path.abspath(a.traffic)], m1_arm=m1_arm,
                               m2_max_candidates=a.m2_max_candidates, **akw)
    errs = m2_errors(a.m2_max_candidates, akw, getattr(proto, "m2_max_candidates", None))
    if errs:
        raise SystemExit("; ".join(errs))
    apply_call_cap(proto, a.replay_call_cap)
    if a.gate == "isolated":                         # SYSTEM's own client, unchanged; the gate's CPU is not in this process
        gate = TimedGate(G.GateClient(a.gate_root, timeout_s=a.gate_timeout_s))
    else:
        gate = TimedGate(G.LocalGateStub(SYSDEV.holdout_check(
            PA.ProtocolAdapter(clone, os.path.join(a.work, "gate_adapter"), [os.path.abspath(a.holdout)], m1_arm="R-label"))))
    arm_loc = a.arm_localize == "both" or (a.arm_localize == "supplied" and a.labels == "supplied")
    sh = S.EvoShim(proto, gate, system=sysd, expect_m1_vocabulary=proto.m1_vocab, gate_timeout_s=a.gate_timeout_s if a.gate == "isolated" else 3600,
                   arm_localize=arm_loc)
    dev_logs = json.load(open(a.dev_logs)) if a.dev_logs else None
    dev_ledgers = [json.load(open(x)) for x in a.dev_ledgers]
    witnesses = json.load(open(a.witnesses)) if a.witnesses else None
    dev_logs, witnesses, held = hold_out(dev_logs, witnesses, a.hold_out_gap)
    if a.only_gaps:
        sh.order = [g for g in a.only_gaps.split(",") if g]
    if a.arm in R.NEEDS_DEV_LOGS and not dev_logs:
        raise SystemExit("%s needs --dev-logs" % a.arm)
    triage, triage_sha, triage_path = R.load_core_triage(os.path.dirname(edv0))
    led = A.Ledger(a.arm, a.salt, a.cap)
    st = R.build_state(a.arm, led, dev_logs, witnesses, dev_ledgers)
    sh.sys_history = list(st.history)          # frozen SYSTEM-format history (STATIC-SYSTEM-ORDER); empty for other arms
    search_log = []
    status = "complete"
    try:
        R._run(a.arm, sh, a.cap, a.salt, triage, st, led, search_log, replay_timeout_budget=a.replay_timeout_budget)
    except S.GateTimeout as e:
        status = "INCONCLUSIVE: " + str(e)
    lj = led.to_json()
    out = {"schema": "e2e1-arms-devrun/1", "arm": a.arm, "knockouts": [] if a.knockout_patch else sorted(KNOCKOUTS), "labels": a.labels, "status": status,
           "gate": gate.kind, "counts_toward_goal": False, "cap": a.cap, "salt": a.salt, "system_seed": sh.system_seed,
           "system_cand_cap": sh.system_cand_cap, "cap_unit": sysd["cap_unit"], "m1_vocabulary": sh.m1_vocabulary, "m1_arm": m1_arm,
           "traffic_sha256": sha_file(a.traffic), "holdout_sha256": sha_file(a.holdout) if a.gate == "stub" else None,
           "gate_setting": {"gate": a.gate, "gate_root": a.gate_root, "gate_timeout_s": a.gate_timeout_s,
                            "gate_worst_case_s": a.gate_worst_case_s, "d0_tree": d0_tree},
           "triage": {"sha256": triage_sha, "path": triage_path}, "system_closure": sysd["closure"],
           "system_closure_end": S.tree_closure(edv0),
           "code": R.manifest()["code"], "ledger": lj, "search_log": search_log, "witnesses_seen": sh.witnesses_seen,
           "rerun_log": sh.rerun_log, "readout": {str(f): A.readout(lj, f) for f in R.FRACTIONS},
           "adapter_costs": proto.costs, "adapter_meta": sh.adapter_meta(), "adapter_kwargs": akw,
           "arm_localize": {"mode": a.arm_localize, "applied": arm_loc, "per_gap": {k: {x: y for x, y in v.items() if x != "log"}
                                                                                    for k, v in sh.loc_info.items()}}, "wall_s": round(time.time() - t_start, 1),
           "spec_regex": {"pattern": S.SPEC_NUM_PATTERN, "sha256": hashlib.sha256(S.SPEC_NUM_PATTERN.encode()).hexdigest()},
           "dev_logs_sha256": sha_file(a.dev_logs) if a.dev_logs else None,
           "witnesses_sha256": sha_file(a.witnesses) if a.witnesses else None,
           "dev_ledgers_sha256": [sha_file(x) for x in a.dev_ledgers],
           "cap_vs_list_cap": {"check_cap": a.cap, "system_cand_cap": sh.system_cand_cap,
                               "m2_max_candidates": proto.m2_max_candidates,
                               "orders_equal_needs": "check_cap <= m2_max_candidates (check_setup --counted asserts it)"},
           "hold_out": held, "only_gaps": a.only_gaps or None,
           "evaluation": ("out-of-sample (leave-one-gap-out)" if a.hold_out_gap else
                          "in-sample" if (a.dev_logs or a.witnesses) else "no dev-derived state"),
           "gap_ids": sorted({e["item"] for e in led.events if e["op"] == "observe"}, key=str),
           "per_gap": per_gap(sh), "dev_set_gap_ids": getattr(sh, "m1_gap_ids", None)}
    out.update(loc_widen_record(a.loc_widen))
    if a.knockout_patch:                         # recorded only when given: a builtin-set output keeps its keys
        out["knockout_patches"] = [{"path": os.path.abspath(p), "sha256": sha_file(p)} for p in a.knockout_patch]
    if a.base:
        out["base"] = a.base
    if a.expect_d0_tree:
        out["expect_d0_tree"] = {"prefix": a.expect_d0_tree, "d0_tree": d0_tree, "equal": True}
    if a.record_replay_timeouts:                 # record-only; the run itself is unchanged
        out["replay_timeouts_by_item"] = replay_timeouts_by_item(sh)
    if a.replay_timeout_budget is not None:      # recorded only when on: a flag-off output keeps its keys
        out["replay_timeout_budget"] = a.replay_timeout_budget
    if a.replay_call_cap is not None:            # recorded only when on, under SYSTEM's run_start key (check_setup compares it)
        out["replay_call_cap_s"] = a.replay_call_cap
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True, default=str)
    ro = out["readout"]["1.0"]
    print(json.dumps({"arm": a.arm, "labels": a.labels, "status": status, "admitted": ro["n_admitted"],
                      "items": [(i["item"], i["outcome"], i["checks"]) for i in ro["items"]], "counts": ro["counts"],
                      "cpu_s": ro["cpu_s"], "elapsed_s": ro["elapsed_s"], "layout": ro["meta"].get("layout")}))


if __name__ == "__main__":
    main()
