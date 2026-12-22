#!/usr/bin/env python3
"""Type M near-miss mutants for a new data source (NEXTSRC-TYPEM). Dev only. Python 3.9, standard library only.

A reusable, tested form of TYPEM-1 (the DATA-2/DATA-3 script typem.py 5fd201e7). The mutation algorithm, the recipe
and therefore RECIPE_SHA256 (de7f4a92...) are unchanged: tests/test_typem.py checks that `mutate` gives byte-identical
mutants to the frozen copy tests/frozen/typem_5fd201e7.py (only script_sha256 differs, because it names this file).
New here: a label step that takes the pinned reference build's session-record answers (outcome + family string) and
puts every mutant in exactly one class, and a counts step that writes the DATA3_COUNTS tables.

Family-agnostic: no protocol, family, value or rule-code constant. Family names enter only through files the key
holder supplies (the seed rows, the reference labels and the family map), which never enter this repository.

One CLI, three steps (the key holder runs it on real rows; builder lanes never do):
  typem.py mutate --rows SEEDS.jsonl --split S --out MUTANTS.jsonl [--id-field F] [--group-field F] [--split-field F]
                  [--label-field F] [--origin-field F]
      As TYPEM-1: each seed row (origin "C", split S, non-empty "hex") gives 4 mutants; nothing is filtered or dropped;
      a row of another split or origin, an empty payload or a duplicate id refuses the whole run.
  typem.py label --mutants MUTANTS.jsonl --labels REF.jsonl --reference-sha SHA256 --family-map MAP.json --out LABELLED.jsonl
      REF.jsonl: one {"mutant_id", "outcome", "family"} per mutant from the pinned reference build: outcome "identified"
      or the reference's closed unknown code (e.g. malformed, no-dispatch); family = the reference's family string or
      null. MAP.json: {"<reference family string>": ["<label>", ...]} (the key holder's map to the source's labels).
      Every mutant must have exactly one answer (missing, extra, duplicate refuse the run); every row is kept.
  typem.py counts --labelled LABELLED.jsonl --out-md COUNTS.md --out-json COUNTS.json --d-index D.json [--dev-rows DEV.jsonl]
      The DATA3_COUNTS tables: mutants by class and family (by the key holder's D-index, required: a hash of a label is
      not opaque), the unused-other count whose family string is missing from the map, labels by reference code, and the
      count byte-identical to an existing dev row (only with --dev-rows).
  typem.py --self-test | --print-recipe

Classes (DATA-3 RULE section 2; RT-10 A1, RT-11 K1 and K8). The family string is mapped with MAP.json, never inferred from
the seed family (K8):
  kept-valid           outcome identified, family string maps to exactly the seed's label;
  kept-!               outcome not identified ("!"), family string maps to exactly the seed's label;
  unused-other         maps to exactly one other label, or the string maps to no label (ref_family null, flagged
                       "unmapped" and counted apart, so a gap in the map shows);
  unused-unattributed  "!" with no family string, or a string that maps to more than one label (ambiguous, K8);
                       an ambiguous identified answer is unattributed too (flagged "ambiguous");
                       an identified answer with no family string refuses the run;
  identical_to_parent  a flag only; the mutant is counted in its class.
Every mutant has counts_as_group false and keeps its seed's lineage group (rows, never groups).
"""
import argparse
import hashlib
import json
import os
import random
import re
import sys

# ---- recipe: TYPEM-1 rev 1, unchanged (5fd201e7); changing any value changes RECIPE_SHA256 -------------------------------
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
FROZEN_RECIPE_SHA256 = "de7f4a92f1462858d2def9fd057126e2327e7f83e06601e4870eb5d9685b2cf7"
FROZEN_SCRIPT_SHA256 = "5fd201e7b87e73b8436d8ded14637e2501b0e733bd21c032c0abb3bdc72a23f1"
SPLITS = ("VAL2", "DEV2")
CLASSES = ("kept-!", "kept-valid", "unused-other", "unused-unattributed")
IDENTIFIED = "identified"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


# ---- mutation (TYPEM-1 algorithm, verbatim) -------------------------------------------------------------------------------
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


