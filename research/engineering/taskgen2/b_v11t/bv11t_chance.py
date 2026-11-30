"""Per-task chance table for B-V11T (hash this file before scoring). For each task dir: M_i = number of condition lines of engine.py; chance_k = min(k, M_i)/M_i.
Usage: python3 bv11t_chance.py task_dir [task_dir ...]  -> one JSON line per task. Reads engine.py only."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b_v11t as B

for d in sys.argv[1:]:
    M = len(B.condition_lines(open(os.path.join(d, "engine.py")).read()))
    print(json.dumps({"task_dir": d, "M": M, **{"chance_top%d" % k: min(k, M) / float(M) for k in (1, 3, 10)}}, sort_keys=True))
