#!/usr/bin/env python3
"""Assert that several runs (dev_run.py outputs of different arms, and SYSTEM's run_meta if given as JSON) used the
SAME adapter setting (CF freeze condition 2): adapter_kwargs equal, and adapter_meta equal on every key except the
per-run ones listed in RUN_KEYS; knowledge_sha256_by_gap must agree on every gap that both runs acquired.

    python3 -B check_setup.py RUN1.json RUN2.json [...]      exit 0 and "setup equal" or exit 1 with the differences
    python3 -B check_setup.py --plan-compare PC.json [...]   assert a WITH-localize plan_compare output shows the arms' move space
        equals SYSTEM's (CF ruling, PI 05:28Z): on every gap only_system = 0, only_arm = 0, the arm's pre-truncation list
        (order included) equals SYSTEM's, knowledge sha equal, triage and plan equal
    python3 -B check_setup.py --system-order PC.json SYSTEM_RUN.jsonl   STATIC-SYSTEM-ORDER (history []) reproduces SYSTEM's
        logged order of its first gap, id for id (repeats reduced to the first copy)
    python3 -B check_setup.py --counted RUN.json [...] [--state DEV_LOGS WITNESSES LEDGER...] [--system-run-start RS.json]
        replay-timeout budget (SYSTEM's --replay-timeout-budget): absent in every run = off; a run that has it needs the
        same N in every run and in SYSTEM's run_start record (RS.json, the first record of run.jsonl); --counted always needs
        --system-run-start, compared even when SYSTEM's budget is off
        RS.json also checks every run's --loc-widen rule and --replay-call-cap (replay_call_cap_s) and --parent-relative-cap against SYSTEM's, and with --counted that every run was started
        with --expect-d0-tree and ran on SYSTEM's run_start tree
        the --state files are found by the shas the runs name; every item in them must be a dev gap of the run (fail closed)
    python3 -B check_setup.py --counted RUN.json [...]       also assert each run is on the counted E2E-1 setting (CF 01:58Z):
        adapter_kwargs go_only True, local_go_test "off", protocols_md given; run_meta go_only True, local_verify replay only,
        m1_vocabulary "exact", protocols_md_sha256 = PROTOCOLS_SHA256, m1_arm R-label (labels supplied) or R-none (withheld),
        check cap <= adapter_meta.m2_max_candidates (SYSTEM's list cap, 200)
"""
import hashlib
import json
import re
import sys

PER_GAP_KEYS = ("pre_truncation_sha256", "knowledge_sha256", "n_vacuous_last")   # dev_run per_gap, compared where both searched
RUN_KEYS = ("knowledge_sha256_by_gap",)    # filled during a run; compared gap by gap where both have the gap


def setup_of(d):
    meta = d.get("adapter_meta") if "adapter_meta" in d else d
    return d.get("adapter_kwargs"), meta or {}


PROTOCOLS_SHA256 = "cf282324f04ebae351c6736b1afe7ac76f39b0a33c153adaeef142b0121538c6"   # supplied PROTOCOLS_e5c0f90.md
M1_ARM = {"supplied": "R-label", "withheld": "R-none"}
ADAPTER_SETTING_KEYS = ("go_only", "local_verify", "protocols_md_sha256", "go_test_subset_sha256")   # v8 R4, SYSTEM vs arm


