"""Per test task, the top-10 candidate sites of a frozen weight file, for the key holder (M11 part B audit).
Rows: task, rank (1-10), nid, line, score. Key-free: the order uses T's code and traffic only."""
import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import qm27  # noqa: E402

if __name__ == "__main__":
    data, weights, out = sys.argv[1], sys.argv[2], sys.argv[3]
    w = json.load(open(weights))["w"]
    rows, skipped = qm27.load(data, [12, 13, 14])
    with open(out, "w") as f:
        for tid, feats, _, ids in rows:
            order = sorted(range(len(feats)), key=lambda j: (-qm27.score_of(w, feats[j]), ids[j][0]))[:10]
            for r, j in enumerate(order, 1):
                f.write(json.dumps({"task": tid, "rank": r, "nid": ids[j][0], "line": ids[j][1],
                                    "score": round(qm27.score_of(w, feats[j]), 6)}, sort_keys=True) + "\n")
    print(len(rows), "tasks; skipped", skipped)
