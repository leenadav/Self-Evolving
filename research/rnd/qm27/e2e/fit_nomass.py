"""The ablation weights: qm27's learner refitted on the same training tasks without the traffic-mass feature."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qm27  # noqa: E402

DROP = ("mass",)

if __name__ == "__main__":
    data, out = sys.argv[1], sys.argv[2]
    rows, skipped = qm27.load(data, [5, 6, 7])
    rows = [(t, [{k: v for k, v in f.items() if k not in DROP} for f in fs], p, i) for t, fs, p, i in rows]
    w = qm27.fit(rows)
    with open(out, "w") as f:
        json.dump({"schema": "qm27-weights/1", "seeds": [5, 6, 7], "tasks": len(rows), "skipped": skipped,
                   "dropped": list(DROP), "w": {k: round(v, 6) for k, v in sorted(w.items())}}, f, indent=1,
                  sort_keys=True)