def counted_errors(name, d):
    """Differences of one run output from the counted E2E-1 adapter setting (empty: counted)."""
    kw, m = setup_of(d)
    kw, errs = kw or {}, []
    for k, want in (("go_only", True), ("local_go_test", "off")):
        if kw.get(k) != want:
            errs.append("%s: adapter_kwargs.%s=%r, counted needs %r" % (name, k, kw.get(k), want))
    if not kw.get("protocols_md"):
        errs.append("%s: adapter_kwargs.protocols_md missing" % name)
    want_arm = M1_ARM.get(d.get("labels", "supplied"))
    for k, ok, want in (("go_only", m.get("go_only") is True, True),
                        ("local_verify", str(m.get("local_verify", "")).startswith("replay only"), "replay only ..."),
                        ("m1_vocabulary", m.get("m1_vocabulary") == "exact", "exact"),
                        ("protocols_md_sha256", m.get("protocols_md_sha256") == PROTOCOLS_SHA256, PROTOCOLS_SHA256),
                        ("m1_arm", m.get("m1_arm") == want_arm, want_arm)):
        if not ok:
            errs.append("%s: run_meta.%s=%r, counted needs %r" % (name, k, m.get(k), want))
    if not (d.get("arm_localize") or {}).get("applied"):       # CF 05:28Z: localize on for every arm, from the run record
        errs.append("%s: arm_localize.applied=%r in the run record, counted needs True" % (name, (d.get("arm_localize") or {}).get("applied")))
    m2 = m.get("m2_max_candidates")
    if not isinstance(d.get("cap"), int) or not isinstance(m2, int) or d["cap"] > m2:   # CF 08:30Z (C): orders match only
        errs.append("%s: check cap %r vs m2_max_candidates %r, counted needs cap <= m2_max_candidates" % (name, d.get("cap"), m2))
    if kw.get("infer_structure") or kw.get("structure_transforms") or "infer_structure" in m:   # KH on #493 condition 1
        errs.append("%s: STRUCT-0 infer_structure is on (adapter_kwargs or run_meta.infer_structure); it reads project-folder dev "
                    "set 1 traffic, which a counted learner must not see: counted needs it off" % name)
    for g, pg in sorted((d.get("per_gap") or {}).items()):     # CF 05:07Z: no silent skip of the supplied-knowledge compare
        if not pg.get("supplied_knowledge_sha256"):
            errs.append("%s: per_gap[%s].supplied_knowledge_sha256 missing, counted needs it on every searched gap" % (name, g))
    return errs


def timeout_budget_of(d):
    """The replay-timeout budget a run was on: an arms dev_run output (top level, set only when on) or SYSTEM's run_start
    record (payload key, set only when on). None = off."""
    if "payload" in d:
        return (d.get("payload") or {}).get("replay_timeout_budget")
    return d.get("replay_timeout_budget")


def timeout_budget_errors(runs, system_run_start=None, counted=False):
    """Absent everywhere: off, no error. Otherwise the same N in every run and in SYSTEM's run_start when given. --counted
    always needs SYSTEM's run_start (--system-run-start), and its value is compared even when it is None (off), so a
    SYSTEM-on / arms-off mismatch cannot pass silently (KH on #443 7e763807)."""
    errs = []
    if counted and system_run_start is None:
        errs.append("--counted needs SYSTEM's run_start (--system-run-start): the replay-timeout budget must be compared with SYSTEM's")
    vals = [(n, timeout_budget_of(d)) for n, d in runs]
    if system_run_start is not None:
        vals.append(system_run_start)
    if len(set(v for _, v in vals)) > 1:
        errs.append("replay_timeout_budget differs: %s" % ", ".join("%s=%r" % nv for nv in vals))
    return errs


