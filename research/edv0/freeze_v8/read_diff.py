#!/usr/bin/env python3
"""(Copied unchanged from the project folder edv0/f4/read_diff.py, used for the f4, f4b, f4c, dk3 and dk4 traces; only
--learner-uid was added.) Post-run diff of a fanotify read trace (fan_watch.py TSV: path, uid, exec) against the ledgered read set of a freeze head.

  python3 -I read_diff.py TRACE.tsv --closure freeze_<h>_shas.txt --addendum freeze_<h>_addendum_shas.txt --top /srv/edv0-XX

Prints, as JSON:
  new_learner_paths   learner (uid 62200) opens that are neither import-closure files, addendum paths, toolchain files, nor gate views
  missing_ledgered    ledgered closure/addendum files the learner did not open this run (information, not a failure)
  forbidden_learner   uid 62200 opens under a forbidden tree (gate, admitted, broker, base, d0, cand, the operator's op/ and d0/, /home, /mnt)
  forbidden_unattributed  uid -1 opens under a forbidden tree: NOT attributed to anyone, listed in full for a human to judge
  counts              opens per uid
Exit status 1 when new_learner_paths or forbidden_learner is non-empty, else 0."""
import argparse
import collections
import json
import sys

LEARNER = "62200"   # the gate's learner uid (research/evo/gate); --learner-uid overrides


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--closure", required=True)
    ap.add_argument("--addendum", required=True)
    ap.add_argument("--top", required=True, help="the run's top directory, e.g. /srv/edv0-f4")
    ap.add_argument("--learner-uid", default=LEARNER)
    a = ap.parse_args()
    learner_uid = str(a.learner_uid)
    top = a.top.rstrip("/")
    code = top + "/code/"
    closure = {l.split()[1] for l in open(a.closure) if l.strip() and not l.startswith("#")}
    add_repo, add_abs = set(), set()
    for l in open(a.addendum):
        if l.startswith("#") or "|" not in l:
            continue
        p = l.rsplit("|", 1)[1].strip().split(" (")[0]
        (add_abs if p.startswith("/") else add_repo).add(p)
    gate_rt = {p for p in add_repo if p.startswith("research/evo/gate/")}   # gate-lane runtime: provisioned into <root>/lib by the supervisor
    known = {code + p for p in closure | (add_repo - gate_rt)} | {top + "/root/lib/" + p.rsplit("/", 1)[1] for p in gate_rt} \
        | {p for p in add_abs if p.startswith(top)}
    known.add(code + "data/traffic_dev.jsonl")   # the addendum ledgers its source path; the learner reads the operator's copy here
    forbidden = tuple(top + s for s in ("/root/gate", "/root/admitted", "/root/broker", "/root/base", "/root/d0", "/root/cand", "/op", "/d0")) + ("/home", "/mnt")
    rows = []
    for l in open(a.trace):
        p, uid, ex = l.rstrip("\n").split("\t")
        rows.append((p, uid, ex))
    learner = {p for p, u, _ in rows if u == learner_uid}
    new = sorted(p for p in learner if p not in known and not p.startswith((top + "/root/toolchain/", top + "/root/view/")))
    missing = sorted(p[len(code):] for p in known if p.startswith(code) and p not in learner)
    out = {"new_learner_paths": new, "missing_ledgered": missing,
           "forbidden_learner": sorted(p for p, u, _ in rows if u == learner_uid and p.startswith(forbidden)),
           "forbidden_unattributed": sorted(p for p, u, _ in rows if u == "-1" and p.startswith(forbidden)),
           "counts": dict(sorted(collections.Counter(u for _, u, _ in rows).items()))}
    print(json.dumps(out, indent=1))
    sys.exit(1 if out["new_learner_paths"] or out["forbidden_learner"] else 0)


if __name__ == "__main__":
    main()
