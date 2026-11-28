#!/usr/bin/env python3
"""Deterministic export of the K bundle (K2, K3, K5) and the placebo P to `proposer-prior/1` (Sonnet 1; PI ruling).

No hand-tuning: every constant is below and frozen by this file's hash; the only inputs are
  obs.jsonl      harness/gate event records of earlier cycles (written by the gate, not by hand)
  taxonomy.json  the frozen feature taxonomy (taxonomy/1): {"features": [...], "K2": [prefix, ...], "K3": [prefix, ...]}
  space.json     the falsifier's proposer-space/1 (template library) of the SOURCE cycle: candidates and their tags are recomputed
                 from it. A record with a non-null tag_error, or a candidate that equals a space text after whitespace
                 normalisation but not byte for byte, is REFUSED (never counted as outside the space).
  --target-space the space the bundle will be used in (K5 placebo texts are drawn from it); default = the source space
Observation record (one JSON object per line):
  {"cycle": 1, "candidate": "<exact text>", "features": ["tag:kind=...", ...],
   "outcome": "pass" | "fail" | "accept" | "reject",   # S1-S6 pass/fail; S7 accept/reject
   "final": true|false,                                 # on the S1-S6 "pass" record of the cycle's accepted candidate
   "deterministic": true|false}                         # a failure that repeated on rerun (K5 only)
Items:
  K2  feature weights over the K2 prefixes; K3 feature weights over the K3 prefixes; both are the SHRUNK lift
      b_f = n_f / |E| (base rate of f among every S1-S6 candidate evaluated, E), a_f = accepted candidates (A, the final
      records) carrying f, w_f = clamp( ((a_f + c*b_f) / (|A| + c)) / b_f ), c = 2, clamp [1/16, 16].
      The accepted-rate is shrunk toward the base rate, so with no accepted candidate (|A| = 0) every weight is exactly 1,
      a feature never accepted gets w <= 1, and a feature never seen is absent (the reader treats it as 1): no feature
      can get weight above 1 without accepted evidence.
  K5  candidate_weights = 1/16 for the exact text of each deterministic S1-S6 failure (soft, never a block).
  K4  NOT representable in proposer-prior/1 (no promotion-rule field): recorded in the ledger as UNREPRESENTED.
  P   five placebos j = 0..4, seed sha256(inputs, j): K2/K3 keep their keys and the weights are permuted by hash order;
      K5 is rebuilt on the same number of OTHER candidate texts drawn from the space by hash order (so its content differs).
      Joint file wording for P: "same size and format ... or shuffled"; the gate uses the median over the 5.
Every record is accounted for in LEDGER.json; counts needed to recompute each weight are stored in the prior file
(extra keys are ignored by a reader of feature_weights and candidate_weights).
  python3 -B -I k_to_prior.py convert --obs obs.jsonl --taxonomy taxonomy.json --space SOURCE_space.json [--target-space TARGET_space.json] --out DIR
  python3 -B -I k_to_prior.py verify  --obs obs.jsonl --taxonomy taxonomy.json --space space.json --out DIR
  python3 -B -I k_to_prior.py --self-test
"""
import argparse, hashlib, json, math, os, sys, tempfile

SCHEMA = "proposer-prior/1"
CLAMP = 16.0
FAIL_WEIGHT = 1.0 / 16.0
SHRINK_C = 2.0  # pseudo-count toward the base rate, fixed before any data (two accepted candidates' worth)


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


def load_space(path):
    """{candidate text: sorted taxonomy tags} for every candidate of the space (first template wins on duplicates).
    Format only: templates with {slot} text; slot values are strings or {"v":..., "tags":[...]}."""
    import itertools
    sp = json.load(open(path, "rb"))
    if sp.get("schema") != "proposer-space/1":
        raise ValueError("space schema must be proposer-space/1")
    out = {}
    for t in sp["templates"]:
        names = sorted(t.get("slots", {}))
        doms = []
        for n in names:
            d = []
            for v in t["slots"][n]:
                d.append((v, []) if isinstance(v, str) else (v["v"], ["tag:" + x for x in v.get("tags", [])]))
            doms.append(d)
        for combo in itertools.product(*doms):
            text, tags = t["text"], []
            for n, (v, tg) in zip(names, combo):
                text = text.replace("{%s}" % n, v)
                tags += tg
            out.setdefault(text, sorted(set(tags)))
    return out


