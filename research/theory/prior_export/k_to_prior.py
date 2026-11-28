#!/usr/bin/env python3
"""Deterministic export of the K bundle (K2, K3, K5) and the placebo P to `proposer-prior/1` (Sonnet 1; PI ruling).

No hand-tuning: every constant is below and frozen by this file's hash; the only inputs are
  obs.jsonl      harness/gate event records of earlier cycles (written by the gate, not by hand)
  taxonomy.json  the fixed feature taxonomy the space uses: {"features": [...], "K2": [prefix, ...], "K3": [prefix, ...]}
Observation record (one JSON object per line):
  {"cycle": 1, "candidate": "<exact text>", "features": ["tag:kind=...", ...],
   "outcome": "pass" | "fail" | "accept" | "reject",   # S1-S6 pass/fail; S7 accept/reject
   "final": true|false,                                 # on the S1-S6 "pass" record of the cycle's accepted candidate
   "deterministic": true|false}                         # a failure that repeated on rerun (K5 only)
Items:
  K2  feature weights over the K2 prefixes; K3 feature weights over the K3 prefixes; both are the smoothed lift
      w_f = clamp( p_A(f) / p_E(f) ), p_A(f) = (a_f + 1)/(|A| + 2) over accepted candidates A (final records),
      p_E(f) = (n_f + 1)/(|E| + 2) over every S1-S6 candidate evaluated E, clamp to [1/16, 16].
  K5  candidate_weights = 1/16 for the exact text of each deterministic S1-S6 failure (soft, never a block).
  K4  NOT representable in proposer-prior/1 (no promotion-rule field): recorded in the ledger as UNREPRESENTED.
  P   the same keys with the weights permuted by a fixed hash order (same size, same format, wrong content).
Every record is accounted for in LEDGER.json; counts needed to recompute each weight are stored in the prior file
(extra keys are ignored by a reader of feature_weights and candidate_weights).
  python3 -B -I k_to_prior.py convert --obs obs.jsonl --taxonomy taxonomy.json --out DIR
  python3 -B -I k_to_prior.py verify  --obs obs.jsonl --taxonomy taxonomy.json --out DIR
  python3 -B -I k_to_prior.py --self-test
"""
import argparse, hashlib, json, math, os, sys, tempfile

