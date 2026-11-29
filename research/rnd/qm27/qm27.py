"""Q-M-27: a prior over candidate sites learned across tasks (M09 Q-M-27). Key-free; LLM off.

  python3 -B qm27.py gen   --seeds 5,6,7 --out DIR           discovery bundles (relabel share 1.0), as ACQ-1
  python3 -B qm27.py fit   --data DIR --seeds 5,6,7 --out weights.json
  python3 -B qm27.py eval  --data DIR --seeds 12,13,14 --weights weights.json --out eval.json
  python3 -B qm27.py --self-test

Question: does a prior learned on other tasks put the gap's site at an expected rank below (H+1)/2, the rank of a
random order, among the H candidate sites the planner sees?

- Candidates are the planner's own site-level candidates (acq1/planner.py: site_cells(cells_of(bundle))). Each has
  name-free features read from T's code and the unlabelled traffic only.
- A task's gap sites, for fitting and for scoring, are the decisive comparisons of T on the labels.json entries whose
  label differs from T's answer (the passive labels; no key, no oracle server, no *.hidden). A task with no such
  entry has no known site and is left out, and the count is reported.
- The model is a conditional logit over the candidates of a task (softmax within the task), fitted by gradient
  ascent with an L2 penalty. The rank of a task is the 1-based position of its first gap site in the model's order.
"""
import argparse
import hashlib
import json
import math
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ACQ = os.path.join(os.path.dirname(HERE), "acq1")
GEN = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engineering", "m3_generator")
sys.path.insert(0, ACQ)
import planner as PL  # noqa: E402
import run_dev as RD  # noqa: E402

L2 = 1e-2
EPOCHS = 300
LR = 0.1


def task_ids():
    return [(c, st, i) for c in ("E1", "E2", "E3", "E4", "E5") for st in (1, 2, 3) for i in (3, 8)]


def gen(seeds, out):
    for s in seeds:
        for c, st, i in task_ids():
            b = os.path.join(out, "s%d" % s, "%s-s%d-i%d" % (c, st, i))
            if os.path.isdir(b):
                continue
            subprocess.run([sys.executable, "-B", os.path.join(GEN, "discover.py"), "--condition", c, "--stage", str(st),
                            "--index", str(i), "--seed", str(s), "--beta", repr(RD.beta_for(c, st, i, s)),
                            "--traffic-n", "2000", "--with-labels", "--relabel-share", "1.0", "--n-labels", "128",
                            "--out", b], check=True, stdout=subprocess.DEVNULL)
            h = b + ".hidden"  # the generator's key; never read here, removed so nothing can read it later
            if os.path.isdir(h):
                subprocess.run(["rm", "-rf", h], check=True)


def features(s, src_lines, shapes):
    """Name-free features of one candidate site."""
    shp = shapes.get(s["nid"], "")
    ops, opnd, const, loop = (shp.split("|") + ["", "", "", ""])[:4]
    f = {"bias": 1.0,
         "depth": math.log1p(s["depth"]),
         "near": math.log1p(s["near"]) if s["near"] != float("inf") else 0.0,
         "near_inf": float(s["near"] == float("inf")),
         "mass": math.log1p(len(s["inputs"])),
         "ord": math.log1p(s["ordinary_hits"]),
         "ord0": float(s["ordinary_hits"] == 0),
         "pos": s["line"] / float(max(1, src_lines)),
         "op=" + ops: 1.0, "opnd=" + opnd: 1.0, "const=" + const: 1.0, "loop=" + loop: 1.0}
    return f


def task_rows(bundle):
    """(candidate features, the indices of gap sites) for one bundle; gap sites from the passive labels only."""
    t, cands, _ = PL.cells_of(bundle)
    sites = sorted(PL.site_cells(cands), key=lambda s: (s["nid"]))
    with open(os.path.join(bundle, "engine.py")) as f:
        n_lines = len(f.read().splitlines())
    with open(os.path.join(bundle, "labels.json")) as f:
        labels = json.load(f)
    gap_nids = set()
    for r in labels:
        out, tr = t.run(bytes.fromhex(r["hex"]))
        if (r["label"] or None) != (out or None) and tr:
            gap_nids.add(tr[-1][0])
    feats = [features(s, n_lines, t.shapes) for s in sites]
    pos = [j for j, s in enumerate(sites) if s["nid"] in gap_nids]
    return feats, pos, [(s["nid"], s["line"]) for s in sites]