def check_taxonomy(tax):
    pre = tuple(tax["K2"]) + tuple(tax["K3"])
    if set(tax["K2"]) & set(tax["K3"]) or any(a != b and (a.startswith(b) or b.startswith(a)) for a in tax["K2"] for b in tax["K3"]):
        raise ValueError("K2 and K3 prefixes overlap")
    for f in tax["features"]:
        if not f.startswith(pre):
            raise ValueError("taxonomy feature %r is under no K2/K3 prefix" % f)


def check_records(recs, tax, space):
    """Recompute every record's tags from the space; return (in_space_records, outside_count, with_feature_count)."""
    allowed = set(tax["features"])
    norm = lambda t: " ".join(t.split())
    nspace = {}
    for t in space:
        nspace.setdefault(norm(t), t)
    ins, outside, withf = [], 0, 0
    for r in recs:
        if r.get("tag_error") is not None:
            raise ValueError("record has a non-null tag_error (refused, never counted as outside the space): %r" % (r.get("tag_error"),))
        if r["candidate"] not in space and norm(r["candidate"]) in nspace:
            raise ValueError("candidate %r is a near-match (whitespace) of space text %r: refused" % (r["candidate"], nspace[norm(r["candidate"])]))
        tags = sorted(f for f in r["features"] if f.startswith("tag:"))
        if r["candidate"] in space:
            if tags != space[r["candidate"]]:
                raise ValueError("tags of %r differ from the space: %r vs %r" % (r["candidate"], tags, space[r["candidate"]]))
            for f in tags:
                if f not in allowed:
                    raise ValueError("feature %r is not in the taxonomy" % f)
            ins.append(r)
            withf += 1 if tags else 0
        else:
            if tags:
                raise ValueError("candidate outside the space carries features: %r" % r["candidate"])
            outside += 1
    return ins, outside, withf


def weight(a, n, nA, nE):
    b = n / nE
    return round(min(CLAMP, max(1.0 / CLAMP, ((a + SHRINK_C * b) / (nA + SHRINK_C)) / b)), 12)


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
        w[f] = weight(a, n, len(A), len(E))
        counts[f] = [a, n]
    return w, counts, len(A), len(E)


def build(allrecs, tax, space):
    check_taxonomy(tax)
    recs, outside, withf = check_records(allrecs, tax, space)
    seen = {f for r in recs for f in r["features"] if f.startswith("tag:")}
    pre = tuple(tax["K2"]) + tuple(tax["K3"])
    absent = sorted(f for f in seen if not f.startswith(pre))
    if absent:
        raise ValueError("features seen but under no K2/K3 prefix: %r" % absent)
    out, ledger = {}, {"records": len(allrecs), "records_outside_space_contribute_nothing": outside,
                       "records_with_at_least_one_exported_feature": withf, "features_seen_but_not_exported": absent}
    for item in ("K2", "K3"):
        w, c, nA, nE = lifts(recs, tax, tax[item])
        out[item] = {"schema": SCHEMA, "item": item, "feature_weights": w, "candidate_weights": {},
                     "counts_a_n": c, "n_accepted": nA, "n_evaluated": nE, "clamp": CLAMP, "shrink_c": SHRINK_C}
    k5 = {r["candidate"] for r in recs if r["outcome"] == "fail" and r.get("deterministic")}
    out["K5"] = {"schema": SCHEMA, "item": "K5", "feature_weights": {},
                 "candidate_weights": {t: FAIL_WEIGHT for t in sorted(k5)}, "fail_weight": FAIL_WEIGHT}
    s7 = sum(1 for r in recs if r["outcome"] in ("accept", "reject"))  # in-space S7 records (outside ones are counted as outside)
    ledger.update({"S1_S6_records_in_space": sum(1 for r in recs if r["outcome"] in ("pass", "fail")),
                   "final_accepted_in_space": out["K2"]["n_accepted"],
                   "K5_deterministic_failures": len(k5),
                   "S7_records_K4_UNREPRESENTED": s7})
    # independent of the category split: a record that is in the space and S1-S6 must either carry a feature or be
    # counted as feature-free; nothing may be both dropped and unlisted
    ledger["in_space_without_features"] = sum(1 for r in recs if not any(f.startswith("tag:") for f in r["features"]))
    ledger["unaccounted"] = ledger["records"] - outside - ledger["S1_S6_records_in_space"] - s7 \
        + (withf + ledger["in_space_without_features"] - len(recs))  # last term: with-feature + feature-free must equal in-space
    return out, ledger


