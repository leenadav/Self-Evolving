#!/usr/bin/env python3
"""Normalise an EDv0 run ledger for byte-for-byte comparison across processes and hash seeds.

  python3 -B dev_gaps/ledger_norm.py RUN.jsonl WORKDIR [--stages order,localize,...]   -> normalised JSON lines on stdout

Dropped or rewritten, and nothing else:
  - record fields entry_sha256 and prev (the hash chain depends on the dropped fields below);
  - any payload key, at any depth, whose name matches TIMING (wall clock, CPU, elapsed, durations, performance timings, and
    an artifact's acquisition_cost, which is CPU seconds);
  - in every string: the run's WORKDIR prefix becomes <WORK>, the replay tempdirs /tmp/evo_* become <TMP>.
On stderr, one JSON line {"dropped_keys": {name: count}, "records": n}: every key name the run dropped, so a reader can
check that only timing keys (and entry_sha256/prev) were removed.
Everything else (stage order, gap ids, candidate ids and order, charge events, witness store order, verdicts) is kept.
Python 3.9, standard library only."""
import json
import re
import sys

TIMING = re.compile(r"(^wall_t$|^acquisition_cost$|cpu|seconds|elapsed|_ms$|_ns$|^ns_|^ms_|^time|_time$|^dataplane_perf$|^perf$|^started$|^ended$)")
TMP = re.compile(r"/tmp/evo_[A-Za-z0-9_]+")


def norm(v, work, dropped=None):
    if isinstance(v, dict):
        out = {}
        for k, x in v.items():
            if TIMING.search(k):
                if dropped is not None:
                    dropped[k] = dropped.get(k, 0) + 1
                continue
            out[k] = norm(x, work, dropped)
        return out
    if isinstance(v, list):
        return [norm(x, work, dropped) for x in v]
    if isinstance(v, str):
        return TMP.sub("<TMP>", v.replace(work, "<WORK>"))
    return v


def main(argv):
    path, work = argv[0], argv[1].rstrip("/")
    stages = set(argv[argv.index("--stages") + 1].split(",")) if "--stages" in argv else None
    dropped, n = {}, 0
    for line in open(path):
        r = json.loads(line)
        p = r.get("payload") or {}
        if stages is not None and p.get("stage") not in stages and not (stages and "knowledge" in stages and r.get("kind") == "knowledge"):
            continue
        for k in ("entry_sha256", "prev"):
            if k in r:
                dropped[k] = dropped.get(k, 0) + 1
        r = {k: v for k, v in r.items() if k not in ("entry_sha256", "prev")}
        n += 1
        sys.stdout.write(json.dumps(norm(r, work, dropped), sort_keys=True) + "\n")
    sys.stderr.write(json.dumps({"dropped_keys": dict(sorted(dropped.items())), "records": n}) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