def shape_key(f):
    return "|".join(sorted(k for k in f if k.split("=")[0] in ("op", "opnd", "const", "loop")))


def fit_count(rows, alpha=1.0):
    """The K-prior baseline of the same kind (#229): Dirichlet counts of the gap sites' shapes, alpha = 1.
    P(shape | gap) = (count + alpha) / (total + alpha * |V|), V the shapes seen among the training candidates."""
    vocab, counts = set(), {}
    for _, feats, pos, _ in rows:
        vocab.update(shape_key(f) for f in feats)
        for j in pos:
            counts[shape_key(feats[j])] = counts.get(shape_key(feats[j]), 0) + 1
    total = sum(counts.values())
    return {v: (counts.get(v, 0) + alpha) / (total + alpha * len(vocab)) for v in vocab}, alpha / (total + alpha * len(vocab))


def count_rank(model, feats, pos, ids):
    probs, unseen = model
    order = sorted(range(len(feats)), key=lambda j: (-probs.get(shape_key(feats[j]), unseen), ids[j][0]))
    return 1 + min(order.index(j) for j in pos)


def hand_rank(bundle, pos_nids):
    """The rank of the first gap site under ACQ-1's frozen hand prior (planner.order 'pool'): the control to beat."""
    _, cands, _ = PL.cells_of(bundle)
    seq = [s["nid"] for s in PL.order(PL.site_cells(cands), "pool", 0)]
    return 1 + min(i for i, n in enumerate(seq) if n in pos_nids)


def load(data, seeds):
    rows, skipped = [], []
    for s in seeds:
        for c, st, i in task_ids():
            tid = "s%d/%s-s%d-i%d" % (s, c, st, i)
            f, pos, ids = task_rows(os.path.join(data, tid))
            (rows if pos else skipped).append((tid, f, pos, ids))
    return rows, [x[0] for x in skipped]


def score_of(w, f):
    return sum(w.get(k, 0.0) * v for k, v in f.items())


def fit(rows, epochs=EPOCHS, lr=LR, l2=L2):
    """Conditional logit: maximise sum over tasks of log(sum over gap sites p_j), p = softmax of w.x within the task."""
    w = {}
    for _ in range(epochs):
        g = {}
        for _, feats, pos, _ in rows:
            sc = [score_of(w, f) for f in feats]
            m = max(sc)
            e = [math.exp(x - m) for x in sc]
            z = sum(e)
            zp = sum(e[j] for j in pos)
            for j, f in enumerate(feats):
                coef = (e[j] / zp if j in pos else 0.0) - e[j] / z
                if coef:
                    for k, v in f.items():
                        g[k] = g.get(k, 0.0) + coef * v
        for k in set(g) | set(w):
            w[k] = w.get(k, 0.0) + lr * (g.get(k, 0.0) / len(rows) - l2 * w.get(k, 0.0))
    return w


def rank(w, feats, pos, ids):
    """1-based rank of the first gap site; ties broken by the candidate's nid, so no tie favours the gap."""
    order = sorted(range(len(feats)), key=lambda j: (-score_of(w, feats[j]), ids[j][0]))
    return 1 + min(order.index(j) for j in pos)


def rand_rank(n, pos, seed):
    """The expected first-hit rank of a random order with |pos| gap sites among n: (n+1)/(|pos|+1)."""
    return (n + 1) / float(len(pos) + 1)


def evaluate(w, rows):
    out = []
    for tid, f, pos, ids in rows:
        out.append({"task": tid, "H": len(f), "n_gap_sites": len(pos), "rank": rank(w, f, pos, ids),
                    "rand_expected": round(rand_rank(len(f), pos, 0), 3)})
    return out


