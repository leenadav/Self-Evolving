#!/usr/bin/env python3
"""Runner for the T arms (D primitive search, P placebo, A blind order) of relation experiment 3, for the key holder. Python 3.9, standard library only, no network, no T code.
It reads ONE file of valid messages and writes the candidate lists; it never sees T's engine, labels or keys, and it applies nothing to T. The key holder turns each candidate into a
check on T (the semantics are primsearch.holds: the trailing byte of a message equals the expression's value), runs T's gates, and releases coverage counts only.
  python3 -B t_arm_runner.py --views views.jsonl --out arms.json [--seed 0] [--max-blind 20000]
views.jsonl: one JSON object per line {"lineage": "<string>", "hex": "<valid message bytes in hex>"}; at least 3 lineages and 100 messages; the dependency must be a trailing byte.
arms.json: {"schema": "t-arms/1", "runner_sha256", "views_sha256", "D": {"candidates": [...], "evals": n}, "P": {...}, "A": {"candidates": [first max-blind of the seeded blind order]}}.
A candidate is [toff, expr] with expr = [op, term1, term2, const] in primsearch.py's form (JSON lists)."""
import argparse, hashlib, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import primsearch as P
import task3 as T3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--max-blind", type=int, default=20000)
    a = ap.parse_args()
    raw = open(a.views, "rb").read()
    views = []
    for l in raw.decode().splitlines():
        if l.strip():
            o = json.loads(l)
            views.append((str(o["lineage"]), bytes.fromhex(o["hex"])))
    if len({l for l, _ in views}) < 3 or len(views) < 100:
        sys.exit("need at least 3 lineages and 100 messages")
    cd = [0]; found = P.search(views, cd)
    cp = [0]; plac = P.search(views, cp, shuffle_positions=True)
    blind = T3.blind_space()
    random.Random("A|%d" % a.seed).shuffle(blind)
    out = {"schema": "t-arms/1", "runner_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(), "primsearch_sha256": hashlib.sha256(open(P.__file__, "rb").read()).hexdigest(),
           "task3_sha256": hashlib.sha256(open(T3.__file__, "rb").read()).hexdigest(), "views_sha256": hashlib.sha256(raw).hexdigest(), "n_views": len(views),
           "D": {"candidates": [[t, e] for t, e in found], "evals": cd[0]}, "P": {"candidates": [[t, e] for t, e in plac], "evals": cp[0]},
           "A": {"candidates": [[t, e] for t, e in blind[: a.max_blind]], "evals": 0}}
    json.dump(out, open(a.out, "w"), separators=(",", ":"))
    print("D: %d candidates, %d evals; P: %d candidates; A: %d" % (len(found), cd[0], len(plac), min(len(blind), a.max_blind)))


if __name__ == "__main__":
    main()
