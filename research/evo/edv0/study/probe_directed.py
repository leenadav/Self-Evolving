"""PDM: probe-directed mutation (step10/PDM_PLAN.md sha 6b13425f, CF-amended). A REPORT-ONLY, RECORD-ONLY, dev study; opt-in, standalone:
nothing in run/, the harness, the adapter or admission imports this module. Question: can a label-free search that gets feedback from the
guard probes (R2 instrument, R) reach a guard line the closed grammar (len / pad / splice, D) does not?

Arms (labels): CONTROL = grammar only, one round (D); PDM-DEPTH = grammar + depth feedback over 3 rounds (feedback R); PDM-FULL = + cut_to
(constants read from the D0 function source, R). A result is "R-assisted, dev", never "discovered"; it says nothing about gate admission
or correctness under criterion v2. Caps are fixed in the plan (D6) and are not parameters of any run: 3 rounds, best 8, 512 per round,
4,000 replays per function, cut_to at most 12 values."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import floor_acquire as FA   # noqa: E402
from run import threshold as TS   # noqa: E402

ROUNDS, BEST, PER_ROUND, PER_FUNCTION, MAX_CUT = 3, 8, 512, 4000, 12
ARMS = ("CONTROL", "PDM-DEPTH", "PDM-FULL")
LEN_TERM = re.compile(r"\blen\([^()]*(?:\([^()]*\)[^()]*)*\)\s*(?:[-+]\s*\d+\s*)?(?:<=|>=|==|!=|<|>)\s*(0[xX][0-9a-fA-F]+|\d+)")


def cut_to_values(function_source):
    """The cut_to lengths: k-1, k, k+1 for the constant k of every `len(...) <op> k` term in this function's source text, >= 0,
    deduplicated, sorted, at most MAX_CUT (the smallest MAX_CUT). Source text only: no diff, patch, knockout record or label."""
    ks = set()
    for m in LEN_TERM.finditer(function_source):
        k = int(m.group(1), 0)
        ks.update(v for v in (k - 1, k, k + 1) if v >= 0)
    return sorted(ks)[:MAX_CUT]


def cut_payload(payload, length):
    """Truncate, or zero-extend, the payload to exactly `length` bytes."""
    return payload[:length] if length <= len(payload) else payload + bytes(length - len(payload))


def depth_of(stderr, function_pids):
    """How many of the function's own guard probes printed at least one line in this run."""
    return len(set(TS.parse_hits(stderr)) & set(function_pids))


def select_best(scored, n=BEST):
    """scored: [(id, depth)]; the n deepest, ties by id (deterministic)."""
    return [i for i, _ in sorted(scored, key=lambda x: (-x[1], x[0]))[:n]]


def _children(parents, use_cut, cuts, seen):
    """Mutants of the parents (id, bytes): the closed grammar, plus cut_to when asked. Deterministic order, deduplicated."""
    out = []
    cands = FA.candidates(sorted(parents))
    for _sid, _op, _prm, b in cands:
        out.append(b)
    if use_cut:
        for _pid, pb in sorted(parents):
            parsed = FA._first_c(pb)
            if not parsed:
                continue
            pay = parsed[2][parsed[3]][1]
            for length in cuts:
                nb = FA._with_c(parsed, cut_payload(pay, length))
                if nb is not None:
                    out.append(nb)
    uniq = []
    for b in out:
        if b not in seen:
            seen.add(b)
            uniq.append(b)
    return uniq


def search(arm, seeds, replay, function_pids, guard_pids, cuts):
    """arm in ARMS; seeds [(id, bytes)]; replay([(id, bytes)]) -> {id: stderr} (the caller applies the probe build and the 60 s limit);
    function_pids: the probe ids of the guards in the function (the depth); guard_pids: those to report reaching. Returns counts only:
    {"rounds": [{"mutants", "best_depth", "reach": {pid: n}}], "replays", "reach": {pid: n}} plus the mutant bytes under "_bytes" (the
    caller keeps them in the run directory only)."""
    assert arm in ARMS
    use_depth, use_cut = arm != "CONTROL", arm == "PDM-FULL"
    seen = set(b for _, b in seeds)
    parents = list(seeds)
    rounds, total, replays, kept = [], {p: 0 for p in guard_pids}, 0, {}
    for r in range(1 if arm == "CONTROL" else ROUNDS):
        muts = _children(parents, use_cut, cuts, seen)[:PER_ROUND]
        muts = muts[:max(0, PER_FUNCTION - replays)]
        if not muts:
            break
        items = [("r%d_%04d" % (r, k), b) for k, b in enumerate(muts)]
        errs = replay(items)
        replays += len(items)
        scored, reach = [], {p: 0 for p in guard_pids}
        for i, b in items:
            e = errs.get(i) or ""
            hits = TS.parse_hits(e)
            for p in guard_pids:
                if p in hits:
                    reach[p] += 1
                    total[p] += 1
            scored.append((i, depth_of(e, function_pids)))
            kept[i] = b
        rounds.append({"mutants": len(items), "best_depth": max((d for _, d in scored), default=0), "reach": reach})
        if not use_depth:
            break
        best = select_best(scored, BEST)
        parents = [(i, kept[i]) for i in best]
    return {"arm": arm, "rounds": rounds, "replays": replays, "reach": total, "_bytes": kept}
