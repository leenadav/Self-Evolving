#!/usr/bin/env python3
"""E1 analysis + E2 transfer experiment. Python 3 stdlib only, deterministic (seeded).

E1: turn reason-labelled single-byte probes into a per-family positional constraint grammar.
E2: does constraint knowledge extracted from N-1 known families help learn an unfamiliar family from k positives,
    without any oracle access to that family? Arms: none / prefix-signature / knowledge / shuffled knowledge /
    oracle (upper bound, uses the family's own probe).
"""
import json, random, sys, collections, math, pathlib, hashlib

R = pathlib.Path(__file__).resolve().parents[2] / "results"
RNG = random.Random(20261129)


def bits(bm):
    return {v for v in range(256) if (int(bm[v // 64]) >> (v % 64)) & 1}


def load():
    fam = collections.defaultdict(lambda: collections.defaultdict(dict))  # family -> id -> off -> accepted set
    reasons = collections.defaultdict(collections.Counter)  # family -> rejection reason counts
    lens = {}
    calls = 0
    for line in open(R / "e1_probe.jsonl"):
        r = json.loads(line)
        base_status, base_proto = r["base"].split("|")[:2]
        if base_status != "identified":
            continue
        acc = set()
        for k, bm in r["outcomes"].items():
            st, pr, rs = k.split("|", 2)
            vs = bits(bm)
            if st == "identified" and pr == base_proto:
                acc |= vs
            else:
                reasons[r["family"]][(r["off"], st, rs[:70])] += len(vs)
        fam[r["family"]][r["id"]][r["off"]] = acc
        lens[r["id"]] = r["len"]
        calls += 256
    return fam, reasons, lens, calls


def ctype(acc):
    n = len(acc)
    if n == 256:
        return "free"
    if n == 1:
        return "const"
    if n == 0:
        return "dead"
    # bitfield: acc == {v : v & m == c}
    m = 0
    for b in range(8):
        if len({(v >> b) & 1 for v in acc}) == 1:
            m |= 1 << b
    if n == 2 ** (8 - bin(m).count("1")):
        return "mask"
    lo, hi = min(acc), max(acc)
    if n == hi - lo + 1:
        return "range"
    return "set"


def payloads():
    cases = json.load(open(R / "e1_cases.json"))
    return {c["id"]: bytes.fromhex(c["payload"]) for c in cases}


def main():
    fam, reasons, lens, calls = load()
    P = payloads()
    # ---- E1 summary
    summary = {}
    for f, ids in sorted(fam.items()):
        tc = collections.Counter()
        for i, offs in ids.items():
            for o, acc in offs.items():
                tc[ctype(acc)] += 1
        distinct = len({rs for (o, st, rs) in reasons[f]})
        summary[f] = {"fixtures": len(ids), "types": dict(tc), "distinct_reject_reasons": distinct}
    json.dump(summary, open(R / "e1_summary.json", "w"), indent=1, sort_keys=True)

    # ---- E2
    fams = [f for f in fam if len(fam[f]) >= 4]
    # knowledge = empirical P(offset constrained | k samples agree there, position bucket) from OTHER families,
    # and P(constrained | samples disagree). Learned only from probe outcomes of known families.
    def pos_bucket(o):
        return 0 if o < 4 else 1 if o < 16 else 2

    def learn_prior(train_fams, ks, shuffle=False):
        cnt = collections.Counter()
        for f in train_fams:
            ids = list(fam[f])
            for _ in range(30):
                s = RNG.sample(ids, min(ks, len(ids)))
                L = min(lens[i] for i in s)
                for o in range(min(L, 64)):
                    vals = {P[i][o] for i in s}
                    agree = len(vals) == 1
                    accs = [fam[f][i].get(o) for i in s]
                    if any(a is None for a in accs):
                        continue
                    constrained = all(len(a) < 256 for a in accs)
                    cnt[(pos_bucket(o), agree, constrained)] += 1
        pr = {}
        for b in range(3):
            for ag in (True, False):
                c1, c0 = cnt[(b, ag, True)], cnt[(b, ag, False)]
                pr[(b, ag)] = (c1 + 1) / (c1 + c0 + 2)
        if shuffle:  # irrelevant/incorrect knowledge: invert the learned relation
            pr = {k: 1 - v for k, v in pr.items()}
        return pr

    def neg_pool(f):
        neg = [P[i] for g in fam if g != f for i in fam[g]]
        rnd = [bytes(RNG.randrange(256) for _ in range(RNG.choice([8, 20, 32, 48, 64, 100, 200]))) for _ in range(2000)]
        return neg, rnd

    def rule_prefix(s):
        p = bytes(s[0])
        for x in s[1:]:
            n = 0
            while n < min(len(p), len(x)) and p[n] == x[n]:
                n += 1
            p = p[:n]
        lo, hi = min(map(len, s)), max(map(len, s))
        return lambda x: x.startswith(p) and len(p) > 0 and lo <= len(x) <= hi * 2

    def rule_seen(s):
        L = min(map(len, s))
        seen = [{x[o] for x in s} for o in range(min(L, 64))]
        return lambda x: len(x) >= L and all(x[o] in seen[o] for o in range(len(seen)))

    def rule_knowledge(s, prior, thr=0.5):
        L = min(map(len, s))
        cons = {}
        for o in range(min(L, 64)):
            vals = {x[o] for x in s}
            agree = len(vals) == 1
            if prior[(pos_bucket(o), agree)] > thr:
                # constrained: keep the bits common to all samples (bitfield generalisation, not the value set)
                m = 0
                for b in range(8):
                    if len({(v >> b) & 1 for v in vals}) == 1:
                        m |= 1 << b
                c = next(iter(vals)) & m
                if m:
                    cons[o] = (m, c)
        return lambda x: len(x) >= L and all((x[o] & m) == c for o, (m, c) in cons.items()), len(cons)

    def rule_oracle(f, s):
        # uses the family's own probe: intersect accepted sets of the sampled fixtures (upper bound)
        L = min(map(len, s))
        acc = {}
        for o in range(min(L, 64)):
            a = None
            for i in fam[f]:
                if P[i] in s and o in fam[f][i]:
                    a = fam[f][i][o] if a is None else a | fam[f][i][o]
            if a is not None and len(a) < 256:
                acc[o] = a
        return lambda x: len(x) >= L and all(x[o] in a for o, a in acc.items())

    out = []
    for k in (1, 2, 3):
        agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])  # tp, pos, fp_fix, neg_fix, fp_rnd, neg_rnd
        for f in fams:
            train = [g for g in fams if g != f]
            prior_k = learn_prior(train, k)
            prior_bad = learn_prior(train, k, shuffle=True)
            neg, rnd = neg_pool(f)
            ids = list(fam[f])
            for rep in range(20):
                s_ids = RNG.sample(ids, k)
                s = [P[i] for i in s_ids]
                pos = [P[i] for i in ids if i not in s_ids]
                arms = {"none(seen-values)": rule_seen(s), "prefix-signature": rule_prefix(s),
                        "knowledge": rule_knowledge(s, prior_k)[0], "wrong-knowledge": rule_knowledge(s, prior_bad)[0]}
                generic = {(b, ag): (0.9 if ag else 0.1) for b in range(3) for ag in (True, False)}
                arms["generic-heuristic(no data)"] = rule_knowledge(s, generic)[0]
                s_set = set(s)
                arms["oracle-upper"] = rule_oracle(f, s_set)
                for a, rl in arms.items():
                    g = agg[a]
                    g[0] += sum(rl(x) for x in pos); g[1] += len(pos)
                    g[2] += sum(rl(x) for x in neg); g[3] += len(neg)
                    g[4] += sum(rl(x) for x in rnd); g[5] += len(rnd)
        for a, g in agg.items():
            out.append({"k": k, "arm": a, "recall": round(g[0] / g[1], 4), "fpr_other_families": round(g[2] / g[3], 5),
                        "fpr_random": round(g[4] / g[5], 5)})
    pk = learn_prior(fams, 3)
    print("learned prior (all families, k=3):", {f"{b}/{'agree' if a else 'differ'}": round(v, 3) for (b, a), v in pk.items()})
    json.dump({"families": fams, "probe_calls": calls, "rows": out}, open(R / "e2_transfer.json", "w"), indent=1)
    for r in out:
        print(r)
    print("families", len(fams), "probe calls", calls)


if __name__ == "__main__":
    main()
