"""Compare two EDv0 run ledgers (OFF vs --replay-call-cap), name-blind: counts only.

Usage: replay_call_cap_compare.py OFF_run.jsonl ON_run.jsonl
Drops the time fields, then reports records, differing positions (with the
differing payload keys), replay_timeout counts per gap (gap labels g01..),
OFF-only / ON-only timeout pairs, recorded seconds, and the run_end rows.
SELECTED-ON (idea from the g05 census, one gap), dev, R. Report only.
"""
import json
import sys

TIME = {"entry_sha256", "prev", "wall_t", "cpu_s", "elapsed_s", "charged_cpu_s",
        "charged_elapsed_s", "acquisition_cpu_s", "discovery_cpu_s",
        "dataplane_perf", "acquisition_cost"}


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in TIME and k != "seconds"}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o


def timeouts(recs):
    return [(r["payload"]["gap"], r["payload"]["candidate_id"], r["payload"]["replay_timeout"]["seconds"])
            for r in recs
            if isinstance(r.get("payload"), dict) and r["payload"].get("stage") == "replay_timeout"
            and "candidate_id" in r["payload"]]


def main(off_path, on_path):
    off, on = load(off_path), load(on_path)
    print("records", len(off), len(on))
    diffs = []
    for i, (a, b) in enumerate(zip(off, on)):
        sa, sb = strip(a), strip(b)
        if sa != sb:
            pa, pb = sa.get("payload", {}), sb.get("payload", {})
            keys = sorted(k for k in set(pa) | set(pb) if pa.get(k) != pb.get(k)) if isinstance(pa, dict) else ["*"]
            diffs.append((i, keys))
    print("differing positions", len(diffs), diffs)
    to_off, to_on = timeouts(off), timeouts(on)
    gaps = sorted({g for g, _, _ in to_off + to_on})
    label = {g: "g%02d" % (n + 1) for n, g in enumerate(gaps)}
    for name, t in (("OFF", to_off), ("ON", to_on)):
        per = {}
        for g, _, _ in t:
            per[label[g]] = per.get(label[g], 0) + 1
        print(name, "timeouts", len(t), "by gap", per, "seconds", sorted({s for _, _, s in t}))
    so = {(g, c) for g, c, _ in to_off}
    sn = {(g, c) for g, c, _ in to_on}
    print("OFF-only", len(so - sn), "ON-only", len(sn - so))
    print("run_end equal", strip(off[-1]) == strip(on[-1]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
