#!/usr/bin/env python3
"""E11 exploratory (not pre-registered): (a) adaptive U1 and run-mixed U1 vs U3-run, (b) where parameter bits go,
(c) family-level win counts of U3-run vs A1."""
import sys, json, math, collections, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import e11_eval as E

data = E.load()
toks = {f: [t for (_, t, _, _) in v] for f, v in data.items()}
S = json.load(open(E.R / "e11_units.json"))["families"]


def u1_adapt(seq, model, kappa, run_mix=False):
    cnt = [collections.Counter() for _ in range(3)]; n = [0, 0, 0]; bits = 0.0; prev = None
    for o, t in enumerate(seq):
        b = E.bucket(o)
        p = (cnt[b][t] + kappa * E.u1_p(model, o, t)) / (n[b] + kappa)
        if run_mix and prev is not None:
            p = 0.5 * p + 0.5 * (1.0 if t == prev else 0.0)
        bits -= math.log2(p); cnt[b][t] += 1; n[b] += 1; prev = t
    return bits


res = collections.defaultdict(dict)
for f in sorted(toks):
    train = [t for g, s in toks.items() if g != f for t in s]
    m = E.u1_probs(E.u1_fit(train), S[f]["hyper"]["U1"])
    offs = sum(len(t) for t in toks[f])
    for kappa in (4, 16, 64):
        res[f]["U1ad%d" % kappa] = sum(u1_adapt(t, m, kappa) for t in toks[f]) / offs
        res[f]["U1run%d" % kappa] = sum(u1_adapt(t, m, kappa, True) for t in toks[f]) / offs
macro = {k: sum(res[f][k] for f in res) / len(res) for k in res[next(iter(res))]}
# parameter bits by token kind
pk = collections.Counter(); tk = collections.Counter()
for line in open(E.R / "e1_probe.jsonl"):
    r = json.loads(line)
    st, p = r["base"].split("|")[:2]
    acc = set()
    for k, bm in r["outcomes"].items():
        a, q, _ = k.split("|", 2)
        if a == "identified" and q == p:
            acc |= E.bits(bm)
    t, pb, _ = E.tokenize(acc, r["orig"])
    kind = t[0]
    pk[kind] += pb; tk[kind] += 1
wins_run_A1 = sum(S[f]["U3-run"] < S[f]["A1"] for f in S)
wins_run_U3 = sum(S[f]["U3-run"] < S[f]["U3"] for f in S)
out = {"macro": macro, "param_bits_by_kind": dict(pk), "token_counts": dict(tk),
       "U3run<A1_families": wins_run_A1, "U3run<U3_families": wins_run_U3, "per_family": res}
json.dump(out, open(E.R / "e11_explore.json", "w"), indent=1)
print({k: round(v, 3) for k, v in macro.items()})
print("param bits by kind", {k: round(v) for k, v in pk.items()}, "tokens", dict(tk))
print("U3-run<A1 on", wins_run_A1, "; U3-run<U3 on", wins_run_U3, "of", len(S))
