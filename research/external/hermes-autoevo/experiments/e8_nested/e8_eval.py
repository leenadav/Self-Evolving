#!/usr/bin/env python3
"""E8 Phase 2: do actively discovered length relations lift the E4 recall ceiling at equal FPR? Offline.

Protocol = E4c (23 families with >= 4 fixtures, k = 3, 20 draws, no length gate, negatives = other families'
fixtures + 2000 random datagrams), seed 20261203. See PREREG.md (arms A0..A8).
usage: e8_eval.py <phase1 jsonl> <key: edits|guided>
"""
import json, random, collections, pathlib, sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e1_probe"))
import analyze as A  # noqa: E402

R = A.R
MAXO = 64
SEED = 20261203


def load_phase1(path, key):
    out = {}
    for l in open(path):
        r = json.loads(l)
        lens = set()
        partners = collections.defaultdict(set)
        for e in r.get(key) or []:
            sets = []
            if key == "edits":
                sets = [s for s in (e.get("min") or []) if s]
            elif e.get("found") and e.get("min"):
                sets = [e["min"]]
            for s in sets:
                lens |= set(s)
                for o in s:
                    partners[o] |= set(s) - {o}
        out[r["id"]] = (lens, partners)
    return out


def fval(p, o, nm):
    if nm == "b":
        return p[o]
    if nm == "be" and o >= 1:
        return p[o - 1] << 8 | p[o]
    return None


def end_of(p, o, nm):
    v = fval(p, o, nm)
    return None if v is None else o + 1 + v


def fit_relation(s, o, cands, need_var):
    """Relation for length byte o over sample payloads s. Priority root, co(p), ptr. need_var: passive fitting
    requires the quantity to vary across samples (else any constant fits trivially)."""
    for nm in ("b", "be"):
        ends = [end_of(p, o, nm) for p in s]
        if None in ends:
            continue
        cs = {len(p) - e for p, e in zip(s, ends)}
        if len(cs) == 1 and (not need_var or len({len(p) for p in s}) > 1):
            return ("root", nm, cs.pop())
    for nm in ("b", "be"):
        for p_ in cands:
            if p_ == o:
                continue
            for pn in ("b", "be"):
                a = [end_of(x, o, nm) for x in s]
                b = [end_of(x, p_, pn) for x in s]
                if None in a or None in b:
                    continue
                cs = {bb - aa for aa, bb in zip(a, b)}
                if len(cs) == 1 and (not need_var or len(set(a)) > 1):
                    return ("co", nm, cs.pop(), p_, pn)
    for nm in ("b", "be"):
        ends = [end_of(p, o, nm) for p in s]
        if None in ends or any(e > len(p) for e, p in zip(ends, s)):
            continue
        if all(e == len(p) for e, p in zip(ends, s)):
            return ("ptr", nm, "END")
        if all(e < len(p) for e, p in zip(ends, s)):
            return ("ptr", nm, frozenset(p[e] for e, p in zip(ends, s)))
    return None


def rel_ok(x, o, rel, shift=0):
    if o >= len(x):
        return True
    kind, nm = rel[0], rel[1]
    e = end_of(x, o, nm)
    if e is None:
        return False
    if kind == "root":
        return len(x) - e == rel[2] + shift
    if kind == "co":
        p_, pn = rel[3], rel[4]
        if p_ >= len(x):
            return False
        e2 = end_of(x, p_, pn)
        return e2 is not None and e2 - e == rel[2] + shift
    if kind == "ptr":
        e += shift
        if rel[2] == "END":
            return e == len(x)
        return e < len(x) and x[e] in rel[2]
    return False


def features(s, o):
    inr = all(o + 1 + p[o] <= len(p) for p in s)
    var = len({p[o] for p in s}) > 1
    root = fit_relation(s, o, [], True)
    rootk = root is not None and root[0] == "root"
    ptr_same = inr and len({p[o + 1 + p[o]] if o + 1 + p[o] < len(p) else -1 for p in s}) == 1
    small = all(p[o] < 0x80 for p in s)
    return (inr, var, rootk, ptr_same, small)


