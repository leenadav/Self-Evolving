#!/usr/bin/env python3
"""TYPEM-1: DATA-2 Type M near-miss mutation script (RULE.md rev 2 914bd70b, section 6). Dev only. Python 3.9, standard library.

Family-agnostic: generic byte operators only, no protocol, family, value or rule-code constant. Operators, rates, mutants per
seed row and the seed are fixed below, BEFORE any generation, and are recorded in every output row (recipe_sha256).

  typem.py mutate --rows SEED_ROWS.jsonl --split VAL2|DEV2 --out MUTANTS.jsonl [--id-field F] [--group-field F] [--split-field F]
          [--label-field F] [--origin-field F]   (a seed row whose origin is not "C" refuses the run: RT-9 M2)
      Each seed row (a Type C row of that split) gives MUTANTS_PER_ROW mutants. Nothing is filtered or dropped; no label is
      assigned (label = null until the pinned reference labels it). A row of another split, an empty payload or a duplicate id
      refuses the whole run.
  typem.py merge-labels --mutants MUTANTS.jsonl --labels REF_LABELS.jsonl --reference-sha SHA --out LABELLED.jsonl
      REF_LABELS.jsonl: one {"mutant_id", "label"} per mutant from the pinned offline reference detector. Every mutant must have
      exactly one label (a missing, extra or duplicate id refuses the run): every row is kept. use = "neg" when the label starts
      with "!" (a near-miss negative), "unused-same" when it equals the seed's family label, else "unused-other" (counted, flagged).
  typem.py --self-test
Every mutant has counts_as_group false and carries its seed's lineage group (rows, never groups).
"""
import argparse
import hashlib
import json
import os
import random
import sys

# ---- recipe: fixed before generation (TYPEM-1 rev 1); changing any value changes RECIPE_SHA256 ----------------------------
RECIPE = {
    "version": "typem/1",
    "seed": hashlib.sha256(b"TYPEM-1 rev 1 fixed seed").hexdigest()[:16],   # a fixed string's hash, not a tuned value
    "mutants_per_row": 4,
    "ops_per_mutant": [1, 2, 3],          # drawn uniformly
    "operators": ["bitflip", "byte_replace", "byte_insert", "byte_delete", "byte_swap", "truncate", "extend", "range_dup"],
    "operator_weights": "uniform",
    "positions": "uniform over the current payload",
    "max_extend": 8,                      # extend appends 1..8 uniform random bytes
    "max_dup": 8,                         # range_dup duplicates a run of 1..8 bytes in place
}
RECIPE_SHA256 = hashlib.sha256(json.dumps(RECIPE, sort_keys=True).encode()).hexdigest()
SPLITS = ("VAL2", "DEV2")


def _rng(parent_id, k):
    h = hashlib.sha256(("%s|%s|%d" % (RECIPE["seed"], parent_id, k)).encode()).hexdigest()
    return random.Random(int(h, 16))


def apply_op(op, b, r):
    """One generic operator on bytearray b (len >= 1). Returns (new bytes, detail). Every operator changes the payload: a value
    or a length (byte_swap picks two positions with different values; with none it falls back to bitflip, recorded)."""
    n = len(b)
    b = bytearray(b)
    if op == "bitflip":
        i, bit = r.randrange(n), r.randrange(8)
        b[i] ^= 1 << bit
        return bytes(b), {"op": op, "i": i, "bit": bit}
    if op == "byte_replace":
        i = r.randrange(n)
        v = r.randrange(255)
        v = v if v < b[i] else v + 1          # uniform over the 255 other values
        b[i] = v
        return bytes(b), {"op": op, "i": i}
    if op == "byte_insert":
        i = r.randrange(n + 1)
        b.insert(i, r.randrange(256))
        return bytes(b), {"op": op, "i": i}
    if op == "byte_delete":
        if n < 2:
            return apply_op("byte_insert", b, r)[0], {"op": op, "fallback": "byte_insert (payload of 1 byte)"}
        i = r.randrange(n)
        del b[i]
        return bytes(b), {"op": op, "i": i}
    if op == "byte_swap":
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if b[i] != b[j]] if n <= 512 else None
        if pairs is None:   # long payload: draw until two different values (bounded), same distribution over such pairs
            for _ in range(64):
                i, j = sorted(r.sample(range(n), 2))
                if b[i] != b[j]:
                    pairs = [(i, j)]
                    break
            pairs = pairs or []
        if not pairs:
            nb, d = apply_op("bitflip", b, r)
            d["fallback_from"] = "byte_swap (no two different bytes)"
            return nb, d
        i, j = pairs[r.randrange(len(pairs))]
        b[i], b[j] = b[j], b[i]
        return bytes(b), {"op": op, "i": i, "j": j}
    if op == "truncate":
        if n < 2:
            return apply_op("byte_insert", b, r)[0], {"op": op, "fallback": "byte_insert (payload of 1 byte)"}
        k = r.randrange(1, n)                  # keep 1..n-1 bytes: never empty
        return bytes(b[:k]), {"op": op, "keep": k}
    if op == "extend":
        m = r.randrange(1, RECIPE["max_extend"] + 1)
        b += bytes(r.randrange(256) for _ in range(m))
        return bytes(b), {"op": op, "added": m}
    if op == "range_dup":
        m = r.randrange(1, min(RECIPE["max_dup"], n) + 1)
        i = r.randrange(n - m + 1)
        b[i + m:i + m] = b[i:i + m]
        return bytes(b), {"op": op, "i": i, "len": m}
    raise ValueError("unknown operator %r" % op)


