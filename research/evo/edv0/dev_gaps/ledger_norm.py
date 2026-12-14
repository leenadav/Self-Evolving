#!/usr/bin/env python3
"""Normalise an EDv0 run ledger for byte-for-byte comparison across processes and hash seeds.

  python3 -B dev_gaps/ledger_norm.py RUN.jsonl WORKDIR [--stages order,localize,...]   -> normalised JSON lines on stdout

Dropped or rewritten, and nothing else:
  - record fields entry_sha256 and prev (the hash chain depends on the dropped fields below);
  - any payload key, at any depth, named in TIMING_KEYS: an explicit list of wall-clock, CPU and performance measurements
    (and an artifact's acquisition_cost, which is CPU seconds). "seconds" is a measured duration everywhere except directly
    inside a "replay_timeout" record, where it is the configured replay cap and is kept. Every other key is compared,
    including counts and flags whose names merely look like timing (timeout_budget, timeout, timeout_seconds, ...);
  - in every string: the run's WORKDIR prefix becomes <WORK>, the replay tempdirs /tmp/evo_* become <TMP>.
On stderr, one JSON line {"dropped_keys": {name: count}, "kept_timing_like": {name: count}, "unlisted_timing_like": [name],
"wall_seconds_not_configured": [value], "records": n}: every key name the run dropped, so a reader can check that only timing keys (and entry_sha256/prev) were
removed; every kept key whose name the pre-14-Dec regex (OLD_TIMING) would have dropped, so a reader sees what is now compared
that was not before; and those among them in neither TIMING_KEYS nor KEEP_KEYS (should be empty; tests/test_norm_inventory.py
enforces it for the code at PR time); and any wall_seconds value other than the configured budget (should be empty: a
measured duration under a kept name, see CONFIGURED_WALL_SECONDS).
Until 14 Dec the rule was the regex OLD_TIMING, which also dropped the tally key timeout_budget (^time), so a b6-style identity
could not see a change in it (CF note on #463).
Everything else (stage order, gap ids, candidate ids and order, charge events, witness store order, verdicts) is kept.
Python 3.9, standard library only."""
import json
import re
import sys

# Every measured timing key the EDv0 run, core, adapter and the isolated gate write (inventory of edv0 run/, core/, adapter/,
# research/evo/gate and 18 recorded ledgers, 14 Dec). Every name here also matches OLD_TIMING, so the new rule drops a subset
# of what the old one dropped: an identity can only become stricter. A new timing key must be added here by name; an unlisted one is compared (and shows in
# kept_timing_like when it looks like timing), so a missed key fails an identity loudly instead of hiding a change.
TIMING_KEYS = frozenset([
    "wall_t", "started", "ended",                                    # wall clock
    "seconds",                                                       # measured durations (builds, go test, gate); see KEEP_SECONDS_UNDER
    "cpu_s", "acquisition_cpu_s", "discovery_cpu_s", "acquisition_cost",   # CPU seconds
    "cpu_us_per_flow", "replay_cpu_ratio", "ns_op", "ns_op_ratio", "p50_ns", "p99_ns",   # performance measurements
    "dataplane_perf", "perf",                                        # whole performance records
    # the isolated gate's responses and records (research/evo/gate), when a run stores them
    "time", "elapsed_s", "jobs_cpu_s", "learner_reported_cpu_s", "gate_verify_cpu_s", "gate_verify_elapsed_s", "gate_jobs_cpu_s",
    "ctime_ns",
]) | frozenset([
    # ADDED after 14 Dec (names that never existed under the old regex, so no recorded identity rested on them; they need not match
    # OLD_TIMING): HANG-3 measured chunk walls and the parent timing record (--chunk-walls / --parent-relative-cap)
    "chunk_wall_s", "parent_timing",
])
ADDED_TIMING_KEYS = frozenset(["chunk_wall_s", "parent_timing"])
KEEP_SECONDS_UNDER = frozenset(["replay_timeout"])   # {"replay_timeout": {"seconds": <the configured cap>}}: configuration, kept
# LIMIT (KH, 14 Dec): under --parent-relative-cap that cap is derived from measured parent walls, and this normaliser still keeps
# it, so an identity check between two ledgers where either has the flag on fails on replay_timeout.seconds. Such a comparison must
# strip that key itself (the HANG-3 evidence compare script does); ledger_norm alone is not an identity check for flag-on runs.
# Keys whose names look like timing (they match OLD_TIMING) but are deterministic and intentionally COMPARED: counts, flags and
# configured limits. A key the code writes that looks like timing must be in TIMING_KEYS or here: tests/test_norm_inventory.py
# scans edv0 run/, core/, adapter/ and research/edv0/harness (and a toy run's ledger) and fails at PR time on an unlisted one.
KEEP_KEYS = frozenset([
    "timeout_budget",            # run tally: the replay-timeout budget stopped this gap (PR B)
    "timeout",                   # threshold probe: count of STATUS_TIMEOUT inputs; adapter replay: per-case timeout flag
    "timeout_seconds",           # adapter runner contract: configured artifact timeout
    "executor_timeout_seconds",  # adapter runner contract: configured executor timeout
    "wall_seconds",              # adapter runner contract: configured wall budget (CONFIGURED_WALL_SECONDS); see the note below
])
# wall_seconds is kept because in the EDv0 tree it is only the runner contract's configured budget (adapter.py, value below).
# The same name is a MEASURED duration elsewhere (m1_pipeline/m1.py, m2_pipeline/m2.py, arm_harness/harness_v2.py and
# arm_harness.py, llm_gateway.py). If M1/M2 or arm-harness output is ever stored in a ledger that goes through this
# normaliser, that path must go to TIMING_KEYS (path-aware, like "seconds" under replay_timeout) in a reviewed change first.
# Until then, the CLI's stderr reports every wall_seconds value that is not the configured one (wall_seconds_not_configured),
# and tests/test_norm_inventory.py checks that the scanned code only ever writes the configured constant.
CONFIGURED_WALL_SECONDS = 3600
OLD_TIMING = re.compile(r"(^wall_t$|^acquisition_cost$|cpu|seconds|elapsed|_ms$|_ns$|^ns_|^ms_|^time|_time$|^dataplane_perf$|^perf$|^started$|^ended$)")
TMP = re.compile(r"/tmp/evo_[A-Za-z0-9_]+")


