#!/usr/bin/env python3
"""E8 A1: P1 validation for guided vs blind repair search (and found-rate / calls)."""
import json, collections, pathlib, sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "e1_probe"))
import analyze as A  # noqa: E402
from summarize import ber_lengths  # noqa: E402

R = A.R


def main():
    P = A.payloads()
    rows = [json.loads(l) for l in open(R / "e8_guided.jsonl")]
    out = {}
    for key in ("guided", "blind"):
        val = {}
        per = collections.defaultdict(lambda: [0, 0, 0, 0])  # found(size>=1), found(size0), edits, calls
        lens_by_id = {}
        for r in rows:
            act = set()
            for e in r[key] or []:
                g = per[r["family"]]
                g[2] += 1; g[3] += e["calls"]
                if e["found"]:
                    if e["min"]:
                        g[0] += 1; act |= set(e["min"])
                    else:
                        g[1] += 1
            lens_by_id[r["id"]] = act
        for F in ("kerberos", "snmp", "_pooled"):
            tp = fp = fn = 0; parsed = 0
            for r in rows:
                if F != "_pooled" and r["family"] != F or F == "_pooled" and r["family"] not in ("kerberos", "snmp"):
                    continue
                gt = ber_lengths(P[r["id"]])
                if gt is None:
                    continue
                parsed += 1
                gt = {o for o in gt if o < 64}
                act, sing = lens_by_id[r["id"]], set(r["single"] or [])
                tp += len(act & gt); fp += len(act - gt); fn += len((gt & sing) - act)
            val[F] = {"parsed": parsed, "tp": tp, "fp": fp, "fn": fn, "precision": round(tp / max(1, tp + fp), 3),
                      "recall": round(tp / max(1, tp + fn), 3)}
        out[key] = {"ber_validation": val,
                    "per_family": {f: {"repairs": g[0], "free_edits": g[1], "edits": g[2], "calls": g[3]}
                                   for f, g in sorted(per.items()) if g[0]}}
    json.dump(out, open(R / "e8_guided_summary.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
