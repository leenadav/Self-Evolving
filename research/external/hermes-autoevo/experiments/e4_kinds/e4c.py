#!/usr/bin/env python3
"""E4c: counterfactual test of the E4b diagnosis (consistency/relational bytes cap recall, not message kinds).

Arms (k=3, 20 draws per family, same corpus and negatives as E2; no length gate in any arm, min len 4):
  oracle(E2-nogate)    : union of the samples' accepted sets at every constrained offset
  skip-singletons      : as above, but offsets where every sample accepts exactly one value are dropped
                         (upper bound of "relations solved for free"; shows the FPR price of ignoring them)
  relational           : singleton offsets get a relation fitted on the k samples: x[o] == len(x) - c, or the
                         16-bit BE/LE field at (o-1,o)/(o,o+1) == len(x) - c, c shared by all samples; if no
                         relation fits and all samples agree, the value is required; otherwise dropped
  wrong-relational     : the same fitted relations with c+1 (wrong knowledge)
  kind-dispatch        : from E4 (reported there)
  seen-values          : no knowledge (E2 'none' without the gate)
Negatives: other families' fixtures plus 2000 random datagrams. Offline; no host calls.
"""
import json, random, collections, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e1_probe"))
import analyze as A  # noqa: E402

R = A.R
RNG = random.Random(20261130)
MAXO = 64


def fields(p, o):
    out = [("b", p[o])]
    if o >= 1:
        out.append(("be-1", p[o - 1] << 8 | p[o]))
        out.append(("le-1", p[o] << 8 | p[o - 1]))
    if o + 1 < len(p):
        out.append(("be+1", p[o] << 8 | p[o + 1]))
        out.append(("le+1", p[o + 1] << 8 | p[o]))
    return dict(out)


def main():
    fam, _, lens, _ = A.load()
    P = A.payloads()
    fams = [f for f in fam if len(fam[f]) >= 4]
    k = 3
    rnd = [bytes(RNG.randrange(256) for _ in range(RNG.choice([8, 20, 32, 48, 64, 100, 200]))) for _ in range(2000)]
    arms = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    nrel = collections.Counter()
    for f in fams:
        ids = list(fam[f])
        neg = [P[i] for g in fam if g != f for i in fam[g]]
        for rep in range(20):
            s_ids = RNG.sample(ids, k)
            s = [P[i] for i in s_ids]
            L = min(lens[i] for i in s_ids)
            acc, single = {}, {}
            for o in range(min(L, MAXO)):
                a = set()
                for i in s_ids:
                    a |= fam[f][i][o]
                if len(a) < 256:
                    acc[o] = a
                    single[o] = all(len(fam[f][i][o]) == 1 for i in s_ids)
            rel, rel_bad, fixed = {}, {}, {}
            for o, sg in single.items():
                if not sg:
                    continue
                fit = None
                for name in ("b", "be-1", "be+1", "le-1", "le+1"):
                    cs = {len(p) - fields(p, o).get(name, -10 ** 9) for p in s}
                    # require that the samples differ in length, else any constant 'fits' trivially
                    if len(cs) == 1 and len({len(p) for p in s}) > 1 and name in fields(s[0], o):
                        fit = (name, cs.pop())
                        break
                if fit:
                    rel[o] = fit; rel_bad[o] = (fit[0], fit[1] + 1); nrel["relation"] += 1
                elif len({p[o] for p in s}) == 1:
                    fixed[o] = s[0][o]; nrel["fixed"] += 1
                else:
                    nrel["dropped"] += 1
            free_acc = {o: a for o, a in acc.items() if not single[o]}
            seen = [{p[o] for p in s} for o in range(min(L, MAXO))]

            def base_ok(x, A_):
                return len(x) >= 4 and all(x[o] in a for o, a in A_.items() if o < len(x))

            def rel_ok(x, RL):
                for o, (name, c) in RL.items():
                    if o >= len(x):
                        continue
                    v = fields(x, o).get(name)
                    if v is None or len(x) - v != c:
                        return False
                return True

            rules = {
                "oracle(E2-nogate)": lambda x: base_ok(x, acc),
                "skip-singletons": lambda x: base_ok(x, free_acc),
                "relational": lambda x: base_ok(x, free_acc) and rel_ok(x, rel)
                and all(x[o] == v for o, v in fixed.items() if o < len(x)),
                "wrong-relational": lambda x: base_ok(x, free_acc) and rel_ok(x, rel_bad)
                and all(x[o] == v for o, v in fixed.items() if o < len(x)),
                # isolates the relation effect: singleton offsets without a fitted relation keep the union set
                "relational-keep": lambda x: base_ok(x, {o: a for o, a in acc.items() if o not in rel})
                and rel_ok(x, rel),
                "wrong-relational-keep": lambda x: base_ok(x, {o: a for o, a in acc.items() if o not in rel})
                and rel_ok(x, rel_bad),
                "seen-values": lambda x: len(x) >= 4 and all(x[o] in seen[o] for o in range(min(len(seen), len(x)))),
            }
            pos = [P[i] for i in ids if i not in s_ids]
            for nm, rl in rules.items():
                g = arms[nm]
                g[0] += sum(map(rl, pos)); g[1] += len(pos)
                g[2] += sum(map(rl, neg)); g[3] += len(neg)
                g[4] += sum(map(rl, rnd)); g[5] += len(rnd)
    out = {"k": k, "singleton_handling": dict(nrel),
           "arms": {a: {"recall": round(g[0] / g[1], 4), "fpr_other_families": round(g[2] / g[3], 5),
                        "fpr_random": round(g[4] / g[5], 5)} for a, g in arms.items()}}
    json.dump(out, open(R / "e4c_relational.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
