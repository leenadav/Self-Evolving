"""E19 analysis. usage: analyze.py SPLIT(dev|eval) -> prints table; writes results/e19_<split>.json"""
import json, pathlib, sys

S = pathlib.Path.home() / ".hermes/cache/scratch/e19/out"
R = pathlib.Path(__file__).resolve().parents[2] / "results"
ARMS = ["F", "P", "PK", "R"]


def load(p):
    d = {}
    for line in open(p):
        fam, arm, n, acc, dig = line.split()
        d[(fam, arm)] = (int(n), int(acc), dig)
    return d


def flags(a, b, arm):
    fams = sorted({f for f, x in a if x == arm} | {f for f, x in b if x == arm})
    return [f for f in fams if a.get((f, arm)) != b.get((f, arm))]


def main(split):
    base = load(S / "base.txt")
    nfam = len({f for f, _ in base})
    rows, crashed = [], []
    for mj in sorted(S.glob("*.mut.json")):
        m = json.load(open(mj))
        if m["split"] != split:
            continue
        out = S / (m["id"] + ".txt")
        if not out.exists() or out.stat().st_size == 0:
            crashed.append(m["id"]); continue
        cur = load(out)
        fl = {arm: flags(base, cur, arm) for arm in ARMS}
        rows.append({"id": m["id"], "fam": m["fam"], "flags": fl})
    live = [r for r in rows if any(r["flags"][a] for a in ARMS)]
    res = {"split": split, "mutants": len(rows) + len(crashed), "crashed": crashed, "live": len(live),
           "equivalent_or_unseen": [r["id"] for r in rows if r not in live], "arms": {}, "rows": rows}
    for a in ARMS:
        det = [r["fam"] in r["flags"][a] for r in live]
        ff = [len([f for f in r["flags"][a] if f != r["fam"]]) / (nfam - 1) for r in live]
        # shuffled attribution null: expected hit rate if the mutated family were a random other family
        shuf = [len([f for f in r["flags"][a] if f != r["fam"]]) / (nfam - 1) for r in live]
        res["arms"][a] = {"recall_live": sum(det) / max(1, len(live)), "detected": sum(det),
                          "killed_any": sum(bool(r["flags"][a]) for r in live),
                          "false_flag_rate": sum(ff) / max(1, len(live)),
                          "shuffled_recall": sum(shuf) / max(1, len(live))}
    R.mkdir(exist_ok=True)
    json.dump(res, open(R / f"e19_{split}.json", "w"), indent=1)
    print(f"mutants {res['mutants']} crashed {len(crashed)} live {len(live)} unseen {res['equivalent_or_unseen']}")
    for a, v in res["arms"].items():
        print(a, {k: round(x, 3) if isinstance(x, float) else x for k, x in v.items()})
    for r in rows:
        print(r["id"], {a: r["flags"][a] for a in ARMS})


if __name__ == "__main__":
    main(sys.argv[1])
