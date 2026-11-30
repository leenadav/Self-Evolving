#!/usr/bin/env python3
"""Write the tasks still open after a run, for the next operator's --open-from (math lane).

Input: a result JSON with a "tasks" map whose rows carry "all" (covered: train and holdout). Output: {"tasks": {id: {}}}
for every row whose "all" is false. Standard library only; reads and writes only the two named files.

  python3 -B open_after.py --in lib_lib_P.json --out open_P.json
  python3 -B open_after.py --self-test
"""
import argparse
import json
import os
import sys
import tempfile


def open_tasks(rows):
    return {t: {} for t in sorted(rows) if not rows[t].get("all")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        assert open_tasks({"a": {"all": True}, "b": {"all": False}, "c": {}}) == {"b": {}, "c": {}}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.json")
            json.dump({"tasks": {"z": {"all": False}}}, open(p, "w"))
            assert open_tasks(json.load(open(p))["tasks"]) == {"z": {}}
        print("open_after self-test: ok")
        return 0
    rows = json.load(open(a.inp))["tasks"]
    out = {"tasks": open_tasks(rows)}
    json.dump(out, open(a.out, "w"), indent=1, sort_keys=True)
    print(len(out["tasks"]), "open")
    return 0


if __name__ == "__main__":
    sys.exit(main())
