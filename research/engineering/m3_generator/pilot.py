"""Pilot (spec section 9): measure sigma_d, E log2 G0, r_I, the N distribution and the generation time per task, on development tasks only.

Arms: 0 is the blind proposer with an empty bundle. I is the idealised K: the same proposer with one `proposer-prior/1` file whose feature weights are the
tag marginals of the *source* tables P_k (kind and value rule, per key), which is the most a tag-based K can hold if it learned the source perfectly. It stands in
for K until the harness runs the real K arm, so r_I is an upper bound of what K can reach and sigma_d is a first estimate to be replaced by the K run.
Cost of a task for an arm = number of `check` calls until the first candidate that passes the local gates and is accepted by the sealed gate.
Development seeds and development tables only. Usage: python3 pilot.py [--n 60] [--out pilot.json] [--conditions E1,E2,E3,E4,E5]"""
import argparse, collections, json, math, os, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "blind_proposer"))
import generate as G, m3_task as T
from m3_common import admissible, SOURCE_KEYS, PI
import proposer as P

CONDITIONS = ("E1", "E2", "E3", "E4", "E5")


def ideal_k_bundle(directory):
    """feature_weights from the source tables (the training distribution of K), relative to the uniform marginal."""
    fw = {}
    SRC = G.condition_tables("E1")[0]   # source tables, non-plantable pairs dropped and renormalised (what the source tasks were drawn from)
    for key in SOURCE_KEYS:
        tab = SRC[key]
        kinds = sorted({k for k, _ in admissible(key)}); rules = sorted({r for _, r in admissible(key)})
        for k in kinds:
            fw["tag:ks:%s@%d" % (k, key)] = max(1e-3, sum(p for (kk, _), p in tab.items() if kk == k) * len(kinds))
        for r in rules:
            fw["tag:vs:%s@%d" % (r, key)] = max(1e-3, sum(p for (_, rr), p in tab.items() if rr == r) * len(rules))
    # where the gap is: a site of shape k is the gap with probability pi_k, against the share of candidates that sit at shape-k sites in an engine's space
    share = collections.Counter(); tot = 0
    for j in range(24):
        try:
            sp = G.draw("E1", 0, 9000 + j, 5, "S").space()
        except T.Infeasible:
            continue
        for tpl in sp["templates"]:
            k = int(tpl["id"].split(".")[0][1:])
            n = 1
            for sl in tpl["slots"].values():
                n *= len(sl)
            share[k] += n; tot += n
    for key, pi in zip(SOURCE_KEYS, PI):
        if share[key]:
            fw["tag:shape:%d" % key] = max(1e-3, pi / (share[key] / float(tot)))
    os.makedirs(directory, exist_ok=True)
    json.dump({"schema": "proposer-prior/1", "feature_weights": fw}, open(os.path.join(directory, "prior.json"), "w"))
    return directory


def cost(task, space, bundle, seed):
    """Checks until the first candidate that passes `check` and is accepted by `submit`."""
    order, _ = P.plan(space, bundle, seed)
    state = {}
    for n, (tid, text) in enumerate(order, 1):
        if task.check(text) and task.submit(text, state):
            return n
    return len(order) + 1


def run(n, conditions, out):
    tmp = tempfile.mkdtemp()
    empty = os.path.join(tmp, "empty"); os.makedirs(empty)
    kb = ideal_k_bundle(os.path.join(tmp, "k"))
    res = {}
    for cond in conditions:
        rows, fails, i = [], 0, 0
        while len(rows) < n and i < 4 * n:
            t0 = time.time()
            try:
                t = G.draw(cond, 1, i, 31, "D")
            except T.Infeasible:
                fails += 1; i += 1
                continue
            gen = time.time() - t0
            sp = t.space(); N = G._count_space(sp)
            c0 = cost(t, sp, empty, i); cI = cost(t, sp, kb, i)
            rows.append({"index": i, "key": t.key, "recipe": list(t.recipe), "N": N, "gen_s": round(gen, 3), "c0": c0, "cI": cI})
            i += 1
        d = [math.log(r["c0"] / float(r["cI"])) for r in rows]
        mean_d = sum(d) / len(d); sd = (sum((x - mean_d) ** 2 for x in d) / (len(d) - 1)) ** 0.5 if len(d) > 1 else float("nan")
        l0 = sum(math.log2(r["c0"]) for r in rows) / len(rows); lI = sum(math.log2(r["cI"]) for r in rows) / len(rows)
        Ns = sorted(r["N"] for r in rows)
        res[cond] = {"tasks": len(rows), "failed_builds": fails, "E_log2_G0": round(l0, 3), "E_log2_GI": round(lI, 3), "r_I": round(lI / l0, 3) if l0 > 0 else None,
                     "paired_mean_ln_ratio_0_over_I": round(mean_d, 3), "sigma_d": round(sd, 3), "N_min": Ns[0], "N_median": Ns[len(Ns) // 2], "N_max": Ns[-1],
                     "gen_seconds_mean": round(sum(r["gen_s"] for r in rows) / len(rows), 3), "rows": rows}
        print(cond, {k: v for k, v in res[cond].items() if k != "rows"}, flush=True)
    doc = {"schema": "m3-pilot/1", "tasks_per_condition": n, "arm_I": "idealised K from source-table tag marginals (stand-in for K)", "conditions": res}
    json.dump(doc, open(out, "w"), indent=1)
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--out", default="pilot.json")
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    a = ap.parse_args()
    run(a.n, a.conditions.split(","), a.out)


if __name__ == "__main__":
    main()
