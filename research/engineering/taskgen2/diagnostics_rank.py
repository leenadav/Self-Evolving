"""Exchangeability diagnostics for the gap line (CF ruling on B-V11T round 1). Mechanistic, uses NO registered scorer, salt or threshold: per task it computes (a) the truth rate of every condition atom of the SHOWN engine on probes_train
(own evaluation through engine_model.form_holds), the rank histogram of the gap atom among the task's M atoms (ties spread uniformly over the tied positions) and the share of strictly lowest/highest; the share of tasks whose gap atom
is never true vs the share of non-gap atoms never true; (b) c_L = number of pos:L/mut:L tags of each label and the rank histogram of the gap rule's label among the labels; (c) the number of disagreeing probes (engine vs oracle) per part.
Usage: python3 diagnostics_rank.py FIRST_SEED N  (scratch seeds only, never registered ones)."""
import collections, json, math, random, sys
import engine_model as EM, pool as PL, spec as S, vocab as V


EXCL = False


def atoms(task):
    return [(i, j, f) for i, (_, fs) in enumerate(task["rules_engine"]) for j, f in enumerate(fs)]


def holds(f, m):
    try:
        return bool(EM.form_holds(f, m))
    except IndexError:
        return False


def rank_mass(vals, g):
    """Fractional rank histogram contribution of element g (0 = lowest value): ties spread uniformly over tied positions."""
    lower = sum(1 for v in vals if v < vals[g]); tie = sum(1 for v in vals if v == vals[g])
    return {lower + t: 1.0 / tie for t in range(tie)}


def wilson(k, n, z=1.959964):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def run(first, n, spec_over=None):
    spec = dict(S.load(mode="dev"), **(spec_over or {}))
    ents = V.make_dev(64)
    pids = [e["pid"] for e in ents]
    taken = set()
    hist_a, hist_l, Ms, low, high, gz, ngz, ngn = collections.Counter(), collections.Counter(), [], 0.0, 0.0, 0, 0, 0
    dis, nl = [], 0
    hist_x = {'c': collections.Counter(), 'v': collections.Counter()}
    for s in range(first, first + n):
        pid = random.Random("diag-pid:%d" % s).choice(pids)
        task, _, parts, _ = PL.draw_one(spec, ents, [pid], "diag:%d" % s, taken)
        ms = [m for m, _, _ in parts["train"]]
        at = atoms(task)
        shared = [k for k, (i, j, f) in enumerate(at) if all(f in task["rules_engine"][r][1] for r in range(len(task["rules_engine"])))]   # forms identical in every rule (the length field): same truth on every line of that form
        at = [a for k, a in enumerate(at) if k not in shared] if EXCL else at
        rates = [sum(holds(f, m) for m in ms) / float(len(ms)) for _, _, f in at]
        gaps = [k for k, (i, j, f) in enumerate(at) if task["rules_oracle"][i][1][j] != f]
        g = gaps[0]
        M = len(at); Ms.append(M)
        for r, w in rank_mass(rates, g).items():
            hist_a[r] += w
        low += 1.0 / sum(1 for v in rates if v == min(rates)) if rates[g] == min(rates) else 0
        high += 1.0 / sum(1 for v in rates if v == max(rates)) if rates[g] == max(rates) else 0
        gz += rates[g] == 0; ngz += sum(1 for k, v in enumerate(rates) if k != g and v == 0); ngn += M - 1
        # second-order statistics (Math lane): c_i = P(atom i | every other atom of its rule true), v_i = #probes where atom i is false and every other atom of its rule is true
        cs, vs = [], []
        for (i, j, f) in at:
            others = [g for jj, g in enumerate(task["rules_engine"][i][1]) if jj != j]
            rest = [m for m in ms if all(holds(g, m) for g in others)]
            cs.append(sum(holds(f, m) for m in rest) / float(len(rest)) if rest else 1.0)
            vs.append(sum(1 for m in rest if not holds(f, m)))
        for name, vals in (("c", cs), ("v", vs)):
            for r, w in rank_mass(vals, g).items():
                hist_x[name][r] += w
        labs = task["labels"]; c = collections.Counter()
        for _, _, tag in parts["train"]:
            if tag.startswith(("pos:", "mut:")):
                c[tag.split(":")[1]] += 1
        glab = labs.index(task["sites"][0]["label"]); cv = [c[l] for l in labs]
        for r, w in rank_mass(cv, glab).items():
            hist_l[r] += w
        eng, ora = EM.compile_src(task["engine_src"]), EM.compile_src(task["oracle_src"])
        dis.append(sum(1 for m, _, _ in parts["train"] if eng(m) != ora(m)))
    Mmean = sum(Ms) / float(len(Ms))
    return {"n": n, "M_mean": Mmean, "atom_rank_hist(gap)": [round(hist_a[r], 1) for r in range(max(Ms))], "expected_per_rank_for_M_mean": round(n / Mmean, 1),
            "P_gap_lowest": round(low / n, 4), "P_gap_highest": round(high / n, 4), "uniform_1_over_M_mean": round(1 / Mmean, 4), "wilson95_of_1_over_M": [round(x, 4) for x in wilson(round(n / Mmean), n)],
            "gap_never_true_share": round(gz / n, 4), "nongap_never_true_share": round(ngz / float(ngn), 4),
            "c_rank_hist(gap, 0=lowest c)": [round(hist_x["c"][r], 1) for r in range(max(Ms))], "v_rank_hist(gap, 0=lowest v)": [round(hist_x["v"][r], 1) for r in range(max(Ms))],
            "c_L_rank_hist(gap label, 3 labels)": [round(hist_l[r], 1) for r in range(3)],
            "disagreeing_probes_train": {"min": min(dis), "mean": round(sum(dis) / float(n), 2), "max": max(dis), "share_ge_6": round(sum(1 for d in dis if d >= 6) / float(n), 3)}}


if __name__ == "__main__":
    over = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
    EXCL = len(sys.argv) > 4 and sys.argv[4] == "excl_shared"
    print(json.dumps(run(int(sys.argv[1]), int(sys.argv[2]), over), indent=1))
