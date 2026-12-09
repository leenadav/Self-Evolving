#!/usr/bin/env python3
"""E7 Part A: construct a missing concept from residual errors; generalisation, controls, certificates.
Stdlib only. Usage: python3 e7a.py [dev|eval]"""
import calendar, collections, datetime, itertools, json, math, multiprocessing as mp, pathlib, random, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e6_axd"))
import axd

R = pathlib.Path(__file__).resolve().parents[2] / "results"
M = [2, 3, 4, 5, 7, 8, 10, 25, 100, 400]
PRIMES = [2, 3, 5, 7]
CNT = collections.Counter()


def H(labels):
    p = sum(labels) / len(labels)
    return 0 if p in (0, 1) else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


# ------------------------------------------------------------------ A-S1 residual slice
def residual_slice():
    spec = axd.ENGINES["V1"]
    L = axd.Learner(spec, "axd-fresh", random.Random(1 * 1000 + sum(map(ord, "V1"))))
    while len(L.queries) < 320:
        L.step(8)
    _, bnd = axd.evalsets("V1", spec)
    t, at, _ = L.model
    errs = [x for x, y in bnd if axd.predict(t, x, at) != y]
    n = len(errs[0])
    distinct = [len({e[i] for e in errs}) for i in range(n)]
    arg = max(range(n), key=lambda i: distinct[i])
    fixed = {i: collections.Counter(e[i] for e in errs).most_common(1)[0] for i in range(n) if i != arg}
    slice_ = {i: v for i, (v, c) in fixed.items() if c >= 0.9 * len(errs)}
    others = {i: v for i, (v, c) in fixed.items() if i not in slice_}
    return dict(n_errors=len(errs), arg=arg, slice=slice_, fixed_other=others, queries=len(L.queries))