def mutate_payload(payload, parent_id, k):
    r = _rng(parent_id, k)
    ops = []
    b = payload
    for _ in range(r.choice(RECIPE["ops_per_mutant"])):
        b, d = apply_op(r.choice(RECIPE["operators"]), b, r)
        ops.append(d)
    return b, ops


def _load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def mutate_rows(rows, split, id_field="input_id", group_field="lineage_group", split_field="split", label_field="label",
                origin_field="origin"):
    if split not in SPLITS:
        raise SystemExit("--split must be VAL2 or DEV2")
    seen, out = set(), []
    for r in rows:
        pid = r.get(id_field)
        if pid is None or pid in seen:
            raise SystemExit("seed row without %s or duplicate id %r: refused" % (id_field, pid))
        seen.add(pid)
        if r.get(split_field) != split:
            raise SystemExit("seed row %r has %s %r, not %s: refused (VAL2 mutants from VAL2 rows only, DEV2 from DEV2)"
                             % (pid, split_field, r.get(split_field), split))
        if r.get(origin_field) != "C":
            raise SystemExit("seed row %r has %s %r, not \"C\": refused (Type M seeds are Type C rows only)"
                             % (pid, origin_field, r.get(origin_field)))
        payload = bytes.fromhex(r.get("hex") or "")
        if not payload:
            raise SystemExit("seed row %r has an empty payload: refused (Type C excludes no-payload flows)" % pid)
        for k in range(RECIPE["mutants_per_row"]):
            b, ops = mutate_payload(payload, pid, k)
            out.append({"mutant_id": "m-" + hashlib.sha256(("%s|%d|%s" % (pid, k, RECIPE_SHA256)).encode()).hexdigest()[:16],
                        "origin": "M", "parent_id": pid, "k": k, "split": split, "transport": r.get("transport"),
                        "hex": b.hex(), "ops": ops, "identical_to_parent": b == payload,
                        "lineage_group": r.get(group_field), "counts_as_group": False,
                        "seed_label": r.get(label_field), "label": None, "recipe_sha256": RECIPE_SHA256,
                        "script_sha256": _self_sha()})
    return out


def merge_labels(mutants, labels, reference_sha):
    if not reference_sha or len(reference_sha) < 16:
        raise SystemExit("--reference-sha: the pinned reference detector's sha is required")
    lab = {}
    for x in labels:
        mid = x.get("mutant_id")
        if mid in lab:
            raise SystemExit("duplicate label for %r: refused" % mid)
        lab[mid] = x.get("label")
    ids = [m["mutant_id"] for m in mutants]
    missing = [i for i in ids if i not in lab or not isinstance(lab[i], str) or not lab[i]]
    extra = sorted(set(lab) - set(ids))
    if missing or extra:
        raise SystemExit("labels must cover every mutant exactly once: %d missing, %d extra: refused" % (len(missing), len(extra)))
    out = []
    for m in mutants:
        m = dict(m)
        m["label"] = lab[m["mutant_id"]]
        m["label_source"] = "labelled by the reference detector, not by construction"
        m["reference_sha256"] = reference_sha
        m["use"] = "neg" if m["label"].startswith("!") else ("unused-same" if m["label"] == m.get("seed_label") else "unused-other")
        out.append(m)
    return out