def system_run_start_errors(runs, run_start, counted=False):
    """Every arm run against SYSTEM's run_start record (KH notes on #431):
    (a) the --loc-widen rule (absent = "none" on both sides; SYSTEM writes the key only when on) equals SYSTEM's;
    (d) the adapter setting: go_only, local_verify, protocols_md_sha256 and go_test_subset_sha256 of SYSTEM's run_start adapter_meta
        equal each run's adapter_meta (v8 R4: a counted SYSTEM run uses --e2e1-protocols-md, as the arms); with --counted a run_start
        without adapter_meta is refused;
    (c) SYSTEM's --replay-call-cap (run_start replay_call_cap_s, absent = off) equals the run's (absent = off; ARMS-COST-PARITY);
    (d) SYSTEM's --parent-relative-cap (run_start parent_relative_cap, absent = off) equals the run's (absent = off). chunk_walls
        is record-only (it changes no verdict) and is not compared;
    (b) --counted: every run was started with --expect-d0-tree (dev_run refuses a mismatch) and its D0 tree
        (gate_setting.d0_tree) equals SYSTEM's run_start tree, so the arms ran on SYSTEM's D0 (the 7 Dec tree lesson)."""
    pl = (run_start or {}).get("payload") or {}
    errs = []
    sys_rule = pl.get("loc_widen") or "none"
    for n, d in runs:
        rule = d.get("loc_widen") or "none"
        if rule != sys_rule:
            errs.append("loc_widen: %s=%r vs SYSTEM run_start %r" % (n, rule, sys_rule))
    sys_meta = pl.get("adapter_meta")             # (d) the adapter setting (v8 R4): SYSTEM's run_start adapter_meta vs each run's
    if isinstance(sys_meta, dict):
        for n, d in runs:
            m = setup_of(d)[1]
            for k in ADAPTER_SETTING_KEYS:
                if m.get(k) != sys_meta.get(k):
                    errs.append("adapter_meta.%s: %s=%r vs SYSTEM run_start %r (SYSTEM's --e2e1-protocols-md must match the arms' "
                                "adapter setting)" % (k, n, m.get(k), sys_meta.get(k)))
    elif counted:
        errs.append("SYSTEM run_start has no adapter_meta: the adapter setting cannot be compared")
    sys_cap = pl.get("replay_call_cap_s")         # (c) SYSTEM writes it only when --replay-call-cap is on; absent = off
    for n, d in runs:
        cap = d.get("replay_call_cap_s")          # the arm's dev_run --replay-call-cap, recorded only when on
        if cap != sys_cap:
            errs.append("replay_call_cap_s: %s=%r vs SYSTEM run_start %r (arms and SYSTEM need the same --replay-call-cap)" % (n, cap, sys_cap))
    sys_prc = pl.get("parent_relative_cap")       # (d) SYSTEM's --parent-relative-cap (#471): its run_start dict, absent = off
    for n, d in runs:
        prc = d.get("parent_relative_cap")        # the arms have no such setting today, so a SYSTEM cap is always refused
        if prc != sys_prc:
            errs.append("parent_relative_cap: %s=%r vs SYSTEM run_start %r (the arms do not honour --parent-relative-cap)" % (n, prc, sys_prc))
    if counted:
        sys_tree = pl.get("tree")
        if not sys_tree:
            errs.append("SYSTEM run_start has no tree: --counted needs it to check the arms' D0")
        for n, d in runs:
            if not (d.get("expect_d0_tree") or {}).get("equal"):
                errs.append("%s: --counted needs a run started with --expect-d0-tree (SYSTEM's recorded D0)" % n)
            tree = (d.get("gate_setting") or {}).get("d0_tree")
            if sys_tree and tree != sys_tree:
                errs.append("d0_tree: %s=%r vs SYSTEM run_start %r" % (n, tree, sys_tree))
    return errs


def run_start_errors_from_file(runs, rs_path, counted=False):
    with open(rs_path) as f:
        return system_run_start_errors(runs, json.load(f), counted)


GAP_KEY_RE = re.compile(r"G[0-9a-f]{16}")     # SYSTEM's gap_key form
FORBIDDEN = ("e2e1_hidden", "hidden_gap", "task_source_sealed", "m5_selection_sealed", "baseline_prompts_")


def _strings(x):
    if isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            for s in _strings(v):
                yield s
    elif isinstance(x, list):
        for v in x:
            for s in _strings(v):
                yield s
    elif x is not None:
        yield str(x)


def accepted_gap_ids(d, peers=()):
    """The dev gap ids a run's state may name: the run's dev set (dev_set_gap_ids, every M1 gap of its traffic) if it
    records one; else its own gap_ids when it searched the whole set; else (a --only-gaps run, e.g. leave-one-gap-out)
    the gap_ids of a whole-set peer run on the same traffic (same traffic_sha256). None when there is no such source."""
    if d.get("dev_set_gap_ids"):
        return set(d["dev_set_gap_ids"]), "dev_set_gap_ids"
    if not d.get("only_gaps") and d.get("gap_ids"):
        return set(d["gap_ids"]), "gap_ids"
    full = [p for p in peers if not p.get("only_gaps") and p.get("gap_ids") and d.get("traffic_sha256")
            and p.get("traffic_sha256") == d.get("traffic_sha256")]
    sets = {tuple(sorted(p.get("dev_set_gap_ids") or p["gap_ids"])) for p in full}
    if len(sets) == 1:
        return set(sets.pop()), "whole-set peer on the same traffic"
    return None, "no whole-set run on the same traffic" if not sets else "whole-set peers disagree"


