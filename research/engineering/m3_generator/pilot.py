"""Pilot (spec section 9): measure sigma_d, E log2 G0, r_I, the N distribution and the generation time per task, on development tasks only.

Cost (Theorist ruling): the PRIMARY cost of a task for an arm is the position, in the proposer's order over the whole space, of the first candidate that passes the
local gates S1 to S6 (the number of `check` calls). The SECONDARY cost is the number of `submit` calls among check-passing candidates until the first accepted one.
Arms: 0 is the blind proposer with an empty bundle. I is the idealised K: the same proposer with one `proposer-prior/1` file per task, built the way the K-builder would:
the generic analyser maps the task (T and the symptom inputs) to a key; the prior puts weight on candidates whose site shape equals that key and the interaction tags
ks:kind@key and vs:rule@key from the source table of that key. It stands in for K until the harness runs the real K arm, so r_I is an upper bound of what K can reach
and sigma_d a first estimate. Development seeds and development tables only.
Usage: python3 pilot.py [--n 60] [--out pilot.json] [--conditions E1,E2,E3,E4,E5] [--size-max 12] [--no-key]   (--no-key: the earlier tag-marginal prior without the analyser)"""
import argparse, collections, json, math, os, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "blind_proposer"))
import generate as G, m3_task as T, m3_analyser as AN
from m3_common import admissible, SOURCE_KEYS, NEW_KEYS, PI
import proposer as P

CONDITIONS = ("E1", "E2", "E3", "E4", "E5")
OFF_SHAPE = 1e-3


def prior_for_key(directory, key):
    """The K-builder's map from an analysed key to a prior file (the source table of that key, and the shape)."""
    tab = G.condition_tables("E1")[0].get(key) if key in SOURCE_KEYS else None
    fw = {"tag:shape:%d" % k: (1.0 if k == key else OFF_SHAPE) for k in list(SOURCE_KEYS) + list(NEW_KEYS)}
    if tab:
        kinds = sorted({k for k, _ in admissible(key)}); rules = sorted({r for _, r in admissible(key)})
        for k in kinds:
            fw["tag:ks:%s@%d" % (k, key)] = max(1e-3, sum(p for (kk, _), p in tab.items() if kk == k) * len(kinds))
        for r in rules:
            fw["tag:vs:%s@%d" % (r, key)] = max(1e-3, sum(p for (_, rr), p in tab.items() if rr == r) * len(rules))
    os.makedirs(directory, exist_ok=True)
    json.dump({"schema": "proposer-prior/1", "feature_weights": fw}, open(os.path.join(directory, "prior.json"), "w"))
    return directory


def prior_no_key(directory):
    """The earlier stand-in: source-table tag marginals for every key and the gap-key prior, no analyser."""
    fw = {}
    SRC = G.condition_tables("E1")[0]
    for key in SOURCE_KEYS:
        tab = SRC[key]
        kinds = sorted({k for k, _ in admissible(key)}); rules = sorted({r for _, r in admissible(key)})
        for k in kinds:
            fw["tag:ks:%s@%d" % (k, key)] = max(1e-3, sum(p for (kk, _), p in tab.items() if kk == k) * len(kinds))
        for r in rules:
            fw["tag:vs:%s@%d" % (r, key)] = max(1e-3, sum(p for (_, rr), p in tab.items() if rr == r) * len(rules))
    for key, pi in zip(SOURCE_KEYS, PI):
        fw["tag:shape:%d" % key] = pi
    os.makedirs(directory, exist_ok=True)
    json.dump({"schema": "proposer-prior/1", "feature_weights": fw}, open(os.path.join(directory, "prior.json"), "w"))
    return directory


def costs(task, space, bundle, seed):
    """(primary, secondary): position of the first check-passing candidate; submits among check-passing candidates until the first accepted."""
    order, _ = P.plan(space, bundle, seed)
    state = {}
    first = None; sub = 0
    for n, (tid, text) in enumerate(order, 1):
        if task.check(text):
            first = first or n
            sub += 1
            if task.submit(text, state):
                return first, sub
    return len(order) + 1, sub


