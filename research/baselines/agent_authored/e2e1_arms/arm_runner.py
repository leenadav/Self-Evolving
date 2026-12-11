#!/usr/bin/env python3
"""E2E-1 baseline arms: one accounted loop, pluggable ordering (spec E2E1_BASELINES_SPEC v2.1, sections 1-3, 9, 10).

Arms (spec 10M): FRESH-M2 (weak fresh), SPEC-FRESH (ablation), FRESH-STRONG, CONVENTIONAL (Codex-style conditional
failure frequency) with controls CONVENTIONAL-0u (unconditional table) and CONVENTIONAL-FLAT (all-ones table, must
order exactly like FRESH-M2), RECHECK-WITNESS, NULL. Deterministic, no LLM, no network, no learning beyond what the
spec names. SYSTEM is not here: it is the EDv0 loop.

Common frame for every arm except NULL, per item, in the fixed presentation order:
  1. common triage (core/triage.py, identical for all arms, injected); a label other than missing_capability is an
     abstention with 0 checks (spec 8.3);
  2. candidates from the adapter (the M2 generator on the as-admitted detector), deduplicated by canonical edit;
  3. RECHECK-WITNESS only: rerun every development failure witness on the current detector (1 check each);
  4. repeat while the item's checks < cap: pick the next candidate by the arm's policy; [spec arms] layout check
     (1 check); build (1 check); dev_verify if the adapter has it (1 check; INVALID/UNKNOWN never reach the gate);
     gate submission (1 check). The first accept is admitted and the item ends; a failure appends its outcome class
     to the observations and updates the arm's online table if it has one;
  5. abstention iff the cap is exhausted without an accept (spec 9B). No arm-specific abstain heuristics.

Usage:
  arm_runner.py --self-test
  (real runs are driven from Python: run_arm(...), readout(...); see README.md)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import accounting as A   # noqa: E402
import adapter_iface as I   # noqa: E402
import policies as P   # noqa: E402

ARMS = ("FRESH-M2", "SPEC-FRESH", "FRESH-STRONG", "CONVENTIONAL", "CONVENTIONAL-0u", "CONVENTIONAL-FLAT",
        "RECHECK-WITNESS", "STATIC-SYSTEM-ORDER", "NULL")
USES_SPEC = ("SPEC-FRESH", "FRESH-STRONG", "RECHECK-WITNESS")
NEEDS_TABLE = ("CONVENTIONAL", "CONVENTIONAL-0u")
NEEDS_DEV_LOGS = NEEDS_TABLE + ("STATIC-SYSTEM-ORDER",)   # STATIC-SYSTEM-ORDER: its frozen SYSTEM-format history
FRACTIONS = (0.50, 0.75, 1.00)


class ArmState(object):
    """What an arm carries between items. Only CONVENTIONAL* keep anything across items (their table T); every other
    arm starts each item empty (spec: empty store across gaps and runs)."""

    def __init__(self, arm, table=None, witnesses=None, history=None):
        self.arm = arm
        self.history = list(history or [])      # STATIC-SYSTEM-ORDER: SYSTEM-format history, frozen from dev logs
        if arm == "CONVENTIONAL-FLAT":
            table = P.FailTable(0)          # never filled: every p_fail is 1/2, order = FRESH-M2 order
        self.table = table
        self.witnesses = list(witnesses or [])


def _next(arm, salt, remaining, spec_consts, obs, st, gap_table, failing_sites):
    if arm == "FRESH-M2":
        key = lambda c: P.fresh_key(salt, c)
    elif arm == "SPEC-FRESH":
        key = lambda c: P.spec_key(salt, c, spec_consts)
    elif arm == "FRESH-STRONG":
        key = lambda c: P.strong_key(salt, c, spec_consts, gap_table, obs)
    elif arm.startswith("CONVENTIONAL"):
        key = lambda c: P.cond_key(salt, c, st.table, obs)
    elif arm == "RECHECK-WITNESS":
        key = lambda c: P.witness_key(salt, c, spec_consts, gap_table, obs, failing_sites)
    elif arm == "STATIC-SYSTEM-ORDER":
        key = P.system_order_key
    else:
        raise ValueError(arm)
    # SYSTEM's vacuous-guard rule (#372 48fe6d0), shared by every arm: a candidate whose diff adds a constant
    # length-vs-0 comparison is tried after every other candidate, never dropped
    live = [c for c in remaining if not c.get("vacuous")]
    return min(live or remaining, key=key)


def run_arm(arm, adapter, cap, salt, triage, state=None, meter=None, search_log=None, replay_timeout_budget=None):
    """Run one arm over the adapter's items. Returns the Ledger. `cap` is the per-item check cap; `salt` the ledgered
    SALT; `triage(evidence) -> (label, reason)` the common triage; `state` an ArmState (tables, witnesses) whose
    offline build the caller has already charged with ledger.acquire (see build_state). `search_log`, if a list, gets
    one {"cluster", "attempts"} record per searched item (the development-log format of policies.table_from_dev_logs)."""
    if arm not in ARMS:
        raise ValueError("unknown arm %r" % arm)
    if not salt:
        raise ValueError("a ledgered SALT is required (spec 9E)")
    I.check_adapter(adapter)
    st = state or ArmState(arm)
    if st.table is not None:                     # never mutate the caller's frozen table (CF item 6)
        st = ArmState(arm, table=P.FailTable.from_json(st.table.to_json()), witnesses=st.witnesses, history=st.history)
    if arm in NEEDS_TABLE and st.table is None:
        raise ValueError("%s needs a frozen development table (spec 9F/10K)" % arm)
    led = A.Ledger(arm, salt, cap, meter)
    return _run(arm, adapter, cap, salt, triage, st, led, search_log, replay_timeout_budget=replay_timeout_budget)


def is_plain_reject(reason_class):
    """True for a gate REJECT that lets the gap go on down its list; False for "gate-halted" and any "error:*" class.
    A copy of SYSTEM's research/evo/edv0/run/edv0.py is_plain_reject (#391); a parity test holds them equal."""
    rc = str(reason_class or "")
    return rc != "gate-halted" and not rc.startswith("error:")


