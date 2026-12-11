#!/usr/bin/env python3
"""Position replay (build sprint 1, PR C; LOC_SELECTION_RULE clause 7): the position of a target candidate (E) on the loop's FULL
candidate list for one gap of a RECORDED dev run, optionally with --loc-widen. Dev only, report-only: nothing is built, checked or
submitted.

How: a fresh D0 clone (the recorded base plus its knockouts, as dev_run makes it); the recorded attempts before the target gap are
replayed from the ledger WITHOUT search: each one's gap is marked tried, a recorded admission is re-applied with the adapter's
admit() and its tree checked against the recorded tree_after, and the history entry the loop appended is restored (evidence kind
from M1 on the tree that round observed). Then ONE round runs the loop's own code up to the 'order' record (M1, localization,
knowledge, M2, operators, ordering) and stops: the scan is replaced by a stop, so no candidate is built.

Checks (in the output, never repaired): D0 tree vs the recorded run_start tree; each tree_after; the round's gap is the target gap;
knowledge hash vs the recorded one; with --loc-widen none, the order vs the recorded order as a sequence. A failed tree or gap check
stops the replay (exit 3) and still writes the output with the reason.

The recorded run must have used no other opt-in flag (threshold/route search, typed admission, triage group, config hint, floor
acquire, meters): the replay refuses such a ledger.

  position_replay.py --ledger RUN.jsonl --gap GAP_KEY --work DIR --traffic T --holdout H --repo R --base B
                     [--knockout-patch P ...] [--loc-widen none|W1|W2-10|W2-30|W2-60|W3]
                     (--target-diff FILE | --target-id oXXXXXXXXXXXXXXXX)... --out OUT.json
Output: {target_ids, loc_widen, targets{id: {position (1-based, first occurrence in the full order), distinct_position,
recorded_position}}, n_order, n_distinct, checks{...}, order_ids}.

The order is the loop's own: the replay calls Run.round -> Run.acquire, which orders with core.observe.order_candidates and the
key in run/edv0.py; nothing here re-implements ordering. Python 3.9, standard library only."""
import argparse
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import adapter as A, clone as CL   # noqa: E402
from dev_gaps.knockouts import KNOCKOUTS                  # noqa: E402
from run import dev_run as D, edv0 as E, gate_client as G, localize as LZ   # noqa: E402

REFUSED_FLAGS = ("threshold_search", "route_search", "typed_admission", "typed_exact_builds", "triage_group", "config_hint",
                 "floor_acquire", "meters", "threshold_status", "floor_independent_seeds",
                 "replay_timeout_budget")


class Stop(Exception):
    pass


def target_id(diff):
    return "o" + hashlib.sha256(diff.encode("utf-8")).hexdigest()[:16]


def read_ledger(path, gap):
    """run_start payload, the attempts before `gap` in order, the admitted diffs in order, and the recorded knowledge hash and
    order of `gap`."""
    start, attempts, arts, kh, order = None, [], [], None, None
    for line in open(path):
        p = json.loads(line).get("payload") or {}
        st = p.get("stage")
        if st == "run_start" and start is None:
            start = p
        elif isinstance(p.get("artifact"), dict) and "diff" in (p["artifact"].get("payload") or {}):
            arts.append(p["artifact"]["payload"]["diff"])
        elif st == "attempt":
            attempts.append(p)
        elif st == "knowledge_hash" and p.get("gap") == gap and kh is None:
            kh = p.get("knowledge_sha256")
        elif st == "order" and p.get("gap") == gap and order is None:
            order = [x[0] for x in p.get("order") or []]
    before = []
    for a in attempts:
        if a.get("gap") == gap:
            break
        before.append(a)
    else:
        raise SystemExit("the ledger has no attempt for gap %s" % gap)
    n_adm = sum(1 for a in attempts if a.get("admitted"))
    if n_adm != len(arts):
        raise SystemExit("the ledger has %d admissions but %d admitted artifacts" % (n_adm, len(arts)))
    adm = iter(arts)
    for a in attempts:
        if a.get("admitted"):
            a["_diff"] = next(adm)
    return start, before, kh, order


