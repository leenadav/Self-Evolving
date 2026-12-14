#!/usr/bin/env python3
"""SPLIT-1: a leak-resistant dev/holdout split of ONE family's rows, for the unfamiliar-protocol run (week goal, 14 Dec).

Runs IN KEY-HOLDER CUSTODY after the draw. The procedure (this file) and the seed's sha256 are ledgered BEFORE the draw; the
seed itself is revealed only after the counted run, so anyone can then recompute the split.

Rows: the family's frozen cases from the cases file (--label), plus optional extra labelled rows the KH holds (--rows, jsonl with
input_id, label, hex). A frozen case's bytes are its stream chunks joined, its datagram payload, or its session frames joined.

Grouping (red-team RT-0 F1: case-id splits put /whole, /whole-fin, /bytes and chunk-split variants of one payload in both
splits, so a holdout "hit" can be a dev payload seen again). Rows are joined into one group, and a group goes to one split whole,
when any of these holds:
  - same case-id stem (the id without its last "/" segment);
  - any shared input byte string (whole joined bytes, or any single chunk/frame of 8+ bytes);
  - near duplicates: joined bytes within Levenshtein distance --near (default 2; the Day 4 rule's NEAR).
Assignment: groups are ordered by sha256(seed + "\\n" + the group's smallest row key) and walked in that order; a group goes to
the holdout when it still fits under --holdout-frac of the rows, else to dev. Only the seed and group sizes decide; no row
content or label steers it.

Output (all custody files): dev.jsonl and holdout.jsonl (one row per line: key, kind "case" or "row", label, hex, and for a
frozen case its case id), plus split_record.json. Stdout prints the PUBLIC record only: counts, the seed sha256, the procedure
version and the sha256 of each output file. No id, label or byte goes to stdout.
Minimums (UP-1 prereg draft): --min-holdout-unique (default 30) unique holdout positive byte strings; below it exit 1 and the
family must not be drawn (the record says so). A family whose split leaves an empty dev side is also exit 1.

  family_split.py --cases cases.json --label L [--rows extra.jsonl] --seed-file SEED --out DIR [--holdout-frac 0.5]
                  [--near 2] [--min-holdout-unique 30]
  family_split.py --commit SEED_FILE      (prints sha256 of the seed, for the pre-draw ledger)
  family_split.py --self-test
"""
import argparse
import binascii
import hashlib
import json
import os
import sys
import tempfile

VERSION = "family-split/v1"


def family_of(label):
    return str(label).split("/", 1)[0]


def case_parts(case):
    hx = list(case.get("chunks") or [])
    if case.get("payload"):
        hx.append(case["payload"])
    hx += [p["frame"] for p in case.get("packets") or [] if isinstance(p, dict) and p.get("frame")]
    parts = []
    for h in hx:
        try:
            parts.append(binascii.unhexlify(h))
        except (binascii.Error, TypeError, ValueError):
            pass
    return parts


def load_rows(cases_doc, labels, extra):
    rows = []
    for c in cases_doc["cases"]:
        lab = c.get("label") or ""
        if lab in labels or family_of(lab) in labels:
            parts = case_parts(c)
            rows.append({"key": "case:" + c["id"], "kind": "case", "case_id": c["id"], "label": lab,
                         "stem": c["id"].rsplit("/", 1)[0], "parts": parts, "bytes": b"".join(parts)})
    for r in extra:
        b = binascii.unhexlify(r["hex"])
        rows.append({"key": "row:" + r["input_id"], "kind": "row", "label": r["label"], "stem": "row:" + r["input_id"],
                     "parts": [b], "bytes": b})
    return rows