_ACTIVE = []   # one arm at a time per process (CF item 5): CPU is metered by process-wide rusage deltas


class SharedProcessError(Exception):
    pass


def _check_budget(replay_timeout_budget):
    """SYSTEM's --replay-timeout-budget rule (run/edv0.py Run.__init__): None (off) or a positive int."""
    if replay_timeout_budget is not None and (isinstance(replay_timeout_budget, bool) or not isinstance(replay_timeout_budget, int)
                                              or replay_timeout_budget < 1):
        raise ValueError("replay_timeout_budget must be a positive int or None")


def _run(arm, adapter, cap, salt, triage, st, led, search_log, replay_timeout_budget=None):
    """Runs are sequential within a process: rusage deltas then belong to this run alone. A second run started while
    one is active (threads, re-entry) would mix CPU between arms and is refused. Children are counted when waited for,
    so an adapter must not leave background processes running across checks."""
    if _ACTIVE:
        raise SharedProcessError("arm %s started while %s is running in this process" % (arm, _ACTIVE[0]))
    _check_budget(replay_timeout_budget)
    if replay_timeout_budget is not None:        # recorded only when on: a flag-off ledger is byte-equal to before
        led.meta["replay_timeout_budget"] = replay_timeout_budget
    _ACTIVE.append(arm)
    try:
        return _run_inner(arm, adapter, cap, salt, triage, st, led, search_log, replay_timeout_budget)
    finally:
        _ACTIVE.pop()


def _run_inner(arm, adapter, cap, salt, triage, st, led, search_log, replay_timeout_budget=None):
    layout_available = [True]
    layout_called = [False]
    try:
        return _items(arm, adapter, cap, salt, triage, st, led, search_log, layout_available, layout_called, replay_timeout_budget)
    finally:
        # stated per run, so a missing line is never read as "available" (CF note)
        if arm not in USES_SPEC:
            led.meta["layout"] = "not used by this arm"
        elif not callable(getattr(adapter, "layout_ok", None)):
            led.meta["layout"] = "not available (adapter has no layout_ok)"
        elif not layout_available[0]:
            led.meta["layout"] = "not available"
        elif layout_called[0]:
            led.meta["layout"] = "available"
        else:
            led.meta["layout"] = "never reached"