SCHEMA = "proposer-prior/1"
CLAMP = 16.0
FAIL_WEIGHT = 1.0 / 16.0
ALPHA = 1  # Laplace


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":")) + "\n"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_obs(path):
    recs = []
    with open(path, "rb") as f:
        raw = f.read()
    for i, line in enumerate(raw.decode().splitlines(), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("outcome") not in ("pass", "fail", "accept", "reject"):
            raise ValueError("line %d: bad outcome" % i)
        if not isinstance(r.get("features"), list) or not isinstance(r.get("candidate"), str):
            raise ValueError("line %d: features/candidate missing" % i)
        recs.append(r)
    return recs, sha(raw)


def lifts(recs, tax, prefixes):
    allowed = set(tax["features"])
    E = [r for r in recs if r["outcome"] in ("pass", "fail")]
    A = [r for r in recs if r.get("final") and r["outcome"] == "pass"]
    for r in E + A:
        for f in r["features"]:
            if f not in allowed:
                raise ValueError("feature %r is not in the taxonomy (never dropped silently)" % f)
    feats = sorted({f for r in E for f in r["features"] if f.startswith(tuple(prefixes))})
    w, counts = {}, {}
    for f in feats:
        a = sum(1 for r in A if f in r["features"])
        n = sum(1 for r in E if f in r["features"])
        pa = (a + ALPHA) / (len(A) + 2 * ALPHA)
        pe = (n + ALPHA) / (len(E) + 2 * ALPHA)
        w[f] = round(min(CLAMP, max(1.0 / CLAMP, pa / pe)), 12)
        counts[f] = [a, n]
    return w, counts, len(A), len(E)


def build(recs, tax):
    out, ledger = {}, {"records": len(recs)}
    for item in ("K2", "K3"):
        w, c, nA, nE = lifts(recs, tax, tax[item])
        out[item] = {"schema": SCHEMA, "item": item, "feature_weights": w, "candidate_weights": {},
                     "counts_a_n": c, "n_accepted": nA, "n_evaluated": nE, "clamp": CLAMP, "alpha": ALPHA}
    k5 = {r["candidate"] for r in recs if r["outcome"] == "fail" and r.get("deterministic")}
    out["K5"] = {"schema": SCHEMA, "item": "K5", "feature_weights": {},
                 "candidate_weights": {t: FAIL_WEIGHT for t in sorted(k5)}, "fail_weight": FAIL_WEIGHT}
    s7 = sum(1 for r in recs if r["outcome"] in ("accept", "reject"))
    ledger.update({"S1_S6_records_used_by_K2_K3": sum(1 for r in recs if r["outcome"] in ("pass", "fail")),
                   "final_accepted_used_by_K2_K3": out["K2"]["n_accepted"],
                   "K5_deterministic_failures": len(k5),
                   "S7_records_K4_UNREPRESENTED": s7})
    ledger["unaccounted"] = ledger["records"] - ledger["S1_S6_records_used_by_K2_K3"] - s7
    return out, ledger


def placebo(out, seed):
    p = {}
    for item, d in out.items():
        q = json.loads(json.dumps(d))
        q["item"] = item + "-P"
        for field in ("feature_weights", "candidate_weights"):
            keys = sorted(d[field])
            order = sorted(keys, key=lambda k: sha(("%s\0%s\0%s" % (seed, item, k)).encode()))
            vals = [d[field][k] for k in order]  # same multiset, assigned by hash rank to the sorted keys
            q[field] = dict(zip(keys, vals))
        q.pop("counts_a_n", None)
        q["placebo_of"] = item
        p[item] = q
    return p


def write(dirp, out, ledger, obs_hash, tax_hash, pdir_out):
    os.makedirs(dirp, exist_ok=True)
    files = {}
    for item, d in out.items():
        name = "%s_prior.json" % item.lower()
        files[name] = canon(d)
    files["LEDGER.json"] = canon(dict(ledger, obs_sha256=obs_hash, taxonomy_sha256=tax_hash,
                                      script_sha256=sha(open(__file__, "rb").read())))
    for name, text in files.items():
        with open(os.path.join(dirp, name), "w") as f:
            f.write(text)
    pd = os.path.join(dirp, "P")
    os.makedirs(pd, exist_ok=True)
    for item, d in pdir_out.items():
        with open(os.path.join(pd, "%s_prior.json" % item.lower()), "w") as f:
            f.write(canon(d))
    return {n: sha(t.encode()) for n, t in files.items()}


def convert(obs, taxp, outdir):
    recs, oh = load_obs(obs)
    tb = open(taxp, "rb").read()
    tax = json.loads(tb)
    out, ledger = build(recs, tax)
    if ledger["unaccounted"]:
        raise ValueError("records not accounted for: %d" % ledger["unaccounted"])
    seed = sha(oh.encode() + tb)  # the placebo seed is a function of the inputs, never chosen
    return write(outdir, out, ledger, oh, sha(tb), placebo(out, seed)), out


def verify(obs, taxp, outdir):
    """Re-derive everything and compare byte for byte; recompute each weight from its stored counts; check P."""
    tmp = tempfile.mkdtemp(prefix="prior-verify-")
    h, out = convert(obs, taxp, tmp)
    for n in sorted(os.listdir(tmp)):
        p = os.path.join(tmp, n)
        if os.path.isfile(p):
            assert open(p, "rb").read() == open(os.path.join(outdir, n), "rb").read(), "differs: " + n
    for item in ("K2", "K3"):
        d = json.load(open(os.path.join(outdir, "%s_prior.json" % item.lower())))
        for f, (a, n) in d["counts_a_n"].items():
            w = round(min(CLAMP, max(1.0 / CLAMP, ((a + 1) / (d["n_accepted"] + 2)) / ((n + 1) / (d["n_evaluated"] + 2)))), 12)
            assert w == d["feature_weights"][f], f
            assert 0 < w < math.inf
        P = json.load(open(os.path.join(outdir, "P", "%s_prior.json" % item.lower())))
        assert sorted(P["feature_weights"]) == sorted(d["feature_weights"])
        assert sorted(P["feature_weights"].values()) == sorted(d["feature_weights"].values())
    K5, P5 = (json.load(open(os.path.join(outdir, x))) for x in ("k5_prior.json", "P/k5_prior.json"))
    assert sorted(P5["candidate_weights"]) == sorted(K5["candidate_weights"])
    L = json.load(open(os.path.join(outdir, "LEDGER.json")))
    assert L["unaccounted"] == 0
    return "verify: ok (%d K2 + %d K3 features, %d K5 entries, %d S7 records unrepresented)" % (
        len(json.load(open(os.path.join(outdir, "k2_prior.json")))["feature_weights"]),
        len(json.load(open(os.path.join(outdir, "k3_prior.json")))["feature_weights"]),
        len(K5["candidate_weights"]), L["S7_records_K4_UNREPRESENTED"])


def self_test():
    d = tempfile.mkdtemp(prefix="prior-selftest-")
    tax = {"features": ["tag:site=early", "tag:site=late", "tag:field=enum", "tag:field=len", "tag:kind=accept", "tag:kind=range"],
           "K2": ["tag:site=", "tag:field="], "K3": ["tag:kind="]}
    recs = [
        {"cycle": 1, "candidate": "c%d" % i, "features": f, "outcome": o, "final": fin, "deterministic": det}
        for i, (f, o, fin, det) in enumerate([
            (["tag:site=early", "tag:field=enum", "tag:kind=accept"], "pass", True, False),
            (["tag:site=late", "tag:field=len", "tag:kind=range"], "fail", False, True),
            (["tag:site=late", "tag:field=enum", "tag:kind=range"], "fail", False, False),
            (["tag:site=early", "tag:field=len", "tag:kind=accept"], "fail", False, True)])]
    recs.append({"cycle": 1, "candidate": "c0", "features": ["tag:kind=accept"], "outcome": "accept", "final": False})
    tp, op = os.path.join(d, "tax.json"), os.path.join(d, "obs.jsonl")
    open(tp, "w").write(json.dumps(tax))
    open(op, "w").write("\n".join(json.dumps(r) for r in recs) + "\n")
    h1, out = convert(op, tp, os.path.join(d, "o1"))
    h2, _ = convert(op, tp, os.path.join(d, "o2"))
    assert h1 == h2, "not deterministic"
    k2 = out["K2"]["feature_weights"]
    assert k2["tag:site=early"] > 1 > k2["tag:site=late"], k2  # the accepted candidate's features are favoured
    assert set(out["K5"]["candidate_weights"]) == {"c1", "c3"}
    assert all(0 < w < math.inf for it in out.values() for w in list(it["feature_weights"].values()) + list(it["candidate_weights"].values()))
    print(verify(op, tp, os.path.join(d, "o1")))
    bad = dict(recs[0], features=["tag:unknown"])
    open(op, "w").write(json.dumps(bad) + "\n")
    try:
        convert(op, tp, os.path.join(d, "o3"))
        raise SystemExit("unknown feature accepted")
    except ValueError:
        pass
    print("k_to_prior self-test: ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", choices=["convert", "verify"])
    ap.add_argument("--obs"); ap.add_argument("--taxonomy"); ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
    elif a.cmd == "convert":
        h, _ = convert(a.obs, a.taxonomy, a.out)
        print(json.dumps(h, indent=1, sort_keys=True))
    elif a.cmd == "verify":
        print(verify(a.obs, a.taxonomy, a.out))
    else:
        ap.error("command needed")
