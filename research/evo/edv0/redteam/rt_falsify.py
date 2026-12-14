#!/usr/bin/env python3
"""Red-team falsifiers for structure profiles (dev-only, record-only, keyless). Two tests proposed on issue #392 (Q3):

  source-disjoint  Groups the target's positives by an independent-source key, then for each group g infers a profile
                   (structure.struct0.infer) on the positives outside g plus half the negatives (payload-hash halves), and
                   scores recall on g's positives and false positives on the other half of the negatives. Recall gets an exact one-sided lower bound (Clopper-Pearson) at alpha/m, with
                   m the number of groups that have positives (Bonferroni). A profile that fits its own source and fails a
                   disjoint one has learned the generator, not the protocol. Group keys:
                     generator  the row's producer: parity case file vs spec_gen.py vs anything else
                     stem       the parity case id without its last component (the /whole, /bytes, /half variants of one case)
  ignored-bytes    For each row, writes variants that change only bytes the profile's conjunction never reads (and keep the
                   length), so every predicate keeps its truth value (checked here). Replay the variants through the built
                   detector; `compare` reports every decision that flips. A flip falsifies the claim that the profile describes
                   what the detector reads.

Evaluation-side only: this tool reads the rows' `source` to form groups. It is never imported by the engine, the adapter or an
operator, and its output never goes back to them. It refuses the same paths as struct0 (holdout, sealed, pool files), and a
target must be on the declared burned list (--targets).

  python3 -B rt_falsify.py source-disjoint --traffic DEV.jsonl --targets burned.json --target T [--group generator|stem]
  python3 -B rt_falsify.py ignored-bytes --traffic DEV.jsonl --structure S.json --out VARIANTS.jsonl [--per-row 4]
  python3 -B rt_falsify.py compare --base BASE.jsonl --variants VARIANTS.jsonl --replayed REPLAYED.jsonl
        BASE / REPLAYED: one JSON object per line with input_id and label (the detector's answer)
  python3 -B rt_falsify.py --self-test
Standard library only."""
import argparse
import hashlib
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from structure import struct0 as S  # noqa: E402

ALPHA = 0.05
GROUPS = ("generator", "stem")


def load_rows_with_source(path):
    """Rows with the keys struct0 reads plus `source` (needed for grouping here only). Same refused paths as struct0."""
    S.refuse_path(path)
    if hasattr(S, "allowed_traffic"):  # struct0's hard traffic allowlist, once it has one
        S.allowed_traffic(path)
    out = []
    with open(path) as f:
        for ln in f:
            if ln.strip():
                r = json.loads(ln)
                d = {k: r[k] for k in S.KEEP_KEYS if k in r}
                d["input_id"] = r.get("input_id")
                d["source"] = r.get("source") or ""
                out.append(d)
    return out


def group_of(row, how):
    src = row.get("source") or ""
    if how == "generator":
        if " id=" in src and "cases.json" in src:
            return "parity_cases"
        return src.split(" ", 1)[0] if src else "unknown"
    if how == "stem":
        if " id=" in src:
            return src.rsplit(" id=", 1)[1].rsplit("/", 1)[0]
        return "generated:" + src.split(",", 1)[0]
    raise ValueError(how)


