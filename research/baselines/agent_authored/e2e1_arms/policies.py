"""Ordering policies of the E2E-1 arms (spec E2E1_BASELINES_SPEC v2.1). Pure functions and small tables; no I/O.

Every policy answers one question: given the candidates still untried for this item and the observations made so far,
which candidate is checked next? Ties are always broken by the salted hash rule of spec 9E:
rank = sha256(SALT + canonical edit string), the SALT ledgered before the gaps are drawn.

Observations: o_0 is the item's M1 cluster kind; each failed candidate then adds one observation, its outcome class
("layout_reject", "build_fail", "dev:invalid", "dev:unknown" or the gate's reason class "gate:<class>").
"""
import hashlib

ALPHA = 1.0   # Laplace pseudo-count (spec 9F, fixed, not tuned)
M_MIN = 3     # back-off threshold: a cell with fewer than M_MIN observations backs off (spec 9F, fixed)


def salted_rank(salt, edit):
    return hashlib.sha256((salt + "\x00" + edit).encode("utf-8")).hexdigest()


def fresh_key(salt, c):
    """FRESH-M2: structural distance (atoms edited) ascending, then the salted hash. No knowledge of any kind."""
    return (c["atoms"], salted_rank(salt, c["edit"]))


def system_order_key(c):
    """STATIC-SYSTEM-ORDER: SYSTEM's own order (run/edv0.py Run.acquire: routed first, vacuous last, family-site rank, then
    OP.order_score on a FROZEN development history: conditional admit rate, then library frequency), ties by SYSTEM's list
    position, as core.observe.order_candidates. The shim computes sys_score with SYSTEM's functions."""
    if c.get("sys_score") is None:
        raise ValueError("STATIC-SYSTEM-ORDER needs sys_score from SYSTEM's order (load_system sys_order)")
    return (-c["sys_score"], c["_pos"])


def spec_bit(c, spec_consts):
    """0 if any replacement constant of the candidate appears in the supplied spec for this family, else 1."""
    return 0 if spec_consts and any(str(v) in spec_consts for v in c.get("constants") or ()) else 1


def spec_key(salt, c, spec_consts):
    """SPEC-FRESH: spec-backed constants first, then FRESH-M2 order."""
    return (spec_bit(c, spec_consts),) + fresh_key(salt, c)


class FailTable(object):
    """Failure counts keyed by (kind, context). P(fail | kind, ctx) with Laplace ALPHA, backing off from the longest
    context to shorter ones (dropping the oldest observation first) and finally to (kind, ()) and the global prior 1/2,
    whenever a cell has fewer than M_MIN tries. `depth` is the number of most recent observations in the context:
    2 for CONVENTIONAL (spec 10K), 1 for FRESH-STRONG's within-run table, 0 for the unconditional control."""

    def __init__(self, depth):
        self.depth = depth
        self.cells = {}   # (kind, ctx tuple) -> [fails, tries]

    def _ctxs(self, obs):
        tail = tuple(obs[-self.depth:]) if self.depth else ()
        return [tail[i:] for i in range(len(tail) + 1)]   # longest first, () last

    def record(self, kind, obs, failed):
        for ctx in self._ctxs(obs):
            cell = self.cells.setdefault((kind, ctx), [0, 0])
            cell[0] += 1 if failed else 0
            cell[1] += 1

    def p_fail(self, kind, obs):
        for ctx in self._ctxs(obs):
            f, n = self.cells.get((kind, ctx), (0, 0))
            if n >= M_MIN:
                return (f + ALPHA) / (n + 2 * ALPHA)
        f, n = self.cells.get((kind, ()), (0, 0))
        return (f + ALPHA) / (n + 2 * ALPHA)   # () with fewer than M_MIN tries still beats nothing; empty -> 1/2

    def cells_at_least(self, m=M_MIN):
        return sum(1 for v in self.cells.values() if v[1] >= m)

    def to_json(self):
        return {"depth": self.depth, "alpha": ALPHA, "m": M_MIN,
                "cells": sorted([[k, list(c), v[0], v[1]] for (k, c), v in self.cells.items()])}

    @classmethod
    def from_json(cls, j):
        t = cls(j["depth"])
        for k, c, f, n in j["cells"]:
            t.cells[(k, tuple(c))] = [f, n]
        return t


def table_from_dev_logs(logs, depth):
    """Build a FailTable from development search logs. A log is a list of searches
    {"cluster": str, "attempts": [{"kind": str, "accept": bool, "outcome": str}, ...]} in time order; the arm runner
    writes exactly this format (`search_log`), so a development run of any arm yields a table source."""
    t = FailTable(depth)
    for s in logs:
        obs = [s["cluster"]]
        for a in s["attempts"]:
            t.record(a["kind"], obs, not a["accept"])
            if not a["accept"]:
                obs.append(a["outcome"])
    return t


def cond_key(salt, c, table, obs):
    """CONVENTIONAL: highest estimated accept probability (= lowest failure probability, spec 11O) given the
    observations so far, then FRESH-M2 order. The unit ordered is a candidate; checks inside a candidate are fixed."""
    return (table.p_fail(c["kind"], obs),) + fresh_key(salt, c)


def strong_key(salt, c, spec_consts, table, obs):
    """FRESH-STRONG: spec-backed first, then the within-run failure estimate, then FRESH-M2 order."""
    return (spec_bit(c, spec_consts), table.p_fail(c["kind"], obs)) + fresh_key(salt, c)


def witness_key(salt, c, spec_consts, table, obs, failing_sites):
    """RECHECK-WITNESS: candidates at a site of a still-failing development witness first, then FRESH-STRONG order."""
    return (0 if c["site"] in failing_sites else 1,) + strong_key(salt, c, spec_consts, table, obs)
