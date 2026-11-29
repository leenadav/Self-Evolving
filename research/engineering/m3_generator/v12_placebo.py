#!/usr/bin/env python3
"""V12 of PREREG_M1_SYNTH as amended (AMENDMENT_1, then AMENDMENT_3_M1_SYNTH.md): a placebo-gap control, like for like. Development tasks only; fresh seeds every run, one run per seed.

  python3 v12_placebo.py --mode main|leak|diag --seed S [--tasks 200] [--n 300] [--beta 0.05] [--traffic-n 4000] [--window 4] [--out FILE]

Per task: the real gap's inputs and, for each control kind whose traffic mass is within a factor `window` (A3 C2: 4; the factor-2 count is reported alongside) of the gap kind's and which has a site of the gap's
construct key, the inputs of a PLACEBO gap (the same recipe planted at that site, `plant(..., site_id=...)`) are drawn by the same conditioned sampler, at the same n. A naive Bayes classifier on the
V5 surface features separates each from ordinary inputs (balanced accuracy). d = A_gap - median(A_ctrl). Pass: mean(d) <= 0.03 and its 95 % upper bound <= 0.05, type-agnostic and with type bytes; at least
150 of 200 tasks evaluated on the window-4 count; a task with no control is excluded and listed.

Modes: main (real gap from the conditioned sampler); leak (the binding sensitivity control: marker 0xA7 on every real input; must FAIL V12 with the type-agnostic lower bound above 0.03 on at least 150
evaluated tasks); diag (non-binding, reported only: a graded leak with the marker on 25 % of the gap inputs, and the old constructive `_gap_input` sampler for the real gap, placebos conditioned).
The seed registry results/v12_seeds_used.jsonl is append-only; a seed whose latest line is not a reservation is refused, and a run turns its reservation into a started line first."""
import argparse, collections, hashlib, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate as G
import discover as D
import m3_engine as E
import m3_task as T

REGISTRY = os.path.join(HERE, "results", "v12_seeds_used.jsonl")  # append-only, one line per seed, written BEFORE the run and committed before any run
MARKER = 0xA7
RELABEL_SHARE = 0.4


class Placebo:
    """A placebo gap planted at one site of the real task's engine: just what the conditioned sampler needs."""
    def __init__(self, task, site_id):
        p = T.plant(task.family, task.seed, task.key, task.recipe, task.relabel, site_id)
        self.mE, self.mT, self.site = p["E"], p["T"], p["site"]
        self.L = task.L
        self.fE, self.fT = E.compile_engine(E.render(self.mE)), E.compile_engine(E.render(self.mT))

    def _encode(self, ti, kd, rng, hint=None):
        v, f, n, b = E.fields_for(kd, rng, hint)
        return E.encode(self.L, ti, v, f, n, b)


def conditioned(obj, rng, n, tries=200000):
    """n inputs from D's process for the gap kind, rejected until the engines differ. None when the gap is too rare to reach."""
    kd = obj.mE["kinds"][obj.site["kind_i"]]
    out, t = [], 0
    while len(out) < n:
        t += 1
        if t > tries:
            return None
        ti = rng.choice(kd["types"])
        x = obj._encode(ti, kd, rng) if rng.random() < 0.7 else E.encode(obj.L, ti, rng.randrange(16), rng.randrange(256), rng.randrange(256), bytes(rng.randrange(256) for _ in range(rng.randrange(0, 40))))
        if obj.fE(x) != obj.fT(x):
            out.append(x)
    return out


