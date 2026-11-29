"""ACQ-1 development runner on public M3 part-D tasks (no key, no *.hidden).

  python3 -B run_dev.py --seed 5 --out DIR [--budget 64] [--tasks E1-1-3,...]

For each task it does the following:
- writes the discovery bundle (traffic 2,000, labels on);
- runs each planner variant against its own loopback oracle with a hard cap;
- computes the passive floor P0, the 1-based index of the first labels.json entry where the label differs from T's
  answer. That is the call at which an ideal passive learner, one that localises at its first disagreement, has its
  first gap input.

All counts are oracle calls. The planner variants are A-pool and A-rand at cell and site level. Whether a found site is
the key site is for the custody scorer (score.py), run by the key holder. Here a run counts as "found" at the first
disagreement, and the reported line is kept for scoring."""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engineering", "m3_generator")
sys.path.insert(0, HERE)
import planner as PL  # noqa: E402
import oracle_server as OS  # noqa: E402

VARIANTS = (("pool", "cell"), ("rand", "cell"), ("pool", "site"), ("rand", "site"))


def tasks(seed):
    return [(c, st, i) for c in ("E1", "E2", "E3", "E4", "E5") for st in (1, 2, 3) for i in (3, 8)]


def beta_for(c, st, i, seed):
    r = random.Random("acq1-beta:%s:%d:%d:%d" % (c, st, i, seed))
    return math.exp(r.uniform(math.log(1e-2), math.log(5e-2)))  # PREREG_M1_SYNTH rev 4 range


def with_oracle(c, st, i, seed, cap, log, fn, gen=GEN, relabel=None):
    pf = log + ".port"
    if os.path.exists(pf):
        os.remove(pf)
    p = subprocess.Popen([sys.executable, "-B", os.path.join(HERE, "oracle_server.py"), "--condition", c, "--stage",
                          str(st), "--index", str(i), "--seed", str(seed), "--cap", str(cap), "--log", log,
                          "--port-file", pf, "--gen", gen]
                         + ([] if relabel is None else ["--relabel-share", repr(relabel)]))
    try:
        for _ in range(200):
            if os.path.exists(pf):
                break
            time.sleep(0.05)
        port = int(open(pf).read())
        return fn(port)
    finally:
        try:
            OS.stop(port)
        except Exception:
            pass
        p.wait(timeout=10)


def passive_floor(bundle):
    with open(os.path.join(bundle, "engine.py")) as f:
        t = PL.Traced(f.read())
    with open(os.path.join(bundle, "labels.json")) as f:
        labels = json.load(f)
    for k, r in enumerate(labels, 1):
        if (r["label"] or None) != (t.run(bytes.fromhex(r["hex"]))[0] or None):
            return k, len(labels)
    return None, len(labels)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget", type=int, default=64)
    ap.add_argument("--gen", default=GEN, help="m3_generator directory; relabel mode needs #220's generator")
    ap.add_argument("--relabel-share", type=float, default=None, help="1.0 makes every task a relabel task (#220)")
    ap.add_argument("--n-labels", type=int, default=128)
    a = ap.parse_args(argv)
    sys.path.insert(0, a.gen)
    os.makedirs(a.out, exist_ok=True)
    res_p = os.path.join(a.out, "results.jsonl")
    done = set()
    if os.path.exists(res_p):
        done = {json.loads(x)["task"] for x in open(res_p) if x.strip()}
    for c, st, i in tasks(a.seed):
        tid = "%s-s%d-i%d" % (c, st, i)
        if tid in done:
            continue
        beta = beta_for(c, st, i, a.seed)
        b = os.path.join(a.out, tid, "bundle")
        if not os.path.isdir(b):
            extra = [] if a.relabel_share is None else ["--relabel-share", repr(a.relabel_share), "--n-labels",
                                                          str(a.n_labels)]
            subprocess.run([sys.executable, "-B", os.path.join(a.gen, "discover.py"), "--condition", c, "--stage",
                            str(st), "--index", str(i), "--seed", str(a.seed), "--beta", repr(beta), "--traffic-n",
                            "2000", "--with-labels", "--out", b] + extra, check=True, stdout=subprocess.DEVNULL)
        row = {"task": tid, "beta": round(beta, 5), "inv_beta": round(1 / beta, 1)}
        row["P0"], row["n_labels"] = passive_floor(b)
        for how, unit in VARIANTS:
            name = "A-%s-%s" % (how, unit)
            log = os.path.join(a.out, tid, name + ".calls.jsonl")
            if os.path.exists(log):
                os.remove(log)
            rep = with_oracle(c, st, i, a.seed, a.budget, log,
                              lambda port: PL.run(b, port, a.budget, how, 0, unit), a.gen, a.relabel_share)
            with open(os.path.join(a.out, tid, name + ".json"), "w") as f:
                json.dump(rep, f, indent=1, sort_keys=True)
            row[name] = rep["found"]["call"] if rep["found"] else None
            row[name + ":H"] = rep["H"]
        with open(res_p, "a") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        print(json.dumps(row, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
