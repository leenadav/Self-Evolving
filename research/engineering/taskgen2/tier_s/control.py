"""Tier S planted-leak controls (CF 18:48Z and rulings). DRAFT, nothing frozen.
Order (CF c): the control seeds are disjoint from the main seeds and logged in v12_seeds_used.jsonl BEFORE the main read; the main result is recorded in the ledger BEFORE the control is read. So main_read and
control_read are SEPARATE functions here; nothing calls both. Rows are read from the pool files emitted by gen.write_pool (the files the arms see), not from in-memory objects (CF d).
Controls: the leak is agreement conditioning, a fraction `share` of the witnesses satisfying the parity relation (share 1.0 = the old leak). The graded control uses share in GRADES, 200 tasks each, distinct seeds;
the minimum detectable leak is the smallest grade at which the gate FAILs. The gate uses z for alpha = 0.05/3 per look (one look + 2 reserve rounds)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen, xor_reader as X   # noqa: E402

GRADES = (0.05, 0.10, 0.20, 0.40)


def _read(seed, n, agree_share):
    out = tempfile.mkdtemp(prefix="tiers_")
    gen.write_pool(gen.build(seed, n, "chain", free_parity=True, agree_share=agree_share), out)
    return X.rows_from_pool(out)


def main_read(main_seed, n=200):
    """The main result: free parity probes (no agreement conditioning)."""
    return X.gate(_read(main_seed, n, None))


def control_read(control_seed, n=200, share=1.0):
    """A control: agreement-conditioned witnesses at `share`. Read only after the main result is in the ledger."""
    return X.gate(_read(control_seed, n, share))


def graded(seeds_by_grade, n=200):
    """{grade: gate result}; seeds_by_grade maps each grade to its own logged seed. Minimum detectable leak = smallest grade with FAIL."""
    out = {g: control_read(seeds_by_grade[g], n, g) for g in GRADES}
    det = [g for g in GRADES if out[g]["FAIL"]]
    return {"grades": out, "min_detectable": det[0] if det else None}


def verdict(main, control_full):
    return "NOT TESTED (control not detected)" if not control_full["FAIL"] else ("FAIL (leak)" if main["FAIL"] else "PASS")


def reasons(control_seed, n=60, share=1.0):
    """Per control task: the gate's own credit (tie-aware top-1) and the rank of the true set among the ranked sets (sorted-tuple compare, as the gate)."""
    out = []
    for hexes, true in _read(control_seed, n, share):
        credit, m = X.task_hit(hexes, true)
        r = X.rank(hexes)
        t = tuple(sorted(true))
        out.append({"true": t, "credit": credit, "rank": r.index(t) if t in r else None, "n_ranked": m})
    return out
