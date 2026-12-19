#!/usr/bin/env python3
"""Parity of the profile/1 kif atom (menu rev 5) with Fable's keyed implications (fable_dev/m_rel.py _kif via core.holds). Dev-only.

  python3 kif_parity.py --traffic DEV.jsonl --out PARITY.json [--fuzz 2000] [--seed 20261219]

1. MINED: every kif atom Fable's conservative relation miner (plain.mine_rel_plain_all: byte keys) emits on the training folds of
   every target label in the file. Each one, mapped to a one-consequent kif atom (kif_convert.to_kif), and, per fold, every
   group of them that shares a key, mapped to ONE kif atom (kif_convert.group), is evaluated by core.holds (the AND of the group)
   and by compile.kif_holds on every row of the file; they must agree on every (atom, row).
2. FUZZ: seeded random kif atoms of every consequent kind (key offsets and values often hit, lengths and adjustments near the
   message's, zero regions past the end) on seeded random messages (empty, short, long, sparse); same requirement.
Writes only counts and atom kinds: no row bytes, no labels."""
import argparse
import hashlib
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "fable_dev"))
import compile as C  # noqa: E402
import core  # noqa: E402
import kif_convert as K  # noqa: E402
import plain  # noqa: E402


def mined(path):
    import harness
    B = harness.Bench(path)
    singles, groups = set(), []

    def learner(task):
        fold = [a for a, _ in plain.mine_rel_plain_all(task) if a[0] == "kif"]
        singles.update(fold)
        by = {}
        for a in fold:
            by.setdefault(a[1], []).append(a)
        groups.extend(tuple(sorted(g, key=repr)) for g in by.values() if len(g) > 1)
        return []
    for lab in B.targets:
        B.cv(lab, learner)
    return sorted(singles, key=repr), sorted(set(groups), key=repr)


def rnd_msg(r):
    n = r.choice([0, 1, 2, 3, 4, 6, 9, 16, 24, 40, 64, 70])
    sparse = r.random() < .5
    return bytes((0 if sparse and r.random() < .6 else r.randrange(256)) for _ in range(n))


def rnd_kif(r, msgs):
    m = r.choice(msgs) or b"\x00"
    o = r.randrange(0, min(len(m) + 2, 48))
    v = m[o] if o < len(m) and r.random() < .8 else r.randrange(256)
    cons = []
    for _ in range(r.choice([1, 1, 2, 3])):
        kind = r.choice(["lset", "b", "lf", "z", "sum"])
        if kind == "lset":
            cons.append(("lset", frozenset({len(m) + r.choice([0, 0, 1, -1])} - {-1}) or frozenset({0})))
        elif kind == "b":
            j = r.randrange(0, 48)
            cons.append(("b", j, frozenset({m[j] if j < len(m) else 0, r.randrange(256)} if r.random() < .3 else
                                           {m[j] if j < len(m) else 0})))
        elif kind == "lf":
            w, order = r.choice([(1, "big"), (2, "big"), (2, "little"), (4, "big"), (4, "little")])
            k = r.randrange(0, 24)
            f = core.read_int(m, k, w, order)
            adj = len(m) - f if f is not None and -8 <= len(m) - f <= 64 else r.randrange(-8, 65)
            cons.append(("lf", k, w, order, adj, "eq"))
        elif kind == "z":
            a = r.randrange(0, 48)
            cons.append(("z", a, r.randrange(a + 1, min(a + 20, 64) + 1)))
        else:
            k, rr = r.randrange(0, 32), r.choice([2, 3, 4])
            s = sum(m[k:k + rr]) if len(m) >= k + rr else 0
            adj = len(m) - s if -8 <= len(m) - s <= 64 else r.randrange(-8, 65)
            cons.append(("sum", k, rr, adj))
    return tuple(("kif", ("kb", o, v), c) for c in cons)


def compare(groups, msgs):
    """groups: tuples of Fable kif atoms with one key. Returns (cases, per consequent kind, disagreements)."""
    n, per, bad = 0, {}, []
    for g in groups:
        a = C._atom(K.group(g))  # canonical: the schema must accept every mined atom
        for i, m in enumerate(msgs):
            x = all(core.holds(f, m, "udp") for f in g)
            y = C.kif_holds(a, m)
            n += 1
            key = "+".join(sorted({f[2][0] for f in g}))
            p = per.setdefault(key, [0, 0, 0])
            p[0] += 1
            p[1] += x
            if x != y:
                p[2] += 1
                bad.append((key, i, x, y))
    return n, per, bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fuzz", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261219)
    a = ap.parse_args(argv)
    raw = open(a.traffic, "rb").read()
    msgs = [bytes.fromhex(json.loads(x).get("hex") or "") for x in raw.decode().split("\n") if x.strip()]
    singles, groups = mined(a.traffic)
    n1, per1, bad1 = compare([(s,) for s in singles], msgs)
    n2, per2, bad2 = compare(groups, msgs)
    r = random.Random(a.seed)
    fm = [rnd_msg(r) for _ in range(300)]
    fz = [rnd_kif(r, fm) for _ in range(a.fuzz)]
    n3, per3, bad3 = compare(fz, fm)
    out = {"traffic_sha256": hashlib.sha256(raw).hexdigest(), "rows": len(msgs), "compile_sha256": C._self_sha(),
           "mined_single": {"atoms": len(singles), "cases": n1, "per_consequent": per1, "disagreements": len(bad1)},
           "mined_grouped": {"groups": len(groups), "cases": n2, "per_consequents": per2, "disagreements": len(bad2)},
           "fuzz": {"seed": a.seed, "atoms": len(fz), "messages": len(fm), "cases": n3, "per_consequents": per3,
                    "disagreements": len(bad3), "first": bad3[:20]}}
    json.dump(out, open(a.out, "w"), indent=1, sort_keys=True)
    print("mined single: %d atoms x %d rows = %d cases, %d disagreements" % (len(singles), len(msgs), n1, len(bad1)))
    print("mined grouped: %d groups x %d rows = %d cases, %d disagreements" % (len(groups), len(msgs), n2, len(bad2)))
    print("fuzz: %d atoms x %d messages = %d cases, %d disagreements" % (len(fz), len(fm), n3, len(bad3)))
    return 0 if not (bad1 or bad2 or bad3) else 1


if __name__ == "__main__":
    sys.exit(main())