def _binom_cdf(k, n, p):
    """P(X <= k), X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def cp_lower(hit, n, alpha):
    """Exact one-sided lower bound on a binomial rate (Clopper-Pearson): the largest p with P(X >= hit | p) <= alpha."""
    if n == 0 or hit == 0:
        return 0.0
    lo, hi = 0.0, hit / n
    for _ in range(60):
        mid = (lo + hi) / 2
        if 1 - _binom_cdf(hit - 1, n, mid) > alpha:
            hi = mid
        else:
            lo = mid
    return round(lo, 4)


def _neg_half(row):
    """Negatives are split in two halves by payload hash (byte-identical rows share a half), independent of the positive groups:
    training sees half 0, false positives are counted on half 1. Holding negatives out by source would empty the training
    negatives, since nearly all of them come from one file."""
    return int(hashlib.sha256(("neg:" + row["transport"] + ":" + S.message(row).hex()).encode()).hexdigest(), 16) % 2


def source_disjoint(rows, target, how="generator"):
    """Per group g with positives: infer outside g, score inside g. Returns a summary with counts and Bonferroni bounds."""
    pos = [r for r in rows if r["label"] == target]
    neg = [r for r in rows if r["label"] != target]
    gs = sorted({group_of(r, how) for r in pos})
    m = len(gs)
    out = []
    for g in gs:
        ptr = [r for r in pos if group_of(r, how) != g]
        pte = [r for r in pos if group_of(r, how) == g]
        ntr = [r for r in neg if _neg_half(r) == 0]
        nte = [r for r in neg if _neg_half(r) == 1]
        row = {"group": hashlib.sha256(g.encode()).hexdigest()[:10], "n_train_pos": len(ptr), "n_test_pos": len(pte),
               "n_test_neg": len(nte)}
        b = S.infer(ptr, ntr) if ptr else {"abstain": "no_training_positives"}
        if b.get("abstain"):
            row.update(abstain=b["abstain"], recall=[0, len(pte)])
        else:
            hit = sum(1 for r in pte if S.match_conj(b["conjunction"], r))
            fp = sum(1 for r in nte if S.match_conj(b["conjunction"], r))
            row.update(abstain=None, recall=[hit, len(pte)], neg_fp=[fp, len(nte)], conj_len=len(b["conjunction"]),
                       recall_lower=cp_lower(hit, len(pte), ALPHA / max(m, 1)))
        out.append(row)
    hit = sum(r["recall"][0] for r in out)
    tot = sum(r["recall"][1] for r in out)
    return {"target_sha": hashlib.sha256(target.encode()).hexdigest()[:10], "group_by": how, "groups": m,
            "alpha": ALPHA, "bonferroni_alpha": ALPHA / max(m, 1), "pooled_recall": [hit, tot], "per_group": out}


def read_offsets(conj, m):
    """Byte offsets of message m that some predicate of conj reads (length predicates read only the length)."""
    ks = set()
    for p in conj:
        k = p["pred"]
        if k in ("const", "enum"):
            ks.add(p["offset"])
        elif k == "prefix":
            ks.update(range(len(p["hex"]) // 2))
        elif k == "length_field":
            r = S.read_field(m, p["offset"], p.get("width", 1), p["order"])
            end = r[1] if r else p["offset"] + p.get("width", 1)
            ks.update(range(p["offset"], end))
    return ks


def ignored_byte_variants(rows, conj, per_row=4, seed=0):
    """Variants changing only unread bytes (same length). Asserts every predicate keeps its truth value."""
    out = []
    for r in rows:
        m = S.message(r)
        free = [k for k in range(len(m)) if k not in read_offsets(conj, m)]
        if not free:
            continue
        rnd = random.Random("%d:%s:%s" % (seed, r["transport"], m.hex()))
        for j in range(per_row):
            b = bytearray(m)
            for k in rnd.sample(free, min(len(free), max(1, len(free) // 2))):
                b[k] = (b[k] + rnd.randrange(1, 256)) % 256
            v = {"input_id": "%s~ib%d" % (r["input_id"], j), "transport": r["transport"], "hex": bytes(b).hex(),
                 "rt_parent": r["input_id"]}
            for p in conj:
                assert S.holds(p, r["transport"], m) == S.holds(p, v["transport"], bytes(b)), (p, j)
            out.append(v)
    return out


def compare(base, variants, replayed):
    """base/replayed: {input_id: label}; variants: rows with rt_parent. Returns counts and the flipped ids."""
    flips = [v["input_id"] for v in variants if v["input_id"] in replayed and v["rt_parent"] in base
             and replayed[v["input_id"]] != base[v["rt_parent"]]]
    seen = sum(1 for v in variants if v["input_id"] in replayed and v["rt_parent"] in base)
    return {"variants_compared": seen, "flips": len(flips), "falsified": bool(flips), "flipped_ids": flips[:50]}


# ---- self-test -------------------------------------------------------------------------------------------------------------

def _synthetic():
    """Two made-up generators for one label: generator A always puts 0x41 at offset 5 (a source byte), B puts random bytes.
    Half the negatives (another protocol) share the magic, so the magic alone does not separate, and a profile trained on one
    generator picks that generator's bytes."""
    rnd = random.Random(3)
    rows = []
    for i in range(16):
        tail = bytes(rnd.randrange(256) for _ in range(10))
        a = b"\xab\xcd\x01\x00\x00\x41" + tail
        rows.append({"input_id": "a%d" % i, "transport": "tcp", "hex": a.hex(), "label": "PX", "source": "genA x, y"})
    for i in range(6):
        tail = bytes(rnd.randrange(256) for _ in range(11))
        b = b"\xab\xcd\x02\x00\x00" + tail
        rows.append({"input_id": "b%d" % i, "transport": "tcp", "hex": b.hex(), "label": "PX",
                     "source": "protocol-detector z migration/fixtures/cases.json (sha256 0) id=stream/9-px/whole"})
    for i in range(40):
        n = (b"\xab\xcd" if i % 2 else b"") + bytes(rnd.randrange(256) for _ in range(rnd.randrange(4, 20)))
        rows.append({"input_id": "n%d" % i, "transport": "tcp", "hex": n.hex(), "label": "!unknown",
                     "source": "protocol-detector z migration/fixtures/cases.json (sha256 0) id=stream/%d-neg/whole" % i})
    return rows


