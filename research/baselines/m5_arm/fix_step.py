#!/usr/bin/env python3
"""M5 baseline arm, fix step (independently agent-authored). Turns candidate sites into a final-tree edit set so the arm
competes on the primary score. Written against an ABSTRACT interface; the real edit grammar is the shared one the arms
receive at handoff and is not in this repository.

Grammar interface (duck-typed):
  initial_state()                 -> the unmodified tree state
  candidate_edits(site)           -> iterable of edits (any hashable, repr-stable)
  apply(state, edit)              -> new state (the old one is untouched, so a failed edit is reverted by dropping it)
  verify(state, site)             -> True when the tree in `state` passes the verification for that site (the harness's
                                     accept rule: for instance the oracle says `same` on the site and no regression)
Policy: sites in the order given (shortest first), each site's edits in a fixed, seeded order, at most V verifications in
all (the same verification budget as the other arms; every verify call is charged). A site that already verifies in the
current state costs 1 and is skipped. The FIRST edit that verifies is kept (no ranking, no learning); if none does, the
site stays unfixed and its edits are not retried. Output: the kept edits, the verification count, the sites fixed.
"""
import hashlib, random

def fix(sites, grammar, seed=0, v_budget=500):
    state = grammar.initial_state(); used = [0]; kept = []; unfixed = []

    def charge():
        if used[0] >= v_budget:
            raise StopIteration
        used[0] += 1
    try:
        for i, site in enumerate(sites):
            charge()
            if grammar.verify(state, site):
                continue                                   # already fixed by an earlier edit
            edits = sorted(grammar.candidate_edits(site), key=repr)
            random.Random("m5fix:%d:%d" % (seed, i)).shuffle(edits)
            done = False
            for e in edits:
                charge()
                s2 = grammar.apply(state, e)
                if grammar.verify(s2, site):
                    state = s2; kept.append({"site": i, "edit": repr(e)}); done = True
                    break
            if not done:
                unfixed.append(i)
    except StopIteration:
        pass
    h = hashlib.sha256(repr([k["edit"] for k in kept]).encode()).hexdigest()
    return {"schema": "m5-fix/1", "seed": seed, "verifications": used[0], "budget": v_budget, "kept": kept,
            "unfixed_sites": unfixed, "edit_set_sha256": h, "final_state": state}