def consumed_ledger_shas(d):
    """The dev ledger shas the run consumed, from its own ledger (build_state's acquire event), plus any file shas the
    run record names."""
    out = []
    for e in (d.get("ledger") or {}).get("events", []):
        if e.get("op") == "acquire":
            out += list(e.get("dev_ledger_sha256") or [])
    return sorted(set(out) | set(d.get("dev_ledgers_sha256") or []))


def provenance_errors(name, d, state_paths, peers=()):
    """CF/PI 08:30Z (A), fail closed: the files behind an arm's dev-derived state (dev logs, witnesses, dev ledgers) are
    found among `state_paths` by the sha256 the run record names (the ledgers by the shas the run's own acquire event
    records), so the check binds to what the run consumed, not to which file was passed. Every item they name (log
    "item", witness "gap", ledger event "item") and every SYSTEM gap key anywhere in them must be one of the run's dev
    gaps (accepted_gap_ids); a hidden or sealed path name fails. The hidden ids are not known here, so this is the
    inverse check. Returns (errors, number of items checked)."""
    errs, n = [], 0
    accepted, src = accepted_gap_ids(d, peers)
    want = [("dev logs", d.get("dev_logs_sha256")), ("witnesses", d.get("witnesses_sha256"))]
    want = [(k, x) for k, x in want if x]
    led = consumed_ledger_shas(d)
    if want and not led:
        errs.append("%s: dev-derived state but no dev ledger sha in the run (fail closed)" % name)
    want += [("dev ledger", x) for x in led]
    if not want:
        return errs, 0
    if not accepted:
        return errs + ["%s: no dev gap list to check the state against: %s (fail closed)" % (name, src)], 0
    by_sha = {}
    for p in state_paths:
        with open(p, "rb") as f:
            by_sha[hashlib.sha256(f.read()).hexdigest()] = p
    for kind, sha in want:
        if sha not in by_sha:
            errs.append("%s: %s file sha256 %s not given (fail closed)" % (name, kind, sha))
            continue
        with open(by_sha[sha]) as f:
            obj = json.load(f)
        if kind == "dev logs":
            named = [lg.get("item") for lg in obj]
        elif kind == "witnesses":
            named = [w.get("gap") for w in obj]
        else:
            named = [e["item"] for e in obj.get("events", []) if "item" in e]
        for it in named:
            n += 1
            if it not in accepted:
                errs.append("%s: %s names item %r, not a dev gap of this run" % (name, kind, it))
        for s in _strings(obj):
            for g in GAP_KEY_RE.findall(s):
                n += 1
                if g not in accepted:
                    errs.append("%s: %s refers to gap key %s, not a dev gap of this run" % (name, kind, g))
            if any(t in s for t in FORBIDDEN):
                errs.append("%s: %s refers to a hidden or sealed location" % (name, kind))
    return errs, n


DETECTOR_KEYS = ("tree_id", "knowledge_sha256_by_gap")   # end-of-run detector state and the adapter's own gap index (g01...)


def admitted_prefix(d):
    """Items observed before the run's first admission (None: the run admitted nothing). Up to there the detector is D0 in
    every arm; after an admission it differs per arm, so per-gap lists and knowledge are compared on that prefix only."""
    ev = ((d.get("ledger") or {}).get("events")) or []
    out = []
    for e in ev:
        if e.get("op") == "admit":
            return out
        if e.get("op") == "observe" and e.get("item") not in out:
            out.append(e.get("item"))
    return None