def _self_sha():
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _write(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")


def self_test():
    import tempfile
    fails = []

    def check(cond, what):
        if not cond:
            fails.append(what)
    # 1. every operator changes the payload, on many payloads and lengths, and never empties it
    r = random.Random(1)
    for op in RECIPE["operators"]:
        for n in (1, 2, 3, 7, 64, 600):
            for t in range(40):
                p = bytes(r.randrange(256) for _ in range(n)) if t % 4 else bytes([7]) * n   # incl. constant payloads
                q, d = apply_op(op, p, random.Random(t))
                check(q != p and len(q) >= 1, "op %s n=%d t=%d did not change or emptied the payload" % (op, n, t))
    # 2. determinism and row accounting (no drop: rows x mutants_per_row), lineage and group flags
    rows = [{"input_id": "r%d" % i, "hex": bytes(range(i + 1)).hex(), "transport": "udp", "split": "DEV2",
             "lineage_group": "g%d" % (i % 3), "label": "fam-x", "origin": "C"} for i in range(30)]
    a, b = mutate_rows(rows, "DEV2"), mutate_rows(rows, "DEV2")
    check(a == b, "mutate_rows not deterministic")
    check(len(a) == 30 * RECIPE["mutants_per_row"], "row count %d != rows x mutants_per_row" % len(a))
    check(all(m["counts_as_group"] is False for m in a), "a mutant counts as a group")
    check(all(m["lineage_group"] == rows[int(m["parent_id"][1:])]["lineage_group"] for m in a), "lineage group not inherited")
    check(all(m["label"] is None for m in a), "mutate assigned a label")
    check(len({m["mutant_id"] for m in a}) == len(a), "mutant ids collide")
    check(sum(m["identical_to_parent"] for m in a) < len(a) // 10, "too many mutants identical to their parent")
    # 3. refusals: wrong split, empty payload, duplicate id, bad split name
    for bad, what in (([dict(rows[0], split="VAL2")], "split mismatch"), ([dict(rows[0], hex="")], "empty payload"),
                      ([rows[0], rows[0]], "duplicate id"), ([dict(rows[0], origin="M")], "origin M seed"),
                      ([{k: v for k, v in rows[0].items() if k != "origin"}], "seed without origin")):
        try:
            mutate_rows(bad, "DEV2")
            fails.append("no refusal on " + what)
        except SystemExit:
            pass
    try:
        mutate_rows(rows, "TRAIN")
        fails.append("no refusal on split name")
    except SystemExit:
        pass
    # 4. merge-labels keeps every row, refuses gaps, maps use
    labs = [{"mutant_id": m["mutant_id"], "label": ("!malformed" if i % 3 == 0 else ("fam-x" if i % 3 == 1 else "fam-y"))}
            for i, m in enumerate(a)]
    out = merge_labels(a, labs, "0" * 64)
    check(len(out) == len(a), "merge dropped rows")
    check({m["use"] for m in out} == {"neg", "unused-same", "unused-other"}, "use mapping")
    check(all(m["label_source"].startswith("labelled by the reference detector") for m in out), "label source text")
    for bad, what in ((labs[1:], "missing label"), (labs + [{"mutant_id": "m-extra", "label": "!x"}], "extra label"),
                      (labs + labs[:1], "duplicate label")):
        try:
            merge_labels(a, bad, "0" * 64)
            fails.append("no refusal on " + what)
        except SystemExit:
            pass
    try:
        merge_labels(a, labs, "")
        fails.append("no refusal on missing reference sha")
    except SystemExit:
        pass
    # 5. CLI round trip through files
    with tempfile.TemporaryDirectory() as t:
        _write(os.path.join(t, "rows.jsonl"), rows)
        main(["mutate", "--rows", os.path.join(t, "rows.jsonl"), "--split", "DEV2", "--out", os.path.join(t, "m.jsonl")])
        check(_load(os.path.join(t, "m.jsonl")) == a, "CLI mutate differs from the function")
    # 6. the source holds no label-like or protocol literal beyond the self-test's placeholders
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    body = src.split("def self_test")[0]
    check("fam-" not in body and "identified" not in body, "family-like literal outside the self-test")
    if fails:
        print("typem self-test FAILED:\n  " + "\n  ".join(fails))
        return 1
    print("typem self-test: ok (recipe %s)" % RECIPE_SHA256[:16])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--print-recipe", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    m = sub.add_parser("mutate")
    m.add_argument("--rows", required=True)
    m.add_argument("--split", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--id-field", default="input_id")
    m.add_argument("--group-field", default="lineage_group")
    m.add_argument("--split-field", default="split")
    m.add_argument("--label-field", default="label")
    m.add_argument("--origin-field", default="origin")
    g = sub.add_parser("merge-labels")
    g.add_argument("--mutants", required=True)
    g.add_argument("--labels", required=True)
    g.add_argument("--reference-sha", required=True)
    g.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.print_recipe:
        print(json.dumps({"recipe": RECIPE, "recipe_sha256": RECIPE_SHA256, "script_sha256": _self_sha()}, indent=1, sort_keys=True))
        return 0
    if a.cmd == "mutate":
        out = mutate_rows(_load(a.rows), a.split, a.id_field, a.group_field, a.split_field, a.label_field, a.origin_field)
        _write(a.out, out)
        print(json.dumps({"seed_rows": len(out) // RECIPE["mutants_per_row"], "mutants": len(out), "recipe_sha256": RECIPE_SHA256}))
        return 0
    if a.cmd == "merge-labels":
        out = merge_labels(_load(a.mutants), _load(a.labels), a.reference_sha)
        _write(a.out, out)
        c = {}
        for x in out:
            c[x["use"]] = c.get(x["use"], 0) + 1
        print(json.dumps({"mutants": len(out), "use": c}, sort_keys=True))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
