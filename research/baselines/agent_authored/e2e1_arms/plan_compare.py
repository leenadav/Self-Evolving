#!/usr/bin/env python3
"""Arm-vs-SYSTEM equivalence check on the development D0 (CF request): for every M1 gap, compare
(1) the candidate set the arms get through the shim with the set SYSTEM's Run.acquire builds, and
(2) the dev-check observation plan the arms get with the one SYSTEM's Run.plan returns.

SYSTEM's side is a real Run (made with __init__, a null gate, a scratch log). It runs Run.localize first, as
Run.round does, because localize extends m1["sites"] with the gap family's registration and validator sites and
operator_candidates reads m1["sites"]. The arms' side is the shim exactly as dev_run.py builds it. The output reports
both sides with and without localize, so any difference is attributed to a named SYSTEM stage.

    python3 -B plan_compare.py --edv0 EDV0 --repo PD --traffic traffic_dev.jsonl --work DIR --seed 0 --cand-cap 40 \\
        [--labels supplied|withheld] [--system-log LOG.jsonl ...] --out OUT.json
    python3 -B plan_compare.py --place OUT.json LOG.jsonl ...   (join SYSTEM logs that land later)
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arm_runner as R   # noqa: E402
import policies as P   # noqa: E402
import evo_shim as S   # noqa: E402
import dev_run as D   # noqa: E402


def h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


class NullGate(object):
    kind = "none (plan_compare: no submissions)"


def system_knowledge(run, know, m1):
    """SYSTEM's Run.acquire knowledge: the adapter's records plus, from #372 1cbc32b, Run.length_knowledge(m1)."""
    know = list(know)
    lk = run.length_knowledge(m1) if hasattr(run, "length_knowledge") else None
    if lk:
        know.append(lk)
    return know, lk


def S_canon(run, obj):
    import sys as _s
    st = getattr(_s.modules.get(type(run).__module__), "S", None)
    return st.canonical(obj) if st is not None else json.dumps(obj, sort_keys=True, separators=(",", ":"))


def values_of(know):
    out = set()
    for k in know:
        p = k.get("payload") or {}
        for v in p.get("values", []) if isinstance(p, dict) else []:
            out.add(json.dumps(v, sort_keys=True))
    return out


def system_cands(run, ad, m1, know):
    cands = list(ad.candidates(m1, know))
    ops, _ = run.operator_candidates(m1, know)
    seen = {c["diff"] for c in cands}
    cands += [c for c in ops if c["diff"] not in seen]
    if run.labels == "withheld":
        cands = [c for c in cands if (c.get("meta") or {}).get("value_source") != "labels"]
    return [(c.get("candidate_id"), c["diff"]) for c in cands]


def system_admitted(paths):
    """{gap: [candidate_id, ...]} of the candidates SYSTEM admitted, from its store logs (stage "attempt", admitted)."""
    out = {}
    for p in paths or []:
        with open(p) as f:
            for line in f:
                pl = (json.loads(line).get("payload") or {}) if line.strip() else {}
                if isinstance(pl, dict) and pl.get("stage") == "attempt" and pl.get("admitted"):
                    out.setdefault(pl.get("gap"), []).append((pl.get("candidate") or {}).get("candidate_id"))
    return out


def system_ordering(paths):
    """{gap: {...}} SYSTEM-only ORDER facts from its `order` records (not move-space differences): n_routed_first and
    unsupported_family (library_register for a family the detector calls an unsupported candidate goes first),
    n_vacuous_last, n_candidates."""
    out = {}
    for p in paths or []:
        with open(p) as f:
            for line in f:
                pl = (json.loads(line).get("payload") or {}) if line.strip() else {}
                if isinstance(pl, dict) and pl.get("stage") == "order":
                    out[pl.get("gap")] = {k: pl.get(k) for k in ("n_routed_first", "unsupported_family", "n_vacuous_last",
                                                                  "n_candidates")}
    return out


def repeats(cand_list):
    """Repeated diffs in SYSTEM's ordered list [(candidate_id, diff)]: the shim keeps the first and drops the later copies (byte-
    identical, so the set is unchanged). One entry per repeated diff: its sha256, every position and candidate id, and the diff."""
    pos = {}
    for i, (cid, d) in enumerate(cand_list):
        pos.setdefault(d, []).append((i, cid))
    return [{"diff_sha256": hashlib.sha256(d.encode()).hexdigest(), "positions": [i for i, _ in ps],
             "candidate_ids": [c for _, c in ps], "diff": d} for d, ps in pos.items() if len(ps) > 1]


def place(cids, arm_ids, raw_ids, loc_ids):
    return [{"candidate_id": cid, "in_arm_list": cid in arm_ids, "only_system": cid not in arm_ids,
             "why_only_system": (None if cid in arm_ids else "localize_extra_site" if cid in set(loc_ids) - set(raw_ids)
                                 else "system_knowledge" if cid in raw_ids else "not_regenerated")} for cid in cids]