def self_test():
    rows = _synthetic()
    sd = source_disjoint(rows, "PX", "generator")
    assert sd["groups"] == 2, sd
    by = {r["n_test_pos"]: r for r in sd["per_group"]}
    # Trained on generator A only (16 rows), the 0x41 source byte and the 01 version byte are learned: B rows fail.
    assert by[6]["recall"][0] < 6, by[6]
    # Trained on B only (6 rows): magic plus version 02; A rows fail on the version byte.
    assert by[16]["recall"][0] < 16, by[16]
    assert 0 <= by[6].get("recall_lower", 0) <= 1
    assert abs(cp_lower(10, 10, 0.05) - 0.05 ** 0.1) < 1e-3, cp_lower(10, 10, 0.05)
    st = source_disjoint(rows, "PX", "stem")
    assert st["groups"] >= 2
    # ignored-bytes: predicates keep their truth value, and a detector reading only the magic never flips.
    pos = [r for r in rows if r["label"] == "PX"]
    conj = [{"pred": "transport", "values": ["tcp"]}, {"pred": "const", "offset": 0, "values": [0xab]},
            {"pred": "const", "offset": 1, "values": [0xcd]}, {"pred": "len_min", "value": 15}]
    vs = ignored_byte_variants(pos, conj, per_row=3)
    assert vs and all(bytes.fromhex(v["hex"])[:2] == b"\xab\xcd" for v in vs)
    det = lambda h: "PX" if bytes.fromhex(h)[:2] == b"\xab\xcd" else "!unknown"  # noqa: E731
    base = {r["input_id"]: det(r["hex"]) for r in pos}
    assert compare(base, vs, {v["input_id"]: det(v["hex"]) for v in vs})["flips"] == 0
    # A detector that also reads offset 5 (not in the profile) is caught.
    det5 = lambda h: "PX" if bytes.fromhex(h)[:2] == b"\xab\xcd" and bytes.fromhex(h)[5] in (0x41, 0) else "!unknown"  # noqa: E731
    base5 = {r["input_id"]: det5(r["hex"]) for r in pos}
    assert compare(base5, vs, {v["input_id"]: det5(v["hex"]) for v in vs})["falsified"]
    for p in ("/x/traffic_holdout.jsonl", "/mnt/project-files/edv0/dev_traffic_full/traffic_dev.jsonl"):
        try:
            load_rows_with_source(p)
            raise AssertionError("not refused: " + p)
        except S.Refused:
            pass
    print("rt_falsify self-test: ok")
    return 0


def _read_labels(path):
    S.refuse_path(path)
    with open(path) as f:
        return {d["input_id"]: d["label"] for d in (json.loads(x) for x in f if x.strip())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=("source-disjoint", "ignored-bytes", "compare"))
    ap.add_argument("--traffic")
    ap.add_argument("--targets")
    ap.add_argument("--target")
    ap.add_argument("--group", choices=GROUPS, default="generator")
    ap.add_argument("--structure")
    ap.add_argument("--per-row", type=int, default=4)
    ap.add_argument("--out")
    ap.add_argument("--base")
    ap.add_argument("--variants")
    ap.add_argument("--replayed")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    try:
        if a.cmd == "source-disjoint":
            if not (a.traffic and a.targets and a.target):
                ap.error("source-disjoint needs --traffic, --targets and --target")
            if a.target not in S.load_targets(a.targets):
                print("rt_falsify: refused target (not on the declared burned list)", file=sys.stderr)
                return 2
            res = source_disjoint(load_rows_with_source(a.traffic), a.target, a.group)
        elif a.cmd == "ignored-bytes":
            if not (a.traffic and a.structure and a.out):
                ap.error("ignored-bytes needs --traffic, --structure and --out")
            S.refuse_path(a.out)
            with open(a.structure) as f:
                s = json.load(f)
            rows = load_rows_with_source(a.traffic)
            vs = ignored_byte_variants(rows, s["conjunction"], a.per_row)
            with open(a.out, "w") as f:
                for v in vs:
                    f.write(json.dumps(v, sort_keys=True) + "\n")
            res = {"rows": len(rows), "variants": len(vs)}
        elif a.cmd == "compare":
            if not (a.base and a.variants and a.replayed):
                ap.error("compare needs --base, --variants and --replayed")
            S.refuse_path(a.variants)
            with open(a.variants) as f:
                vs = [json.loads(x) for x in f if x.strip()]
            res = compare(_read_labels(a.base), vs, _read_labels(a.replayed))
        else:
            ap.error("a command or --self-test is required")
    except S.Refused as e:
        print("rt_falsify: %s" % e, file=sys.stderr)
        return 2
    print(json.dumps(res, sort_keys=True, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
