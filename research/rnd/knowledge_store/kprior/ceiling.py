#!/usr/bin/env python3
"""Per-key information ceiling from the generator's PUBLIC development tables (prereg amendment A1), computed before any evaluation run.
ceiling(k) = KL(P_k || uniform over the plantable recipes at k), in bits, where P_k is the condition's renormalised recipe table
(generate.condition_tables). The per-task ceiling is ceiling(key of the task) under the table the task was drawn from.
  python3 -B ceiling.py --out results/ceiling.json"""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kp_common as K


def ceilings(cond):
    tb, kw = K.G.condition_tables(cond)
    per = {}
    for k in kw:
        P = tb[k]
        per[str(k)] = sum(p * math.log2(p * len(P)) for p in P.values() if p > 0)
    z = sum(kw.values())
    return {"per_key_bits": per, "key_weights": {str(k): v for k, v in kw.items()}, "expected_bits": sum(kw[k] / z * per[str(k)] for k in kw)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args()
    out = {"definition": "KL(P_k || uniform over plantable recipes at k), bits", "conditions": {c: ceilings(c) for c in ("E1", "E2", "E3", "E4")}}
    json.dump(out, open(a.out, "w"), indent=1, sort_keys=True)
    for c, v in out["conditions"].items():
        print(c, "expected ceiling %.3f bits" % v["expected_bits"], {k: round(x, 2) for k, x in v["per_key_bits"].items()})


if __name__ == "__main__":
    main()