def summary(ev):
    n = len(ev)
    mr = sum(e["rank"] for e in ev) / float(n)
    mx = sum(e["rand_expected"] for e in ev) / float(n)
    wins = sum(e["rank"] < e["rand_expected"] for e in ev)
    loss = sum(e["rank"] > e["rand_expected"] for e in ev)
    # one-sided sign test, wins vs losses (ties dropped)
    m = wins + loss
    p = sum(math.comb(m, k) for k in range(wins, m + 1)) / 2.0 ** m if m else 1.0
    lr = sorted(math.log(e["rank"] / e["rand_expected"]) for e in ev)
    return {"tasks": n, "mean_rank": round(mr, 2), "mean_rand_expected": round(mx, 2), "wins": wins, "losses": loss,
            "sign_p_one_sided": round(p, 5), "median_log_ratio": round(lr[n // 2], 3),
            "ratio_of_means": round(mr / mx, 3)}


def self_test():
    # Synthetic tasks: the gap site is the one with feature "a" set; the learned order must put it first.
    rnd = random.Random(1)
    rows = []
    for t in range(40):
        n = 20
        feats = [{"bias": 1.0, "a": 0.0, "noise": rnd.random()} for _ in range(n)]
        j = rnd.randrange(n)
        feats[j]["a"] = 1.0
        rows.append(("t%d" % t, feats, [j], [(k, k) for k in range(n)]))
    w = fit(rows[:30], epochs=200, lr=0.5)
    ev = evaluate(w, rows[30:])
    assert all(e["rank"] == 1 for e in ev), ev
    s = summary(ev)
    assert s["wins"] == 10 and s["sign_p_one_sided"] < 0.01, s
    assert rand_rank(9, [0], 0) == 5.0
    print("qm27 self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--seeds")
    ap.add_argument("--data")
    ap.add_argument("--out")
    ap.add_argument("--weights")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    seeds = [int(x) for x in a.seeds.split(",")]
    if 11 in seeds:
        sys.exit("seed 11 is ACQ-1's evaluation set and is not used here")
    if a.cmd == "gen":
        gen(seeds, a.out)
        return 0
    rows, skipped = load(a.data, seeds)
    if a.cmd == "fit":
        w = fit(rows)
        with open(a.out, "w") as f:
            json.dump({"schema": "qm27-weights/1", "seeds": seeds, "tasks": len(rows), "skipped": skipped,
                       "l2": L2, "epochs": EPOCHS, "lr": LR, "w": {k: round(v, 6) for k, v in sorted(w.items())}},
                      f, indent=1, sort_keys=True)
    elif a.cmd == "eval":
        with open(a.weights) as f:
            wj = json.load(f)
        w = wj["w"]
        train_rows, _ = load(a.data, wj["seeds"])  # the count prior is learned on the same training tasks
        ev = evaluate(w, rows)
        nid_order = evaluate({}, rows)  # zero weights: nid order, a fixed arbitrary order (control)
        hand = [dict(e, rank=hand_rank(os.path.join(a.data, e["task"]), {r[3][j][0] for j in r[2]}))
                for e, r in zip(ev, rows)]
        cm = fit_count(train_rows)
        count = [dict(e, rank=count_rank(cm, r[1], r[2], r[3])) for e, r in zip(ev, rows)]
        wins_c = sum(e["rank"] < h["rank"] for e, h in zip(ev, count))
        loss_c = sum(e["rank"] > h["rank"] for e, h in zip(ev, count))
        mc = wins_c + loss_c
        pc = sum(math.comb(mc, k) for k in range(wins_c, mc + 1)) / 2.0 ** mc if mc else 1.0
        wins = sum(e["rank"] < h["rank"] for e, h in zip(ev, hand))
        losses = sum(e["rank"] > h["rank"] for e, h in zip(ev, hand))
        m = wins + losses
        p = sum(math.comb(m, k) for k in range(wins, m + 1)) / 2.0 ** m if m else 1.0
        with open(a.out, "w") as f:
            json.dump({"schema": "qm27-eval/1", "seeds": seeds, "skipped": skipped, "summary": summary(ev),
                       "control_nid_order": summary(nid_order), "control_hand_prior": summary(hand),
                       "control_count_prior": summary(count),
                       "learned_vs_count": {"wins": wins_c, "losses": loss_c, "sign_p_one_sided": round(pc, 5)},
                       "learned_vs_hand": {"wins": wins, "losses": losses, "sign_p_one_sided": round(p, 5)},
                       "weights_sha256": hashlib.sha256(open(a.weights, "rb").read()).hexdigest(),
                       "tasks": ev}, f, indent=1, sort_keys=True)
        print(json.dumps(summary(ev)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