def _items(arm, adapter, cap, salt, triage, st, led, search_log, layout_available, layout_called, replay_timeout_budget=None):
    has_dev = callable(getattr(adapter, "dev_verify", None))
    timed_out = getattr(adapter, "dev_timed_out", None) if replay_timeout_budget else None
    if replay_timeout_budget and has_dev and not callable(timed_out):
        raise ValueError("replay_timeout_budget needs an adapter with dev_timed_out (the shared adapter's replay_timeout trace)")
    for item in adapter.items():
        iid = item["id"]
        if arm == "NULL":
            led.event("abstain", item=iid, gap_checks=0, reason="null_arm")
            continue
        n = 1                                                   # SYSTEM charges each gap's M1 observation (Run.round)
        led.event("observe", item=iid, gap_checks=n, charge="m1_observation")
        label, why = triage(item["evidence"])
        led.event("triage", item=iid, gap_checks=n, label=label)
        if label != "missing_capability":
            led.event("abstain", item=iid, gap_checks=n, reason="triage:" + label)
            continue
        cands = I.check_candidates(adapter.candidates(item))
        acq = getattr(adapter, "acquisition_cpu", None)
        led.event("generate", item=iid, gap_checks=n, n_candidates=len(cands), check_cap=cap,
                  acquisition_cpu_s=acq(item) if callable(acq) else None,
                  **(adapter.item_meta(item) if callable(getattr(adapter, "item_meta", None)) else {}),
                  system_cand_cap=getattr(adapter, "system_cand_cap", None))
        spec_consts = set(adapter.spec_constants(item)) if arm in USES_SPEC else set()
        failing_sites = set()
        if arm == "RECHECK-WITNESS":
            if st.witnesses and callable(getattr(adapter, "witness_base", None)) and n < cap:
                # building D0's current artifact: logged and CPU-charged, not a check (SYSTEM charges no build)
                led.event("build", item=iid, gap_checks=n, edit="<witness-base>", ok=bool(adapter.witness_base()))
            for w in st.witnesses:
                if n >= cap:
                    break
                n += 1
                still = bool(adapter.rerun_witness(w))
                # one replayed witness input = one check (CF/PI 21:20Z); the item-start rechecks are one batch
                led.event("witness", item=iid, gap_checks=n, charge="witness_recheck", by="driver", witness=w["id"],
                          n_inputs=1, batch="start:%s" % iid, still_fails=still)
                if still:
                    failing_sites.add(w["site"])
        gap_table = P.FailTable(1)   # FRESH-STRONG / RECHECK-WITNESS within-item table, empty at every item
        cl = item.get("cluster")
        obs = ["" if cl is None else str(cl)]   # SYSTEM's ev_kind as it is ("" for an evidence-less gap), so the
        #                                         frozen history (STATIC-SYSTEM-ORDER) matches SYSTEM's key (CF/PI 08:30Z)
        attempts = []
        remaining = list(cands)
        accepted = False
        stopped = None
        n_timeouts = 0           # this item's charged dev checks whose replay timed out (SYSTEM's per-gap tally)
        budget_stop = False
        while remaining and n < cap and not accepted:
            # reserve the candidate's whole charged cost before starting it, as SYSTEM does:
            # (layout) + 1 verification + 1 gate submission (the submission is the verification without a dev check)
            use_layout = (arm in USES_SPEC and layout_available[0] and callable(getattr(adapter, "layout_ok", None))
                          and bool(spec_consts))
            if cap - n < (1 if use_layout else 0) + (2 if has_dev else 1):
                break
            c = _next(arm, salt, remaining, spec_consts, obs, st, gap_table, failing_sites)
            remaining.remove(c)
            outcome = None
            if use_layout:
                res = adapter.layout_ok(item, c)
                layout_called[0] = True
                if res is None:                  # "not available": no supplied field layouts; no check, never again
                    layout_available[0] = False
                    led.event("generate", item=iid, gap_checks=n, layout="not available")
                else:
                    n += 1
                    ok = bool(res)
                    led.event("layout", item=iid, gap_checks=n, charge="layout_check", edit=c["edit"], ok=ok)
                    if not ok:
                        outcome = "layout_reject"
            if outcome is None:                  # a build is logged and CPU-charged; a failed build is not a check
                ok = bool(adapter.build(c))
                led.event("build", item=iid, gap_checks=n, edit=c["edit"], ok=ok)
                if not ok:
                    outcome = "build_fail"
            if outcome is None and has_dev:
                if n >= cap:
                    break
                n += 1
                v = adapter.dev_verify(item, c)
                # SYSTEM's submit decision (Run.submittable, #372 2177331) where the adapter exposes it: a clean replay
                # submits even when the verdict is UNKNOWN (local go test off); INVALID never does
                dec = getattr(adapter, "dev_submittable", None)
                go = bool(dec(c)) if callable(dec) else v == "VALID"
                led.event("dev", item=iid, gap_checks=n, charge="candidate_verified", edit=c["edit"], verdict=v,
                          submittable=go)
                if not go:
                    outcome = "dev:" + str(v).lower()
                if timed_out is not None and timed_out(item, c):
                    # SYSTEM's --replay-timeout-budget (run/edv0.py _scan): the N-th timed-out dev replay of this item stops
                    # it. The candidate's outcome is recorded as without the flag; nothing after it runs.
                    n_timeouts += 1
                    if n_timeouts >= replay_timeout_budget:
                        led.event("timeout_budget", item=iid, gap_checks=n, status="TIMEOUT_BUDGET", replay_timeouts=n_timeouts,
                                  budget=replay_timeout_budget)
                        budget_stop = True
                        if outcome is None:          # a timed-out replay is never submittable; kept explicit all the same
                            outcome = "dev:timeout_budget"
            if outcome is None:                  # one check; without a dev check it is the candidate's verification
                if n >= cap:
                    break
                n += 1
                r = adapter.submit(item, c)
                accepted = bool(r.get("accept"))
                led.event("submit", item=iid, gap_checks=n, charge="submission" if has_dev else "candidate_verified",
                          edit=c["edit"], cand_kind=c["kind"], accept=accepted,
                          reason_class=r.get("reason_class"), gate_cpu_s=r.get("gate_cpu_s"))
                if not accepted:
                    outcome = "gate:" + str(r.get("reason_class"))
                    if not is_plain_reject(r.get("reason_class")):
                        # a halted or erroring gate (PI F-A, 2 Dec; SYSTEM's #391 rule): the gap ends here, no budget is
                        # spent on it and nothing is learned from it, so no table record and no observation
                        stopped = r.get("reason_class")
                        led.event("gate_stop", item=iid, gap_checks=n, edit=c["edit"], reason_class=stopped)
                        attempts.append({"kind": c["kind"], "accept": False, "outcome": "gate_stop:" + str(stopped)})
                        break
            attempts.append({"kind": c["kind"], "accept": accepted, "outcome": outcome or "accept"})
            if not accepted:
                gap_table.record(c["kind"], obs, True)
                if st.table is not None and arm != "CONVENTIONAL-FLAT":
                    st.table.record(c["kind"], obs, True)
                obs.append(outcome)
            else:
                if st.table is not None and arm != "CONVENTIONAL-FLAT":
                    st.table.record(c["kind"], obs, False)
                adapter.admit(item, c)
                led.event("admit", item=iid, gap_checks=n, edit=c["edit"])
            if budget_stop:
                break
        if budget_stop:
            led.event("abstain", item=iid, gap_checks=n, reason="timeout_budget")
        elif not accepted and stopped is None:
            led.event("abstain", item=iid, gap_checks=n, reason="budget" if (n >= cap or remaining) else "exhausted")
        if search_log is not None:
            search_log.append({"item": iid, "cluster": obs[0], "attempts": attempts})
    return led


