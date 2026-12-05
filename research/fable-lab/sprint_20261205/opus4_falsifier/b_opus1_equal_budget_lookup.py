#!/usr/bin/env python3
"""Opus 4 falsifier vs opus1 certify_extend.py: an EQUAL-BUDGET lookup-table learner and an assumption-testing variant.
Imports a snapshot (copied/certify_extend_opus1_snapshot.py); writes nothing. Run: python3 -B b_opus1_equal_budget_lookup.py"""
import importlib.util, os, sys, json
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ce", os.path.join(here, "copied", "certify_extend_opus1_snapshot.py"))
ce = importlib.util.module_from_spec(spec); spec.loader.exec_module(ce)       # module-level builds H (no file writes)
M, devmask, H, level = ce.M, ce.devmask, ce.H, ce.level
nondev = [k for k in range(M) if not devmask >> k & 1]

def lookup_learner(t, Q):
    """Memorise dev + Q queried non-dev points (fixed order); default 0 elsewhere. No concept, no family assumption."""
    asked = list(nondev[:Q]); h = t & devmask
    for k in asked:
        h |= (t >> k & 1) << k
    return h

def certify_then_spend(t, Q):
    """opus1's run(), then spend any remaining budget testing the family assumption on unasked points."""
    st, q, h, occ, core = ce.run(t, Q)
    if st != "EXTEND":
        return st
    asked = devmask
    # re-derive which points run() asked is not exposed; conservatively test the unasked points in index order
    left = Q - q
    for k in nondev:
        if left <= 0: break
        if (h >> k & 1) != (t >> k & 1):
            return "FALSIFIED_BY_SPARE_QUERY"
        left -= 1
    return "EXTEND_" + ("correct" if h == t else "wrong")

out = {}
Hs = set(H)
outs = [t for t in range(0, 1 << M, 97) if t not in Hs]
for Q in (4, 8):
    r = {"in_family_n": len(H), "lookup_exact_in_family": sum(lookup_learner(t, Q) == t for t in H),
         "out_family_n": len(outs), "lookup_exact_out_family": sum(lookup_learner(t, Q) == t for t in outs)}
    tally = {}
    for t in outs:
        s = certify_then_spend(t, Q); tally[s] = tally.get(s, 0) + 1
    r["certify_then_spend_out_family"] = tally
    out["Q%d" % Q] = r
print(json.dumps(out, indent=1))