def d0(work, repo, base, patches):
    clone = os.path.join(work, "clone")
    if os.path.exists(clone):
        raise SystemExit("%s exists: the replay needs a fresh D0" % clone)
    CL.materialize(clone, repo, base)
    if patches:
        for pf in patches:
            r = subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", os.path.abspath(pf)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                raise SystemExit("%s does not apply" % pf)
    else:
        for ko, k in sorted(KNOCKOUTS.items()):
            p = os.path.join(clone, k["file"])
            with open(p) as f:
                s = f.read()
            if s.count(k["old"]) != 1:
                raise SystemExit("%s does not apply" % ko)
            with open(p, "w") as f:
                f.write(s.replace(k["old"], k["new"]))
    return clone


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--gap", required=True, help="the recorded gap key (G...)")
    ap.add_argument("--work", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--holdout", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--knockout-patch", action="append", default=[])
    ap.add_argument("--loc-widen", default="none", choices=list(LZ.WIDEN_RULES))
    ap.add_argument("--target-diff", action="append", default=[], help="a target candidate's diff file (repeatable)")
    ap.add_argument("--target-id", action="append", default=[], help="a target candidate id oXXXXXXXXXXXXXXXX (repeatable)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    tids = list(a.target_id) + [target_id(open(p).read()) for p in a.target_diff]
    if not tids:
        ap.error("give at least one --target-id or --target-diff")
    start, before, kh_rec, order_rec = read_ledger(a.ledger, a.gap)
    used = [k for k in REFUSED_FLAGS if start.get(k)]
    if used:
        raise SystemExit("the recorded run used opt-in flags this replay does not reproduce: %s" % used)
    out = {"target_ids": tids, "gap": a.gap, "loc_widen": a.loc_widen, "checks": {}, "ledger_sha256": hashlib.sha256(open(a.ledger, "rb").read()).hexdigest()}

    def finish(code, reason=None):
        if reason:
            out["stopped"] = reason
        with open(a.out, "w") as f:
            json.dump(out, f, indent=1, sort_keys=True)
        return code
    os.makedirs(a.work, exist_ok=True)
    clone = d0(a.work, a.repo, a.base, a.knockout_patch)
    labels = start.get("labels") or "supplied"
    arm = "R-label" if labels == "supplied" else "R-none"
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [a.traffic], m1_arm=arm)
    gate = G.LocalGateStub(D.holdout_check(A.ProtocolAdapter(clone, os.path.join(a.work, "gate_adapter"), [a.holdout], m1_arm="R-label")))
    out["checks"]["d0_tree"] = {"recorded": start.get("tree"), "replay": ad.tree_id()}
    if ad.tree_id() != start.get("tree"):
        return finish(3, "D0 tree differs from the recorded run_start tree")
    cap = {}
    orig_scan = E.Run._scan

    def stop_scan(self, gap, m1, it, tally, built, dedupe=True):
        cap["gap"] = gap["id"]
        raise Stop()
    run = E.Run(ad, gate, os.path.join(a.work, "run.jsonl"), cand_cap=start["cand_cap"], labels=labels,
                expect_cand_cap=start.get("expect_cand_cap"), localize=start.get("localize") or "add",
                length_knowledge=start.get("length_knowledge", True), after_reject=start.get("after_reject") or "continue",
                witness_order=start.get("witness_order") or "dev_first", loc_widen=a.loc_widen)
    tried = set()
    trees = []
    for att in before:
        if att.get("label") == "missing_capability":
            evk = {E.gap_key(g): E.ev_kind(g) for g in ad.observe().get("gaps", [])}
            run.history.append({"gap": att["gap"], "ev_kind": evk.get(att["gap"], ""), "template": (att.get("candidate") or {}).get("template"),
                                "admitted": bool(att.get("admitted")), "mech_class": (att.get("candidate") or {}).get("template") or "none",
                                "cpu_s": att.get("cpu_s"), "closed": bool(att.get("admitted"))})
        if att.get("admitted"):
            tr = ad.admit(att["_diff"])
            trees.append({"gap": att["gap"], "recorded": att.get("tree_after"), "replay": tr})
            if tr != att.get("tree_after"):
                out["checks"]["trees_after"] = trees
                return finish(3, "tree after re-admitting %s differs from the recorded one" % att["gap"])
        tried.add(att["gap"])
    out["checks"]["trees_after"] = trees
    E.Run._scan = stop_scan
    try:
        run.round(tried)
    except Stop:
        pass
    finally:
        E.Run._scan = orig_scan
    order, kh = None, None
    with open(os.path.join(a.work, "run.jsonl")) as f:
        for line in f:
            p = json.loads(line).get("payload") or {}
            if p.get("stage") == "order" and p.get("gap") == a.gap:
                order = [x[0] for x in p["order"]]
            if p.get("stage") == "knowledge_hash" and p.get("gap") == a.gap:
                kh = p.get("knowledge_sha256")
    out["checks"]["round_gap"] = {"target": a.gap, "replay": cap.get("gap")}
    if cap.get("gap") != a.gap:
        return finish(3, "the replayed round did not reach the target gap (no order record for it)")
    out["checks"]["knowledge_hash"] = {"recorded": kh_rec, "replay": kh, "equal": kh == kh_rec}
    if a.loc_widen == "none" and order_rec is not None:
        out["checks"]["order_equals_recorded"] = order == order_rec
    if order_rec is not None:
        out["checks"]["order_set_vs_recorded"] = {"missing": len(set(order_rec) - set(order)), "extra": len(set(order) - set(order_rec))}
    distinct = list(dict.fromkeys(order))
    out.update(order_ids=order, n_order=len(order), n_distinct=len(distinct),
               targets={t: {"position": (order.index(t) + 1) if t in order else None,
                            "distinct_position": (distinct.index(t) + 1) if t in distinct else None,
                            "recorded_position": (order_rec.index(t) + 1) if order_rec and t in order_rec else None} for t in tids})
    return finish(0)


if __name__ == "__main__":
    sys.exit(main())