def mutate_rows(rows, split, id_field="input_id", group_field="lineage_group", split_field="split", label_field="label",
                origin_field="origin"):
    """TYPEM-1 mutate. Output rows are identical to typem.py 5fd201e7's except script_sha256 (this file's sha)."""
    if split not in SPLITS:
        raise SystemExit("--split must be VAL2 or DEV2")
    seen, out, me = set(), [], self_sha()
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
                        "script_sha256": me})
    return out


# ---- label: the pinned reference's answers -> one class per mutant ---------------------------------------------------------
def load_family_map(doc):
    """{"<reference family string>": [labels]} -> {str: tuple(sorted labels)}. Refuses anything else."""
    if not isinstance(doc, dict):
        raise SystemExit("--family-map: a JSON object {reference family string: [labels]} is required")
    out = {}
    for k, v in doc.items():
        if not isinstance(k, str) or not k or not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
            raise SystemExit("--family-map: entry %r must map a non-empty string to a list of non-empty labels" % (k,))
        out[k] = tuple(sorted(set(v)))
    return out


def classify(outcome, family, seed_label, fmap):
    """(class, ref_family, ambiguous) for one reference answer. ref_family is the mapped label or None. An identified answer
    with no family string refuses the run (RT N3)."""
    if outcome == IDENTIFIED and not family:
        raise SystemExit("an identified answer without a family string: refused (the reference names what it identifies)")
    labels = fmap.get(family, ()) if family else ()
    if outcome != IDENTIFIED and not family:
        return "unused-unattributed", None, False
    if len(labels) > 1:
        return "unused-unattributed", None, True       # K8: an ambiguous string is never resolved by the seed family
    if not labels:
        return "unused-other", None, False             # a family string that names none of the source's labels
    ref = labels[0]
    if ref != seed_label:
        return "unused-other", ref, False
    return ("kept-valid" if outcome == IDENTIFIED else "kept-!"), ref, False


def label_rows(mutants, answers, reference_sha, fmap):
    if not isinstance(reference_sha, str) or not SHA256_RE.match(reference_sha):
        raise SystemExit("--reference-sha: the pinned reference build's full sha256 (64 lowercase hex) is required")
    bad = sorted({m.get("recipe_sha256") for m in mutants} - {RECIPE_SHA256})
    if bad:
        raise SystemExit("mutants were made with another recipe (%s), not %s: refused" % (", ".join(map(str, bad)), RECIPE_SHA256[:16]))
    ans = {}
    for a in answers:
        mid = a.get("mutant_id")
        if mid in ans:
            raise SystemExit("duplicate reference answer for %r: refused" % mid)
        out, fam = a.get("outcome"), a.get("family")
        if not isinstance(out, str) or not out or not (fam is None or (isinstance(fam, str) and fam)):
            raise SystemExit("reference answer for %r needs a non-empty outcome and a family string or null: refused" % mid)
        ans[mid] = (out, fam)
    ids = [m["mutant_id"] for m in mutants]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids in the mutants file: refused")
    missing = [i for i in ids if i not in ans]
    extra = sorted(set(ans) - set(ids))
    if missing or extra:
        raise SystemExit("the reference must answer every mutant exactly once: %d missing, %d extra: refused" % (len(missing), len(extra)))
    out = []
    for m in mutants:
        o, f = ans[m["mutant_id"]]
        cls, ref, amb = classify(o, f, m.get("seed_label"), fmap)
        m = dict(m)
        m.update({"label": o if o == IDENTIFIED else "!" + o, "ref_outcome": o, "ref_family_string": f, "ref_family": ref,
                  "ambiguous": amb, "unmapped": bool(f) and f not in fmap, "class": cls, "label_source": "labelled by the reference detector, not by construction",
                  "reference_sha256": reference_sha})
        out.append(m)
    return out