def timing_like(key):
    """True when the name looks like timing (the pre-14-Dec regex), whether it is dropped or kept."""
    return bool(OLD_TIMING.search(key))


def unlisted(key, parent=None):
    """True for a timing-looking key that is in neither TIMING_KEYS nor KEEP_KEYS (nor the configured replay cap): it is compared
    by default, and it needs a reviewed decision before it reaches a ledger."""
    if not timing_like(key) or key in TIMING_KEYS or key in KEEP_KEYS:
        return False
    return not (key == "seconds" and parent in KEEP_SECONDS_UNDER)


def wall_seconds_not_configured(v, out=None):
    """Distinct wall_seconds values, at any depth of v, that differ from CONFIGURED_WALL_SECONDS (a measured duration under a
    kept name). Should be empty for every EDv0 ledger."""
    out = set() if out is None else out
    if isinstance(v, dict):
        for k, x in v.items():
            if k == "wall_seconds" and x != CONFIGURED_WALL_SECONDS:
                out.add(json.dumps(x, sort_keys=True))
            wall_seconds_not_configured(x, out)
    elif isinstance(v, list):
        for x in v:
            wall_seconds_not_configured(x, out)
    return out


def is_timing(key, parent=None):
    """True when `key` (a dict key whose enclosing dict sits under the key `parent`) is a measured timing value."""
    if key == "seconds" and parent in KEEP_SECONDS_UNDER:
        return False
    return key in TIMING_KEYS


def norm(v, work, dropped=None, kept=None, parent=None):
    if isinstance(v, dict):
        out = {}
        for k, x in v.items():
            if is_timing(k, parent):
                if dropped is not None:
                    dropped[k] = dropped.get(k, 0) + 1
                continue
            if kept is not None and OLD_TIMING.search(k):
                kept[k] = kept.get(k, 0) + 1
            out[k] = norm(x, work, dropped, kept, k)
        return out
    if isinstance(v, list):
        return [norm(x, work, dropped, kept, parent) for x in v]
    if isinstance(v, str):
        return TMP.sub("<TMP>", v.replace(work, "<WORK>"))
    return v


def main(argv):
    path, work = argv[0], argv[1].rstrip("/")
    stages = set(argv[argv.index("--stages") + 1].split(",")) if "--stages" in argv else None
    dropped, kept, wall, n = {}, {}, set(), 0
    for line in open(path):
        r = json.loads(line)
        p = r.get("payload") or {}
        if stages is not None and p.get("stage") not in stages and not (stages and "knowledge" in stages and r.get("kind") == "knowledge"):
            continue
        for k in ("entry_sha256", "prev"):
            if k in r:
                dropped[k] = dropped.get(k, 0) + 1
        r = {k: v for k, v in r.items() if k not in ("entry_sha256", "prev")}
        wall_seconds_not_configured(r, wall)
        n += 1
        sys.stdout.write(json.dumps(norm(r, work, dropped, kept), sort_keys=True) + "\n")
    sys.stderr.write(json.dumps({"dropped_keys": dict(sorted(dropped.items())), "kept_timing_like": dict(sorted(kept.items())),
                                 # a kept "seconds" sits under replay_timeout (any other "seconds" is dropped)
                                 "unlisted_timing_like": sorted(k for k in kept if unlisted(k, "replay_timeout" if k == "seconds" else None)),
                                 "wall_seconds_not_configured": sorted(wall), "records": n}) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
