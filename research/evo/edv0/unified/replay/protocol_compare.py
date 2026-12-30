"""Compare two result.json files of the protocol replay (declared in DECLARATION_REPLAY_PROTOCOL.md).
    python3 protocol_compare.py OLD_RESULT NEW_RESULT
First a byte comparison (sha256 of both). Then, for part in (result, shuffled) and EVERY key of either file (picks, inner, outer, outer_clean, curve, memorise, predicted,
predicted_per, n_pos, points, budgets, gates, taus, engines, late_engines, families, base_point), the parsed values are compared; for the outer points (strict, tight, mid,
balanced, wide, loose and the * reference points) and for curve and memorise every token's tp, fpb, fpo, n is compared and the sums are printed. A key-order difference
with equal parsed values is listed and does not fail. Exit 0 only if every parsed value is equal."""
import hashlib
import json
import sys

LABEL = "replay mode: confirmation off, so this does not show no-harm for the K>0 config"


def walk(a, b, path, diffs):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                diffs.append("%s/%s only in %s" % (path, k, "new" if k in b else "old"))
            else:
                walk(a[k], b[k], path + "/" + str(k), diffs)
    elif a != b:
        diffs.append("%s: old %s, new %s" % (path, json.dumps(a)[:60], json.dumps(b)[:60]))


def sums(d):
    out = {}
    for point, per in sorted(d.items()):
        if isinstance(per, dict) and per and all(isinstance(v, dict) and "tp" in v for v in per.values()):
            out[point] = tuple(sum(v.get(k, 0) for v in per.values()) for k in ("tp", "fpb", "fpo", "n"))
    return out


def main():
    print(LABEL)
    po, pn = sys.argv[1], sys.argv[2]
    bo, bn = open(po, "rb").read(), open(pn, "rb").read()
    print("old result.json sha256 %s, new %s: byte-identical: %s" % (hashlib.sha256(bo).hexdigest()[:8], hashlib.sha256(bn).hexdigest()[:8], bo == bn))
    o, n = json.loads(bo), json.loads(bn); diffs = []
    walk(o, n, "", diffs)
    print("keys compared per part: %s" % sorted(set(next(iter(o.values()))["result"]) | set(next(iter(n.values()))["result"])))
    print("parsed values equal everywhere: %s (%d differences)" % (not diffs, len(diffs)))
    for d in diffs[:40]:
        print("  DIFF", d)
    for menu, part in o.items():
        for which in ("result", "shuffled"):
            so, sn = sums(part[which]["outer"]), sums(n[menu][which]["outer"])
            print("%s outer sums (tp, fpb, fpo, n) equal: %s" % (which, so == sn))
            if which == "result":
                for pt in sorted(so):
                    print("  %-10s old %s new %s" % (pt, so[pt], sn.get(pt)))
    if bo != bn and not diffs:
        print("byte difference with all parsed values equal (key order or float text): listed, does not fail")
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
