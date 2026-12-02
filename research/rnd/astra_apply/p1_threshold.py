#!/usr/bin/env python3
"""Astra proposal 1 (issue #392, comment 7357062198), dev data only: threshold-constant search at one single-literal guard.

Instruments the guard's left-hand side with a println probe (one charged build), replays every dev input through the
probed build one at a time (charged as replays), and intersects the full integer-literal library of the clone's
go/internal sources with the constraint that labelled inputs reaching the guard put on the constant.
  positive: label == the family, so the Malformed guard must be false on every hit.
  negative: label == "!malformed", so the guard must be true on at least one hit. This is only a necessary condition,
            because another path could make the input malformed. Reported separately.

  EVO_GOROOT=... python3 -B p1_threshold.py --work DIR --traffic traffic_dev.jsonl --file go/... --line N --lhs EXPR \
      --op '>' --family smtp --truth 512
"""
# ruff: noqa: UP031, SIM115  (research script: %-formatting and short-lived files are deliberate)
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

EDV0 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "evo", "edv0")
sys.path.insert(0, os.path.abspath(EDV0))
from adapter.protocol import adapter as A
from adapter.protocol import frames as FR
from adapter.protocol import observe as OB
from run import edv0 as E

OPS = {">": lambda x, k: x > k, ">=": lambda x, k: x >= k, "<": lambda x, k: x < k, "<=": lambda x, k: x <= k,
       "!=": lambda x, k: x != k, "==": lambda x, k: x == k}


def int_library(files):
    vals = {}
    for text in files.values():
        for m in re.finditer(r"(?<![\w.])(0x[0-9a-fA-F]+|\d+)(?![\w.])", text):
            s = m.group(1)
            v = int(s, 16) if s.lower().startswith("0x") else int(s)
            vals[v] = vals.get(v, 0) + 1
    return vals


def main():
    ap = argparse.ArgumentParser()
    for k in ("work", "traffic", "file", "lhs", "op", "family"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--line", type=int, required=True)
    ap.add_argument("--truth", type=int, help="the known answer: used ONLY to score retention, after the set is fixed")
    a = ap.parse_args()
    clone = os.path.join(a.work, "clone")
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [a.traffic], m1_arm="R-label")
    src = open(os.path.join(clone, a.file)).read().split("\n")
    ln = src[a.line - 1]
    indent = ln[: len(ln) - len(ln.lstrip())]
    diff = "--- a/%s\n+++ b/%s\n@@ -%d,1 +%d,2 @@\n+%sprintln(\"EVOPROBE\", %s)\n %s\n" % (a.file, a.file, a.line, a.line, indent, a.lhs, ln)
    t0 = time.time()
    b = ad.build(diff)
    if not b.get("ok"):
        sys.exit("probe build failed: %s" % b.get("error"))
    t_build = time.time() - t0
    rows = [dict(m, label=m.get("expected")) for m in ad.meta]
    hits, replays, t1 = {}, 0, time.time()
    with open(OB.content_for(b["artifact"]), "rb") as f:
        pack = f.read()
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, "content.json"), "wb").write(pack)
        for r in rows:
            c = FR.to_session_case(r["input_id"], ad._input_bytes(r["input_id"]))
            if c is None:
                continue
            cp = os.path.join(tmp, "cases.json")
            json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": [c]}, open(cp, "w"))
            p = subprocess.run([b["artifact"], "replay", "--cases", cp, "--out", os.path.join(tmp, "r.json")],
                               capture_output=True, text=True, timeout=60, check=False)
            replays += 1
            xs = [int(m.group(1)) for m in re.finditer(r"EVOPROBE (-?\d+)", p.stderr)]
            if xs:
                hits[r["input_id"]] = {"label": r["label"], "x": xs}
    t_replay = time.time() - t1
    f = OPS[a.op]
    pos = [h for h in hits.values() if h["label"] == a.family]
    neg = [h for h in hits.values() if h["label"] == "!malformed"]
    lib = int_library(E.library_files(ad))
    keep_pos = sorted(k for k in lib if all(not f(x, k) for h in pos for x in h["x"]))
    keep_both = [k for k in keep_pos if all(any(f(x, k) for x in h["x"]) for h in neg)]
    out = {"site": "%s:%d" % (a.file, a.line), "guard": "%s %s K" % (a.lhs, a.op), "reaching_inputs": len(hits),
           "labels_reaching": sorted({str(h["label"]) for h in hits.values()}), "positives": len(pos), "negatives_malformed": len(neg),
           "pos_x_range": [min(min(h["x"]) for h in pos), max(max(h["x"]) for h in pos)] if pos else None,
           "neg_x_range": [min(max(h["x"]) for h in neg), max(max(h["x"]) for h in neg)] if neg else None,
           "other_reaching": sorted([[str(h["label"]), max(h["x"])] for h in hits.values() if h["label"] != a.family], key=lambda t: -t[1]),
           "library_size": len(lib), "after_positives": len(keep_pos), "after_both": len(keep_both),
           "after_both_values": keep_both[:40], "cost": {"probe_builds": 1, "probe_replays": replays,
                                                         "build_s": round(t_build, 1), "replay_s": round(t_replay, 1)}}
    if a.truth is not None:
        out["truth_in_library"] = a.truth in lib
        out["truth_retained_pos"] = a.truth in keep_pos
        out["truth_retained_both"] = a.truth in keep_both
        out["rank_of_truth_by_lib_freq"] = (sorted(keep_both, key=lambda k: -lib[k]).index(a.truth) + 1) if a.truth in keep_both else None
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
