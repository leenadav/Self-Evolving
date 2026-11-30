#!/usr/bin/env python3
"""No-LLM controls for the pre-freeze gate's SELF - SHUFFLED gap (independently agent-authored, not human-authored). See PLAN_GATE_CONTROLS.md.
  python3 -B gate_controls.py --self-test
  python3 -B gate_controls.py --seeds 41,42,43 --out results/gate_controls_41_43.json
"""
import argparse, json, math, os, random, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ecum_guard_audit")); sys.path.insert(0, os.path.join(HERE, "..", "ecum_placebo_decomp"))
import audit as A, rep_audit as RA, decomp as D, decomp_rep as DR

BOOT, BSEED, NR = 10000, 20261130, 20


def feats(c):
    return (c["template"].split(".", 1)[1], c["vrule"], str(c["off"]))


def floor_order(train_feats, cand_feats):
    """Frequency-only store order: score = prod over feature slots of (count of that value in the training fixes + 1); ties in COLD order."""
    cnt = [dict() for _ in range(len(cand_feats[0]) if cand_feats else 0)]
    for f in train_feats:
        for i, v in enumerate(f):
            cnt[i][v] = cnt[i].get(v, 0) + 1
    sc = []
    for f in cand_feats:
        s = 1.0
        for i, v in enumerate(f):
            s *= cnt[i].get(v, 0) + 1
        sc.append(s)
    return sorted(range(len(cand_feats)), key=lambda i: (-sc[i], i))


def _il():
    RA.load(); import interleave as IL
    return IL


def gain_from_order(IL, cc, fpos, store_order):
    if not store_order:
        return 0.0
    arm = IL.interleave(list(range(len(cc))), store_order)
    return math.log2((fpos + 1) / (arm.index(fpos) + 1))


def boot(xs, rng):
    n = len(xs); m = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(BOOT))
    return [round(m[int(0.05 * BOOT)], 4), round(m[int(0.95 * BOOT) - 1], 4)]


def run(R, AL, rep, seeds, conds=("E1", "E2", "E3", "E4"), stages=(1, 2, 3, 4), idxs=tuple(range(10))):
    K = A.load_kp(); IL = _il()
    tmp = tempfile.mkdtemp(); rows = []
    def g(cc, fpos, sb):
        return math.log2((fpos + 1) / (R.arm_order(rep, cc, sb).index(fpos) + 1))
    try:
        for seed in seeds:
            for cond in conds:
                ch = D.chain_tasks(K, seed, cond, list(stages), list(idxs))
                for j in stages[1:]:
                    train = [t["cands"][t["fix"]] for s in stages if s < j for t in ch[s]]
                    if not train or not ch[j]: continue
                    sb = RA.build_store(R, AL, rep, train, tmp)
                    shs = [rep.shuffle(sb, s) for s in D.SHUF_SEEDS]
                    tf = [feats(c) for c in train]
                    for t in ch[j]:
                        cc = [t["cands"][i] for i in t["cold"]]; fpos = list(t["cold"]).index(t["fix"])
                        fo = floor_order(tf, [feats(c) for c in cc])
                        rr = []
                        for s in range(NR):
                            p = list(range(len(cc))); random.Random("%s|%s|%s|%d|%d" % (seed, cond, t["ident"], j, s)).shuffle(p)
                            rr.append(gain_from_order(IL, cc, fpos, p))
                        fs = []
                        for s in range(NR):
                            r2 = random.Random("fs|%s|%s|%s|%d|%d" % (seed, cond, t["ident"], j, s)); cols = [[f[i] for f in tf] for i in range(3)]
                            for col in cols: r2.shuffle(col)
                            fs.append(gain_from_order(IL, cc, fpos, floor_order(list(zip(*cols)), [feats(c) for c in cc])))
                        rows.append({"SELF": g(cc, fpos, sb), "SHUFFLED": D.mean([g(cc, fpos, b) for b in shs]),
                                     "FREQ_FLAT": gain_from_order(IL, cc, fpos, fo), "RAND_ORDER": D.mean(rr), "FREQ_SHUFFLED": D.mean(fs),
                                     "seed": seed, "cond": cond, "cycle": j, "task": t["ident"]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return rows


def summarise(rows):
    rng = random.Random(BSEED); out = {"n_tasks": len(rows)}
    for a in ("SELF", "SHUFFLED", "FREQ_FLAT", "RAND_ORDER", "FREQ_SHUFFLED"):
        xs = [r[a] for r in rows]; out[a] = {"mean_bits": round(D.mean(xs), 4), "ci90": boot(xs, rng)}
    for nm, a, b in (("SELF-SHUFFLED", "SELF", "SHUFFLED"), ("SELF-FREQ_FLAT", "SELF", "FREQ_FLAT"), ("SHUFFLED-RAND_ORDER", "SHUFFLED", "RAND_ORDER"),
                     ("FREQ_FLAT-RAND_ORDER", "FREQ_FLAT", "RAND_ORDER"), ("FREQ_FLAT-SHUFFLED", "FREQ_FLAT", "SHUFFLED"), ("FREQ_FLAT-FREQ_SHUFFLED", "FREQ_FLAT", "FREQ_SHUFFLED")):
        xs = [r[a] - r[b] for r in rows]; out[nm] = {"mean_bits": round(D.mean(xs), 4), "ci90": boot(xs, rng)}
    d = out["SELF-SHUFFLED"]["mean_bits"]
    out["freq_share_of_gap"] = round(out["FREQ_FLAT-SHUFFLED"]["mean_bits"] / d, 3) if d else None
    return out


def self_test():
    assert floor_order([], [("a", "b", "0")] * 3) == [0, 1, 2]
    tr = [("set-hi", "v-next", "0")] * 3 + [("drop", "v-mode", "0")]
    cf = [("drop", "v-mode", "0"), ("set-hi", "v-next", "0"), ("add", "v-x", "0")]
    assert floor_order(tr, cf) == [1, 0, 2]
    IL = _il()
    assert gain_from_order(IL, [0] * 4, 3, [3, 2, 1, 0]) > 0 and gain_from_order(IL, [0] * 4, 0, []) == 0.0
    R, AL, _ = RA.load(); name = sorted(R.REGISTRY)[0]
    r = run(R, AL, R.get(name), [41], conds=("E1",), idxs=(0, 1), stages=(1, 2))
    assert r and all(abs(x["FREQ_FLAT"] - x["FREQ_SHUFFLED"]) < 1e-12 for x in r)
    print("self-test ok", len(r)); return 0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--self-test", action="store_true"); ap.add_argument("--seeds", default="41,42,43"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.self_test: return self_test()
    R, AL, files = RA.load(); res = {"seeds": a.seeds, "interleave_pin": RA.PIN, "per_rep": {}}; allrows = []
    for name in sorted(R.REGISTRY):
        rows = run(R, AL, R.get(name), [int(x) for x in a.seeds.split(",")]); res["per_rep"][name] = summarise(rows); allrows.append(rows)
        print(name, json.dumps({k: res["per_rep"][name][k] for k in ("SELF", "SHUFFLED", "FREQ_FLAT", "RAND_ORDER", "SELF-SHUFFLED", "SELF-FREQ_FLAT", "FREQ_FLAT-SHUFFLED", "freq_share_of_gap")}))
    res["gate_controls_sha256"] = __import__("hashlib").sha256(open(__file__, "rb").read()).hexdigest()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); json.dump(res, open(a.out, "w"), sort_keys=True, indent=1)
    return 0

if __name__ == "__main__":
    sys.exit(main())
