"""NEWDEV-1 end-to-end smoke on SYNTHETIC rows (run by hand; needs fable_dev and the pinned design inputs, ~3 min).
Two toy "families" (C1, C10) of 6 groups x 8 positives + 3 substitution mutants each, folds per RULE §5; no project
family, tool or judge is involved. Checks: the run completes, the outcome is a RULE §7 string, spy counts are present.

  python3 -B envcheck_newdev1_toy.py --design-inputs DIR (holding traffic_design.jsonl and b0_design_result.json)
"""
import argparse
import json
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import newdev1 as N  # noqa: E402


def toy_rows():
    rng = random.Random(7)
    rows = []
    for fam, base_len, magic in (("C1", 6, 0xF7), ("C10", 9, 0x3C)):
        out = []
        for t in range(6):
            g = "%s-g%d" % (fam, t)
            for j in range(8):
                body = bytes([magic, 0x01, t * 17 % 256, base_len + 4 * t]) + bytes(
                    rng.randrange(65, 90) for _ in range(base_len + 4 * t))
                rid = "%s-r%d-%d" % (fam, t, j)
                out.append({"family": fam, "id": rid, "group": g, "label": "pos", "step": "det" if j < 3 else "seeded",
                            "transport": "udp", "hex": body.hex()})
                for m in range(1, 4):
                    b = bytearray(body)
                    for _ in range(m):
                        b[rng.randrange(0, 4)] = rng.randrange(256)
                    out.append({"family": fam, "id": "%s-m%d" % (rid, m), "group": g, "label": "bang",
                                "edits": ["sub"] * m, "source": rid, "transport": "udp", "hex": bytes(b).hex()})
        cnt = {}
        for r in out:
            cnt[r["group"]] = cnt.get(r["group"], 0) + 1
        fold, size = {}, {"A": 0, "B": 0}
        for g in sorted(cnt, key=lambda g: (-cnt[g], g)):
            k = "A" if size["A"] <= size["B"] else "B"
            fold[g] = k
            size[k] += cnt[g]
        for r in out:
            r["fold"] = fold[r["group"]]
        rows += out
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design-inputs", required=True)
    ap.add_argument("--rule", required=True)
    a = ap.parse_args()
    d = tempfile.mkdtemp()
    rows = os.path.join(d, "rows.jsonl")
    with open(rows, "w") as f:
        for r in toy_rows():
            f.write(json.dumps(r) + "\n")
    out = os.path.join(d, "out")
    subprocess.run([sys.executable, "-B", os.path.join(HERE, "..", "newdev1.py"), "--fable-dev",
                    os.path.join(HERE, "..", "..", "fable_dev"), "--design-traffic",
                    os.path.join(a.design_inputs, "traffic_design.jsonl"), "--b0-result",
                    os.path.join(a.design_inputs, "b0_design_result.json"), "--rule", a.rule, "--rows", rows,
                    "--out", out], check=True)
    res = json.load(open(os.path.join(out, "newdev1_result.json")))
    assert res["outcome"] in N.OUTCOMES, res["outcome"]
    for f in N.FAMILIES:
        assert "spy" in res["families"][f] and "metrics" in res["families"][f]
    print("envcheck ok:", res["outcome"])


if __name__ == "__main__":
    main()