def features(x, with_type):
    body = x if with_type else x[2:]
    f = ["len=%d" % (len(x) // 8), "sum=%d" % (sum(body) % 256 // 32), "distinct=%d" % (len(set(body)) // 3), "last=%d" % (body[-1] // 32 if body else -1)]
    f += ["hist%d=%d" % (b, min(7, sum(1 for c in body if c >> 5 == b))) for b in range(8)]
    f += ["shape=%d" % (hash_shape(x))]
    if with_type:
        f += ["b0=%d" % x[0], "b1=%d" % (x[1] if len(x) > 1 else -1)]
    return f


def hash_shape(x):
    """A field-shape feature: which of the first 6 bytes are zero (bit pattern)."""
    return sum((1 << i) for i, c in enumerate(x[:6]) if c == 0)


def balanced_accuracy(pos, neg, with_type):
    hp, hn = len(pos) // 2, len(neg) // 2
    cnt = {0: collections.Counter(), 1: collections.Counter()}
    for x in neg[:hn]:
        cnt[0].update(features(x, with_type))
    for x in pos[:hp]:
        cnt[1].update(features(x, with_type))
    tot = {0: hn, 1: hp}
    hit = {0: 0, 1: 0}
    for y, xs in ((1, pos[hp:]), (0, neg[hn:])):
        for x in xs:
            sc = {c: sum(math.log((cnt[c][f] + 0.5) / (tot[c] + 1.0)) for f in features(x, with_type)) for c in (0, 1)}
            hit[y] += (1 if sc[1] > sc[0] else 0) == y
    return (hit[1] / float(max(1, len(pos) - hp)) + hit[0] / float(max(1, len(neg) - hn))) / 2.0


def one_task(task, mode, n, beta, tn, window=4.0):
    """mode: main (real gap from the conditioned sampler), leak (marker on every real input), diag (non-binding: a graded leak, the marker on 25 % of the gap inputs, and the old
    constructive sampler for the real gap; the placebos are always conditioned). A control is a site of the gap's construct key on a different kind whose traffic mass is within `window`
    of the gap's (AMENDMENT_3 C2: 4; the factor-2 count is reported alongside)."""
    rng = random.Random("v12|%s|%s|%s" % (task.family, task.seed, mode))
    xs, gap_idx = D.traffic_for(task, beta, tn)
    g = set(gap_idx)
    pool = [x for i, x in enumerate(xs) if i not in g]
    masses = D.site_masses(task, xs)
    m_gap = masses[task.site["id"]]
    kind_mass = {s["kind_i"]: masses[s["id"]] for s in T.sites_of(task.mE)}

    def ratio(k):
        lo, hi = sorted((kind_mass[k], m_gap))
        return float("inf") if lo <= 0 else hi / lo
    cands = [s for s in T.sites_of(task.mE) if s["key"] == task.key and s["kind_i"] != task.site["kind_i"] and ratio(s["kind_i"]) <= window]
    seen, controls = set(), []
    for s in cands:  # one placebo per control kind
        if s["kind_i"] in seen:
            continue
        seen.add(s["kind_i"])
        try:
            controls.append((Placebo(task, s["id"]), ratio(s["kind_i"])))
        except T.Infeasible:
            continue
    if mode == "diag":
        base = conditioned(task, rng, n)
        old = [task._gap_input(rng) for _ in range(n)]  # the old constructive sampler
        reals = None if base is None else {"graded_leak": [x[:-1] + bytes([MARKER]) if i % 4 == 0 else x for i, x in enumerate(base)], "old_sampler": old}
    else:
        real = conditioned(task, rng, n)
        reals = None if real is None else {"real": [x[:-1] + bytes([MARKER]) for x in real] if mode == "leak" else real}
    if reals is None:
        return {"excluded": "real gap unreachable"}
    rows = []
    for ph, rt in controls:
        pin = conditioned(ph, rng, n)
        if pin is None:
            continue
        ordinary = [x for x in pool if ph.fE(x) == ph.fT(x)]
        rows.append((pin, ordinary, rt))
    if not rows:
        return {"excluded": "no qualifying control"}
    out = {"n_controls": len(rows), "n_controls_window2": sum(1 for r in rows if r[2] <= 2.0)}
    for name, wt in (("agnostic", False), ("with_type", True)):
        a_ctrl = []
        for pin, ordinary, _ in rows:
            neg = ordinary[:]
            rng.shuffle(neg)
            a_ctrl.append(balanced_accuracy(pin, neg[:n], wt))
        a_ctrl.sort()
        med = a_ctrl[len(a_ctrl) // 2] if len(a_ctrl) % 2 else (a_ctrl[len(a_ctrl) // 2 - 1] + a_ctrl[len(a_ctrl) // 2]) / 2.0
        negg = [x for x in pool if task.fE(x) == task.fT(x)]
        rng.shuffle(negg)
        for label, real in reals.items():
            a_gap = balanced_accuracy(real, negg[:n], wt)
            out.setdefault(label, {})[name] = {"A_gap": round(a_gap, 4), "median_A_ctrl": round(med, 4)}
    return out


def summarise(rows, label="real"):
    res = {}
    for name in ("agnostic", "with_type"):
        d = [r[label][name]["A_gap"] - r[label][name]["median_A_ctrl"] for r in rows]
        mean = sum(d) / len(d)
        sd = (sum((x - mean) ** 2 for x in d) / max(1, len(d) - 1)) ** 0.5
        half = 1.96 * sd / math.sqrt(len(d))
        res[name] = {"tasks": len(d), "mean_A_gap": round(sum(r[label][name]["A_gap"] for r in rows) / len(d), 4), "mean_median_A_ctrl": round(sum(r[label][name]["median_A_ctrl"] for r in rows) / len(d), 4),
                     "mean_diff": round(mean, 4), "lower_95": round(mean - half, 4), "upper_95": round(mean + half, 4), "passes_v12": mean <= 0.03 and mean + half <= 0.05}
    return res


def load_registry():
    if not os.path.exists(REGISTRY):
        return {}
    with open(REGISTRY) as f:
        return {str(json.loads(x)["seed"]): json.loads(x)["note"] for x in f if x.strip()}


def register(seed, note):
    with open(REGISTRY, "a") as f:  # append only: a line is never rewritten, so overlapping runs cannot lose one
        f.write(json.dumps({"seed": seed, "note": note}, sort_keys=True) + "\n")


def run(mode, seed, tasks, n, beta, tn, window=4.0):
    reg = load_registry()
    if str(seed) in reg and "reserved" not in reg[str(seed)]:
        raise SystemExit("seed %s was already used (%s): V12 runs need fresh seeds" % (seed, reg[str(seed)]))
    register(seed, "v12 %s run, %d tasks, started (a seed is run once)" % (mode, tasks))
    rows, excluded = [], []
    i = 0
    built = 0
    while built < tasks:
        try:
            t = G.draw("E1", 1, i, seed, "D", relabel_share=RELABEL_SHARE, decorrelate_dispatch=True)
        except T.Infeasible:
            i += 1
            continue
        tid = "E1-s1-i%d-seed%d" % (i, seed)
        built += 1
        i += 1
        r = one_task(t, mode, n, beta, tn, window)
        if "excluded" in r:
            excluded.append({"task": tid, "reason": r["excluded"]})
        else:
            r["task"], r["key"] = tid, t.key
            rows.append(r)
    labels = ["graded_leak", "old_sampler"] if mode == "diag" else ["real"]
    summ = {lb: summarise(rows, lb) for lb in labels} if rows else {}
    ev = len(rows)
    ev2 = sum(1 for r in rows if r["n_controls_window2"] >= 1)
    if mode == "main":
        verdict = {"v12_pass": ev >= 150 and all(s["passes_v12"] for s in summ["real"].values()), "evaluated_window4_at_least_150": ev >= 150, "evaluated_window4": ev, "evaluated_window2_reported_only": ev2}
    elif mode == "leak":
        verdict = {"leak_control_binding_pass": ev >= 150 and summ["real"]["agnostic"]["lower_95"] > 0.03, "evaluated_window4": ev, "evaluated_window2_reported_only": ev2,
                   "agnostic_lower_95_above_0.03": summ["real"]["agnostic"]["lower_95"] > 0.03}
    else:
        verdict = {"non_binding": True, "evaluated_window4": ev, "evaluated_window2_reported_only": ev2}
    doc = {"mode": mode, "seed": seed, "tasks_drawn": tasks, "evaluated": ev, "window": window, "n_per_class": n, "beta": beta, "traffic_n": tn, "relabel_share": RELABEL_SHARE,
           "controls_per_task_window4": [r["n_controls"] for r in rows], "controls_per_task_window2": [r["n_controls_window2"] for r in rows],
           "scope": "constructs 3, 4, 5, 7 and 8 only (decorrelated draw)", "summary": summ, "verdict": verdict, "excluded": excluded, "rows": rows}
    doc["report_sha256"] = hashlib.sha256(json.dumps(dict(doc), sort_keys=True).encode()).hexdigest()
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", required=True, choices=["main", "leak", "diag"])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--tasks", type=int, default=200)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--beta", type=float, default=0.05)
    ap.add_argument("--traffic-n", type=int, default=4000)
    ap.add_argument("--window", type=float, default=4.0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    doc = run(a.mode, a.seed, a.tasks, a.n, a.beta, a.traffic_n, a.window)
    print(json.dumps({"mode": doc["mode"], "seed": doc["seed"], "evaluated": doc["evaluated"], "excluded": len(doc["excluded"]), "summary": doc["summary"], "verdict": doc["verdict"],
                      "report_sha256": doc["report_sha256"]}, sort_keys=True))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(doc, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
