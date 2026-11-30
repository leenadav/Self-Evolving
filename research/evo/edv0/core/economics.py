"""EDv0 economics gate (draft for research/evo/core/economics.py). Python 3.9, standard library only.

Formulas as relayed from the Codex Phase III math (PI, 30 Nov 18:36Z); no other theory.

1. admit(records, ...): per mechanism m, DEFAULT or OFF, from paired development runs against a NAMED baseline.
     g_t = cost_baseline,t - cost_with,t        (gain on dev pair t, charged CPU s to a VALID fix; cap if none)
     h_t = W * wrong_with,t                      (harm: a wrong admission costs W, declared)
     Delta_t = g_t - h_t
   Verification shared by both arms cancels only if both arms actually ran it; any extra audit observation that m
   runs is part of cost_with (it is charged, never assumed to cancel).
     NetSaving over a horizon of H uses = H * mean(Delta) - D     (= p * sum g - D - sum h, with p the use rate)
   m becomes DEFAULT only if
     mean(Delta) - D/H - M * sqrt(2 ln(1/delta) / n) > 0   and   no wrong admission on dev,
   where M bounds |Delta_t| a priori (default cap_s + W: costs are censored at the cap) and n is the number of
   dev pairs. Otherwise OFF. OFF is the default. The p, s, c, h decomposition of mean(Delta) (M17) is reported beside.

2. applicability_bound(n, errors, delta): after n applicability audits with 0 errors, 1 - delta**(1/n) is reported
   as an EMPIRICAL upper bound on the error rate at confidence 1 - delta. It is never a correctness guarantee.

3. rollback_regret(k, M, D): a rollback check every k uses bounds the extra regret of a bad default at about
   k * M + D (k uses at worst M each before rollback, plus the acquisition spent).

4. next_gap(gaps, history, ...): expected verified gain per CPU second, with a fixed exploration share.
   score = P_k / C_k for an eligible gap of mechanism class k; P_k = (closed + 1) / (attempts + 2), C_k = mean CPU
   per attempt (cap if none). Only gaps triaged "missing_capability" are eligible. Untried gaps go first; a fixed
   share EXPLORE_SHARE of picks (every 1/EXPLORE_SHARE-th) goes to the least-tried gap. Ties: oldest gap.
"""
import json
import math
import sys

DELTA = 0.05
EXPLORE_SHARE = 0.2


def admit(records, cap_s, baseline, wrong_cost_s=None, acquisition_s=None, horizon=None, M=None, delta=DELTA):
    """records: dicts with mechanism, task, cost_with_s, cost_baseline_s, valid_with, valid_baseline, wrong_with.
    baseline: the name of the configuration the pairs were run against (reported, never implied)."""
    W = cap_s if wrong_cost_s is None else wrong_cost_s
    M = (cap_s + W) if M is None else M
    acquisition_s = acquisition_s or {}
    horizon = horizon or {}
    by_m = {}
    for r in records:
        by_m.setdefault(r["mechanism"], []).append(r)
    out = {}
    for m, rs in sorted(by_m.items()):
        if len({r["task"] for r in rs}) != len(rs):
            raise ValueError(f"mechanism {m}: a task appears twice")
        cw = [r["cost_with_s"] if r["valid_with"] else cap_s for r in rs]
        c0 = [r["cost_baseline_s"] if r["valid_baseline"] else cap_s for r in rs]
        wrong = [1 if r["wrong_with"] else 0 for r in rs]
        d = [a - b - W * w for a, b, w in zip(c0, cw, wrong)]
        if any(abs(x) > M for x in d):
            raise ValueError(f"mechanism {m}: |Delta| exceeds M = {M}")
        n = len(d)
        hit = {i for i in range(n) if rs[i]["valid_with"] and not wrong[i] and c0[i] - cw[i] > 0}
        p = len(hit) / n
        s = sum(c0[i] - cw[i] for i in hit) / len(hit) if hit else 0.0
        c = sum(cw[i] - c0[i] for i in range(n) if i not in hit) / n
        h = W * sum(wrong) / n
        mean = sum(d) / n
        assert abs((p * s - c - h) - mean) < 1e-9 * max(1.0, abs(mean))
        D = float(acquisition_s.get(m, 0.0))
        H = horizon.get(m, n)
        radius = M * math.sqrt(2 * math.log(1 / delta) / n)
        lb = mean - D / H - radius
        res = {"baseline": baseline, "n": n, "mean_saving_s": mean, "p": p, "s": s, "c": c, "h": h,
               "wrong": sum(wrong), "D": D, "H": H, "M": M, "delta": delta, "radius_s": radius, "lower_bound_s": lb,
               "net_saving_over_H_s": H * mean - D,
               "n_needed_at_this_mean": (math.ceil(2 * math.log(1 / delta) * (M / (mean - D / H)) ** 2)
                                         if mean - D / H > 0 else None),
               "rollback_regret_bound_s_per_k": M}
        if sum(wrong):
            res.update(verdict="OFF", why=f"{sum(wrong)} wrong admission(s) on development")
        elif lb > 0:
            res.update(verdict="DEFAULT", why=f"lower bound {lb:.3g} s > 0")
        else:
            res.update(verdict="OFF", why=f"lower bound {lb:.3g} s <= 0")
        out[m] = res
    return out