def main():
    path, key = sys.argv[1], sys.argv[2]
    rng = random.Random(SEED)
    fam, _, lens, _ = A.load()
    P = A.payloads()
    ph1 = load_phase1(path, key)
    fams = [f for f in fam if len(fam[f]) >= 4]
    k = 3
    rnd = [bytes(rng.randrange(256) for _ in range(rng.choice([8, 20, 32, 48, 64, 100, 200]))) for _ in range(2000)]
    # transfer table: per family, counts of (feature bucket) -> [active-length, total] over singleton offsets
    # of single fixtures' own E1 singletons, labelled by Phase 1 (computed from k=3 random triples, like the test)
    table_by_fam = {}
    for f in fams:
        ids = sorted(fam[f])
        cnt = collections.defaultdict(lambda: [0, 0])
        r2 = random.Random(SEED + sum(f.encode()))
        for _ in range(20):
            s_ids = r2.sample(ids, k)
            s = [P[i] for i in s_ids]
            L = min(lens[i] for i in s_ids)
            for o in range(min(L, MAXO)):
                if all(len(fam[f][i].get(o, ())) == 1 for i in s_ids):
                    lab = all(o in ph1.get(i, (set(), {}))[0] for i in s_ids)
                    c = cnt[features(s, o)]
                    c[0] += lab; c[1] += 1
        table_by_fam[f] = cnt
    arms = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    stats = collections.Counter()
    for f in fams:
        ids = list(fam[f])
        neg = [P[i] for g in fam if g != f for i in fam[g]]
        # transfer table from the other families only (no family-f data)
        T = collections.defaultdict(lambda: [0, 0])
        for g, cnt in table_by_fam.items():
            if g == f:
                continue
            for b, (a, n) in cnt.items():
                T[b][0] += a; T[b][1] += n
        for rep in range(20):
            s_ids = rng.sample(ids, k)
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
            sing = [o for o, v in single.items() if v]
            # E4c relational-keep (total-length only, passive, needs variation)
            e4c = {}
            for o in sing:
                r = fit_relation(s, o, [], True)
                if r and r[0] == "root":
                    e4c[o] = r
            # active-own: lengths seen in Phase 1 of all k samples; partners = union of partners
            act = [o for o in sing if all(o in ph1.get(i, (set(), {}))[0] for i in s_ids)]
            def rels_for(lset, need_var, partner_fn):
                out = {}
                for o in lset:
                    r = fit_relation(s, o, sorted(partner_fn(o)), need_var)
                    if r:
                        out[o] = r
                return out
            def act_partners(o):
                ps = set()
                for i in s_ids:
                    ps |= ph1.get(i, (set(), {}))[1].get(o, set())
                return {p_ for p_ in ps if p_ in single}
            A3 = rels_for(act, False, act_partners)
            inrange = [o for o in sing if features(s, o)[0]]
            A5 = rels_for(inrange, True, lambda o: [p_ for p_ in sing if p_ < o])
            def P_len(o):
                a, n = T.get(features(s, o), (0, 0))
                return (a + 0.5) / (n + 1)
            tr = [o for o in sing if P_len(o) > 0.5]
            A4 = rels_for(tr, True, lambda o: [p_ for p_ in tr if p_ != o])
            wr = [o for o in inrange if P_len(o) <= 0.5]
            A6 = rels_for(wr, True, lambda o: [p_ for p_ in wr if p_ != o])
            # shuffled labels: same count of active lengths, random singleton offsets, own-partner logic as A3
            sh = rng.sample(sing, min(len(act), len(sing)))
            A8 = rels_for(sh, False, lambda o: [p_ for p_ in sh if p_ != o])
            stats["singletons"] += len(sing); stats["A3_lengths"] += len(act); stats["A3_rel"] += len(A3)
            stats["A4_rel"] += len(A4); stats["A5_rel"] += len(A5); stats["e4c_rel"] += len(e4c)
            seen = [{p[o] for p in s} for o in range(min(L, MAXO))]

            def mk(RL, shift=0):
                keep = {o: a for o, a in acc.items() if o not in RL}
                return lambda x: (len(x) >= 4 and all(x[o] in a for o, a in keep.items() if o < len(x))
                                  and all(rel_ok(x, o, r, shift) for o, r in RL.items()))
            rules = {
                "A0 seen-values": lambda x: len(x) >= 4 and all(x[o] in seen[o] for o in range(min(len(seen), len(x)))),
                "A1 oracle-union": mk({}),
                "A2 relational-keep(E4c)": mk(e4c),
                "A3 active-own": mk(A3),
                "A4 transfer": mk(A4),
                "A5 generic": mk(A5),
                "A6 wrong-transfer": mk(A6),
                "A7 active-own c+1": mk(A3, 1),
                "A8 active-shuffled": mk(A8),
            }
            pos = [P[i] for i in ids if i not in s_ids]
            for nm, rl in rules.items():
                g = arms[nm]
                g[0] += sum(map(rl, pos)); g[1] += len(pos)
                g[2] += sum(map(rl, neg)); g[3] += len(neg)
                g[4] += sum(map(rl, rnd)); g[5] += len(rnd)
    out = {"phase1": f"{pathlib.Path(path).name}:{key}", "k": k, "seed": SEED, "stats": dict(stats),
           "arms": {a: {"recall": round(g[0] / g[1], 4), "fpr_other_families": round(g[2] / g[3], 5),
                        "fpr_random": round(g[4] / g[5], 5)} for a, g in arms.items()}}
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = main()
    json.dump(o, open(R / f"e8_eval_{sys.argv[2]}.json", "w"), indent=1)
