"""Subprocess custody check (CF requirement D). Reads `strace -f -e trace=open,openat,execve` output on stdin (streamed with
strace -o '|...', so nothing large is written), counts opens and execs of ALL processes (Go builds included), and writes only the
forbidden and holdout hits to OUT.json. usage: strace_filter.py OUT.json HOLDOUT_PATH"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness_paths import FORBIDDEN  # noqa: E402

out, holdout = sys.argv[1], os.path.abspath(sys.argv[2])
PAT = re.compile(r'\b(open|openat|execve)\((?:AT_FDCWD, |\d+, )?"((?:[^"\\]|\\.)*)"')
n = {"lines": 0, "open": 0, "execve": 0, "forbidden": 0, "holdout_opened": 0}
hits = []
for line in sys.stdin:
    n["lines"] += 1
    m = PAT.search(line)
    if not m:
        continue
    call, path = m.group(1), m.group(2)
    n["execve" if call == "execve" else "open"] += 1
    if any(f in path for f in FORBIDDEN):
        n["forbidden"] += 1
        if len(hits) < 50:
            hits.append(line.strip()[:300])
    if os.path.basename(path) == os.path.basename(holdout) and path.endswith(holdout.split("/")[-1]):
        n["holdout_opened"] += 1
json.dump({"counts": n, "forbidden_lines": hits, "tool": "strace -f (all subprocesses)"}, open(out, "w"), indent=1, sort_keys=True)
