#!/usr/bin/env python3
"""Replay-only dev check of single-literal edits (no go test): per edit, labelled inputs that become correct (gain) and
inputs whose answer changes to a wrong one (bad). Charged as one build + one corpus replay each.

  python3 -B p1_try.py --work DIR --file go/... --line N --old 128 --new 256 [--new 512 ...]
"""
# ruff: noqa: UP031  (research script: %-formatting and short-lived files are deliberate)
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "evo", "edv0")))
from adapter.protocol import adapter as A


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--line", type=int, required=True)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", action="append", required=True)
    a = ap.parse_args()
    clone = os.path.join(a.work, "clone")
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), ["/mnt/project-files/edv0/dev_knockouts_3/traffic_dev.jsonl"], m1_arm="R-label")
    with open(os.path.join(clone, a.file)) as f:
        src = f.read().split("\n")
    ln, pre, post = src[a.line - 1], src[a.line - 2], src[a.line]
    assert ln.count(" %s {" % a.old) == 1, ln
    before = ad.projections(ad.current_build())
    for v in a.new:
        new = ln.replace(" %s {" % a.old, " %s {" % v)
        diff = "--- a/%s\n+++ b/%s\n@@ -%d,3 +%d,3 @@\n %s\n-%s\n+%s\n %s\n" % (a.file, a.file, a.line - 1, a.line - 1, pre, ln, new, post)
        b = ad.build(diff)
        if not b.get("ok"):
            print(json.dumps({"value": v, "build": "failed", "error": str(b.get("error"))[-400:]}))
            continue
        after = ad.projections(b["artifact"])
        gain = bad = 0
        for m in ad.meta:
            i, lab = m["input_id"], m.get("label")
            if before.get(i) == after.get(i):
                continue
            if lab is not None and after.get(i) == lab:
                gain += 1
            else:
                bad += 1
        print(json.dumps({"value": v, "gain": gain, "bad": bad, "replay_pass": bool(gain and not bad)}), flush=True)


if __name__ == "__main__":
    main()