# ------------------------------------------------------------------ constructors
def c1_periodic(ys, s):
    N = len(ys)
    d = dict(zip(ys, s))
    for P in range(1, N // 2 + 1):
        CNT["c1_checks"] += 1
        if all(d[y] == d[y + P] for y in ys if y + P in d):
            y0 = ys[0]
            table = {((y - y0) % P): d[y] for y in ys}
            return dict(P=P, y0=y0, table=table, bits=math.log2(N / 2) + P)
    return None


def _c2_worker(args):
    ys, s, part = args
    N = len(ys)
    pos = sum(1 << i for i, v in enumerate(s) if v)
    allm = (1 << N) - 1
    neg = allm & ~pos
    flagbits = {m: sum(1 << i for i, y in enumerate(ys) if y % m == 0) for m in M}
    fsets = [c for r in range(0, 4) for c in itertools.combinations(M, r)]
    fpatterns = []
    for F in fsets:  # bitsets of each flag pattern
        pats = []
        for bitsv in itertools.product([0, 1], repeat=len(F)):
            b = allm
            for m, v in zip(F, bitsv):
                b &= flagbits[m] if v else allm & ~flagbits[m]
            if b:
                pats.append(b)
        fpatterns.append((F, pats))
    best, searched = None, 0
    for (ms, k, coefs, o) in part:
        vals = [sum(a * ((y + o) % m) for a, m in zip(coefs, ms)) % k for y in ys]
        cls = [0] * k
        for i, v in enumerate(vals):
            cls[v] |= 1 << i
        for F, pats in fpatterns:
            searched += 1
            cells = 0
            ok = True
            for c in cls:
                if not c:
                    continue
                for b in pats:
                    cb = c & b
                    if cb:
                        if cb & pos and cb & neg:
                            ok = False
                            break
                        cells += 1
                if not ok:
                    break
            if ok and (best is None or cells < best[0]):
                best = (cells, ms, k, coefs, o, F)
    return best, searched


def c2_space():
    out = []
    for r in (1, 2, 3):
        for ms in itertools.combinations(M, r):
            for k in PRIMES:
                for coefs in itertools.product(range(1, k), repeat=r):
                    for o in (0, -1):
                        out.append((ms, k, coefs, o))
    return out


def c2_residue(ys, s, pool):
    space = c2_space()
    parts = [space[i::16] for i in range(16)]
    res = pool.map(_c2_worker, [(ys, s, p) for p in parts])
    searched = sum(r[1] for r in res)
    cands = [r[0] for r in res if r[0]]
    if not cands:
        return None, searched
    cells, ms, k, coefs, o, F = min(cands, key=lambda c: c[0])
    return dict(cells=cells, moduli=ms, k=k, coefs=coefs, offset=o, flags=F,
                bits=math.log2(searched) + cells), searched


def c2_concept(c, ys, s):
    def key(y):
        return (sum(a * ((y + c["offset"]) % m) for a, m in zip(c["coefs"], c["moduli"])) % c["k"],
                tuple(y % m == 0 for m in c["flags"]))
    table = {}
    for y, v in zip(ys, s):
        table[key(y)] = v
    return lambda y: table.get(key(y), None)


def c1_concept(c):
    return lambda y: c["table"][(y - c["y0"]) % c["P"]]


def construct(name, ys, s, pool):
    t0 = time.time()
    N = len(ys)
    base = N * H(s)
    out = dict(target=name, N=N, label_bits=round(base, 1), positives=sum(s))
    c1 = c1_periodic(ys, s)
    out["C1"] = None if not c1 else dict(P=c1["P"], bits=round(c1["bits"], 1), accepted=c1["bits"] <= base - 16)
    c2, searched = c2_residue(ys, s, pool)
    out["C2_searched"] = searched
    out["C2"] = None if not c2 else {**{k: v for k, v in c2.items()}, "bits": round(c2["bits"], 1),
                                    "accepted": c2["bits"] <= base - 16}
    out["C0_bits"] = N
    acc = []
    if out["C2"] and out["C2"]["accepted"]:
        acc.append(("C2", c2["bits"], c2_concept(c2, ys, s)))
    if out["C1"] and out["C1"]["accepted"]:
        acc.append(("C1", c1["bits"], c1_concept(c1)))
    out["accepted"] = [a[0] for a in acc]
    out["chosen"] = min(acc, key=lambda a: a[1])[0] if acc else None
    out["wall"] = round(time.time() - t0, 1)
    return out, {a[0]: a[2] for a in acc}


# ------------------------------------------------------------------ engines and targets
def wk53_engine(y, sl):  # the V1 engine restricted to the discovered slice (arg = year)
    x = [0, 0, 0]
    for i, v in {**sl["slice"], **sl["fixed_other"]}.items():
        x[int(i)] = v
    x[sl["arg"]] = y
    return axd.eng_isocal(tuple(x))


def g_transfer(y):
    return int(datetime.date(y, 12, 28).isocalendar().week == 53)


def g_unrel(y):
    return int(calendar.isleap(y))


def g_unrel2(y):
    return int(datetime.date(y, 1, 1).weekday() == 3)


def lcg_bits(n):
    x, out = 1, []
    for _ in range(n):
        x = (1103515245 * x + 12345) % 4096
        out.append((x >> 11) & 1)
    return out


def acc_on(concept, f, ys):
    return sum(concept(y) == f(y) for y in ys) / len(ys)


def applicable(concept, f, rng, n=30, lo=1, hi=9999):
    ys = [rng.randint(lo, hi) for _ in range(n)]
    return all(concept(y) == f(y) for y in ys)


def main(mode):
    out = {}
    with mp.Pool(4) as pool:
        sl = residual_slice()
        out["slice"] = sl
        ys = list(range(1, 1001))
        if mode == "dev":  # timing only, on a random-label set not used in evaluation (seed 999)
            rr = random.Random(999)
            r, _ = construct("dev_timing", ys, [int(rr.random() < 0.18) for _ in ys], pool)
            print(json.dumps(dict(slice=sl, dev=r), default=str)); return
        f = lambda y: wk53_engine(y, sl)
        s = [f(y) for y in ys]
        res, concepts = construct("wk53", ys, s, pool)
        out["wk53"] = res
        near, far = list(range(1001, 3001)), list(range(7000, 10000))
        rng = random.Random(7)
        ver = [rng.randint(1001, 9999) for _ in range(60)]
        gens = {}
        for nm, c in concepts.items():
            gens[nm] = dict(near=acc_on(c, f, near), far=acc_on(c, f, far), verify_errors=sum(c(y) != f(y) for y in ver),
                            transfer_acc=acc_on(c, g_transfer, list(range(1, 10000))),
                            applies_transfer=applicable(c, g_transfer, random.Random(11)),
                            applies_isleap=applicable(c, g_unrel, random.Random(12)),
                            applies_thursday=applicable(c, g_unrel2, random.Random(13)))
        out["generalisation"] = gens
        if res["chosen"]:
            c = concepts[res["chosen"]]
            out["certificate"] = dict(slice=sl["slice"], fixed=sl["fixed_other"], arg_field=sl["arg"], trained="1..1000",
                                      constructor=res["chosen"], params=res[res["chosen"]], N=1000,
                                      mdl_margin_bits=round(res["label_bits"] - res[res["chosen"]]["bits"], 1),
                                      n_v=60, verify_errors=gens[res["chosen"]]["verify_errors"],
                                      error_bound_95=round(1 - 0.05 ** (1 / 60), 4),
                                      applicability_test="30 uniform args in target domain; applies iff all predicted")
            # PA4: concept as an atom for the V1 learner
            orig = axd.vector_atoms
            arg = sl["arg"]

            def va(X, ranges, levels, _c=c):
                return orig(X, ranges, levels) + [(0, f"concept_wk53(f{arg})", (lambda x: _c(x[arg]) == 1))]
            axd.vector_atoms = va
            rows = []
            for seed in range(1, 6):
                r = axd.run("V1", "axd-fresh", seed)
                rows.append(dict(seed=seed, final_bnd=r["final_bnd"], q99=r["q99"], atoms=r["atoms_used"][:8]))
            axd.vector_atoms = orig
            out["PA4_v1_with_concept"] = rows
        # controls
        ctrl = {}
        base_rate = sum(s) / len(s)
        k1 = []
        for seed in range(1, 31):
            rr = random.Random(1000 + seed)
            lab = [int(rr.random() < base_rate) for _ in ys]
            r, _ = construct(f"K1_{seed}", ys, lab, pool)
            k1.append(dict(seed=seed, accepted=r["accepted"], c2_cells=(r["C2"] or {}).get("cells"), c1=(r["C1"] or {}).get("P")))
        ctrl["K1"] = k1
        lab = [int(sum(map(int, str(y))) % 7 == 0) for y in ys]
        ctrl["K2a_digitsum"], _ = construct("K2a", ys, lab, pool)
        lab = [s[i] if y < 600 else 1 - s[i] for i, y in enumerate(ys)]
        r, cs = construct("K2b", ys, lab, pool)
        regime = lambda y: f(y) if y < 600 else 1 - f(y)
        r["generalisation"] = {nm: dict(far=acc_on(c, regime, far), verify_errors=sum(c(y) != regime(y) for y in ver)) for nm, c in cs.items()}
        ctrl["K2b_regime"] = r
        ctrl["K2c_lcg"], _ = construct("K2c", ys, lcg_bits(len(ys)), pool)
        out["controls"] = ctrl
    out["compute"] = dict(CNT)
    json.dump(out, open(R / "e7a.json", "w"), indent=1, default=str)
    print(json.dumps(out, default=str)[:4000])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