def compare_detail(runs):
    """runs: [(name, dict)]. Returns (differences, coverage). Per pair (first run vs each other run), per gap searched in both:
    - the supplied-knowledge sha is compared on every gap;
    - on the pre-admission prefix (gaps observed before the EARLIEST first admission of the two runs; all gaps when neither
      admitted) the detector is D0 in both, so tree_id and every PER_GAP_KEYS field are compared, with no exception;
    - after it, a gap is compared on every field only where both runs recorded the same tree_id; otherwise it is listed as
      not compared ("different detector tree", or "tree_id not recorded"), never skipped silently.
    A gap searched in one run only is listed as not compared too. coverage: [{pair, compared: [...], not_compared: [...]}]."""
    diffs, coverage = [], []
    (n0, d0), rest = runs[0], runs[1:]
    kw0, m0 = setup_of(d0)
    pre0 = admitted_prefix(d0)
    if m0 == {}:
        diffs.append("%s: no adapter_meta" % n0)
    for n, d in rest:
        kw, m = setup_of(d)
        if kw != kw0:
            diffs.append("adapter_kwargs %s=%r vs %s=%r" % (n0, kw0, n, kw))
        if m == {}:
            diffs.append("%s: no adapter_meta" % n)
        pre = admitted_prefix(d)
        moved = pre0 is not None or pre is not None
        for k in sorted(set(m0) | set(m)):
            if moved and k in DETECTOR_KEYS:          # end-of-run detector state; covered per gap below
                continue
            if k in RUN_KEYS:
                a, b = m0.get(k) or {}, m.get(k) or {}
                for g in sorted(set(a) & set(b)):
                    if a[g] != b[g]:
                        diffs.append("%s[%s]: %s=%s vs %s=%s" % (k, g, n0, a[g], n, b[g]))
            elif m0.get(k) != m.get(k):
                diffs.append("adapter_meta.%s: %s=%r vs %s=%r" % (k, n0, m0.get(k), n, m.get(k)))
        if d0.get("loc_widen", "none") != d.get("loc_widen", "none"):   # SYSTEM's --loc-widen rule (PR C): one for every arm
            diffs.append("loc_widen: %s=%r vs %s=%r" % (n0, d0.get("loc_widen", "none"), n, d.get("loc_widen", "none")))
        if "gap_ids" in d0 and "gap_ids" in d:
            if d0.get("only_gaps") or d.get("only_gaps"):     # a --only-gaps run observes a subset of the dev set
                sub, sup = (d0, d) if d0.get("only_gaps") and not d.get("only_gaps") else (d, d0)
                if not set(sub["gap_ids"]) <= set(sup["gap_ids"]) or (
                        sub.get("only_gaps") and set(sub["gap_ids"]) != set(sub["only_gaps"].split(","))):
                    diffs.append("gap_ids: %s=%r vs %s=%r (an --only-gaps run must observe exactly its gaps, "
                                 "inside the other run's set)" % (n0, d0["gap_ids"], n, d["gap_ids"]))
            elif d0["gap_ids"] != d["gap_ids"]:
                diffs.append("gap_ids: %s=%r vs %s=%r" % (n0, d0["gap_ids"], n, d["gap_ids"]))
        p0, p = d0.get("per_gap") or {}, d.get("per_gap") or {}
        prefix = None if not moved else set(pre0 if pre0 is not None else p0) & set(pre if pre is not None else p)
        cov = {"pair": [n0, n], "compared": [], "not_compared": []}
        for g in sorted(set(p0) ^ set(p)):
            cov["not_compared"].append({"gap": g, "why": "searched in one run only"})
        for g in sorted(set(p0) & set(p)):
            a, b = p0[g], p[g]
            if "supplied_knowledge_sha256" in a or "supplied_knowledge_sha256" in b:
                if a.get("supplied_knowledge_sha256") != b.get("supplied_knowledge_sha256"):
                    diffs.append("per_gap[%s].supplied_knowledge_sha256: %s=%s vs %s=%s" % (
                        g, n0, a.get("supplied_knowledge_sha256"), n, b.get("supplied_knowledge_sha256")))
            if prefix is None or g in prefix:
                where = "pre-admission"
            elif a.get("tree_id") is not None and a.get("tree_id") == b.get("tree_id"):
                where = "same detector tree"
            else:
                why = "tree_id not recorded" if a.get("tree_id") is None or b.get("tree_id") is None else "different detector tree"
                cov["not_compared"].append({"gap": g, "why": why})
                continue
            cov["compared"].append({"gap": g, "where": where})
            if a.get("tree_id") != b.get("tree_id"):
                diffs.append("per_gap[%s].tree_id: %s=%s vs %s=%s" % (g, n0, a.get("tree_id"), n, b.get("tree_id")))
            for f in PER_GAP_KEYS:
                if a.get(f) != b.get(f):
                    diffs.append("per_gap[%s].%s: %s=%s vs %s=%s" % (g, f, n0, a.get(f), n, b.get(f)))
        coverage.append(cov)
    return diffs, coverage


