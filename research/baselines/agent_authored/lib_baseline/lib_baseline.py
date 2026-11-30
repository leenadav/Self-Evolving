"""No-LLM comparators for the primitive-library frequency gain. See PLAN_LIB_BASELINE.md. Independently agent-authored."""
import argparse, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TWO = os.path.join(HERE, "..", "..", "..", "rnd", "two_edit")
sys.path.insert(0, TWO)
import library as L  # noqa: E402
CD, TA, TE = L.CD, L.TA, L.TE
CAP = L.CAP
SEED = 20261130


def build(pool, tid, eng, fa, fr):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    donors = [s for x, ch, s in eng if ch != chain]
    cand, seen = [], set()
    for kind, desc, esrc, added in L.candidates(t.src, donors):
        if esrc in seen:
            continue
        seen.add(esrc)
        if kind == "atom":
            key = len(fa.get(desc.split(" += ", 1)[1], set()) - {chain})
        else:
            rt = L.rule_text_of(esrc, t.src)
            key = len(fr.get(rt, set()) - {chain}) if rt else 0
        cand.append((kind, desc, esrc, added, key))
    passed = []
    for i, c in enumerate(cand):
        try:
            fn = TA._classify(c[2])
            if all(fn(m) == lab for m, lab in t.probes):
                passed.append(i)
        except Exception:
            pass
    return d, cand, passed


def first_rank(order_pos, passed):
    return min(order_pos[i] for i in passed) + 1


def lg(x):
    return math.log2(x)


def boot(v, n=10000):
    rng = random.Random(SEED)
    meds, means = [], []
    for _ in range(n):
        s = sorted(rng.choice(v) for _ in v)
        meds.append(s[len(s) // 2]); means.append(sum(s) / len(s))
    meds.sort(); means.sort()
    return {"median_ci90": [meds[int(.05 * n)], meds[int(.95 * n)]], "mean_ci90": [means[int(.05 * n)], means[int(.95 * n)]]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True); ap.add_argument("--prior", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--ref")
    a = ap.parse_args()
    eng = L.engines(a.pool)
    fa, fr = {}, {}
    for _, ch, s in eng:
        at, ru = L.texts(s)
        for x in at: fa.setdefault(x, set()).add(ch)
        for x in ru: fr.setdefault(x, set()).add(ch)
    prior = json.load(open(a.prior))["tasks"]
    ref = json.load(open(a.ref))["tasks"] if a.ref else {}
    rng = random.Random(SEED)
    rows = {}
    for tid in sorted(prior):
        p = prior[tid]
        if p["single_all"] or p.get("two_all"):
            continue
        d, cand, passed = build(a.pool, tid, eng, fa, fr)
        N = len(cand)
        if not passed:
            continue
        plain_pos = list(range(N))
        fo = sorted(range(N), key=lambda i: (-cand[i][4], i)); fpos = [0] * N
        for r, i in enumerate(fo): fpos[i] = r
        r_plain = first_rank(plain_pos, passed); r_freq = first_rank(fpos, passed)
        so = sorted(range(N), key=lambda i: (len(cand[i][3]) if False else len(cand[i][2]), i)); spos = [0] * N
        for r, i in enumerate(so): spos[i] = r
        r_short = first_rank(spos, passed)
        ps = set(passed)
        # random: expected log2 rank over 5000 permutations (sample positions of the k passing candidates)
        lr = 0.0
        for _ in range(5000):
            lr += lg(min(rng.sample(range(1, N + 1), len(passed))))
        lr /= 5000
        keys = [c[4] for c in cand]; lc = 0.0
        for _ in range(200):
            sk = keys[:]; rng.shuffle(sk)
            o = sorted(range(N), key=lambda i: (-sk[i], i)); pos = [0] * N
            for r, i in enumerate(o): pos[i] = r
            lc += lg(first_rank(pos, passed))
        lc /= 200
        ok_all = TE.holdout_ok(d, cand[min(passed, key=lambda i: fpos[i])][2])
        ok_plain = TE.holdout_ok(d, cand[passed[0]][2])
        row = {"N": N, "k_pass": len(passed), "plain": r_plain, "freq": r_freq, "short": r_short,
               "random_mean_log2": lr, "countshuf_mean_log2": lc, "freq_holdout": ok_all, "plain_holdout": ok_plain}
        if tid in ref:
            row["ref_plain"] = ref[tid]["plain"].get("rank"); row["ref_freq"] = ref[tid]["freq"].get("rank")
            row["matches_ref"] = (row["ref_plain"] == r_plain and row["ref_freq"] == r_freq)
        rows[tid] = row
        print(tid, json.dumps(row), flush=True)
    both = [r for r in rows.values() if r["freq_holdout"] and r["plain_holdout"]]
    g = {"plain": [lg(r["plain"]) - lg(r["freq"]) for r in both],
         "random": [r["random_mean_log2"] - lg(r["freq"]) for r in both],
         "countshuf": [r["countshuf_mean_log2"] - lg(r["freq"]) for r in both],
         "short": [lg(r["short"]) - lg(r["freq"]) for r in both]}
    s = {"covered_both": len(both), "ref_mismatch": sum(1 for r in rows.values() if r.get("matches_ref") is False)}
    for k, v in g.items():
        sv = sorted(v)
        s[k] = {"median": sv[len(sv) // 2] if sv else None, "mean": sum(v) / len(v) if v else None, **(boot(v) if v else {})}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))


if __name__ == "__main__":
    main()
