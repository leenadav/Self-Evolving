#!/usr/bin/env python3
"""E-CUM placebo decomposition (independently agent-authored, not human-authored). Public M3 dev tasks only; no sealed data, no LLM.

Question (PI, 2026-11-30): SHUFFLED (production k_builder.shuffle) gains about +0.24 bits over COLD. How much of SELF's gain is
carried by the store's MARGINALS (which SHUFFLED keeps) and how much by its JOINT structure (which SHUFFLED destroys)?

Chain design (a proxy for the real chain; the real SELF stores its own dev-verified accepts, here the true fix of each task):
  chain = (seed, cond); cycle = stage 1..4, 10 tasks per stage. The store for cycle j is built from the true fixes of stages < j of the
  SAME chain (SELF), tested on the tasks of stage j (j = 2, 3, 4). All stores go through production accept_log.append -> k_builder.build,
  and the order through production interleave.arm_order (frozen hash; the same pin as ecum_guard_audit).
Arms per test task: SELF; SHUFFLED = production k_builder.shuffle(SELF store, s) for 20 seeds s (mean over seeds is the task's value, and
the spread over seeds is reported); IRRELEVANT = the same builder on the unrelated E5 chain (same seed, stages < j), truncated to SELF's
size; INDEP = the marginals-only store (the shuffle's expectation: template count = n_key * n_kind / N, vrule|key count = n_key * n_vrule / N,
off count unchanged), built directly as counts (a diagnostic, not a K-builder output); EMPTY (= COLD).
Gain = log2(COLD rank / arm cost) in bits, positive = cheaper than COLD. Split: marginal part = gain(INDEP); joint part = gain(SELF) - gain(INDEP).
Factor ablations keep one of the three score factors (template, vrule|key, off) and flatten the others.

  python3 -B decomp.py --self-test
  python3 -B decomp.py --out results/decomp.json
"""
import argparse, hashlib, json, math, os, random, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(HERE, "..", "ecum_guard_audit")
sys.path.insert(0, AUD)
import audit as A   # load_prod (the frozen interleave pin), prod_store, kp_tasks, load_kp

BOOT, BSEED = 10000, 20261129
SHUF_SEEDS = list(range(20))

def indep_counts(store):
    """Marginals-only counts from a built store (the shuffle's expectation)."""
    es = store["entries"]; n = len(es)
    nk, nd, nv, no = {}, {}, {}, {}
    for e in es:
        nk[e["key"]] = nk.get(e["key"], 0) + 1; nd[e["kind"]] = nd.get(e["kind"], 0) + 1
        nv[e["vrule"]] = nv.get(e["vrule"], 0) + 1; no[e["off"]] = no.get(e["off"], 0) + 1
    c = {"template": {}, "vrule_given_shape": {}, "off": dict(no)}
    for k, a in nk.items():
        for d, b in nd.items():
            c["template"]["s%s.%s" % (k, d)] = a * b / n
        c["vrule_given_shape"][k] = {v: a * x / n for v, x in nv.items()}
    return c

def keep(counts, which):
    # The production scorer treats an empty template-count table as an EMPTY store (n_all == 0 -> every score 1.0), so a flattened
    # template factor must keep a total: an unseen dummy template holding the same total gives a constant factor across candidates.
    out = {"template": {"s0.__flat__": sum(counts["template"].values())}, "vrule_given_shape": {}, "off": {}}
    if which in out: out[which] = counts[which]
    return out

def ordered(IL, cc, counts_or_bytes):
    if isinstance(counts_or_bytes, dict):
        return IL.arm_order(cc, json.dumps({"counts": counts_or_bytes}).encode())
    return IL.arm_order(cc, counts_or_bytes)

def gain(IL, task, stores):
    cc = [task["cands"][j] for j in task["cold"]]; fpos = list(task["cold"]).index(task["fix"]); r = fpos + 1
    return math.log2(r / (ordered(IL, cc, stores).index(fpos) + 1))

def mean(x): return sum(x) / len(x)

