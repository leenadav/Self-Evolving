#!/usr/bin/env python3
"""E4b: falsification pass on the E4 diagnosis. Characterise the VALUE false negatives.

For every (draw, held-out positive x, failing offset o) where x is constrained at o but x[o] is outside the
samples' accepted union, classify o by what the samples' probes look like there:
  SINGLETON : every sample accepts exactly one value at o (a consistency byte: length, count, checksum, echo)
  LENCORR   : across the family corpus, value at o (alone or as low byte of a BE/LE 16-bit field) minus len is
              constant for >= 90% of fixtures (FieldHunter-style MSG-Len test, done on the corpus)
  other
Also report kinds found by the E4 clusterer, and the top failing (family, offset) cells.
Offline; no host calls.
"""
import json, random, collections, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e1_probe"))
import analyze as A  # noqa: E402

R = A.R
RNG = random.Random(20261130)
MAXO = 64


def main():
    fam, _, lens, _ = A.load()
    P = A.payloads()
    fams = [f for f in fam if len(fam[f]) >= 4]
    k = 3

    def lencorr(f, o):
        ids = [i for i in fam[f] if lens[i] > o + 1]
        if len(ids) < 4:
            return False
        for fn in (lambda p: p[o], lambda p: (p[o - 1] << 8 | p[o]) if o else None,
                   lambda p: (p[o + 1] << 8 | p[o])):
            for scale in (1, 4):
                d = collections.Counter()
                for i in ids:
                    v = fn(P[i])
                    if v is None:
                        break
                    d[len(P[i]) - v * scale] += 1
                else:
                    if d and d.most_common(1)[0][1] >= 0.9 * len(ids) and len({len(P[i]) for i in ids}) > 1:
                        return True
        return False

    lc = {(f, o): lencorr(f, o) for f in fams for o in range(MAXO)}
    cls = collections.Counter()
    cells = collections.Counter()
    xfail = collections.Counter()  # per failing positive: are ALL its value-fails singleton/lencorr?
    for f in fams:
        ids = list(fam[f])
        for rep in range(20):
            s_ids = RNG.sample(ids, k)
            L = min(lens[i] for i in s_ids)
            acc, single = {}, {}
            for o in range(min(L, MAXO)):
                a = None
                for i in s_ids:
                    if o in fam[f][i]:
                        a = set(fam[f][i][o]) if a is None else a | fam[f][i][o]
                if a is not None and len(a) < 256:
                    acc[o] = a
                    single[o] = all(len(fam[f][i][o]) == 1 for i in s_ids)
            for i in ids:
                if i in s_ids:
                    continue
                x = P[i]
                bad = [o for o, a in acc.items() if o < len(x) and x[o] not in a
                       and len(fam[f][i].get(o, range(256))) < 256]
                if not bad:
                    continue
                kinds = set()
                for o in bad:
                    c = "LENCORR" if lc[(f, o)] else "SINGLETON" if single[o] else "other"
                    cls[c] += 1
                    kinds.add(c)
                    cells[(f, o, c)] += 1
                xfail["only-consistency-bytes" if "other" not in kinds else "has-other"] += 1
    tot = sum(cls.values())
    out = {"value_fail_offsets": dict(cls), "share": {c: round(v / tot, 3) for c, v in cls.items()},
           "failing_positives": dict(xfail),
           "lencorr_cells": sorted(f"{f}@{o}" for (f, o), v in lc.items() if v),
           "top_cells": [f"{f}@{o}:{c}={n}" for (f, o, c), n in cells.most_common(25)]}
    json.dump(out, open(R / "e4b_value_failures.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
