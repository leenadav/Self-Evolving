#!/usr/bin/env python3
"""M5 baseline arm, fix step (independently agent-authored). Turns candidate sites into a final-tree edit set so the arm
competes on the primary score. Written against an ABSTRACT interface; the real edit grammar is the one A0 and R receive
at handoff and is not in this repository.

Grammar interface (duck-typed), the same shape for every arm:
  initial_state()                 -> the unmodified tree state
  candidate_edits(site)           -> iterable of edits (hashable, repr-stable)
  apply(state, edit)              -> new state (the old one is untouched, so a failed edit is reverted by dropping it)
  deploy(state)                   -> make the arm's engine at the fixed artifact path reflect `state` (the build)
  verify(state, site, env)        -> True when `state` passes the accept rule for the site. It must reach the world only
                                     through env.ask(data, ctx) (one ORACLE call, counted toward the same Q = 2000 as the
                                     search) and env.unit_run() (one unit-test run, counted against the common cap).
Budget: ONE Oracle object and counter, cap Q = 2000, for search and fix verification together (search stops at the
constant Q_SEARCH = 1200 in this file; the fix step has Q minus the calls already used, never a number of its own); unit-test runs under a common cap `unit_cap`, which is a required parameter (no default). When either is
spent the step stops. Policy: sites shortest first; each site's edits in a fixed, seeded order; the FIRST edit that verifies
is kept; no ranking, no learning; failed edits are dropped, never kept; a site that already verifies costs its verify and
is skipped. "Sites found" is a diagnostic, never a score.
"""
import hashlib, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m5_arm as A

Q_SEARCH = 1200         # fixed constant, frozen by this file's hash: the search stops here; the fix step has Q - calls used

class UnitCap(Exception):
    pass

class Env:
    def __init__(self, orc, unit_cap):
        self.orc, self.unit_cap, self.units, self.tag = orc, unit_cap, 0, ""
    def ask(self, data, ctx):
        return self.orc.ask(data, ctx, self.tag)           # charged to the shared Q; Budget is raised at the cap
    def unit_run(self):
        if self.units >= self.unit_cap:
            raise UnitCap()
        self.units += 1

def fix(sites, grammar, orc, unit_cap, seed=0):
    env = Env(orc, unit_cap); state = grammar.initial_state(); kept = []; unfixed = []; start = orc.n
    def check(st, site):
        env.tag = repr(st); grammar.deploy(st); return grammar.verify(st, site, env)
    try:
        for i, site in enumerate(sites):
            if check(state, site):
                continue
            edits = sorted(grammar.candidate_edits(site), key=repr)
            random.Random("m5fix:%d:%d" % (seed, i)).shuffle(edits)
            done = False
            for e in edits:
                s2 = grammar.apply(state, e)
                if check(s2, site):
                    state = s2; kept.append({"site": i, "edit": repr(e)}); done = True
                    break
            if not done:
                unfixed.append(i)
    except (A.Budget, UnitCap):
        pass
    grammar.deploy(state)
    return {"schema": "m5-fix/1", "seed": seed, "fix_oracle_calls": orc.n - start, "unit_runs": env.units, "unit_cap": unit_cap,
            "kept": kept, "unfixed_sites": unfixed, "final_state": state,
            "edit_set_sha256": hashlib.sha256(repr([k["edit"] for k in kept]).encode()).hexdigest()}

def pipeline(raw, pool, grammar, unit_cap, seed=0, q=A.Q):
    """Search then fix on ONE Oracle object and counter: total calls, search and verification alike, never exceed q.
    The fix step's budget is q minus the calls already used; it has no budget of its own."""
    orc = A.Oracle(raw, q)
    grammar.deploy(grammar.initial_state())
    rep = A.run(raw, pool, seed, q, orc=orc, q_search=min(Q_SEARCH, q))
    f = fix(rep["sites"], grammar, orc, unit_cap, seed)
    return {"schema": "m5-run/1", "q": q, "oracle_calls_total": orc.n, "q_search": min(Q_SEARCH, q), "search_calls": rep["calls"], "sites_found_diagnostic": len(rep["sites"]),
            "fix": f}