def placebo(out, seed, space):
    p = {}
    for item, d in out.items():
        q = json.loads(json.dumps(d))
        q["item"] = item + "-P"
        q["placebo_of"] = item
        q.pop("counts_a_n", None)
        keys = sorted(d["feature_weights"])
        order = sorted(keys, key=lambda k: sha(("%s\0%s\0%s" % (seed, item, k)).encode()))
        q["feature_weights"] = dict(zip(keys, [d["feature_weights"][k] for k in order]))
        if item == "K5":
            n = len(d["candidate_weights"])
            others = sorted((t for t in space if t not in d["candidate_weights"]),
                            key=lambda t: sha(("%s\0K5\0%s" % (seed, t)).encode()))[:n]
            q["candidate_weights"] = {t: FAIL_WEIGHT for t in sorted(others)}
            q["shortfall"] = n - len(others)
        p[item] = q
    return p


def fixed_points(out, p):
    r = {}
    for item in ("K2", "K3"):
        k, q = out[item]["feature_weights"], p[item]["feature_weights"]
        r[item] = {"keys": len(k), "same_weight_and_informative": sum(1 for f in k if q[f] == k[f] and k[f] != 1.0),
                   "uninformative_all_weights_1": all(v == 1.0 for v in k.values())}
    return r


def write(dirp, out, ledger, obs_hash, tax_hash, ps):
    os.makedirs(dirp, exist_ok=True)
    files = {}
    for item, d in out.items():
        files["%s_prior.json" % item.lower()] = canon(d)
    fp = {str(j): fixed_points(out, p) for j, p in enumerate(ps)}
    files["LEDGER.json"] = canon(dict(ledger, obs_sha256=obs_hash, taxonomy_sha256=tax_hash, placebo_fixed_points=fp,
                                      script_sha256=sha(open(__file__, "rb").read())))
    for name, text in files.items():
        with open(os.path.join(dirp, name), "w") as f:
            f.write(text)
    for j, p in enumerate(ps):
        pd = os.path.join(dirp, "P%d" % j)
        os.makedirs(pd, exist_ok=True)
        for item, d in p.items():
            with open(os.path.join(pd, "%s_prior.json" % item.lower()), "w") as f:
                f.write(canon(d))
    return {n: sha(t.encode()) for n, t in files.items()}


NP = 5
ALL_ITEMS = ('K2', 'K3', 'K5')


def convert(obs, taxp, spacep, outdir, target_spacep=None, items=ALL_ITEMS):
    """spacep: the SOURCE space (tags the events). target_spacep: the space K will be used in (K5 placebo texts); default = source."""
    recs, oh = load_obs(obs)
    tb = open(taxp, "rb").read()
    tax = json.loads(tb)
    space = load_space(spacep)
    target = load_space(target_spacep) if target_spacep else space
    out, ledger = build(recs, tax, space)
    ledger["items_exported"] = list(items)
    out = {k: v for k, v in out.items() if k in items}
    ledger["source_space_sha256"] = sha(open(spacep, "rb").read())
    ledger["target_space_sha256"] = sha(open(target_spacep or spacep, "rb").read())
    ledger["K5_note"] = "K5 holds exact texts of the source space; across cycles it matches nothing in a different target space (inert by construction)"
    if "K5" in out:
        ledger["K5_entries_present_in_target_space"] = sum(1 for t in out["K5"]["candidate_weights"] if t in target)
    if ledger["unaccounted"]:
        raise ValueError("records not accounted for: %d" % ledger["unaccounted"])
    ps = [placebo(out, sha(oh.encode() + tb + str(j).encode()), target) for j in range(NP)]
    return write(outdir, out, ledger, oh, sha(tb), ps), out