TRIAGE_PATHS = ("edv0/core/triage.py", "core/triage.py")   # PR #369 has edv0/core; INTERFACE.md rev 1 says core/


def load_core_triage(evo_dir=None):
    """The common triage of every arm and SYSTEM: the EDv0 core's triage.py (spec 8.3), found under research/evo at the
    first of TRIAGE_PATHS that exists. Returns (triage function, sha256 of the file, path used); the hash and path go
    into the freeze manifest so all arms are known to have used the same module."""
    import importlib.util
    d = evo_dir or os.path.normpath(os.path.join(HERE, "..", "..", "..", "evo"))
    for rel in TRIAGE_PATHS:
        path = os.path.join(d, rel)
        if os.path.isfile(path):
            spec = importlib.util.spec_from_file_location("evo_core_triage", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod.triage, sha256_file(path), rel
    raise FileNotFoundError("no EDv0 core triage under %s (looked for %s)" % (d, ", ".join(TRIAGE_PATHS)))


# ---------------------------------------------------------------------------------------------------------------
# Offline state (charged), full runs, readouts


def system_history_from_dev_logs(logs):
    """SYSTEM's Run.history format, frozen from development search logs (one per searched missing-capability gap): ev_kind =
    the log's cluster (SYSTEM's ev_kind), template = the kind of the gap's last attempted candidate (SYSTEM records its
    cur["candidate"], the last one considered), admitted = whether any attempt was accepted. Used only by
    STATIC-SYSTEM-ORDER, through SYSTEM's own OP.order_score; never updated during a run (no carry)."""
    out = []
    for lg in logs:
        att = lg.get("attempts") or []
        acc = [a for a in att if a.get("accept")]
        last = (acc[-1] if acc else att[-1]) if att else {}
        out.append({"ev_kind": lg.get("cluster"), "template": last.get("kind"), "admitted": bool(acc)})
    return out


def dev_cost(dev_ledgers):
    """Total cost of the development runs whose logs or witnesses an arm consumes: CPU, elapsed and checks summed over
    their ledgers (all events, acquisition included), plus each ledger's sha256 for the manifest."""
    import hashlib
    cpu = wall = 0.0
    checks = 0
    shas = []
    for lj in dev_ledgers or []:
        for ev in lj["events"]:
            cpu += ev["cpu_s"] + ev.get("charged_cpu_s", 0.0)
            wall += ev["elapsed_s"] + ev.get("charged_elapsed_s", 0.0)
            checks += ev.get("charged_checks", 0) + (1 if ev.get("stage") == "charge" else 0)
        shas.append(hashlib.sha256(json.dumps(lj, sort_keys=True).encode("utf-8")).hexdigest())
    return {"cpu_s": cpu, "elapsed_s": wall, "checks": checks, "ledger_sha256": shas}


def witness_key(w):
    """SYSTEM's store_witness key (#372 fa50173): one witness per (input, expected answer). The input is named by
    input_id, else input_hex, else id (the adapter's witness id hashes the observed answer, so it comes last)."""
    return (w.get("input_id") or w.get("input_hex") or w.get("id"), json.dumps(w.get("expected"), sort_keys=True))


def dedupe_witnesses(witnesses):
    """The frozen RECHECK-WITNESS store keeps the first witness of each (input, expected answer), as SYSTEM's store does:
    a repeat adds no knowledge and would cost one charged recheck per item."""
    return dedupe_report(witnesses)[0]


def dedupe_report(witnesses):
    """(store, {"witness_in_gap": {gap: n}, "witness_duplicate": n}) under SYSTEM's rules (#372 fa50173)."""
    seen, out, in_gap, dup = set(), [], {}, 0
    for w in witnesses:
        if w.get("in_gap"):          # the gap's own unfixed input: SYSTEM stores no witness for it (witness_in_gap)
            g = str(w.get("gap"))
            in_gap[g] = in_gap.get(g, 0) + 1
            continue
        k = witness_key(w)
        if k in seen:
            dup += 1
            continue
        seen.add(k)
        out.append(w)
    return out, {"witness_in_gap": in_gap, "witness_duplicate": dup}


def build_state(arm, led, dev_logs=None, witnesses=None, dev_ledgers=None):
    """Build an arm's offline state from FROZEN development inputs and charge it to the ledger's column B (spec 9G,
    10J): the CPU of building it here PLUS the full cost of the development runs that produced the logs or witnesses
    (`dev_ledgers`, the ledgers of those runs; their shas are recorded). CONVENTIONAL: table keyed by (kind, last two
    observations); CONVENTIONAL-0u: (kind) only. RECHECK-WITNESS: the development witness store as given."""
    if (dev_logs or witnesses) and not dev_ledgers and (arm in NEEDS_DEV_LOGS or arm == "RECHECK-WITNESS"):
        raise ValueError("%s: development logs or witnesses need the ledgers of the runs that made them (column B), "
                         "or their cost would be charged as 0" % arm)
    table = None
    if arm == "CONVENTIONAL":
        table = P.table_from_dev_logs(dev_logs or [], depth=2)
    elif arm == "CONVENTIONAL-0u":
        table = P.table_from_dev_logs(dev_logs or [], depth=0)
    ws, wrep = dedupe_report(witnesses or []) if arm == "RECHECK-WITNESS" else ([], {})
    hist = system_history_from_dev_logs(dev_logs or []) if arm == "STATIC-SYSTEM-ORDER" else None
    st = ArmState(arm, table=table, witnesses=ws, history=hist)
    if hist is not None:
        dc = dev_cost(dev_ledgers)
        led.acquire("system_history_from_dev_logs", charged_cpu_s=dc["cpu_s"], charged_elapsed_s=dc["elapsed_s"],
                    charged_checks=dc["checks"], n_dev_ledgers=len(dc["ledger_sha256"]), dev_ledger_sha256=dc["ledger_sha256"],
                    n_searches=len(dev_logs or []), n_history=len(hist),
                    history_sha256=__import__("hashlib").sha256(json.dumps(hist, sort_keys=True).encode()).hexdigest())
    if table is not None or ws:
        dc = dev_cost(dev_ledgers)
        fields = {"n_dev_ledgers": len(dc["ledger_sha256"]), "dev_ledger_sha256": dc["ledger_sha256"]}
        if table is not None:
            fields.update(n_searches=len(dev_logs or []), cells=len(table.cells), cells_ge_m=table.cells_at_least())
        if ws:
            fields.update(n_witnesses=len(ws), n_witnesses_given=len(witnesses or []), **wrep)
        led.acquire("table_from_dev_logs" if table is not None else "witness_store",
                    charged_cpu_s=dc["cpu_s"], charged_elapsed_s=dc["elapsed_s"], charged_checks=dc["checks"], **fields)
    return st


def run_full(arm, make_adapter, cap, salt, triage, dev_logs=None, witnesses=None, meter_factory=None, exact=True,
             dev_ledgers=None, replay_timeout_budget=None):
    """One arm at the full cap (read at 50/75/100% by prefix replay) and, if `exact`, separate runs capped at each
    fraction. Prefix replay is the preregistered reading; the exact runs show where it is inexact (an online table
    that learned from checks beyond the prefix, or a later item searched on a detector the prefix would not have
    admitted). `make_adapter()` must return a FRESH adapter on the unmodified D0 each call."""
    def one(c):
        adapter = I.check_adapter(make_adapter())
        meter = meter_factory() if meter_factory else None
        led = A.Ledger(arm, salt, c, meter)
        st = build_state(arm, led, dev_logs, witnesses, dev_ledgers)
        if arm in NEEDS_DEV_LOGS and not dev_logs:
            raise ValueError("%s needs development logs (spec 9F/10K)" % arm)
        return _run(arm, adapter, c, salt, triage, st, led, None, replay_timeout_budget=replay_timeout_budget).to_json()
    out = {"arm": arm, "cap": cap, "prefix": {}, "exact": {}, "prefix_vs_exact": {}}
    full = one(cap)
    out["ledger"] = full
    for f in FRACTIONS:
        out["prefix"][str(f)] = A.readout(full, f)
    if exact:
        for f in FRACTIONS:
            ex = A.readout(one(int(f * cap)), 1.0)
            out["exact"][str(f)] = ex
            pa = sorted(map(tuple, out["prefix"][str(f)]["admitted"]))
            ea = sorted(map(tuple, ex["admitted"]))
            out["prefix_vs_exact"][str(f)] = "same" if pa == ea else {"prefix_only": sorted(set(pa) - set(ea)),
                                                                       "exact_only": sorted(set(ea) - set(pa))}
    return out


def arm_neutral_cap(dev_checks_to_accept, dev_hard_cap):
    """Per-gap cap, E2E-1 prereg section 5 (the CF's ruling, 30 Nov 18:42Z; supersedes the spec's 11N proposal):
    cap = max over all arms except NULL of the 90th percentile of per-gap checks to a verified accept on the development
    environments; an unclosed dev gap (None) counts at `dev_hard_cap`; with fewer than 10 development gaps for an arm
    its maximum is used instead of the 90th percentile; rounded up to a power of two; no extra multiple.
    The 90th percentile is the nearest-rank one: the ceil(0.9 * n)-th smallest value.
    Input: {arm: [checks to accept, or None if unclosed, per development gap]}. Returns the cap and what the ledger
    entry must state (dev hard cap, gap counts, each arm's value)."""
    import math
    per_arm = {}
    for arm, vals in sorted(dev_checks_to_accept.items()):
        if arm == "NULL":
            continue
        xs = sorted(dev_hard_cap if v is None else v for v in vals)
        if not xs:
            continue
        if len(xs) < 10:
            per_arm[arm] = {"n_dev_gaps": len(xs), "statistic": "max", "value": xs[-1]}
        else:
            per_arm[arm] = {"n_dev_gaps": len(xs), "statistic": "p90_nearest_rank",
                            "value": xs[int(math.ceil(0.9 * len(xs))) - 1]}
    m = max((v["value"] for v in per_arm.values()), default=0)
    cap = 1
    while cap < m:
        cap *= 2
    return {"cap": cap, "max_value": m, "dev_hard_cap": dev_hard_cap, "per_arm": per_arm,
            "rule": "prereg section 5, CF ruling 2026-11-30T18:42Z"}


def witness_disclosure(adapter, witnesses):
    """Spec 11P: before any run, the number of stored witnesses and how many still fail on D0. If none fails, the
    arm is FRESH-STRONG plus rerun overhead and must be labelled so."""
    still = [w["id"] for w in witnesses if adapter.rerun_witness(w)]
    return {"n_witnesses": len(witnesses), "n_still_failing_on_d0": len(still), "still_failing": still,
            "label": "RECHECK-WITNESS" if still else "FRESH-STRONG + witness rerun overhead"}


def dev_table_report(dev_logs, candidate_sets, salt):
    """Spec owner's freeze item: number of development searches, cells with >= m observations, and whether CONVENTIONAL's
    FIRST ordering (o_0 only) on each given candidate set equals CONVENTIONAL-0u's and FLAT's. `candidate_sets` is
    [(cluster, [candidates])], taken from D0 before the draw. Equal orders mean the frequency floor is non-informative."""
    t2 = P.table_from_dev_logs(dev_logs, depth=2)
    t0 = P.table_from_dev_logs(dev_logs, depth=0)
    flat = P.FailTable(0)
    same0, sameflat = [], []
    for cluster, cands in candidate_sets:
        def order(t):
            return [c["edit"] for c in sorted(cands, key=lambda c: P.cond_key(salt, c, t, [cluster]))]
        o2 = order(t2)
        same0.append(o2 == order(t0))
        sameflat.append(o2 == order(flat))
    return {"n_dev_searches": len(dev_logs), "cells_depth2": len(t2.cells), "cells_ge_m": t2.cells_at_least(),
            "conventional_eq_0u_all": all(same0) if same0 else None,
            "conventional_eq_flat_all": all(sameflat) if sameflat else None,
            "per_set": [{"eq_0u": a, "eq_flat": b} for a, b in zip(same0, sameflat)]}


def summary_rows(results):
    """One row per arm per fraction: admitted, checks (by type), CPU and elapsed (A and B), kept apart."""
    rows = []
    for r in results:
        for f, ro in r["prefix"].items():
            rows.append({"arm": r["arm"], "fraction": float(f), "n_admitted": ro["n_admitted"],
                         "admitted_items": [a[0] for a in ro["admitted"]], "checks": ro["counts"],
                         "cpu_s": ro["cpu_s"], "elapsed_s": ro["elapsed_s"],
                         "prefix_vs_exact": r["prefix_vs_exact"].get(f, "not run")})
    return rows


# ---------------------------------------------------------------------------------------------------------------
# Freeze manifest (spec 9I): hashes of the code now; T, witnesses, SALT and gap order are added at freeze time.

CODE_FILES = ("arm_runner.py", "policies.py", "accounting.py", "adapter_iface.py", "evo_shim.py")


def sha256_file(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""):
            h.update(b)
    return h.hexdigest()


def manifest(extra=None):
    m = {"schema": "e2e1-arms-freeze/1", "arms": list(ARMS), "alpha": P.ALPHA, "m": P.M_MIN,
         "tie_break": "sha256(SALT + '\\x00' + canonical edit string), hex ascending (policies.salted_rank)",
         "backoff": "(kind, last 2 obs) -> (kind, last obs) -> (kind, ()); first cell with >= m tries; if none, "
                    "(kind, ()) with Laplace even below m; an empty cell gives 1/2",
         "fractions": list(FRACTIONS), "code": {}}
    for f in CODE_FILES:
        p = os.path.join(HERE, f)
        if os.path.exists(p):
            m["code"][f] = sha256_file(p)
    for k, v in sorted((extra or {}).items()):
        m[k] = v
    return m


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.path.insert(0, os.path.join(HERE, "tests"))
        import unittest
        import test_arms
        res = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(test_arms))
        sys.exit(0 if res.wasSuccessful() else 1)
    if "--manifest" in sys.argv:
        print(json.dumps(manifest(), indent=1, sort_keys=True))
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
