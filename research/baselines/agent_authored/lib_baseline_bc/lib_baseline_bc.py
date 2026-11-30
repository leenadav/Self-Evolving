"""No-LLM comparators for Amendments B and C (demo pool). See PLAN_LIB_BASELINE_BC.md. Independently agent-authored.
  b-task  --pool P --tid T --out F           (pass set and ranks of one Part-B task)
  b-pool  --in F... --out OUT                (aggregate Part B)
  c-run   --pool P --seeds A:B --mode rand|cs --out F   (Part C draws for the 7 non-stuck tasks)
  c-pool  --freq-ref results/lib_replace_d.json --in F... --out OUT
"""
import argparse, ast, difflib, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TWO = os.path.join(HERE, "..", "..", "..", "rnd", "two_edit")
sys.path.insert(0, TWO)
import cross_donor as CD  # noqa
import lib_lift as LL  # noqa
import lib_replace as LR  # noqa
import lib_replace_sim as LS  # noqa
import lib_replace_d as LD  # noqa
import library as L  # noqa
import two_edit as TE  # noqa
TA = L.TA
SEED = 20261130
lg = math.log2


def boot(v, n=10000):
    rng = random.Random(SEED); meds, means = [], []
    for _ in range(n):
        s = sorted(rng.choice(v) for _ in v); meds.append(s[len(s) // 2]); means.append(sum(s) / len(s))
    meds.sort(); means.sort()
    return {"median_ci90": [meds[int(.05 * n)], meds[int(.95 * n)]], "mean_ci90": [means[int(.05 * n)], means[int(.95 * n)]]}


def med(v):
    s = sorted(v); return s[len(s) // 2] if s else None


def first_pos(order, passed):
    pos = {i: r for r, i in enumerate(order)}
    return min(pos[i] for i in passed) + 1


def b_task(pool, tid):
    eng = L.engines(pool); d = os.path.join(pool, tid); t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, cnt = LL.atoms_by_freq(eng, chain)
    rank = {a: i for i, a in enumerate(order)}
    st = LR.sites(t.src)
    _, _, tb = CD.module_parts(t.src)
    site_tok = {}
    for ri, b in enumerate(tb):
        test = b.body[0].test
        vals = test.values if isinstance(test, ast.BoolOp) else [test]
        for ai, v in enumerate(vals):
            site_tok[(ri, ai)] = (LS.tokens(ast.unparse(v)), ast.unparse(v))
    freq_pairs = [(s, a) for a in order for s in st]  # lib_replace order: atom outer, site inner
    valid, passed = [], []
    for s, a in freq_pairs:
        src = LR.replaced(t.src, s[0], s[1], a, helpers[a])
        if src is None:
            continue
        valid.append((s, a))
        try:
            fn = TA._classify(src)
            if all(fn(m) == lab for m, lab in t.probes):
                passed.append(len(valid) - 1)
        except Exception:
            pass
    N = len(valid)
    jac = [LS.jaccard(site_tok[s][0], LS.tokens(a)) for s, a in valid]
    dif = [difflib.SequenceMatcher(None, site_tok[s][1], a).ratio() for s, a in valid]
    freq_order = list(range(N))
    sim_order = sorted(range(N), key=lambda i: (-jac[i], rank[valid[i][1]], valid[i][0]))
    sim2_order = sorted(range(N), key=lambda i: (-dif[i], rank[valid[i][1]], valid[i][0]))
    rng = random.Random("%d:%s" % (SEED, tid))
    # sim-ordering uses the SIM order over ALL pairs, including ones replaced() rejects; the frozen script skips those without counting,
    # which is what restricting to valid pairs does here.
    lr = sum(lg(min(rng.sample(range(1, N + 1), len(passed)))) for _ in range(5000)) / 5000 if passed else None
    ls = 0.0
    for _ in range(200):
        sj = jac[:]; rng.shuffle(sj)
        o = sorted(range(N), key=lambda i: (-sj[i], rank[valid[i][1]], valid[i][0])); ls += lg(first_pos(o, passed))
    ls /= 200
    return {"N": N, "k": len(passed), "freq": first_pos(freq_order, passed), "sim": first_pos(sim_order, passed),
            "sim2": first_pos(sim2_order, passed), "random_mean_log2": lr, "simshuf_mean_log2": ls}


def b_pool(files, ref_sim, ref_freq, out):
    rows = {}
    for f in files:
        rows.update(json.load(open(f)))
    mism = [t for t, r in rows.items() if r["sim"] != ref_sim[t]["checks"] or r["freq"] != ref_freq[t]["checks"]]
    g = {"sf": [], "sr": [], "sh": [], "s2": [], "rf": []}
    for r in rows.values():
        g["sf"].append(lg(r["freq"]) - lg(r["sim"])); g["sr"].append(r["random_mean_log2"] - lg(r["sim"]))
        g["sh"].append(r["simshuf_mean_log2"] - lg(r["sim"])); g["s2"].append(lg(r["sim2"]) - lg(r["sim"]))
        g["rf"].append(r["random_mean_log2"] - lg(r["freq"]))
    s = {"n": len(rows), "ref_mismatch": len(mism), "k_dist": {"k1": sum(r["k"] == 1 for r in rows.values()), "k_gt1": sum(r["k"] > 1 for r in rows.values())}}
    for k, v in g.items():
        s[k] = {"median": med(v), "mean": sum(v) / len(v), **boot(v)}
    s["supported"] = bool(s["sr"]["median"] >= 1 and s["sr"]["median_ci90"][0] > 0.5 and s["sh"]["median"] >= 1)
    s["not_supported"] = bool(s["sr"]["median"] < 0 or s["sh"]["median"] < 0.5)
    json.dump({"summary": s, "tasks": rows}, open(out, "w"), indent=1, sort_keys=True); print(json.dumps(s, sort_keys=True))


def c_split(fd):
    """(re-run ids, excluded ids). Excluded = stuck at its first label with no fix and not capped: the whole candidate set was exhausted, so no order can fix it.
    Capped tasks and tasks stuck after one or more fixes are re-run (the order decides whether a fix is found, or the later label depends on an earlier fix)."""
    ex = sorted(t for t, r in fd.items() if r.get("stuck") and not r.get("fixes") and not r.get("capped"))
    run = sorted(t for t in fd if t not in set(ex))
    assert len(run) + len(ex) == len(fd)
    return run, ex


def c_task(pool, tid, eng, mode, rng):
    d = os.path.join(pool, tid); t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, cnt = LL.atoms_by_freq(eng, chain)
    src = t.src; E = LD.errors(src, t.probes)
    labs = sorted(set(E.values()), key=lambda x: (-sum(v == x for v in E.values()), x))
    checks, fixes = 0, []
    for lab in labs:
        rl = LD.rule_labels(src)
        st = [(ri, ai) for ri, ai in LR.sites(src) if rl[ri] == lab]
        rest = {i for i, v in E.items() if v != lab}
        if mode == "freq":
            pairs = [(s, a) for a in order for s in st]
        elif mode == "rand":
            pairs = [(s, a) for a in order for s in st]; rng.shuffle(pairs)
        else:
            o = order[:]; rng.shuffle(o); pairs = [(s, a) for a in o for s in st]
        done = False
        for (ri, ai), at in pairs:
            new = LR.replaced(src, ri, ai, at, helpers[at])
            if new is None:
                continue
            checks += 1
            if checks > LR.CAP * len(labs):
                return {"train": False, "all": False, "checks": checks, "capped": True}
            try:
                e2 = LD.errors(new, t.probes)
            except Exception:
                continue
            if set(e2) <= rest:
                src, E, done = new, e2, True; fixes.append("%s: r%d.a%d := %s" % (lab, ri, ai, at)); break
        if not done:
            return {"train": False, "all": False, "checks": checks, "capped": False, "fixes": fixes, "stuck": lab}
    ok = not LD.errors(src, t.probes)
    return {"train": ok, "all": ok and TE.holdout_ok(d, src), "checks": checks, "capped": False, "fixes": fixes}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--pool"); ap.add_argument("--tid"); ap.add_argument("--out")
    ap.add_argument("--seeds"); ap.add_argument("--mode"); ap.add_argument("--ref-dir", default=os.path.join(TWO, "results")); ap.add_argument("--in", dest="inp", nargs="*")
    ap.add_argument("--ref-sim", nargs="*"); ap.add_argument("--ref-freq", nargs="*"); ap.add_argument("--ref-d", nargs="*")
    a = ap.parse_args()
    def ref(n, over=None):
        if over:  # explicit per-pool result files (sealed use), merged by task id; ids must be unique
            out = {}
            for f in over:
                d = json.load(open(f))["tasks"]
                assert not set(d) & set(out), "duplicate task id across pools"
                out.update(d)
            return out
        return json.load(open(os.path.join(a.ref_dir, n)))["tasks"]
    if a.cmd == "b-list":  # task ids that pass training under both the frequency and the similarity order
        fs, ff = ref("lib_replace_sim.json", a.ref_sim), ref("lib_replace.json", a.ref_freq)
        print(" ".join(t for t in sorted(fs) if fs[t]["train"] and ff[t]["train"]))
    elif a.cmd == "c-list":  # task ids re-run per draw (all others are open under every order)
        fd = ref("lib_replace_d.json", a.ref_d)
        run, ex = c_split(fd)
        print(" ".join(run)); print("excluded", len(ex), "of", len(fd), file=sys.stderr)
    elif a.cmd == "b-task":
        json.dump({a.tid: b_task(a.pool, a.tid)}, open(a.out, "w"))
    elif a.cmd == "b-pool":
        b_pool(a.inp, ref("lib_replace_sim.json", a.ref_sim), ref("lib_replace.json", a.ref_freq), a.out)
    elif a.cmd == "c-run":
        eng = L.engines(a.pool); fd = ref("lib_replace_d.json", a.ref_d)
        run, _ex = c_split(fd)
        lo, hi = map(int, a.seeds.split(":")); res = {}
        for sd in range(lo, hi):
            for tid in run:
                res["%s|%d" % (tid, sd)] = c_task(a.pool, tid, eng, a.mode, random.Random("%d:%s:%d:%s" % (SEED, tid, sd, a.mode)))
            print(a.mode, sd, flush=True)
        json.dump(res, open(a.out, "w"), indent=1, sort_keys=True)
    elif a.cmd == "c-freq":
        eng = L.engines(a.pool); fd = ref("lib_replace_d.json", a.ref_d); res = {}
        for tid in c_split(fd)[0]:
            res[tid] = c_task(a.pool, tid, eng, "freq", None)
            f = fd[tid]
            assert (res[tid]["checks"], res[tid].get("fixes"), res[tid]["all"], res[tid]["capped"]) == (f["checks"], f.get("fixes"), f["all"], f["capped"]), tid
        json.dump(res, open(a.out, "w"), indent=1, sort_keys=True); print("freq reproduced on", len(res), "tasks")
    elif a.cmd == "c-pool":
        fd = ref("lib_replace_d.json", a.ref_d); n18 = len(fd)
        freq = {t: r for t, r in fd.items()}
        out = {}
        run_ids, ex_ids = c_split(fd)
        for mode in ("rand", "cs"):
            rows = {}
            for f in a.inp:
                d = json.load(open(f))
                for k, v in d.items():
                    t, sd = k.split("|")
                    if f"_{mode}_" in os.path.basename(f):
                        rows.setdefault(int(sd), {})[t] = v
            per = []
            for sd, r in sorted(rows.items()):
                assert sorted(r) == run_ids, ("draw %s of %s does not cover exactly the c-list ids" % (sd, mode))
                tr = [x for x in r.values() if x["train"]]
                per.append({"seed": sd, "covers": sum(x["all"] for x in tr), "train": len(tr), "holdout": (sum(x["all"] for x in tr) / len(tr)) if tr else None})
            cov = [p["covers"] for p in per]
            pairs = {}
            for sd, r in rows.items():
                for t, x in r.items():
                    if x["train"] and freq[t]["train"]:
                        pairs.setdefault(t, []).append(lg(x["checks"]) - lg(freq[t]["checks"]))
            tm = [sum(v) / len(v) for v in pairs.values()]
            out[mode] = {"seeds": len(per), "tasks_of": n18, "excluded_open": len(ex_ids), "rerun": len(run_ids), "covers_mean": sum(cov) / len(cov), "covers_min": min(cov), "covers_max": max(cov),
                         "seeds_ge5": sum(c >= 5 for c in cov), "train_mean": sum(p["train"] for p in per) / len(per),
                         "holdout_mean": sum(p["holdout"] for p in per if p["holdout"] is not None) / max(1, sum(p["holdout"] is not None for p in per)),
                         "checks_log2_ratio_median": med(tm), "n_task_pairs": len(tm), **(boot(tm) if tm else {})}
        out["freq"] = fd and {"covers": sum(r["all"] for r in fd.values()), "train": sum(r["train"] for r in fd.values())}
        out["rule"] = {"attributable_to_decomposition": bool(out["rand"]["covers_mean"] >= 4), "frequency_needed": bool(out["rand"]["covers_mean"] <= 3)}
        json.dump(out, open(a.out, "w"), indent=1, sort_keys=True); print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