def compare(runs):
    """runs: [(name, dict)]. Returns a list of difference strings (empty: equal)."""
    return compare_detail(runs)[0]


def plan_compare_errors(name, out):
    """Differences of one plan_compare output from move-space equality with SYSTEM (empty: equal on every gap)."""
    errs = []
    if not (out.get("arm_localize") or {}).get("applied"):
        errs.append("%s: plan_compare ran without localize; the equality check needs the arms localized" % name)
    rows = out.get("rows") or []
    if not rows:
        errs.append("%s: no gaps" % name)
    for r in rows:
        c, k = r.get("cands") or {}, r.get("knowledge") or {}
        for f, ok in (("only_system", c.get("only_system") == 0), ("only_arm", c.get("only_arm") == 0),
                      ("arm_pre_truncation_list_eq_system", c.get("arm_pre_truncation_list_eq_system") is True),
                      ("knowledge_sha256", k.get("arm_knowledge_sha256") is not None
                       and k.get("arm_knowledge_sha256") == k.get("system_knowledge_sha256")),
                      ("triage", (r.get("triage") or {}).get("arm") == (r.get("triage") or {}).get("system")),
                      ("plan", (r.get("plan") or {}).get("arm_eq_system") is True),
                      ("system_probes (SYSTEM would run a charged probe the arms do not: needs_probe and the adapter has probe())",
                       isinstance(r.get("needs_probe"), bool) and isinstance(r.get("adapter_has_probe"), bool)
                       and r.get("system_probes") is False
                       and not (r["needs_probe"] and r["adapter_has_probe"]))):   # CF 08:35Z: either missing fails
            if not ok:
                errs.append("%s: gap %s: %s differs from SYSTEM" % (name, r.get("gap"), f))
    return errs


def first_order_record(log_path):
    """SYSTEM's first `order` record of a run log (the first gap, searched with an empty history)."""
    with open(log_path) as f:
        for line in f:
            pl = (json.loads(line).get("payload") or {}) if line.strip() else {}
            if isinstance(pl, dict) and pl.get("stage") == "order":
                return pl
    return None


def system_order_errors(pc, log_path):
    """Engineer/PI 05:53Z: STATIC-SYSTEM-ORDER with history [] must reproduce, id for id, SYSTEM's logged order on the first
    gap of a real SYSTEM run. SYSTEM's order keeps byte-identical repeats of a diff; the arms keep the first copy, so
    SYSTEM's order is reduced to the first occurrence of each diff (via plan_compare's id -> diff map) before comparing."""
    rec = first_order_record(log_path)
    if rec is None:
        return ["%s: no order record" % log_path], None
    row = [r for r in pc.get("rows") or [] if r.get("gap") == rec.get("gap")]
    if not row:
        return ["plan_compare has no row for SYSTEM's first gap %s" % rec.get("gap")], None
    row = row[0]
    if row.get("static_order_ids") is None:
        return ["plan_compare row %s has no static_order_ids" % rec.get("gap")], None
    dsha = {}
    for i, d in zip(row["system_list_ids"], row["system_list_diff_sha256"]):
        dsha.setdefault(i, d)
    sys_ids, seen = [], set()
    for x in rec.get("order") or []:
        cid = x[0] if isinstance(x, list) else x
        key = dsha.get(cid, "id:" + str(cid))
        if key in seen:
            continue
        seen.add(key)
        sys_ids.append(cid)
    arm = row["static_order_ids"]
    info = {"gap": rec.get("gap"), "n_system_order": len(rec.get("order") or []), "n_system_dedup": len(sys_ids), "n_arm": len(arm)}
    if arm != sys_ids:
        k = next((j for j, (a, b) in enumerate(zip(arm, sys_ids)) if a != b), min(len(arm), len(sys_ids)))
        return ["STATIC-SYSTEM-ORDER differs from SYSTEM's order on %s at position %d (arm %s, SYSTEM %s; lengths %d vs %d)"
                % (rec.get("gap"), k, arm[k] if k < len(arm) else None, sys_ids[k] if k < len(sys_ids) else None,
                   len(arm), len(sys_ids))], info
    return [], info