def run(n, conditions, out, size_max=None, use_key=True):
    tmp = tempfile.mkdtemp()
    empty = os.path.join(tmp, "empty"); os.makedirs(empty)
    nokey = prior_no_key(os.path.join(tmp, "nokey")) if not use_key else None
    res = {}
    for cond in conditions:
        rows, fails, i = [], 0, 0
        while len(rows) < n and i < 4 * n:
            t0 = time.time()
            try:
                t = G.draw(cond, 1, i, 31, "D", size_max=size_max)
            except T.Infeasible:
                fails += 1; i += 1
                continue
            gen = time.time() - t0
            sp = t.space(); N = G._count_space(sp)
            if use_key:
                key = AN.analyse(t.srcT, t.symptom, t.ordinary)["key"]
                kb = prior_for_key(os.path.join(tmp, "k%d" % i), key)
            else:
                kb = nokey
            c0, s0 = costs(t, sp, empty, i); cI, sI = costs(t, sp, kb, i)
            rows.append({"index": i, "key": t.key, "recipe": list(t.recipe), "N": N, "sites": len({s["v"] for tp in sp["templates"] for s in tp["slots"]["site"]}), "gen_s": round(gen, 3),
                         "c0": c0, "cI": cI, "sub0": s0, "subI": sI})
            i += 1
        d = [math.log(r["c0"] / float(r["cI"])) for r in rows]
        mean_d = sum(d) / len(d); sd = (sum((x - mean_d) ** 2 for x in d) / (len(d) - 1)) ** 0.5 if len(d) > 1 else float("nan")
        l0 = sum(math.log2(r["c0"]) for r in rows) / len(rows); lI = sum(math.log2(r["cI"]) for r in rows) / len(rows)
        s0 = sum(math.log2(r["sub0"]) for r in rows) / len(rows); sI = sum(math.log2(r["subI"]) for r in rows) / len(rows)
        Ns = sorted(r["N"] for r in rows)
        c0s = [r["c0"] for r in rows]; cIs = [r["cI"] for r in rows]
        r_geo = math.exp(-mean_d)                                  # the gate's ratio: exp of the mean ln(cost_K / cost_0)
        r_ari = sum(cIs) / float(sum(c0s))                         # mean cost K / mean cost 0; must also be <= 0.5
        res[cond] = {"tasks": len(rows), "failed_builds": fails, "E_log2_G0": round(l0, 3), "E_log2_GI": round(lI, 3),
                     "r_I_geometric": round(r_geo, 3), "r_I_arithmetic": round(r_ari, 3),
                     "G-r": ({"applies": True, "pass": bool(r_geo <= 0.5 and r_ari <= 0.5)} if cond == "E1" else {"applies": False, "note": "measured only; bounds the gain available in this condition, not a pass/fail"}), "r_I_bits_ratio_(not_the_gate)": round(lI / l0, 3) if l0 > 0 else None,
                     "secondary_E_log2_submits_0": round(s0, 3), "secondary_E_log2_submits_I": round(sI, 3),
                     "paired_mean_ln_ratio_0_over_I": round(mean_d, 3), "median_cost_0": sorted(c0s)[len(c0s) // 2], "median_cost_I": sorted(cIs)[len(cIs) // 2], "sigma_d": round(sd, 3), "N_min": Ns[0], "N_median": Ns[len(Ns) // 2], "N_max": Ns[-1],
                     "sites_mean": round(sum(r["sites"] for r in rows) / len(rows), 1), "gen_seconds_mean": round(sum(r["gen_s"] for r in rows) / len(rows), 3), "rows": rows}
        print(cond, {k: v for k, v in res[cond].items() if k != "rows"}, flush=True)
    doc = {"schema": "m3-pilot/2", "tasks_per_condition": n, "size_max": size_max, "primary_cost": "position of the first candidate passing S1 to S6 (check calls)",
           "arm_I": "idealised K: analyser key -> prior file (shape of the key, ks and vs tags of its source table)" if use_key else "tag marginals and gap-key prior, no analyser", "conditions": res}
    json.dump(doc, open(out, "w"), indent=1)
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--out", default="pilot.json")
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    ap.add_argument("--size-max", type=int, default=None, help="restrict engines to at most this many message kinds (size classes are 6, 12, 20, 30)")
    ap.add_argument("--no-key", action="store_true")
    a = ap.parse_args()
    run(a.n, a.conditions.split(","), a.out, a.size_max, not a.no_key)


if __name__ == "__main__":
    main()
