"""ACQ-METRICS: report-only. Reads an EDv0 run ledger (run.jsonl) and prints, per gap (labels g01.. by first appearance), what the
acquisition cost: candidates listed, candidates per stage (the attempt's tally), charged checks by kind, replays / builds / observed
values (only when the run had --meters; otherwise "n/a", never estimated) and CPU seconds (cpu_s, acquisition_cpu_s, discovery_cpu_s
of the attempt record; wall time is not recorded). No gap ids, family names, paths or constants are printed. It changes no run path and picks no lever.

Readings (stated, not hidden):
  "flows used" = observed_values summed over the gap's charge records: one value per replayed input of the dev traffic, a PROXY
      (the Run's own label), available only with --meters.
  cpu_seconds = the attempt's cpu_s / acquisition_cpu_s / discovery_cpu_s as recorded: CPU seconds of the loop. Wall time: NOT RECORDED
      (the ledger holds no per-check elapsed time; none is estimated here).
  "candidates per stage" = the attempt's tally counters (built, build_failed, witness_invalid, dev_invalid, dev_unknown,
      replay_timeout, duplicate_skipped, witness_in_gap) plus n_candidates (the full ordered list).
  python3 acq_metrics.py RUN_JSONL
Python 3.9, standard library only.
"""
import sys

TALLY = ("built", "build_failed", "duplicate_skipped", "witness_invalid", "witness_in_gap", "dev_invalid", "dev_unknown", "replay_timeout")
METERS = ("builds", "replays", "observed_values")


def load(path):
    import json
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def summarize(records):
    """{label: row} with labels g01.. by first appearance of a gap in an attempt or charge record."""
    labels, rows = {}, {}

    def row(gap):
        lab = labels.setdefault(gap, "g%02d" % (len(labels) + 1))
        return rows.setdefault(lab, {"outcome": None, "n_candidates": None, "tally": {}, "charges": {}, "meters": {k: 0 for k in METERS},
                                     "metered": False, "cpu_s": 0.0, "acquisition_cpu_s": 0.0, "discovery_cpu_s": 0.0})
    for r in records:
        p = r.get("payload") if isinstance(r, dict) else None
        if not isinstance(p, dict) or p.get("gap") is None:
            continue
        if p.get("stage") == "charge":
            w = row(p["gap"])
            w["charges"][p.get("kind")] = w["charges"].get(p.get("kind"), 0) + 1
            m = p.get("meters")
            if isinstance(m, dict):
                w["metered"] = True
                for k in METERS:
                    w["meters"][k] += m.get(k) or 0
        elif p.get("stage") == "attempt":
            w = row(p["gap"])
            w["outcome"] = p.get("outcome")
            w["n_candidates"] = p.get("n_candidates")
            for k in TALLY:
                if (p.get("tally") or {}).get(k):
                    w["tally"][k] = p["tally"][k]
            for k in ("cpu_s", "acquisition_cpu_s", "discovery_cpu_s"):
                w[k] += p.get(k) or 0.0
    return rows


def render(rows):
    out = ["ACQ-METRICS (report-only). cpu_seconds are the loop's recorded CPU; wall time: not recorded; meters are n/a unless the run had --meters."]
    tot = {"charges": 0, "cpu_s": 0.0}
    for lab, w in rows.items():
        n_ch = sum(w["charges"].values())
        tot["charges"] += n_ch
        tot["cpu_s"] += w["cpu_s"]
        m = ("replays %d builds %d flows(observed_values) %d" % (w["meters"]["replays"], w["meters"]["builds"], w["meters"]["observed_values"])
             if w["metered"] else "replays n/a builds n/a flows n/a")
        out.append("%s outcome=%s candidates=%s charged_checks=%d (%s) %s cpu_seconds=%.1f acquisition_cpu_seconds=%.1f discovery_cpu_seconds=%.1f" % (
            lab, w["outcome"], w["n_candidates"], n_ch, ",".join("%s:%d" % kv for kv in sorted(w["charges"].items())) or "-", m,
            w["cpu_s"], w["acquisition_cpu_s"], w["discovery_cpu_s"]))
        out.append("    per stage: " + (" ".join("%s=%d" % kv for kv in sorted(w["tally"].items())) or "-"))
    out.append("total: gaps %d charged_checks %d cpu_seconds %.1f wall_time=not_recorded" % (len(rows), tot["charges"], tot["cpu_s"]))
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        print(__doc__)
        sys.exit(2)
    print(render(summarize(load(sys.argv[1]))))
