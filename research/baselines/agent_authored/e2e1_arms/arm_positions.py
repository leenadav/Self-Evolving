#!/usr/bin/env python3
"""Offline arm positions of one target candidate on one recorded gap list (report-only, dev, R).

Question answered: under each arm's frozen order, at which pick is the target candidate (for example a knockout's inverse E)
reached, if every earlier pick fails its dev check ("dev:invalid")? No build, replay or gate is run.

The arms code does the work, unchanged:
  - EvoShim.candidates maps SYSTEM's list to arm candidates (dedupe by edit, atoms, constants, vacuous-last flag);
  - arm_runner._next picks the next one: FRESH-M2, SPEC-FRESH, FRESH-STRONG, CONVENTIONAL (with a frozen table T, --table) and
    STATIC-SYSTEM-ORDER (SYSTEM's own sys_order from load_system on a frozen development history, --history and --edv0).
The only assumption is the outcome sequence: each pick before the target fails its dev check. As in a run, each failure is
recorded in the arm's tables before the next pick (CONVENTIONAL's table T is updated online, on a copy). CONVENTIONAL's position
and FRESH-STRONG's depend on that sequence; FRESH-M2's, SPEC-FRESH's and STATIC's do not. RECHECK-WITNESS is not covered
(it needs the witness reruns).

Input JSON (--list), from the holder of the recorded run:
  {"gap_id": "...", "target_id": "o...",           # SYSTEM's candidate_id of the target
   "cluster": "<SYSTEM ev_kind of the gap>",       # obs[0]
   "list": [{"candidate_id", "diff", "template", "meta"}, ...],   # SYSTEM's pre-truncation list, before ordering, flags off
   "spec_constants": [...],                        # optional (SPEC-FRESH); [] if none
   "family_sites": [...], "unsupported_family": null, "lib": {}}  # optional, for STATIC (Run.localize's record)
Output: one JSON object with positions and counts only (no diffs, no constants).

Usage:
  arm_positions.py --list g.json --cap 64 [--table T.json] [--edv0 TREE --history H.json] [--salt SALT]
  arm_positions.py --self-test
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arm_runner as R   # noqa: E402
import evo_shim as S   # noqa: E402
import policies as P   # noqa: E402

ASSUMPTION = "every pick before the target fails its dev check (obs += dev:invalid)"


class ReplayProto(object):
    """The recorded list as the adapter side of EvoShim (observe, evidence, acquire, candidates only)."""

    def __init__(self, gap, lst):
        self.gap, self.lst = gap, lst

    def observe(self):
        return {"gaps": [self.gap]}

    def evidence(self, gap):
        return {}

    def acquire(self, gap):
        return []

    def candidates(self, gap, know):
        return list(self.lst)

    def tree_id(self):
        return "recorded"


def arm_candidates(doc, vacuous=None, sys_order=None, history=None):
    """(item, arm candidates) for the recorded list, mapped by EvoShim.candidates exactly as in a run."""
    gap = {"gap_id": doc["gap_id"], "evidence": [{"kind": doc.get("cluster", "")}]}
    sh = S.EvoShim(ReplayProto(gap, doc["list"]), gate=None, cluster_of=lambda g: doc.get("cluster", ""),
                   sys_history=history or [])
    sh.gap_key = lambda g: g["gap_id"]
    sh.vacuous = vacuous
    if sys_order is not None:
        fs, uf, lib = doc.get("family_sites") or [], doc.get("unsupported_family"), doc.get("lib") or {}
        sh.sys_order = lambda raw, _lib, _fs, _uf, hist, m1: sys_order(raw, lib, fs, uf, hist, m1)
    item = sh.items()[0]
    return item, sh.candidates(item)


def pick_of(arm, cands, target_id, cluster, salt, spec=(), table=None):
    """1-based pick at which `arm` reaches the target, every earlier pick failing its dev check; None if never."""
    if table is not None:                    # the run updates its table online (arm_runner._run); never touch the caller's
        table = P.FailTable.from_json(table.to_json())
    st = R.ArmState(arm, table=table)
    remaining, obs, gt = list(cands), [cluster], P.FailTable(1)
    for k in range(1, len(cands) + 1):
        c = R._next(arm, salt, remaining, set(spec), obs, st, gt, set())
        if c["_id"] == target_id:
            return k
        remaining.remove(c)
        # as arm_runner._run after a failed candidate: within-gap table, the arm's table (not -FLAT), then the observation
        gt.record(c["kind"], obs, True)
        if st.table is not None and arm != "CONVENTIONAL-FLAT":
            st.table.record(c["kind"], obs, True)
        obs.append("dev:invalid")
    return None


def positions(doc, cap, salt, table=None, sys_order=None, vacuous=None, history=None):
    item, cands = arm_candidates(doc, vacuous, sys_order, history)
    tid = doc["target_id"]
    out = {"gap_id": doc["gap_id"], "n_list": len(doc["list"]), "n_arm_candidates": len(cands),
           "target_in_list": any(c["_id"] == tid for c in cands), "assumption": ASSUMPTION, "cap": cap, "arms": {}}
    if not out["target_in_list"]:
        return out
    arms = ["FRESH-M2", "SPEC-FRESH", "FRESH-STRONG"] + (["CONVENTIONAL"] if table is not None else []) + \
           (["STATIC-SYSTEM-ORDER"] if sys_order is not None else [])
    for arm in arms:
        pos = pick_of(arm, cands, tid, item["cluster"], salt, doc.get("spec_constants") or (), table)
        # charged: 1 m1_observation, 1 dev check per pick; the target then needs its submission (+1)
        need = None if pos is None else 1 + pos + 1
        out["arms"][arm] = {"pick": pos, "checks_to_submit_target": need, "within_cap": None if need is None else need <= cap}
    return out


def _self_test():
    lst = [{"candidate_id": "o%02d" % i, "diff": "--- a\n+++ b\n-x %d\n+y %d\n" % (i, i),
            "template": ("one_atom_replace", "value_set_extend", "bound")[i % 3], "meta": {"value": i}} for i in range(12)]
    doc = {"gap_id": "g", "target_id": "o07", "cluster": "c", "list": lst}
    out = positions(doc, 64, "s")
    fm = sorted(range(12), key=lambda i: P.fresh_key("s", {"atoms": 1, "edit": lst[i]["diff"]}))
    assert out["arms"]["FRESH-M2"]["pick"] == fm.index(7) + 1, out
    assert out["arms"]["SPEC-FRESH"]["pick"] == out["arms"]["FRESH-M2"]["pick"]
    assert positions(dict(doc, target_id="zz"), 64, "s")["target_in_list"] is False
    print("arm_positions self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--list")
    ap.add_argument("--cap", type=int)
    ap.add_argument("--salt", default="e2e1-dev-salt-0")
    ap.add_argument("--table", help="CONVENTIONAL's frozen table T (FailTable JSON)")
    ap.add_argument("--edv0", help="STATIC-SYSTEM-ORDER: the edv0 tree the run used (SYSTEM's sys_order and vacuous rule)")
    ap.add_argument("--history", help="STATIC-SYSTEM-ORDER: the frozen development history (JSON list)")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    if not (a.list and a.cap):
        sys.exit("give --list and --cap")
    if bool(a.edv0) != bool(a.history):
        sys.exit("STATIC-SYSTEM-ORDER needs both --edv0 and --history")
    with open(a.list) as f:
        doc = json.load(f)
    table = None
    if a.table:
        with open(a.table) as f:
            table = P.FailTable.from_json(json.load(f))
    sys_order = vacuous = history = None
    if a.edv0:
        sysd = S.load_system(os.path.abspath(a.edv0), seed=0, expect_cand_cap=a.cap)
        sys_order, vacuous = sysd.get("sys_order"), sysd.get("vacuous")
        with open(a.history) as f:
            history = json.load(f)
    print(json.dumps(positions(doc, a.cap, a.salt, table, sys_order, vacuous, history), sort_keys=True))


if __name__ == "__main__":
    main()
