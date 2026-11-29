"""Q-M-27 refits on feature groups (PREREG_QM27_REFITS.md)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qm27  # noqa: E402

GROUPS = {"code_only": lambda k: k == "bias" or k == "pos" or k.split("=")[0] in ("op", "opnd", "const", "loop"),
          "traffic_derived": lambda k: k in ("bias", "near", "near_inf", "depth")}


def keep(rows, f):
    return [(t, [{k: v for k, v in x.items() if f(k)} for x in fs], p, i) for t, fs, p, i in rows]


if __name__ == "__main__":
    data, out = sys.argv[1], sys.argv[2]
    tr, _ = qm27.load(data, [5, 6, 7])
    te, skipped = qm27.load(data, [12, 13, 14])
    res = {}
    for name, f in GROUPS.items():
        w = qm27.fit(keep(tr, f))
        res[name] = {"summary": qm27.summary(qm27.evaluate(w, keep(te, f))), "w": {k: round(v, 6) for k, v in sorted(w.items())}}
        print(name, json.dumps(res[name]["summary"]))
    with open(out, "w") as fh:
        json.dump({"schema": "qm27-refits/1", "skipped": skipped, "results": res}, fh, indent=1, sort_keys=True)
