"""TIMEOUT-SUMMARY: report-only. Reads an EDv0 run ledger (run.jsonl) and prints, per gap, the number of replay_timeout
records, the total of their recorded timeout seconds, and the candidate ids that hit them. Gaps are labelled g01.. in order of
first appearance; no gap ids, family names or constants are printed. It changes no run path and picks no lever.

The seconds are the timeout limit recorded in each replay_timeout record (300 by default, the --replay-call-cap value when set):
the time a timed-out call is allowed to take, not a measured wall time.
  python3 timeout_summary.py RUN_JSONL [--ids]   (--ids lists the candidate ids; the default prints counts and seconds only)
  tests: python3 -B -m unittest tests.test_timeout_summary (from this directory)
Python 3.9, standard library only.
"""
import json
import sys


def timeout_rows(records):
    """(gap, candidate_id, seconds) for every replay_timeout record, in ledger order."""
    out = []
    for r in records:
        p = r.get("payload") if isinstance(r, dict) else None
        if isinstance(p, dict) and p.get("stage") == "replay_timeout" and "candidate_id" in p:
            rt = p.get("replay_timeout") or {}
            out.append((p.get("gap"), p["candidate_id"], rt.get("seconds") or 0))
    return out


def summarize(records):
    """{label: {"count", "seconds", "ids"}} with labels g01.. by first appearance."""
    labels, res = {}, {}
    for gap, cid, sec in timeout_rows(records):
        lab = labels.setdefault(gap, "g%02d" % (len(labels) + 1))
        row = res.setdefault(lab, {"count": 0, "seconds": 0, "ids": []})
        row["count"] += 1
        row["seconds"] += sec
        row["ids"].append(cid)
    return res


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def render(res, ids=False):
    lines = ["gap  timeouts  recorded_timeout_seconds_total" + ("  candidate_ids" if ids else "")]
    for lab, row in res.items():
        lines.append("%-4s %8d  %30d" % (lab, row["count"], row["seconds"]) + (("  " + ",".join(row["ids"])) if ids else ""))
    lines.append("total %7d  %30d" % (sum(r["count"] for r in res.values()), sum(r["seconds"] for r in res.values())))
    lines.append("seconds are the recorded timeout limits, not measured wall time. Report-only.")
    return "\n".join(lines)


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    print(render(summarize(load(argv[0])), ids="--ids" in argv[1:]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