def verify(obs, taxp, spacep, outdir, target_spacep=None, items=ALL_ITEMS):
    """Re-derive everything and compare byte for byte; recompute each weight from its stored counts; check the 5 placebos."""
    tmp = tempfile.mkdtemp(prefix="prior-verify-")
    h, out = convert(obs, taxp, spacep, tmp, target_spacep, items)
    for root, _, fns in os.walk(tmp):
        for n in fns:
            rel = os.path.relpath(os.path.join(root, n), tmp)
            assert open(os.path.join(root, n), "rb").read() == open(os.path.join(outdir, rel), "rb").read(), "differs: " + rel
    for item in ("K2", "K3"):
        d = json.load(open(os.path.join(outdir, "%s_prior.json" % item.lower())))
        for f, (a, n) in d["counts_a_n"].items():
            assert weight(a, n, d["n_accepted"], d["n_evaluated"]) == d["feature_weights"][f], f
            assert d["n_accepted"] > 0 or d["feature_weights"][f] == 1.0, "weight above 1 without accepted evidence"
        for j in range(NP):
            P = json.load(open(os.path.join(outdir, "P%d" % j, "%s_prior.json" % item.lower())))
            assert sorted(P["feature_weights"]) == sorted(d["feature_weights"])
            assert sorted(P["feature_weights"].values()) == sorted(d["feature_weights"].values())
    K5 = {"candidate_weights": {}}
    if "K5" in items:
        K5 = json.load(open(os.path.join(outdir, "k5_prior.json")))
        for j in range(NP):
            P5 = json.load(open(os.path.join(outdir, "P%d" % j, "k5_prior.json")))
            assert not (set(P5["candidate_weights"]) & set(K5["candidate_weights"])), "P K5 overlaps K5"
            assert len(P5["candidate_weights"]) + P5["shortfall"] == len(K5["candidate_weights"])
    else:
        assert not os.path.exists(os.path.join(outdir, "k5_prior.json")), "K5 written although not requested"
    L = json.load(open(os.path.join(outdir, "LEDGER.json")))
    assert L["unaccounted"] == 0 and L["features_seen_but_not_exported"] == []
    return "verify: ok (%d K2 + %d K3 features, %d K5 entries, %d S7 records unrepresented, %d placebos, %d records outside the space)" % (
        len(json.load(open(os.path.join(outdir, "k2_prior.json")))["feature_weights"]),
        len(json.load(open(os.path.join(outdir, "k3_prior.json")))["feature_weights"]),
        len(K5["candidate_weights"]), L["S7_records_K4_UNREPRESENTED"], NP, L["records_outside_space_contribute_nothing"])


