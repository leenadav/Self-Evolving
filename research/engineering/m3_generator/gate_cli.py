#!/usr/bin/env python3
"""Gate command for the arm harness (research/engineering/arm_harness): the harness runs `cmd + [candidate_file]` and reads the exit status (0 = pass).
  check_cmd  = [python3, gate_cli.py, --hidden DIR.hidden, check]     (S1 to S6, the visible inputs)
  submit_cmd = [python3, gate_cli.py, --hidden DIR.hidden, submit]    (S7, the sealed companion; the harness counts and caps the queries, as it does for every task)
The last stdout line is JSON {"stage": ..., "failure": ...} so the harness can record the stage. The task is rebuilt deterministically from the hidden record.
This process is the harness's, run outside the arm's jail: the arm never reads DIR.hidden."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as G


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--hidden", required=True); ap.add_argument("verb", choices=["check", "submit"]); ap.add_argument("candidate")
    a = ap.parse_args(argv)
    rec = json.load(open(os.path.join(a.hidden, "key.json")))
    d = rec["draw"]
    task = G.draw(d["condition"], d["stage"], d["index"], d["seed"], d.get("part", "D"))
    text = open(a.candidate).read().strip()
    if a.verb == "check":
        ok, stage, failure = task.check_detail(text)
    else:
        ok, stage, failure = bool(task.submit(text, {})), "S7", None
        if not ok:
            failure = "rejected by the sealed gate"
    print(json.dumps({"stage": stage, "failure": failure}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