def within(a, b, k):
    """Levenshtein distance of a and b is at most k (banded, early exit): the Day 4 rule's NEAR definition."""
    if abs(len(a) - len(b)) > k:
        return False
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [k + 1] * len(b)
        lo, hi = max(1, i - k), min(len(b), i + k)
        for j in range(lo, hi + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        if min(cur[max(0, lo - 1):hi + 1]) > k:
            return False
        prev = cur
    return prev[len(b)] <= k


class DSU:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def group(rows, near):
    d = DSU(len(rows))
    first = {}
    for i, r in enumerate(rows):
        keys = [("stem", r["stem"]), ("bytes", r["bytes"])] + [("part", p) for p in r["parts"] if len(p) >= 8]
        for k in keys:
            if k in first:
                d.union(i, first[k])
            else:
                first[k] = i
    for x in range(len(rows)):
        for y in range(x + 1, len(rows)):
            if within(rows[x]["bytes"], rows[y]["bytes"], near):
                d.union(x, y)
    groups = {}
    for i in range(len(rows)):
        groups.setdefault(d.find(i), []).append(i)
    return list(groups.values())


def split(rows, seed, frac, near):
    groups = group(rows, near)
    order = sorted(groups, key=lambda g: hashlib.sha256(seed + b"\n" + min(rows[i]["key"] for i in g).encode()).hexdigest())
    hold, n = set(), 0
    target = frac * len(rows)
    for g in order:  # a group that would overshoot the target stays in dev; the walk goes on with smaller groups
        if n + len(g) <= target:
            hold.update(g)
            n += len(g)
    return groups, hold


def run(cases_doc, labels, extra, seed, out, frac=0.5, near=2, min_unique=30):
    rows = load_rows(cases_doc, labels, extra)
    if not rows:
        return 2, {"invalid": "no row has the given label"}
    groups, hold = split(rows, seed, frac, near)
    dev_bytes = {rows[i]["bytes"] for i in range(len(rows)) if i not in hold}
    files = {}
    for name, sel in (("dev", [i for i in range(len(rows)) if i not in hold]), ("holdout", sorted(hold))):
        p = os.path.join(out, name + ".jsonl")
        with open(p, "w") as f:
            for i in sel:
                r = rows[i]
                rec = {"key": r["key"], "kind": r["kind"], "label": r["label"], "hex": binascii.hexlify(r["bytes"]).decode()}
                if r["kind"] == "case":
                    rec["case_id"] = r["case_id"]
                f.write(json.dumps(rec, sort_keys=True) + "\n")
        with open(p, "rb") as f:
            files[name + ".jsonl"] = hashlib.sha256(f.read()).hexdigest()
    hu = {rows[i]["bytes"] for i in hold}
    rec = {"procedure": VERSION, "seed_sha256": hashlib.sha256(seed).hexdigest(), "rows": len(rows), "groups": len(groups),
           "largest_group": max(len(g) for g in groups), "dev_rows": len(rows) - len(hold), "holdout_rows": len(hold),
           "holdout_unique_bytes": len(hu), "holdout_bytes_also_in_dev": len(hu & dev_bytes),
           "holdout_frac": frac, "near": near, "min_holdout_unique": min_unique, "files_sha256": files}
    ok = len(hu) >= min_unique and rec["dev_rows"] > 0 and rec["holdout_bytes_also_in_dev"] == 0
    rec["verdict"] = "ok" if ok else "below-minimum: do not draw this family"
    with open(os.path.join(out, "split_record.json"), "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    return (0 if ok else 1), rec


def self_test():
    def case(cid, lab, chunks):
        return {"id": cid, "kind": "stream", "label": lab, "chunks": chunks}
    base = "7a6f72620102030405060708090a"
    cases = {"cases": [case("stream/001-zorb/whole", "zorb", [base]), case("stream/001-zorb/whole-fin", "zorb", [base]),
                       case("stream/001-zorb/bytes", "zorb", [base[:8], base[8:]]),
                       case("stream/002-zorb/a", "zorb", ["7a6f72620102030405060708090b"]),   # 1 byte from base
                       case("stream/003-other/whole", "other", [base])]
             + [case(f"stream/{10 + i:03d}-zorb/v", "zorb",
                    [f"7a6f7262ff{i:02x}{i * 7 % 256:02x}{i * 13 % 256:02x}0000000000000000"])
                for i in range(40)]}
    with tempfile.TemporaryDirectory() as td:
        code, rec = run(cases, ["zorb"], [], b"seed-1", td, min_unique=10)
        assert code == 0, rec
        assert rec["rows"] == 44 and rec["holdout_bytes_also_in_dev"] == 0, rec
        rows = {}
        for n in ("dev", "holdout"):
            with open(os.path.join(td, n + ".jsonl")) as f:
                rows[n] = [json.loads(x) for x in f]
        side = {r["case_id"]: n for n in rows for r in rows[n]}
        fam = {side[c] for c in ("stream/001-zorb/whole", "stream/001-zorb/whole-fin", "stream/001-zorb/bytes", "stream/002-zorb/a")}
        assert len(fam) == 1, "variants and the near duplicate share one side"
        assert "stream/003-other/whole" not in side, "other labels never enter the split"
        out = json.dumps(rec)
        assert "zorb" not in out and "stream/" not in out, "the public record has no id or label"
        _, rec2 = run(cases, ["zorb"], [], b"seed-1", td, min_unique=10)
        assert rec2["files_sha256"] == rec["files_sha256"], "deterministic given the seed"
        _, rec3 = run(cases, ["zorb"], [], b"seed-2", td, min_unique=10)
        assert rec3["files_sha256"] != rec["files_sha256"], "the seed moves the split"
        code4, rec4 = run(cases, ["zorb"], [], b"seed-1", td, min_unique=1000)
        assert code4 == 1 and rec4["verdict"].startswith("below"), rec4
        assert run(cases, ["nosuch"], [], b"s", td)[0] == 2
        assert within(b"abcdef", b"abdef", 2) and within(b"abcdef", b"abXdeYf", 2) and not within(b"abcdef", b"aXcYeZ", 2)
        assert not within(b"abcdef", b"abc", 2)
    print("family_split self-test: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cases")
    ap.add_argument("--label", action="append", default=[])
    ap.add_argument("--rows")
    ap.add_argument("--seed-file")
    ap.add_argument("--out")
    ap.add_argument("--holdout-frac", type=float, default=0.5)
    ap.add_argument("--near", type=int, default=2)
    ap.add_argument("--min-holdout-unique", type=int, default=30)
    ap.add_argument("--commit")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    if a.commit:
        with open(a.commit, "rb") as f:
            print(hashlib.sha256(f.read()).hexdigest())
        return 0
    if not (a.cases and a.label and a.seed_file and a.out) or not 0 < a.holdout_frac < 1:
        ap.error("--cases, --label, --seed-file and --out are required; 0 < --holdout-frac < 1")
    with open(a.cases) as f:
        doc = json.load(f)
    extra = []
    if a.rows:
        with open(a.rows) as f:
            extra = [json.loads(x) for x in f if x.strip()]
    with open(a.seed_file, "rb") as f:
        seed = f.read()
    os.makedirs(a.out, exist_ok=True)
    code, rec = run(doc, a.label, extra, seed, a.out, a.holdout_frac, a.near, a.min_holdout_unique)
    print(json.dumps(rec, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