# ---- counts: the DATA3_COUNTS tables -----------------------------------------------------------------------------------
def count_rows(labelled, d_index, dev_hex=None):
    """d_index is required (RT N1): a hash of a label is not opaque (the label list is small and known)."""
    if any(m.get("class") not in CLASSES for m in labelled):
        raise SystemExit("counts needs a labelled file (every row with a class): refused")
    if not isinstance(d_index, dict) or not d_index:
        raise SystemExit("counts needs --d-index (label -> opaque index): refused")
    miss = sorted({m.get("seed_label") for m in labelled} - set(d_index), key=str)
    if miss:
        raise SystemExit("--d-index lacks %d seed label(s): refused" % len(miss))
    name = d_index.__getitem__
    fams = {}
    for m in labelled:
        d = fams.setdefault(name(m.get("seed_label")), {"seeds": set(), "mutants": 0, "identical to parent": 0,
                                                       "byte-identical to a dev row": 0, "unmapped family string": 0,
                                                       **{c: 0 for c in CLASSES}})
        d["seeds"].add(m["parent_id"])
        d["mutants"] += 1
        d[m["class"]] += 1
        d["identical to parent"] += bool(m.get("identical_to_parent"))
        d["unmapped family string"] += bool(m.get("unmapped"))
        if dev_hex is not None and m["hex"] in dev_hex:
            d["byte-identical to a dev row"] += 1
    by_family = {k: dict(v, seeds=len(v["seeds"])) for k, v in sorted(fams.items())}
    tot = {"seeds": 0, "mutants": 0, "identical to parent": 0, "byte-identical to a dev row": 0, "unmapped family string": 0,
           **{c: 0 for c in CLASSES}}
    for v in by_family.values():
        for k in tot:
            tot[k] += v[k]
    codes = {}
    for m in labelled:
        o = m["ref_outcome"]
        carries = "-" if o == IDENTIFIED else ("family" if m.get("ref_family_string") else "no family")
        codes[(o, carries)] = codes.get((o, carries), 0) + 1
    return {"by_family": by_family, "all": tot, "by_reference_code": [[o, c, n] for (o, c), n in sorted(codes.items())],
            "dev_rows_checked": dev_hex is not None, "reference_sha256": sorted({m["reference_sha256"] for m in labelled}),
            "recipe_sha256": RECIPE_SHA256}