def self_test():
    d = tempfile.mkdtemp(prefix="prior-selftest-")
    tax = {"features": ["tag:site=early", "tag:site=late", "tag:field=enum", "tag:field=length", "tag:kind=enum-add", "tag:kind=range-relax"],
           "K2": ["tag:site=", "tag:field="], "K3": ["tag:kind="]}
    sp = {"schema": "proposer-space/1", "templates": [
        {"id": "A", "text": "A({s},{f},{k})", "slots": {
            "s": [{"v": "e", "tags": ["site=early"]}, {"v": "l", "tags": ["site=late"]}],
            "f": [{"v": "n", "tags": ["field=enum"]}, {"v": "x", "tags": ["field=length"]}],
            "k": [{"v": "a", "tags": ["kind=enum-add"]}, {"v": "r", "tags": ["kind=range-relax"]}]}}]}
    tp, op, spp = (os.path.join(d, n) for n in ("tax.json", "obs.jsonl", "space.json"))
    open(tp, "w").write(json.dumps(tax)); open(spp, "w").write(json.dumps(sp))
    space = load_space(spp)
    def rec(c, o, fin=False, det=False):
        return {"cycle": 1, "candidate": c, "features": space.get(c, []), "outcome": o, "final": fin, "deterministic": det}
    recs = [rec("A(e,n,a)", "pass", True), rec("A(l,x,r)", "fail", False, True), rec("A(l,n,r)", "fail"),
            rec("A(e,x,a)", "fail", False, True), rec("A(e,n,a)", "accept"), rec("outside-cycle1-rule", "fail", False, True)]
    open(op, "w").write("\n".join(json.dumps(r) for r in recs) + "\n")
    h1, out = convert(op, tp, spp, os.path.join(d, "o1"))
    h2, _ = convert(op, tp, spp, os.path.join(d, "o2"))
    assert h1 == h2, "not deterministic"
    k2 = out["K2"]["feature_weights"]
    assert k2["tag:site=early"] > 1 > k2["tag:site=late"], k2
    assert set(out["K5"]["candidate_weights"]) == {"A(l,x,r)", "A(e,x,a)"}
    L = json.load(open(os.path.join(d, "o1", "LEDGER.json")))
    assert L["records_outside_space_contribute_nothing"] == 1 and L["unaccounted"] == 0
    P0 = json.load(open(os.path.join(d, "o1", "P0", "k5_prior.json")))
    K5 = json.load(open(os.path.join(d, "o1", "k5_prior.json")))
    assert set(P0["candidate_weights"]).isdisjoint(K5["candidate_weights"]), "K5 placebo equals K5"
    print(verify(op, tp, spp, os.path.join(d, "o1")))
    # shrinkage: unseen feature is absent (neutral), a feature evaluated but never accepted never gets w > 1,
    # and with no accepted candidate every weight is exactly 1
    assert "tag:kind=range-relax" in out["K3"]["feature_weights"] and out["K3"]["feature_weights"]["tag:kind=range-relax"] <= 1.0
    assert weight(0, 3, 0, 10) == 1.0 and weight(0, 1, 5, 10) < 1.0 and weight(1, 1, 1, 100) <= CLAMP
    noacc = [dict(r, final=False) for r in recs]
    open(op, "w").write("\n".join(json.dumps(r) for r in noacc) + "\n")
    _, o0 = convert(op, tp, spp, os.path.join(d, "o0"))
    assert all(w == 1.0 for it in ("K2", "K3") for w in o0[it]["feature_weights"].values()), "weight != 1 with no accepted evidence"
    open(op, "w").write("\n".join(json.dumps(r) for r in recs) + "\n")
    _, o2 = convert(op, tp, spp, os.path.join(d, "o6"), None, ("K2", "K3"))
    assert set(o2) == {"K2", "K3"} and not os.path.exists(os.path.join(d, "o6", "k5_prior.json"))
    print(verify(op, tp, spp, os.path.join(d, "o6"), None, ("K2", "K3")))
    for name, mut in (("wrong tags", dict(recs[0], features=["tag:site=late"])),
                      ("unknown feature", dict(recs[0], features=["tag:unknown"])),
                      ("tags outside space", dict(recs[5], features=["tag:site=early"]))):
        open(op, "w").write(json.dumps(mut) + "\n")
        try:
            convert(op, tp, spp, os.path.join(d, "o3"))
            raise SystemExit(name + " accepted")
        except ValueError:
            pass
    for name, mut in (("tag_error", dict(recs[0], tag_error="candidate not found")),
                      ("near match", dict(recs[0], candidate="A(e,n,a) ", features=[]))):
        open(op, "w").write(json.dumps(mut) + "\n")
        try:
            convert(op, tp, spp, os.path.join(d, "o4"))
            raise SystemExit(name + " accepted")
        except ValueError:
            pass
    open(op, "w").write("\n".join(json.dumps(r) for r in recs) + "\n")
    tgt = os.path.join(d, "target.json")
    open(tgt, "w").write(json.dumps({"schema": "proposer-space/1", "templates": [
        {"id": "B", "text": "B({z})", "slots": {"z": [{"v": "%d" % i, "tags": ["kind=enum-add"]} for i in range(9)]}}]}))
    _, o5 = convert(op, tp, spp, os.path.join(d, "o5"), tgt)
    L5 = json.load(open(os.path.join(d, "o5", "LEDGER.json")))
    assert L5["K5_entries_present_in_target_space"] == 0
    assert all(t.startswith("B(") for t in json.load(open(os.path.join(d, "o5", "P0", "k5_prior.json")))["candidate_weights"])
    print(verify(op, tp, spp, os.path.join(d, "o5"), tgt))
    badtax = dict(tax, features=tax["features"] + ["tag:orphan=1"])
    try:
        check_taxonomy(badtax); raise SystemExit("orphan taxonomy feature accepted")
    except ValueError:
        pass
    print("k_to_prior self-test: ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", choices=["convert", "verify"])
    ap.add_argument("--obs"); ap.add_argument("--taxonomy"); ap.add_argument("--space", help="source space (tags the events)"); ap.add_argument("--target-space"); ap.add_argument("--items", default="K2,K3,K5", help="K2,K3,K5 (knockout: K2,K3)"); ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
    elif a.cmd == "convert":
        h, _ = convert(a.obs, a.taxonomy, a.space, a.out, a.target_space, tuple(a.items.split(',')))
        print(json.dumps(h, indent=1, sort_keys=True))
    elif a.cmd == "verify":
        print(verify(a.obs, a.taxonomy, a.space, a.out, a.target_space, tuple(a.items.split(','))))
    else:
        ap.error("command needed")
