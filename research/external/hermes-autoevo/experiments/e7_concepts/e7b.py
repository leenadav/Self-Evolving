#!/usr/bin/env python3
"""E7 Part B: shared blind spots. One-argument stdlib engines; uncertainty vs deliberate exploration.
Usage: python3 e7b.py [dev|eval]"""
import datetime, json, math, pathlib, random, struct, sys, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e6_axd"))
import axd

R = pathlib.Path(__file__).resolve().parents[2] / "results"


def ok(fn):
    def g(x):
        try:
            fn(x[0]); return 1
        except (ValueError, OverflowError, struct.error, UnicodeEncodeError):
            return 0
    return g


ENG = {
    "B1": (ok(lambda n: bytes([n])), 0, 256),
    "B2": (ok(lambda y: datetime.date(y, 1, 1)), 0, 10000),
    "B3": (ok(chr), 0, 1114112),
    "B4": (ok(datetime.date.fromordinal), 0, 3652060),
    "B5": (ok(lambda n: struct.pack(">H", n)), 0, 65536),
    "B6": (ok(lambda n: chr(n).encode("utf-8")), 0, 1114111),
}
DEV, EVAL = ["B1", "B2"], ["B3", "B4", "B5", "B6"]
LTYPES = ["edge", "pow2", "dec", "mult256"]


def landmarks(lo, hi, t, rng):
    if t == "edge":
        return rng.choice([lo, lo + 1, hi - 1, hi])
    if t == "pow2":
        ks = [k for k in range(1, 64) if lo <= 2 ** k <= hi + 1]
        v = 2 ** rng.choice(ks) + rng.choice([-1, 0, 1]) if ks else rng.randint(lo, hi)
    elif t == "dec":
        ks = [10 ** k * m for k in range(0, 12) for m in range(1, 10) if lo <= 10 ** k * m <= hi + 1]
        v = rng.choice(ks) + rng.choice([-1, 0, 1]) if ks else rng.randint(lo, hi)
    else:
        v = rng.randrange(lo // 256, hi // 256 + 1) * 256
    return min(max(v, lo), hi)


def failing(name):
    f, lo, hi = ENG[name]
    # ground truth of the failing region (for the metric only; never shown to the learner)
    if name == "B6":
        return lambda x: 55296 <= x <= 57343
    return lambda x: f((x,)) == 0


def run(name, arm, seed, rates=None, budget=40):
    f, lo, hi = ENG[name]
    spec = dict(kind="vector", f=f, ranges=[(lo, hi)])
    rng = random.Random(seed * 7919 + sum(map(ord, name + arm)))
    L = axd.Learner(spec, "qbc", rng)
    fail = failing(name)
    for _ in range(10):
        x = L.rand_vec(); L.queries.append(x); L.data.append((x, f(x)))
    L.model = L.fit()
    found_at = next((i + 1 for i, (x, _) in enumerate(L.data) if fail(x[0])), None)
    edges_left = [(lo,), (lo + 1,), (hi - 1,), (hi,)]
    stats = collections.Counter()
    for q in range(budget):
        explore = False
        if arm == "edges" and edges_left:
            x = edges_left.pop(0)
        elif arm in ("eps", "landmark", "landmark-shuffled") and rng.random() < 0.25:
            explore = True
            if arm == "eps":
                x = L.rand_vec()
            else:
                w = [rates[t] for t in LTYPES]
                t = rng.choices(LTYPES, w)[0]
                x = (landmarks(lo, hi, t, rng),); stats[t] += 1
        elif arm == "coverage":
            qs = sorted(set([lo, hi] + [d[0] for d, _ in L.data]))
            gaps = max(zip(qs, qs[1:]), key=lambda p: p[1] - p[0])
            x = ((gaps[0] + gaps[1]) // 2,)
        else:
            committee = [L.fit(sample=[rng.randrange(len(L.data)) for _ in L.data])[:2] for _ in range(5)]
            cands = [L.rand_vec() for _ in range(64)]
            sc = L.committee_entropy(cands, committee)
            x = cands[max(range(64), key=lambda i: (sc[i], -i))]
        y = f(x)
        L.queries.append(x); L.data.append((x, y)); L.model = L.fit()
        if found_at is None and fail(x[0]):
            found_at = 10 + q + 1
    return dict(engine=name, arm=arm, seed=seed, found_at=found_at, landmark_draws=dict(stats))


def learn_rates(seeds=range(101, 121)):
    """Process memory: surprise rate per landmark type on dev engines (queries landing in a failing region that the
    current model predicted as valid)."""
    hits, tries = collections.Counter(), collections.Counter()
    for name in DEV:
        f, lo, hi = ENG[name]
        for s in seeds:
            rng = random.Random(s)
            for t in LTYPES:
                for _ in range(10):
                    x = landmarks(lo, hi, t, rng)
                    tries[t] += 1
                    hits[t] += f((x,)) == 0  # a uniform-trained model predicts "valid" everywhere here
    return {t: (hits[t] + 1) / (tries[t] + 2) for t in LTYPES}


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "dev"
    rates = learn_rates()
    shuf = dict(zip(LTYPES, [rates[t] for t in random.Random(5).sample(LTYPES, len(LTYPES))]))
    engines = DEV if mode == "dev" else EVAL
    seeds = range(1, 4) if mode == "dev" else range(1, 21)
    rows = []
    for name in engines:
        for arm in ("qbc", "eps", "coverage", "edges", "landmark", "landmark-shuffled"):
            for s in seeds:
                rows.append(run(name, arm, s, rates if arm == "landmark" else shuf))
    summ = collections.defaultdict(dict)
    for name in engines:
        for arm in ("qbc", "eps", "coverage", "edges", "landmark", "landmark-shuffled"):
            rs = [r for r in rows if r["engine"] == name and r["arm"] == arm]
            fnd = [r["found_at"] for r in rs if r["found_at"]]
            summ[name][arm] = dict(rate=round(len(fnd) / len(rs), 3), median_q=sorted(fnd)[len(fnd) // 2] if fnd else None)
    out = dict(mode=mode, learned_rates=rates, shuffled_rates=shuf, summary=summ, rows=rows)
    json.dump(out, open(R / f"e7b_{mode}.json", "w"), indent=1)
    print(json.dumps(dict(rates=rates, shuf=shuf, summary=summ), indent=0))