def place_offline(out_path, logs):
    """Join a finished plan_compare output with SYSTEM store logs that landed later (no adapter work)."""
    out = json.load(open(out_path))
    admitted, ordering = system_admitted(logs), system_ordering(logs)
    for r in out["rows"]:
        ids = r["ids"]
        r["system_ordering_difference"] = ordering.get(r["gap"])
        r["system_admitted"] = place(admitted.get(r["gap"], []), set(ids["arm"]), set(ids["system_no_localize"]),
                                     set(ids["system"]))
    out["system_logs"] = [{"path": p, "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()} for p in logs]
    out["unplaced_gaps"] = sorted(set(admitted) - {r["gap"] for r in out["rows"]}, key=str)
    with open(out_path, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    return out


def main(argv=None):
    if argv is None and len(sys.argv) > 1 and sys.argv[1] == "--place":
        out = place_offline(sys.argv[2], sys.argv[3:])
        print(json.dumps([(r["gap"], r["system_admitted"]) for r in out["rows"]], indent=1))
        return
    ap = argparse.ArgumentParser()
    for k in ("--edv0", "--repo", "--traffic", "--work", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--cand-cap", type=int, required=True)
    ap.add_argument("--labels", default="supplied", choices=["supplied", "withheld"])
    ap.add_argument("--adapter-kwargs", default="{}", help="JSON kwargs for ProtocolAdapter, as SYSTEM's")
    ap.add_argument("--arm-localize", default="both", choices=["supplied", "both", "off"],
                    help="as dev_run: the arms get SYSTEM's Run.localize family sites (default both label modes, as SYSTEM)")
    ap.add_argument("--loc-widen", default="none", choices=list(S.LOC_WIDEN), help="SYSTEM's --loc-widen rule (PR C), ON for both sides")
    ap.add_argument("--system-log", nargs="*", default=[], help="SYSTEM dev-run store logs: where its admitted candidates lie")
    ap.add_argument("--knockout-patch", action="append", default=[],
                    help="a unified-diff knockout for D0, as dev_run --knockout-patch (repeatable); absent: the builtin set-1 knockouts")
    ap.add_argument("--base", help="pinned base commit of D0, as dev_run --base; absent: the default pin")
    a = ap.parse_args(argv)
    edv0 = os.path.abspath(a.edv0)
    sysd = S.load_system(edv0, seed=a.seed, expect_cand_cap=a.cand_cap, labels=a.labels, loc_widen=a.loc_widen)
    from adapter.protocol import adapter as PA, clone as CL   # noqa: E402
    from dev_gaps.knockouts import KNOCKOUTS   # noqa: E402
    from run import edv0 as RUN   # noqa: E402
    clone = os.path.join(a.work, "clone")
    shutil.rmtree(clone, ignore_errors=True)
    D.build_d0(clone, a.repo, KNOCKOUTS, a.knockout_patch, CL.materialize, a.base)   # as dev_run (#444): builtin set 1, or patches
    m1_arm = "R-label" if a.labels == "supplied" else "R-none"
    ad = PA.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [os.path.abspath(a.traffic)], m1_arm=m1_arm,
                            **json.loads(a.adapter_kwargs))
    run = RUN.Run(ad, NullGate(), os.path.join(a.work, "system_log.jsonl"), cand_cap=a.cand_cap, seed=a.seed, labels=a.labels,
                  **({} if a.loc_widen == "none" else {"loc_widen": a.loc_widen}))
    arm_loc = a.arm_localize == "both" or (a.arm_localize == "supplied" and a.labels == "supplied")
    sh = S.EvoShim(ad, NullGate(), system=sysd, expect_m1_vocabulary=ad.m1_vocab, arm_localize=arm_loc)
    triage, triage_sha, _ = R.load_core_triage(os.path.dirname(edv0))
    admitted = system_admitted(a.system_log)
    rows = []
    for it in sh.items():
        gid, m1 = it["id"], it["_gap"]
        run.cur = {"gap": gid}
        sys_ev = run.evidence({"id": gid, "m1": m1})
        tri = {"arm": triage(it["evidence"])[0], "system": triage(sys_ev)[0], "evidence_equal": it["evidence"] == sys_ev}
        arm_c = sh.candidates(it)
        arm = [c["_diff"] for c in arm_c]
        arm_ids = {c["_id"] for c in arm_c}
        arm_know = sh._know[gid]                  # the arm's knowledge: the adapter's own acquisition (M2), cached
        sys_know, lk = system_knowledge(run, arm_know, m1)
        sys_raw_c = system_cands(run, ad, m1, sys_know)
        sys_raw = [d for _, d in sys_raw_c]
        run.cur = {"gap": gid}
        m1_loc = run.localize(m1, gid)
        np_fn = getattr(RUN, "needs_probe", None)
        probe = np_fn(m1_loc.get("sites") or []) if np_fn is not None else None   # SYSTEM's charged probe (arms have none)
        static_ids = ([c["_id"] for c in sorted(arm_c, key=P.system_order_key)]
                      if arm_c and arm_c[0].get("sys_score") is not None else None)   # STATIC-SYSTEM-ORDER, history []
        sys_loc_c = system_cands(run, ad, m1_loc, sys_know)
        sys_loc = [d for _, d in sys_loc_c]
        loc_ids, raw_ids = {i for i, _ in sys_loc_c}, {i for i, _ in sys_raw_c}
        adm = place(admitted.get(gid, []), arm_ids, raw_ids, loc_ids)
        lk_vals = {json.dumps(v, sort_keys=True) for v in ((lk or {}).get("payload") or {}).get("values", [])}
        sys_list = [d for _, d in (sys_loc_c if arm_loc else sys_raw_c)]   # SYSTEM's list on the arm's own (non)localized gap
        knowledge = {"arm_knowledge_sha256": sh.item_meta(it).get("knowledge_sha256"),
                     "system_knowledge_sha256": hashlib.sha256(S_canon(run, sys_know).encode()).hexdigest(),
                     "length_record": lk, "length_values_already_in_arm_knowledge": sorted(lk_vals & values_of(arm_know)),
                     "length_values_only_system": sorted(lk_vals - values_of(arm_know)),
                     "arm_values": len(values_of(arm_know)), "system_values": len(values_of(sys_know))}
        arm_plan = sh.plan(m1, ad) if sh.plan else None
        sys_plan_raw = run.plan(m1)
        sys_plan_loc = run.plan(m1_loc)
        rows.append({
            "gap": gid, "triage": tri, "system_repeats": repeats(sys_raw_c),
            "needs_probe": probe is not None, "adapter_has_probe": hasattr(ad, "probe"),
            "system_probes": probe is not None and hasattr(ad, "probe"),   # SYSTEM probes only if the adapter has probe()
            "probe_sites": [[st.get("file"), st.get("start_line"), st.get("end_line")] for st in probe or []],
            "static_order_ids": static_ids,
            "system_list_ids": [i for i, _ in sh.system_list[gid]],
            "system_list_diff_sha256": [hashlib.sha256(d.encode()).hexdigest()[:16] for _, d in sh.system_list[gid]],
            "n_dropped_repeats": sum(len(r["positions"]) - 1 for r in repeats(sys_raw_c)), "knowledge": knowledge, "system_admitted": adm,
            "ids": {"arm": sorted(arm_ids, key=str), "system_no_localize": sorted(raw_ids, key=str),
                    "system": sorted(loc_ids, key=str)}, "n_m1_sites": len(m1.get("sites") or []), "n_localized_sites": len(m1_loc.get("sites") or []),
            "family_sites": len(run.cur.get("family_sites") or []),
            "cands": {"arm_pre_truncation_list_eq_system": [d for _, d in sh.system_list[gid]] == sys_list,
                      "n_vacuous_last": sh.item_meta(it).get("n_vacuous_last"), "arm": len(arm), "system_no_localize": len(sys_raw), "system": len(sys_loc),
                      "arm_eq_system_no_localize_ordered_list": arm == sys_raw,
                      "arm_eq_system_set": set(arm) == set(sys_loc), "arm_localized": arm_loc,
                      "reachable_without_localize": (len(set(sys_raw) & set(sys_loc)) / float(len(set(sys_loc)))) if sys_loc else None,
                      "only_system": len(set(sys_loc) - set(arm)), "only_arm": len(set(arm) - set(sys_loc)),
                      "sha_arm_set": h(sorted(arm)), "sha_system_set": h(sorted(sys_loc))},
            "plan": {"arm_eq_system_no_localize": arm_plan == sys_plan_raw, "arm_eq_system": arm_plan == sys_plan_loc,
                     "sha_arm": h(arm_plan), "sha_system": h(sys_plan_loc), "n": None if arm_plan is None else len(arm_plan)}})
    out = {"schema": "e2e1-arms-plan-compare/1", "labels": a.labels, "arm_localize": {"mode": a.arm_localize, "applied": arm_loc}, "seed": a.seed, "cand_cap": a.cand_cap,
           "system_closure": S.tree_closure(edv0), "triage_sha256": triage_sha,
           "system_logs": [{"path": p, "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()} for p in a.system_log], "rows": rows}
    if a.loc_widen != "none":                     # recorded only when on: a "none" output is byte-identical to before
        out["loc_widen"] = a.loc_widen
    if a.knockout_patch:                          # recorded only when given: a builtin-set output keeps its keys
        out["knockout_patches"] = [{"path": os.path.abspath(p), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()}
                                   for p in a.knockout_patch]
    if a.base:
        out["base"] = a.base
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