def applicability_bound(n, errors, delta=DELTA):
    """Empirical upper bound on the applicability error rate after n audits; None unless errors == 0."""
    if errors or n <= 0:
        return None
    return 1 - delta ** (1 / n)


def rollback_regret(k, M, D):
    return k * M + D


def next_gap(gaps, history, cap_s, pick_number):
    elig = sorted((g for g in gaps if g["triage"] == "missing_capability"), key=lambda g: (g["opened"], g["id"]))
    if not elig:
        return None
    tries = {g["id"]: 0 for g in elig}
    cls = {}
    for e in history:
        if e["gap"] in tries:
            tries[e["gap"]] += 1
        k = cls.setdefault(e["mech_class"], [0, 0, 0.0])
        k[0] += 1
        k[1] += bool(e["closed"])
        k[2] += e["cpu_s"]
    untried = [g for g in elig if tries[g["id"]] == 0]
    if untried:
        return untried[0]["id"]
    if pick_number % round(1 / EXPLORE_SHARE) == 0:
        return min(elig, key=lambda g: (tries[g["id"]], g["opened"], g["id"]))["id"]

    def score(g):
        a, w, cpu = cls.get(g["mech_class"], [0, 0, 0.0])
        return ((w + 1) / (a + 2)) / ((cpu / a) if a else cap_s)
    return max(elig, key=lambda g: (score(g), -g["opened"]))["id"]


def self_test():
    Q = 100.0

    def recs(m, n, cw, c0, **kw):
        return [dict({"mechanism": m, "task": f"t{i}", "cost_with_s": cw, "cost_baseline_s": c0, "valid_with": True,
                      "valid_baseline": True, "wrong_with": False}, **kw) for i in range(n)]
    # 30 s saved per pair, M = 200: radius = 200*sqrt(2 ln 20 / n) < 30 needs n > 266.3
    r = admit(recs("m1", 266, 10.0, 40.0), Q, "FRESH-M2")["m1"]
    assert r["verdict"] == "OFF" and r["n_needed_at_this_mean"] == 267, r
    r = admit(recs("m1", 267, 10.0, 40.0), Q, "FRESH-M2")["m1"]
    assert r["verdict"] == "DEFAULT" and abs(r["mean_saving_s"] - 30) < 1e-9 and r["baseline"] == "FRESH-M2", r
    # a tighter declared M (costs known to stay under 50 s, no wrong admissions possible) needs fewer pairs
    assert admit(recs("m1", 20, 10.0, 40.0), Q, "B", M=50.0)["m1"]["verdict"] == "DEFAULT"
    # acquisition D amortised over H can switch it off
    assert admit(recs("m1", 2000, 10.0, 40.0), Q, "B", acquisition_s={"m1": 30.0 * 2000})["m1"]["verdict"] == "OFF"
    # upkeep on misses: 1 hit of 60 s, 20 s extra on the rest; p*s - c - h = mean
    rs = recs("m2", 12, 20.0, 0.0)
    rs[0] = dict(rs[0], cost_with_s=30.0, cost_baseline_s=90.0)
    m2 = admit(rs, Q, "B")["m2"]
    assert m2["verdict"] == "OFF" and abs(m2["p"] - 1 / 12) < 1e-12 and abs(m2["c"] - 220 / 12) < 1e-9
    # a wrong admission is OFF whatever the mean
    w = recs("m3", 2000, 10.0, 40.0)
    w[0] = dict(w[0], wrong_with=True)
    assert admit(w, Q, "B")["m3"]["verdict"] == "OFF"
    # baseline censored: charged at the cap
    assert abs(admit(recs("m4", 300, 10.0, 55.0, valid_baseline=False), Q, "B")["m4"]["mean_saving_s"] - 90) < 1e-9
    # applicability: 0 errors in 59 audits -> about 0.05 at delta 0.05; any error -> no bound
    assert abs(applicability_bound(59, 0) - (1 - 0.05 ** (1 / 59))) < 1e-15 and applicability_bound(59, 1) is None
    assert rollback_regret(10, 200.0, 50.0) == 2050.0
    gaps = [{"id": "g1", "opened": 1, "triage": "missing_capability", "mech_class": "constant"},
            {"id": "g2", "opened": 2, "triage": "missing_capability", "mech_class": "rule"},
            {"id": "g3", "opened": 0, "triage": "intentional_limitation", "mech_class": "rule"}]
    assert next_gap(gaps, [], Q, 1) == "g1"
    h = [{"gap": "g1", "mech_class": "constant", "cpu_s": 50.0, "closed": False}]
    assert next_gap(gaps, h, Q, 2) == "g2"
    h += [{"gap": "g2", "mech_class": "rule", "cpu_s": 10.0, "closed": True}]
    assert next_gap(gaps, h, Q, 3) == "g2"
    h += [{"gap": "g2", "mech_class": "rule", "cpu_s": 10.0, "closed": False}]
    assert next_gap(gaps, h, Q, 5) == "g1"
    print("self-test ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) == 4:
        with open(sys.argv[1]) as f:
            recs_in = [json.loads(x) for x in f if x.strip()]
        print(json.dumps(admit(recs_in, float(sys.argv[2]), sys.argv[3]), indent=1, sort_keys=True))
    else:
        sys.exit("usage: economics.py --self-test | economics.py RECORDS.jsonl CAP_S BASELINE_NAME")
