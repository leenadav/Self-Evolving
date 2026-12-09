#!/usr/bin/env python3
"""E8 diagnostic (exploratory, not pre-registered): are oracle-union false negatives explained by length bytes that
the guided Phase 1 found in the held-out positive x itself? If yes, the cap is the positional representation (the
same length sits at different offsets in different fixtures), not discovery."""
import json, random, collections, pathlib, sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e1_probe"))
sys.path.insert(0, str(HERE.parent))
import analyze as A  # noqa: E402
from e8_eval import load_phase1  # noqa: E402

R = A.R


def main():
    rng = random.Random(20261203)
    fam, _, lens, _ = A.load()
    P = A.payloads()
    ph1 = load_phase1(R / "e8_guided.jsonl", "guided")
    fams = [f for f in fam if len(fam[f]) >= 4]
    cls = collections.Counter()
    per = collections.defaultdict(collections.Counter)
    pos_total = 0
    shared = collections.Counter()
    for f in fams:
        ids = list(fam[f])
        for _ in range(20):
            s_ids = rng.sample(ids, 3)
            L = min(lens[i] for i in s_ids)
            acc = {}
            for o in range(min(L, 64)):
                a = set()
                for i in s_ids:
                    a |= fam[f][i][o]
                if len(a) < 256:
                    acc[o] = a
            for i in ids:
                if i in s_ids:
                    continue
                x = P[i]; pos_total += 1
                F = {o for o, a in acc.items() if o < len(x) and x[o] not in a}
                if not F:
                    cls["accepted"] += 1; continue
                own = ph1.get(i, (set(), {}))[0]
                samp = set.union(*[ph1.get(j, (set(), {}))[0] for j in s_ids])
                if F <= own:
                    c = "all failing offsets are x's own lengths"
                elif F & own:
                    c = "some failing offsets are x's own lengths"
                else:
                    c = "none are x's own lengths"
                cls[c] += 1; per[f][c] += 1
                for o in F & own:
                    shared["also a length in some sample" if o in samp else "length only in x"] += 1
    out = {"positives": pos_total, "classes": dict(cls),
           "failing_length_offsets": dict(shared),
           "upper_bound_recall_if_own_lengths_relaxed": round((cls["accepted"] + cls["all failing offsets are x's own lengths"]) / pos_total, 4),
           "union_recall": round(cls["accepted"] / pos_total, 4),
           "per_family": {f: dict(c) for f, c in per.items()},
           "per_family_all_own": {f: c["all failing offsets are x's own lengths"] for f, c in per.items()
                                  if c["all failing offsets are x's own lengths"]}}
    json.dump(out, open(R / "e8_diag.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
