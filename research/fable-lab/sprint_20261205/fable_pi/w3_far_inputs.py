#!/usr/bin/env python3
"""PI audit of w3_instrument: what happens to its EXACT claims when the learner's inputs do not sit at the
target's constants?

The suite (rsynth.gen_inputs) plants dev and corpus inputs within 2-3 of the target's constants. Here the dev
examples and the unlabelled corpus are planted 6-9 away instead. The gate and the held-out evaluation keep the
original generator, so a wrong constant is still caught by the evaluation. Nothing else is changed: the learner,
the decoder and the accounting are w3_instrument's own code.

Run: python3 w3_far_inputs.py   (about 1 minute; writes w3_far_inputs_results.json)
"""
import json
import multiprocessing as mp
import os
import random
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "w3_instrument"))
import rsynth as R  # noqa: E402
import instrument as I  # noqa: E402

ORIG = R.gen_inputs
FAR = [-9, -8, -7, -6, 6, 7, 8, 9]


def gen_far(p, seed, n):
    r = random.Random(seed)
    pl = R.plants(p)
    out = []
    for _ in range(n):
        L = r.choice([r.randint(0, 8), r.randint(0, 40), r.randint(10, 30)])
        x = [r.randint(0, 255) for _ in range(L)]
        if pl and r.random() < 0.8:
            for q in r.sample(pl, min(len(pl), r.randint(1, 3))):
                if q[0] == 'l':
                    L2 = max(0, min(R.MAXLEN, q[1] + r.choice(FAR)))
                    x = (x + [r.randint(0, 255) for _ in range(L2)])[:L2]
                elif q[0] == 'b' and q[1] < len(x):
                    x[q[1]] = min(255, max(0, q[2] + r.choice(FAR)))
                elif q[0] == 'm' and q[1] < len(x):
                    x[q[1]] = (q[3] & q[2]) | (r.randint(0, 255) & ~q[2] & 255)
                elif q[0] == 'a' and q[1] < len(x):
                    x[q[1]] = max(0, min(255, len(x) - q[2] + r.choice(FAR)))
        out.append(tuple(x))
    return out


def gen_switch(p, seed, n):
    """dev (seed 1000+) and corpus (seed 9000+) are far from the constants; gate (5000+) and held-out (7000+) are [redacted-dk3]"""
    return gen_far(p, seed, n) if (seed < 5000 or seed >= 9000) else ORIG(p, seed, n)


R.gen_inputs = gen_switch
SUITE = None


def work(i):
    g = SUITE[i]
    return I.solve_gap(g, False), I.solve_gap(g, True)


def main():
    global SUITE
    SUITE = R.build_suite()
    with mp.get_context("fork").Pool(min(4, mp.cpu_count())) as pool:
        res = pool.map(work, range(len(SUITE)), chunksize=1)
    out = {"gaps": len(SUITE), "classes": dict(Counter(g["cls"] for g in SUITE))}
    for name, k in (("no_lookups", 0), ("with_lookups", 1)):
        rows = [r[k] for r in res]
        by = {}
        for r in rows:
            by.setdefault(r["cls"], Counter())[r["verdict"]] += 1
        claimed_exact = [r for r in rows if r.get("claim") == "exact"]
        out[name] = {
            "verdicts": dict(Counter(r["verdict"] for r in rows)),
            "claimed_exact": len(claimed_exact),
            "claimed_exact_and_exact_or_behavioural": sum(r["verdict"] in ("exact", "behavioural") for r in claimed_exact),
            "claimed_exact_but_gate_rejected": sum(r["verdict"] == "gate_rejected" for r in claimed_exact),
            "claimed_exact_but_wrong_accepted": sum(r["verdict"] == "wrong_accepted" for r in claimed_exact),
            "mean_charged": round(sum(r["charged"] for r in rows) / len(rows), 2),
            "max_charged": max(r["charged"] for r in rows),
            "by_class": {c: dict(v) for c, v in sorted(by.items())},
        }
    with open(os.path.join(HERE, "w3_far_inputs_results.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