def counts_md(c):
    cols = ["seeds", "mutants", "kept-!", "kept-valid", "unused-other", "unused-unattributed", "identical to parent"]
    lines = ["# Type M counts (typem.py counts). Counts only. Labels: %s" % "labelled by the reference detector, not by construction.",
             "", "Reference sha256: %s. Recipe sha256: %s." % (", ".join(c["reference_sha256"]), c["recipe_sha256"]), "",
             "## Mutants by class and family (%d = %d seeds x %d; no row dropped)" % (c["all"]["mutants"], c["all"]["seeds"],
                                                                                    RECIPE["mutants_per_row"]),
             "| D | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for k, v in c["by_family"].items():
        lines.append("| %s | " % k + " | ".join(str(v[x]) for x in cols) + " |")
    lines.append("| all | " + " | ".join(str(c["all"][x]) for x in cols) + " |")
    um = ["%s %d" % (k, v["unmapped family string"]) for k, v in c["by_family"].items() if v["unmapped family string"]]
    lines += ["", "Unused-other because the reference's family string is not in the family map: %s" % (", ".join(um) or "none")]
    lines += ["", "## Labels by reference code (before any use)", "| outcome | carries a family | mutants |", "|---|---|---|"]
    lines += ["| %s | %s | %d |" % (o, f, n) for o, f, n in c["by_reference_code"]]
    if c["dev_rows_checked"]:
        hits = ["%s %d" % (k, v["byte-identical to a dev row"]) for k, v in c["by_family"].items() if v["byte-identical to a dev row"]]
        lines += ["", "Byte-identical to an existing dev row of any label: %s" % (", ".join(hits) or "none")]
    else:
        lines += ["", "Byte-identical to an existing dev row: not checked (no --dev-rows given)"]
    return "\n".join(lines) + "\n"


# ---- io and CLI --------------------------------------------------------------------------------------------------------
def self_sha():
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def dumps_jsonl(rows):
    return "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def self_test():
    """A quick smoke run of all three steps on invented rows; the full tests are tests/test_typem.py."""
    import tempfile
    rows = [{"input_id": "r%d" % i, "hex": bytes(range(i + 1)).hex(), "transport": "udp", "split": "DEV2", "origin": "C",
             "lineage_group": "g%d" % (i % 3), "label": "A" if i % 2 else "B"} for i in range(12)]
    ms = mutate_rows(rows, "DEV2")
    fmap = {"a": ["A"], "b": ["B"], "ab": ["A", "B"]}
    ans = [{"mutant_id": m["mutant_id"], "outcome": ("identified", "malformed", "no-dispatch")[i % 3],
            "family": ("a", "b", None, "ab")[i % 4] or ("a" if i % 3 == 0 else None)} for i, m in enumerate(ms)]
    lab = label_rows(ms, ans, "0" * 64, load_family_map(fmap))
    c = count_rows(lab, {"A": "D01", "B": "D02"})
    ok = (RECIPE_SHA256 == FROZEN_RECIPE_SHA256 and len(ms) == 48 and len(lab) == 48 and c["all"]["mutants"] == 48
          and sum(c["all"][k] for k in CLASSES) == 48)
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "rows.jsonl")
        write_text(p, dumps_jsonl(rows))
        main(["mutate", "--rows", p, "--split", "DEV2", "--out", os.path.join(t, "m.jsonl")])
        ok = ok and load_jsonl(os.path.join(t, "m.jsonl")) == ms
    print("typem self-test: %s (recipe %s)" % ("ok" if ok else "FAILED", RECIPE_SHA256[:16]))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--print-recipe", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    m = sub.add_parser("mutate", help="seed rows -> 4 mutants each (TYPEM-1)")
    m.add_argument("--rows", required=True)
    m.add_argument("--split", required=True)
    m.add_argument("--out", required=True)
    for f, d in (("id", "input_id"), ("group", "lineage_group"), ("split", "split"), ("label", "label"), ("origin", "origin")):
        m.add_argument("--%s-field" % f, default=d)
    lb = sub.add_parser("label", help="the pinned reference's answers -> one class per mutant")
    lb.add_argument("--mutants", required=True)
    lb.add_argument("--labels", required=True)
    lb.add_argument("--reference-sha", required=True)
    lb.add_argument("--family-map", required=True)
    lb.add_argument("--out", required=True)
    cn = sub.add_parser("counts", help="the DATA3_COUNTS tables")
    cn.add_argument("--labelled", required=True)
    cn.add_argument("--out-md", required=True)
    cn.add_argument("--out-json", required=True)
    cn.add_argument("--d-index", required=True)
    cn.add_argument("--dev-rows")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.print_recipe:
        print(json.dumps({"recipe": RECIPE, "recipe_sha256": RECIPE_SHA256, "script_sha256": self_sha(),
                          "algorithm_of": FROZEN_SCRIPT_SHA256}, indent=1, sort_keys=True))
        return 0
    if a.cmd == "mutate":
        out = mutate_rows(load_jsonl(a.rows), a.split, a.id_field, a.group_field, a.split_field, a.label_field, a.origin_field)
        write_text(a.out, dumps_jsonl(out))
        print(json.dumps({"seed_rows": len(out) // RECIPE["mutants_per_row"], "mutants": len(out), "recipe_sha256": RECIPE_SHA256,
                          "mutants_sha256": file_sha(a.out)}, sort_keys=True))
        return 0
    if a.cmd == "label":
        with open(a.family_map, encoding="utf-8") as f:
            fmap = load_family_map(json.load(f))
        out = label_rows(load_jsonl(a.mutants), load_jsonl(a.labels), a.reference_sha, fmap)
        write_text(a.out, dumps_jsonl(out))
        c = {k: sum(1 for x in out if x["class"] == k) for k in CLASSES}
        print(json.dumps({"mutants": len(out), "classes": c, "mutants_sha256": file_sha(a.mutants),
                          "labels_sha256": file_sha(a.labels), "family_map_sha256": file_sha(a.family_map),
                          "labelled_sha256": file_sha(a.out)}, sort_keys=True))
        return 0
    if a.cmd == "counts":
        with open(a.d_index, encoding="utf-8") as f:
            d_index = json.load(f)
        dev_hex = {r.get("hex") for r in load_jsonl(a.dev_rows)} if a.dev_rows else None
        c = count_rows(load_jsonl(a.labelled), d_index, dev_hex)
        c["labelled_sha256"] = file_sha(a.labelled)
        write_text(a.out_json, json.dumps(c, indent=1, sort_keys=True) + "\n")
        write_text(a.out_md, counts_md(c))
        print(json.dumps({"mutants": c["all"]["mutants"], "classes": {k: c["all"][k] for k in CLASSES}}, sort_keys=True))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
