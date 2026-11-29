#!/usr/bin/env python3
"""Development measurement for PREREG_M1_SYNTH (R3): n*_pooled and the effect-stratum split on the PUBLIC development (D) families only.
Needs the Engineer's generator (research/engineering/m3_generator). Reads no sealed data. Standard library only.
  python3 dev_measure.py --beta-lo 1e-2 --beta-hi 5e-2 [--n 120] [--seed 5]
n*_task = max(log2 M / h(beta), ln 2 / beta) with beta' = beta exactly (discover.py gives every site hypothesis the mass beta).
M = distinct sites of the task's candidate space. Stratum: abstain if the engine answers None on every sampled gap input, relabel if on none, else mixed."""
import argparse, collections, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "engineering", "m3_generator"))
import generate as G


def h(b):
    return -(b * math.log2(b) + (1 - b) * math.log2(1 - b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--beta-lo", type=float, required=True); ap.add_argument("--beta-hi", type=float, required=True)
    ap.add_argument("--n", type=int, default=120); ap.add_argument("--seed", type=int, default=5)
    a = ap.parse_args()
    rnd = random.Random("beta|%d" % a.seed)
    strata, ns, fams, Ms = collections.Counter(), [], set(), []
    for i in range(a.n):
        t = G.draw("E1", 1, i, a.seed, "D")
        beta = math.exp(rnd.uniform(math.log(a.beta_lo), math.log(a.beta_hi)))
        r = random.Random("gap|%d|%d" % (a.seed, i))
        xs = [t._gap_input(r) for _ in range(40)]
        ab = sum(1 for x in xs if t.fT(x) is None)
        strata["abstain" if ab == len(xs) else ("relabel" if ab == 0 else "mixed")] += 1
        sp = t.space(); M = len({x["v"] for tp in sp["templates"] for x in tp["slots"]["site"]})
        ns.append(max(math.log2(M) / h(beta), math.log(2) / beta)); Ms.append(M); fams.add(t.family)
    g = math.exp(sum(math.log(n) for n in ns) / len(ns))
    print("beta range [%g, %g]: %d D tasks, %d families; strata %s" % (a.beta_lo, a.beta_hi, len(ns), len(fams), dict(strata)))
    print("n*_pooled (geometric mean, beta'=beta) = %.1f; min %.1f max %.1f; share > 64 = %.2f; M median %d, share M < 40 = %.2f"
          % (g, min(ns), max(ns), sum(n > 64 for n in ns) / len(ns), sorted(Ms)[len(Ms) // 2], sum(m < 40 for m in Ms) / len(Ms)))


if __name__ == "__main__":
    main()
