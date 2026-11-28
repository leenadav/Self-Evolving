#!/usr/bin/env python3
"""Stage 0 (F-9; pre-registered in STAGE0_PREREGISTRATION.md). Dev families only. usage: run_stage0.py CASES OUT"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transferx import data, ecert, kb3, learner, learner3, run, stats  # noqa: E402
from transferx.kb import KB  # noqa: E402

CATS = ("len", "const", "both", "short", "other", "abstain")


# ---------------- check 1 ----------------
def candidate_fraction(c, msgs):
    t, off = c[0], c[1]
    N = len(msgs)
    if t == "E1":
        _, _, w, e, u, a = c
        by = collections.defaultdict(list)
        for i, m in enumerate(msgs):
            L = len(m)
            if off + w > L:
                continue
            rem = (L - off - w) if a == "end" else L
            if rem % u:
                continue
            by[int.from_bytes(m[off:off + w], e) - rem // u].append(i)
    elif t == "E3":
        by = collections.defaultdict(list)
        for i, m in enumerate(msgs):
            r = ecert.read_varint(m, off)
            if r is not None:
                by[r[0] - (len(m) - off - r[1])].append(i)
    elif t == "E4":
        _, _, cw, e, k, tt = c
        by = collections.defaultdict(list)
        for i, m in enumerate(msgs):
            rem = len(m) - off - cw - tt
            if rem < 0 or rem % k or int.from_bytes(m[off:off + cw], e) != rem // k:
                continue
            by[m[len(m) - tt:] if tt else b""].append(i)
    else:
        _, _, tw, lw, e, wh = c
        probe_seg = ("E2", tw, lw, e, wh)
        by = {0: [i for i, m in enumerate(msgs) if len(m) >= off and ecert.accepts({"segs": [("V", off), probe_seg]}, m)]}
    best = max(by.values(), key=len) if by else []
    if t in ("E1", "E3"):
        # delta must be within the registered range
        ok = {d: v for d, v in by.items() if -16 <= d <= 16}
        best = max(ok.values(), key=len) if ok else []
    return len(best) / float(N), len({len(msgs[i]) for i in best})


def check1(fams):
    out = {}
    for f, msgs in sorted(fams.items()):
        best = (0.0, None, 0)
        for c in learner3.CANON:
            if c[1] + learner3._width(c) > min(len(m) for m in msgs):
                continue            # fields must fit in every message; same feasibility as the learner
            fr, nl = candidate_fraction(c, msgs)
            if nl >= 2 and fr > best[0] + 1e-12:
                best = (fr, c, nl)
        # all-messages rule: exact builders used for KBs and PC1
        learner.SET_RULE = "v2c"
        m2, _ = learner.learn(msgs, KB(), "uniform")
        m3 = learner3.source_model3(msgs)
        out[f] = {"n": len(msgs), "best_candidate": list(best[1]) if best[1] else None, "best_fraction": best[0],
                  "has_field_90": best[0] >= 0.90,
                  "v2c_source_has_LEN_all_rule": bool(m2 and any(s[0] == "L" for s in m2["segs"])),
                  "v3_source_has_E_all_rule": bool(m3 and any(s[0] in ("E1", "E2", "E3", "E4") for s in m3["segs"]))}
    return out


# ---------------- check 2 ----------------
def to_v3(model):
    segs = []
    for s in model["segs"]:
        segs.append(("E1", s[1], s[2], 1, "end", s[3]) if s[0] == "L" else s)
    return {"segs": segs}


def diag(model, m):
    L = len(m)
    o = 0
    S = set()
    for s in model["segs"]:
        k = s[0]
        if k == "C":
            if o + len(s[1]) > L:
                S.add("short")
            elif m[o:o + len(s[1])] != s[1]:
                S.add("const")
            o += len(s[1])
        elif k == "V":
            o += s[1]
            if o > L:
                S.add("short")
        elif k == "E1":
            _, w, e, u, a, d = s
            if o + w > L:
                S.add("short")
            else:
                rem = (L - o - w) if a == "end" else L
                if rem % u or int.from_bytes(m[o:o + w], e) != rem // u + d:
                    S.add("len")
            o += w
        else:
            if o > L:
                S.add("short")
            elif not ecert.accepts({"segs": [("V", o), s]}, m):
                S.add("len")
            break
    if "short" in S:
        return "short"
    if S == {"len"}:
        return "len"
    if S == {"const"}:
        return "const"
    if S == {"len", "const"}:
        return "both"
    return "other"


def check2(fams, which):
    out = {}
    E = kb3.KB3()
    mism = 0
    for f in sorted(fams):
        per_n = {}
        for n in stats.GRID:
            mass = {c: 0.0 for c in CATS}
            for j in range(run.N_RESAMPLE):
                train, test = run.split(fams[f], f, n, j)
                if which == "v2c":
                    learner.SET_RULE = "v2c"
                    mod, _ = learner.learn(train, KB(), "uniform")
                    v3m = to_v3(mod) if mod else None
                    if mod:
                        mism += sum(learner.accepts(mod, m) != ecert.accepts(v3m, m) for m in test)
                else:
                    v3m, _ = learner3.learn3(train, E, which)
                if v3m is None:
                    mass["abstain"] += 1.0
                    continue
                for m in test:
                    if not ecert.accepts(v3m, m):
                        mass[diag(v3m, m)] += 1.0 / len(test)
            per_n[n] = {c: v / run.N_RESAMPLE for c, v in mass.items()}
        pooled = {c: sum(per_n[n][c] for n in stats.GRID) / len(stats.GRID) for c in CATS}
        tot = sum(pooled.values())
        sh = lambda cs, den: (sum(pooled[c] for c in cs) / den) if den > 0 else 0.0
        out[f] = {"per_n": per_n, "pooled_mass": pooled, "total_missed_mass": tot,
                  "headline_len_plus_both_share": sh(("len", "both"), tot),
                  "strict_len_only_share": sh(("len",), tot),
                  "headline_excl_abstention": sh(("len", "both"), tot - pooled["abstain"]),
                  "shares": {c: sh((c,), tot) for c in CATS}}
    return out, mism


def main():
    cases, outp = sys.argv[1], sys.argv[2]
    fams = data.load_families(cases)
    res = {"prereg": "STAGE0_PREREGISTRATION.md", "families": sorted(fams), "check1": check1(fams)}
    c1 = res["check1"]
    res["check1_summary"] = {"families": len(c1),
                             "v2c_source_LEN_all_rule": sum(v["v2c_source_has_LEN_all_rule"] for v in c1.values()),
                             "v3_source_E_all_rule": sum(v["v3_source_has_E_all_rule"] for v in c1.values()),
                             "field_90_rule": sum(v["has_field_90"] for v in c1.values())}
    res["check2"] = {}
    mism = {}
    for which in ("v2c", "uniform", "freq"):
        r, mm = check2(fams, which)
        res["check2"][{"v2c": "A0_v2c_uniform", "uniform": "A0expr_uniform", "freq": "A0expr_freq"}[which]] = r
        mism[which] = mm
    res["v2c_vs_v3_matcher_mismatches"] = mism["v2c"]
    F = {k: sum(1 for f in fams if v[f]["headline_len_plus_both_share"] < 0.20) for k, v in res["check2"].items()}
    res["F_x_families_below_20pct"] = F
    res["stop"] = F["A0_v2c_uniform"] >= 8 and F["A0expr_uniform"] >= 8
    json.dump(res, open(outp, "w"), indent=1, sort_keys=True)
    print("check1:", res["check1_summary"])
    for f in sorted(fams):
        print("%-10s best %s frac %.2f | v2c LEN %s v3 E %s | shares len+both: v2c %.2f e-uni %.2f e-freq %.2f | abstain v2c %.2f e-uni %.2f" % (
            f, tuple(c1[f]["best_candidate"][:2]) if c1[f]["best_candidate"] else None, c1[f]["best_fraction"],
            c1[f]["v2c_source_has_LEN_all_rule"], c1[f]["v3_source_has_E_all_rule"],
            res["check2"]["A0_v2c_uniform"][f]["headline_len_plus_both_share"], res["check2"]["A0expr_uniform"][f]["headline_len_plus_both_share"],
            res["check2"]["A0expr_freq"][f]["headline_len_plus_both_share"],
            res["check2"]["A0_v2c_uniform"][f]["shares"]["abstain"], res["check2"]["A0expr_uniform"][f]["shares"]["abstain"]))
    print("F_x (families with length/E share < 20%):", F, "matcher mismatches v2c:", mism["v2c"], "STOP:", res["stop"])


if __name__ == "__main__":
    main()
