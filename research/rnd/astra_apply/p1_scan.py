#!/usr/bin/env python3
"""Proposal 1 and 2 across a localized range: probe EVERY eligible single-literal Malformed guard in one build.

Eligible means a line `if LHS OP INT {` whose next line returns parsing.Malformed (true branch = malformed). One build
probes all of them, and one replay of the dev corpus records LHS per hit. For each site, the current constant either
satisfies the positives (inputs whose expected family is the gap's family must keep the guard false on every hit) or
violates them, which certifies that the current guard misclassifies a labelled input. Survivors are the integer-library
values that satisfy every positive; a candidate edit at an eligible site to a non-survivor is certified to fail the gap.

  python3 -B p1_scan.py --work DIR --file go/... --from A --to B --family F
"""
# ruff: noqa: UP031, SIM115, SIM113  (research script: %-formatting and short-lived files are deliberate)
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "evo", "edv0")))
from adapter.protocol import adapter as A
from adapter.protocol import frames as FR
from adapter.protocol import observe as OB
from p1_threshold import OPS, int_library
from run import edv0 as E

GUARD = re.compile(r"^(\s*)if (.+?) (>=|<=|!=|==|>|<) (0x[0-9a-fA-F]+|\d+) \{\s*$")


def main():
    ap = argparse.ArgumentParser()
    for k in ("work", "file", "family"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--from", dest="lo", type=int, required=True)
    ap.add_argument("--to", dest="hi", type=int, required=True)
    a = ap.parse_args()
    clone = os.path.join(a.work, "clone")
    ad = \
        A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), ["/mnt/project-files/edv0/dev_knockouts_3/traffic_dev.jsonl"], m1_arm="R-label")
    src = open(os.path.join(clone, a.file)).read().split("\n")
    sites, hunks = [], []
    for n in range(a.lo, a.hi + 1):
        m = GUARD.match(src[n - 1])
        if m and "Malformed" in src[n] and re.fullmatch(r"[\w.()\[\]+\-* ]+", m.group(2)):   # abstain: compound or side effects
            lit = m.group(4)
            k = int(lit, 16) if lit.lower().startswith("0x") else int(lit)
            sites.append({"line": n, "lhs": m.group(2), "op": m.group(3), "k": k})
    # one diff, one hunk per probed line (bottom-up offsets do not matter: each hunk is applied to the original numbering)
    off = 0
    for s in sites:
        n = s["line"]
        hunks.append("@@ -%d,1 +%d,2 @@\n+%sprintln(\"EVOPROBE%d\", %s)\n %s\n" % (n, n + off, GUARD.match(src[n - 1]).group(1), n, s["lhs"], src[n - 1]))
        off += 1
    diff = "--- a/%s\n+++ b/%s\n%s" % (a.file, a.file, "".join(hunks))
    b = ad.build(diff)
    if not b.get("ok"):
        sys.exit("probe build failed: %s" % b.get("error"))
    hits, replays = {}, 0
    with open(OB.content_for(b["artifact"]), "rb") as f:
        pack = f.read()
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "content.json"), "wb") as f:
            f.write(pack)
        for m in ad.meta:
            c = FR.to_session_case(m["input_id"], ad._input_bytes(m["input_id"]))
            if c is None:
                continue
            cp = os.path.join(tmp, "cases.json")
            with open(cp, "w") as f:
                json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": [c]}, f)
            p = subprocess.run([b["artifact"], "replay", "--cases", cp, "--out", os.path.join(tmp, "r.json")],
                               capture_output=True, text=True, timeout=60, check=False)
            replays += 1
            for mm in re.finditer(r"EVOPROBE(\d+) (-?\d+)", p.stderr):
                hits.setdefault(int(mm.group(1)), {}).setdefault(m["input_id"], {"label": m.get("expected"), "x": []})["x"].append(int(mm.group(2)))
    lib = int_library(E.library_files(ad))
    out = []
    for s in sites:
        h = hits.get(s["line"], {})
        pos = [v for v in h.values() if v["label"] == a.family]
        f = OPS[s["op"]]
        xs = [x for v in pos for x in v["x"]]

        def ok(k, f=f, xs=xs):
            return all(not f(x, k) for x in xs)
        surv = sorted(k for k in lib if ok(k))
        out.append(dict(s, reaching=len(h), positives=len(pos), current_consistent=ok(s["k"]), survivors=len(surv),
                        survivors_head=sorted(surv, key=lambda k: -lib[k])[:8]))
    print(json.dumps({"file": a.file, "range": [a.lo, a.hi], "eligible_sites": len(sites), "library_size": len(lib),
                      "cost": {"probe_builds": 1, "probe_replays": replays}, "sites": out}, indent=1))


if __name__ == "__main__":
    main()
