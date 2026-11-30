"""Tier S planted-leak control (CF 18:48Z). DRAFT, nothing frozen. The control draws the SAME generator with agreement conditioning ON (free_parity=False: every witness satisfies the parity relation,
the old leak) under seeds distinct from the main round, and reads the joint-aware gate on it AFTER the main result. The gate must FAIL on the control (lower bound above chance), else the main pass reads NOT TESTED (deaf check).
For the CF to verify the right reason: `reasons()` also gives, per control task, the rank of the true set and whether the top-ranked set is the planted one."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen, xor_reader as X   # noqa: E402


def rows(seed, n, free_parity):
    ts = gen.build(seed, n, "chain", free_parity=free_parity)
    return [([m.hex() for m, _, _ in t["parts"]["train"]], tuple(t["fields"])) for t in ts]


def run(main_seed, control_seed, n=200):
    main = X.gate(rows(main_seed, n, True))
    ctl = X.gate(rows(control_seed, n, False))
    return {"main": main, "control": ctl, "verdict": ("NOT TESTED (control not detected)" if not ctl["FAIL"] else ("FAIL (leak)" if main["FAIL"] else "PASS"))}


def reasons(control_seed, n=60):
    out = []
    for hexes, true in rows(control_seed, n, False):
        r = X.rank(hexes)
        out.append({"true": true, "rank": r.index(tuple(sorted(true))) if tuple(sorted(true)) in r else None, "top_is_true": bool(r) and r[0] == tuple(sorted(true))})
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(run(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 200), indent=1))
