"""TRIAGE-1 step 1 (dev-only opt-in, record-only): group M1 gaps that the loop's own probe explains by the same guard terms.

PLAN_TRIAGE1.md rev 2 (sha ac133cb5). A knockout can split its inputs over several small M1 clusters; each one alone is
under the triage floor. This module asks, for a gap under the floor, whether other gaps of the same M1 report are turned
away by exactly the same guard terms, and records how large that merged group would be.

GROUP KEY (fixed before any run, on the pool of 13 gaps of TRIAGE_STUDY.md, and not tuned afterwards):
  One probe build of the current tree instruments every eligible rejecting-guard term of the editable tree (the
  threshold search's tree scope, run/threshold.py). Every input of every gap of the current M1 report is replayed alone
  on it. For an input i, R(i) = the probe terms whose condition was TRUE for i (the term rejected i).
  key(gap) = the intersection of R(i) over the gap's inputs that the probe replayed: the guard terms that reject EVERY
  input of the gap. An empty key means the probe explains nothing common, and the gap is never grouped.
  Two gaps are in one group when their keys are EQUAL and non-empty.
  The group's sample count is the number of distinct inputs over its gaps.

Inputs read: the M1 report's gap input ids, the inputs' bytes (through the adapter), the tree's source and the probe's
output. Never a label, a reference, a knockout file, the true fix, or the meta of an input.

Triage of a merged group: every member's own evidence is scored with the group's sample count, and the group's label is
the conjunction (missing_capability only if every member's is; abstain if any member abstains), with the per-member
verdicts in the record.

The record says "would pass the floor if the unit were a merged group": the floor value (8) is unchanged, the unit it
would apply to is not. Nothing here changes triage, admission, ordering or the cap. The probe build and the replays are
uncharged and metered. Python 3.9, standard library only."""
import os
import sys

if __package__ in (None, ""):   # `python3 run/triage_group.py` (self-test)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from run import threshold as TS   # noqa: E402

WORDING = "would pass the floor if the unit were a merged group"


def tree_terms(files):
    """Every eligible guard term of the given {path: text}, in path order (the threshold search's tree scope)."""
    gs = []
    for p, t in sorted(files.items()):
        gs += TS.guards(p, t.split("\n"), range(1, t.count("\n") + 2))
    return gs


def rejecting(gs, hits):
    """The probe ids of the terms that evaluated TRUE (rejected) given one input's parsed probe hits."""
    by = {TS.probe_id(g): g for g in gs}
    return frozenset(pid for pid, xs in hits.items() if pid in by and any(TS.OP_FN[by[pid]["op"]](x, by[pid]["k"]) for x in xs))


def key(ids, rej):
    """The guard terms that reject every replayed input of a gap (frozenset; empty: no common explanation)."""
    sets = [rej[i] for i in ids if i in rej]
    if not sets:
        return frozenset()
    out = set(sets[0])
    for s in sets[1:]:
        out &= s
    return frozenset(out)


def groups(gaps, rej):
    """gaps: [(gap_key, [input ids])]. Returns {gap_key: {"members", "key", "n"}}: the group of each gap (a gap with an empty
    key is its own group). n = distinct inputs over the members."""
    keys = {gk: key(ids, rej) for gk, ids in gaps}
    ids_of = dict(gaps)
    out = {}
    for gk, k in keys.items():
        members = sorted(h for h, kk in keys.items() if k and kk == k) if k else [gk]
        n = len({i for h in members for i in ids_of[h]})
        out[gk] = {"members": members, "key": sorted(k), "n": n}
    return out


def conjunction(verdicts):
    """The merged group's triage label from its members' labels (each scored with the group's sample count):
    missing_capability only if every member is; abstain if any member abstains; otherwise the first other label."""
    if verdicts and all(v == "missing_capability" for v in verdicts):
        return "missing_capability"
    if "abstain" in verdicts:
        return "abstain"
    return next((v for v in verdicts if v != "missing_capability"), "abstain")


def probe_rejections(ad, gs, ids, files, unified, build, replay):
    """One probe build of the current tree with every term in gs instrumented, then one replay per input alone.
    Returns ({input_id: frozenset of rejecting probe ids} or None if the build failed, meters)."""
    new = TS.probe_edits(files, gs)
    diff = "".join(unified(p, files[p], new[p]) for p in sorted(new))
    b = build(diff)
    if not b.get("ok"):
        return None, {"builds": 1, "replays": 0, "observed_values": 0}
    errs = replay(ad, b["artifact"], ids)
    rej, nv = {}, 0
    for i in ids:
        h = TS.parse_hits(errs.get(i, ""))
        nv += sum(len(v) for v in h.values())
        rej[i] = rejecting(gs, h)
    return rej, {"builds": 1, "replays": len(ids), "observed_values": nv}


def self_test():
    gs = [{"path": "a.go", "line": 3, "term": 0, "op": "<", "k": 4}, {"path": "a.go", "line": 9, "term": 1, "op": "!=", "k": 2}]
    p0, p1 = TS.probe_id(gs[0]), TS.probe_id(gs[1])
    assert rejecting(gs, {p0: [3], p1: [2]}) == {p0}
    assert rejecting(gs, {p0: [5], p1: [1], "other": [0]}) == {p1}
    rej = {"i1": frozenset({p0, p1}), "i2": frozenset({p0}), "i3": frozenset({p0}), "i4": frozenset(), "i5": frozenset({p1})}
    g = groups([("G1", ["i1", "i2"]), ("G2", ["i3"]), ("G3", ["i4"]), ("G4", ["i5", "unreplayed"])], rej)
    assert g["G1"] == {"members": ["G1", "G2"], "key": [p0], "n": 3}, g["G1"]
    assert g["G2"]["members"] == ["G1", "G2"]
    assert g["G3"] == {"members": ["G3"], "key": [], "n": 1}   # empty key: never grouped
    assert g["G4"] == {"members": ["G4"], "key": [p1], "n": 2}
    assert conjunction(["missing_capability"] * 2) == "missing_capability"
    assert conjunction(["missing_capability", "abstain", "insufficient_evidence"]) == "abstain"
    assert conjunction(["missing_capability", "insufficient_evidence"]) == "insufficient_evidence"
    assert conjunction([]) == "abstain"
    print("triage_group self-test ok")


if __name__ == "__main__":
    self_test()
