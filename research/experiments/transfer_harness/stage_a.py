#!/usr/bin/env python3
"""T-3 Stage A: learner-free check of the variability prior (STAGE_A_PREREGISTRATION.md). Stdlib only.
usage: stage_a.py CASES_JSON OUT_JSON"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from transferx import data, run, split  # noqa: E402

NS = (2, 3, 4, 5, 6)
RES = 20
WIN = 24
S = 4.0


def ob(o):
    return 0 if o == 0 else 1 if o == 1 else 2 if o == 2 else 3 if o == 3 else 4 if o < 8 else 5 if o < 16 else 6


def vc(b):
    return 0 if b == 0 else 1 if b < 0x20 else 2 if b < 0x7f else 3


def lb(L):
    return 0 if L < 8 else 1 if L < 16 else 2 if L < 32 else 3


def len_cover(sample, ell):
    cov = set()
    if len({len(s) for s in sample}) < 2:
        return cov
    for w in (1, 2, 4):
        for e in ("big", "little"):
            for off in range(0, ell - w + 1):
                ds = {int.from_bytes(s[off:off + w], e) - (len(s) - off - w) for s in sample}
                if len(ds) == 1 and abs(next(iter(ds))) <= 16:
                    cov.update(range(off, off + w))
    return cov


def instances(fam_msgs, name):
    out = []
    for n in NS:
        for j in range(RES):
            train, test = run.split(fam_msgs, name, n, j)
            if len(test) < 3:
                continue
            ell = min(WIN, min(len(s) for s in train))
            cov = len_cover(train, ell)
            same = [len({s[i] for s in train}) == 1 for i in range(ell)]
            lbk = lb(min(len(s) for s in train))
            for i in range(ell):
                if not same[i]:
                    continue
                b = train[0][i]
                y = sum(1 for m in test if len(m) > i and m[i] == b) / float(len(test))
                phi = (ob(i), vc(b), int(i in cov), int(i > 0 and same[i - 1]), int(i + 1 < ell and same[i + 1]), lbk)
                out.append({"n": n, "phi": phi, "y": y, "off": i, "rem": len(test)})
    return out


class KB:
    """(phi, n) -> r with back-off shrinkage; feature subset chosen by `keys`."""
    def __init__(self, inst, level):
        self.level = level
        self.tabs = [dict() for _ in range(3)]
        self.g = [0.0, 0]
        for x in inst:
            for t, k in zip(self.tabs, self._keys(x)):
                c = t.setdefault(k, [0.0, 0])
                c[0] += x["y"]
                c[1] += 1
            self.g[0] += x["y"]
            self.g[1] += 1
        self.gr = self.g[0] / self.g[1] if self.g[1] else 0.5

    def _keys(self, x):
        n = x["n"]
        if self.level == "full":
            return [(x["phi"], n), (x["phi"][0], n), (n,)]
        if self.level == "offset":
            return [(x["phi"][0], n), (x["phi"][0], n), (n,)]
        return [(n,), (n,), (n,)]            # n-only

    def r(self, x):
        ks = self._keys(x)
        p = self.gr
        for t, k in reversed(list(zip(self.tabs, ks))):
            c = t.get(k, [0.0, 0])
            p = (c[0] + S * p) / (c[1] + S)
        return min(max(p, 1e-4), 1 - 1e-4)


def auc(scores, labels):
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return None
    srt = sorted(neg)
    import bisect
    tot = 0.0
    for p in pos:
        lo = bisect.bisect_left(srt, p)
        hi = bisect.bisect_right(srt, p)
        tot += lo + 0.5 * (hi - lo)
    return tot / (len(pos) * len(neg))


def ce(p, y):
    return -(y * math.log(p) + (1 - y) * math.log(1 - p))


def evaluate(tgt, scorer, name):
    """per cluster: mean-over-n AUC and log-loss; tgt is dict cluster -> instances."""
    out = {}
    for c, inst in tgt.items():
        a = []
        for n in NS:
            xs = [x for x in inst if x["n"] == n]
            v = auc([scorer(x) for x in xs], [x["y"] >= 0.9 for x in xs])
            if v is not None:
                a.append(v)
        out[c] = sum(a) / len(a) if a else None
    return out


def main():
    cases, out = sys.argv[1], sys.argv[2]
    fams = data.load_families(cases)
    cm, f2c = data.load_clusters()
    tuning, _ = split.halves(f2c, fams)
    byfam = {f: instances(fams[f], f) for f in tuning}
    clusters = sorted({f2c[f] for f in tuning})
    res = {"scope": "tuning half only, learner-free", "families": tuning, "clusters": clusters,
           "label_resolution": {f: {n: {"instances": sum(1 for x in byfam[f] if x["n"] == n),
                                         "mean_remaining": (sum(x["rem"] for x in byfam[f] if x["n"] == n) /
                                                            max(1, sum(1 for x in byfam[f] if x["n"] == n)))}
                                    for n in NS} for f in tuning}}
    per = {k: {} for k in ("kb_auc", "offset_auc", "lowoff_auc", "n_auc", "perm_auc")}
    ll = {"kb": {}, "offset": {}, "n_only": {}}
    perm_runs = {c: [] for c in clusters}
    for c in clusters:
        src = [x for f in tuning if f2c[f] != c for x in byfam[f]]
        tgt = [x for f in tuning if f2c[f] == c for x in byfam[f]]
        kbs = {lv: KB(src, lv) for lv in ("full", "offset", "n")}
        for lv, key in (("full", "kb"), ("offset", "offset"), ("n", "n_only")):
            ll[key][c] = sum(ce(kbs[lv].r(x), x["y"]) for x in tgt) / len(tgt)
        T = {c: tgt}
        per["kb_auc"][c] = evaluate(T, kbs["full"].r, "kb")[c]
        per["offset_auc"][c] = evaluate(T, kbs["offset"].r, "off")[c]
        per["lowoff_auc"][c] = evaluate(T, lambda x: -x["off"], "lo")[c]
        per["n_auc"][c] = evaluate(T, kbs["n"].r, "n")[c]
        for p in range(20):                                # permutation null: shuffle phi across instances within n
            rng = random.Random(run.seed_of("perm", c, p))
            sh_src = [dict(x) for x in src]
            sh_tgt = [dict(x) for x in tgt]
            for pool in (sh_src, sh_tgt):
                for n in NS:
                    idx = [i for i, x in enumerate(pool) if x["n"] == n]
                    phis = [pool[i]["phi"] for i in idx]
                    rng.shuffle(phis)
                    for i, ph in zip(idx, phis):
                        pool[i]["phi"] = ph
            kp = KB(sh_src, "full")
            v = evaluate({c: sh_tgt}, kp.r, "p")[c]
            if v is not None:
                perm_runs[c].append(v)
        res.setdefault("instances_per_cluster", {})[c] = len(tgt)
    per["perm_auc"] = {c: sum(v) / len(v) for c, v in perm_runs.items()}
    res["permutation_auc_sd"] = {c: math.sqrt(sum((x - per["perm_auc"][c]) ** 2 for x in v) / max(1, len(v) - 1))
                                 for c, v in perm_runs.items()}
    res["per_cluster"] = {"auc": per, "log_loss_nats": ll}

    def macro(d):
        v = [x for x in d.values() if x is not None]
        return sum(v) / len(v)
    gain = {c: ll["n_only"][c] - ll["kb"][c] for c in clusters}
    gain_off = {c: ll["n_only"][c] - ll["offset"][c] for c in clusters}
    rng = random.Random(20261128)
    boots = []
    for _ in range(2000):
        pick = [rng.choice(clusters) for _ in clusters]
        boots.append((sum(per["kb_auc"][c] for c in pick) / len(pick), sum(gain[c] for c in pick) / len(pick)))
    ba = sorted(b[0] for b in boots)
    bg = sorted(b[1] for b in boots)
    M = {"kb_auc": macro(per["kb_auc"]), "offset_only_kb_auc": macro(per["offset_auc"]),
         "lowest_offset_auc": macro(per["lowoff_auc"]), "n_only_auc": macro(per["n_auc"]),
         "permutation_null_auc": macro(per["perm_auc"]),
         "logloss_gain_kb_nats": macro(gain), "logloss_gain_offset_only_nats": macro(gain_off),
         "auc_boot_95": [ba[int(0.025 * 2000)], ba[int(0.975 * 2000)]],
         "gain_boot_95": [bg[int(0.025 * 2000)], bg[int(0.975 * 2000)]]}
    res["macro"] = M
    stop = []
    if M["kb_auc"] < 0.60:
        stop.append("macro AUC < 0.60")
    if M["logloss_gain_kb_nats"] < 0.02:
        stop.append("log-loss gain < 0.02 nats")
    if M["auc_boot_95"][0] <= 0.55:
        stop.append("AUC bootstrap lower bound <= 0.55")
    if M["kb_auc"] <= M["lowest_offset_auc"]:
        stop.append("KB does not beat lowest-offset ranking")
    if abs(M["permutation_null_auc"] - 0.5) > 0.03:
        stop.append("permutation null not 0.50")
    res["decision"] = {"stop_reasons": stop, "stage_b_released_by_stage_a": not stop,
                       "P_T3_1_met": M["kb_auc"] >= 0.65 and M["logloss_gain_kb_nats"] >= 0.05}
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps({"macro": M, "decision": res["decision"], "per_cluster_auc": per["kb_auc"],
                      "per_cluster_lowoff": per["lowoff_auc"], "gain": gain}, indent=1))


if __name__ == "__main__":
    main()