def boot(xs, rng):
    n = len(xs); m = sorted(mean([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(BOOT))
    return [round(m[int(.025 * BOOT)], 4), round(m[int(.975 * BOOT)], 4)]

def chain_tasks(K, seed, cond, stages, idxs):
    ts = A.kp_tasks(K, seed, [cond], stages, idxs, accept_cap=0)
    return {st: [t for t in ts if t["ident"][1] == st] for st in stages}

def run(seeds, conds, stages=(1, 2, 3, 4), idxs=tuple(range(10)), irr_cond="E5"):
    K = A.load_kp(); IL, AL, KB, sha = A.load_prod(); tmp = tempfile.mkdtemp(); rows = []
    try:
        for seed in seeds:
            irr = chain_tasks(K, seed, irr_cond, list(stages), list(idxs))
            for cond in conds:
                ch = chain_tasks(K, seed, cond, list(stages), list(idxs))
                for j in stages[1:]:
                    train = [t["cands"][t["fix"]] for s in stages if s < j for t in ch[s]]
                    if not train or not ch[j]: continue
                    self_b = A.prod_store(AL, KB, train, tmp); S = json.loads(self_b)
                    irr_fx = [t["cands"][t["fix"]] for s in stages if s < j for t in irr[s]][:len(train)]
                    irr_b = A.prod_store(AL, KB, irr_fx, tmp) if irr_fx else None
                    ic = indep_counts(S); sc = S["counts"]
                    shufs = [KB.shuffle(self_b, s) for s in SHUF_SEEDS]
                    for t in ch[j]:
                        g = {"SELF": gain(IL, t, self_b), "INDEP": gain(IL, t, ic), "IRRELEVANT": gain(IL, t, irr_b) if irr_b else 0.0,
                             "EMPTY": gain(IL, t, None)}
                        sg = [gain(IL, t, b) for b in shufs]
                        g["SHUFFLED"] = mean(sg); g["SHUFFLED_sd_over_seeds"] = (sum((x - mean(sg)) ** 2 for x in sg) / len(sg)) ** .5
                        for f, nm in (("template", "T"), ("vrule_given_shape", "V"), ("off", "O")):
                            g["SELF_only_" + nm] = gain(IL, t, keep(sc, f)); g["INDEP_only_" + nm] = gain(IL, t, keep(ic, f))
                        g.update(seed=seed, cond=cond, cycle=j, task=t["ident"], n_train=len(train), n_cands=len(t["cands"]))
                        rows.append(g)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return rows, sha

ARMS = ("SELF", "SHUFFLED", "IRRELEVANT", "INDEP", "EMPTY", "SELF_only_T", "INDEP_only_T", "SELF_only_V", "INDEP_only_V", "SELF_only_O", "INDEP_only_O")

def summarise(rows):
    rng = random.Random(BSEED); out = {}
    def block(rs):
        b = {a: {"mean_bits": round(mean([r[a] for r in rs]), 4), "ci95": boot([r[a] for r in rs], rng)} for a in ARMS}
        for nm, f in (("joint = SELF - INDEP", lambda r: r["SELF"] - r["INDEP"]), ("SELF - SHUFFLED", lambda r: r["SELF"] - r["SHUFFLED"]),
                      ("SHUFFLED - INDEP", lambda r: r["SHUFFLED"] - r["INDEP"]), ("SHUFFLED - IRRELEVANT", lambda r: r["SHUFFLED"] - r["IRRELEVANT"]),
                      ("SELF - IRRELEVANT", lambda r: r["SELF"] - r["IRRELEVANT"])):
            xs = [f(r) for r in rs]; b[nm] = {"mean_bits": round(mean(xs), 4), "ci95": boot(xs, rng)}
        b["share_of_SELF_gain_in_marginals"] = round(b["INDEP"]["mean_bits"] / b["SELF"]["mean_bits"], 3) if b["SELF"]["mean_bits"] else None
        b["share_of_SELF_gain_kept_by_SHUFFLED"] = round(b["SHUFFLED"]["mean_bits"] / b["SELF"]["mean_bits"], 3) if b["SELF"]["mean_bits"] else None
        b["mean_sd_of_SHUFFLED_over_20_shuffle_seeds"] = round(mean([r["SHUFFLED_sd_over_seeds"] for r in rs]), 4)
        b["n_tasks"] = len(rs); return b
    out["all"] = block(rows)
    for cond in sorted({r["cond"] for r in rows}): out["cond=" + cond] = block([r for r in rows if r["cond"] == cond])
    for seed in sorted({r["seed"] for r in rows}): out["seed=%d" % seed] = block([r for r in rows if r["seed"] == seed])
    return out

def self_test():
    # INDEP of a store with fully independent columns equals the store's own counts up to rounding; a perfectly correlated one does not
    es = [{"key": str(i % 2), "kind": "k%d" % (i % 3), "vrule": "v%d" % (i % 5), "off": str(i % 7)} for i in range(210)]
    ic = indep_counts({"entries": es}); assert abs(sum(ic["template"].values()) - 210) < 1e-6 and abs(sum(ic["off"].values()) - 210) < 1e-6
    assert all(abs(sum(v.values()) - sum(1 for e in es if e["key"] == k)) < 1e-6 for k, v in ic["vrule_given_shape"].items())
    assert keep({"template": {"s1.a": 2}, "vrule_given_shape": {}, "off": {"0": 2}}, "off") == {"template": {"s0.__flat__": 2}, "vrule_given_shape": {}, "off": {"0": 2}}
    rows, sha = run([5], ["E1"], stages=(1, 2), idxs=tuple(range(3)))
    assert rows and abs(mean([r["EMPTY"] for r in rows])) < 1e-12, "EMPTY must equal COLD"
    # production shuffle keeps the marginals of kind, vrule and off
    K = A.load_kp(); IL, AL, KB, _ = A.load_prod(); tmp = tempfile.mkdtemp()
    try:
        ts = A.kp_tasks(K, 5, ["E1"], [1], list(range(6)), accept_cap=0); b = A.prod_store(AL, KB, [t["cands"][t["fix"]] for t in ts], tmp)
        a1, a2 = json.loads(b), json.loads(KB.shuffle(b, 3))
        for f in ("kind", "vrule", "off"):
            assert sorted(e[f] for e in a1["entries"]) == sorted(e[f] for e in a2["entries"]), f
        assert sorted(e["key"] for e in a1["entries"]) == sorted(e["key"] for e in a2["entries"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("self-test ok (frozen interleave %s)" % sha[:8]); return 0

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--self-test", action="store_true"); ap.add_argument("--out")
    ap.add_argument("--seeds", default="5,11,17"); ap.add_argument("--conds", default="E1,E2,E3,E4")
    a = ap.parse_args()
    if a.self_test: return self_test()
    rows, sha = run([int(x) for x in a.seeds.split(",")], a.conds.split(","))
    s = summarise(rows); s["interleave_py_sha256"] = sha
    json.dump({"summary": s, "rows": rows}, open(a.out, "w"), sort_keys=True)
    print(json.dumps(s["all"], sort_keys=True, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main())