def main(argv=None):
    paths = list(argv if argv is not None else sys.argv[1:])
    if paths and paths[0] == "--system-order":
        with open(paths[1]) as f:
            pc = json.load(f)
        errs, info = system_order_errors(pc, paths[2])
        if errs:
            print("\n".join(errs))
            return 1
        print("STATIC-SYSTEM-ORDER reproduces SYSTEM's logged order id for id: gap %(gap)s, %(n_arm)d candidates "
              "(SYSTEM %(n_system_order)d with repeats, %(n_system_dedup)d without)" % info)
        return 0
    if paths and paths[0] == "--plan-compare":
        errs, n = [], 0
        for p in paths[1:]:
            with open(p) as f:
                out = json.load(f)
            n += len(out.get("rows") or [])
            errs += plan_compare_errors(p, out)
        if errs or not paths[1:]:
            print("\n".join(errs or ["give plan_compare outputs"]))
            return 1
        print("move space equal to SYSTEM (with localize): %d files, %d gaps; only_system 0, only_arm 0, list, order, "
              "knowledge, triage and plan identical on every gap" % (len(paths) - 1, n))
        return 0
    counted = "--counted" in paths
    paths = [p for p in paths if p != "--counted"]
    sys_rs = None
    if "--system-run-start" in paths:            # --system-run-start RS.json: SYSTEM's run_start record (one JSON object)
        i = paths.index("--system-run-start")
        rs_path = paths[i + 1]
        paths = paths[:i] + paths[i + 2:]
        sys_rs = (rs_path, timeout_budget_of(json.load(open(rs_path))))
    state = []
    if "--state" in paths:                       # --state FILE...: the dev logs, witnesses and ledgers behind the runs
        i = paths.index("--state")
        paths, state = paths[:i], paths[i + 1:]
    if len(paths) < (1 if counted else 2):
        raise SystemExit("give at least two run outputs (or --counted and one)")
    runs = [(p, json.load(open(p))) for p in paths]
    diffs, coverage = compare_detail(runs) if len(runs) > 1 else ([], [])
    diffs += timeout_budget_errors(runs, sys_rs, counted)
    if sys_rs is not None:                       # loc_widen always; with --counted also the D0 tree
        diffs += run_start_errors_from_file(runs, sys_rs[0], counted)
    if counted:
        n_items, n_state = 0, 0
        for n, d in runs:
            diffs += counted_errors(n, d)
            e, k = provenance_errors(n, d, state, [r for _, r in runs])
            diffs += e
            n_items += k
            n_state += 1 if k else 0
        print("provenance: %d runs with dev-derived state, %d items checked against the run's own dev gap list" % (n_state, n_items))
    nc = sum(len(c["compared"]) for c in coverage)
    nn = sum(len(c["not_compared"]) for c in coverage)
    for c in coverage:
        for x in c["not_compared"]:
            print("not compared: %s vs %s gap %s: %s" % (c["pair"][0], c["pair"][1], x["gap"], x["why"]))
    if diffs:
        print("\n".join(diffs))
        return 1
    print("setup equal: %d runs%s; per-gap pairs compared %d, not compared %d" % (
        len(paths), " (counted setting, arm_localize applied in every run record)" if counted else "", nc, nn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
