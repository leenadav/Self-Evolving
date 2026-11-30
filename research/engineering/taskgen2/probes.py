"""Probes in the public style: {"hex","label"} lines with provenance tags pos:<label>, mut:<label>, rand, rand_prefixed, splice. The tag distribution and the order are the same for every task,
whatever it plants (the tags are not allowed to carry the primitive); only if a part has fewer than MIN_DISAGREE disagreeing probes are extra pos witnesses of the SITE rules appended (the only
place where the primitive's rule shapes the set, and then only through which label is witnessed), up to a cap, and the part fails loudly if it still has too few."""
import random
import errors as E

import engine_model as EM

MIN_DISAGREE = 6
N_SITE = 12
MAX_EXTRA = 60
BOUNDARY = (0x00, 0x01, 0x02, 0x7f, 0x80, 0x81, 0xfe, 0xff)


def _witness(task, i, rng):
    return EM.build_witness(task["rules_oracle"][i][1], task["L"], rng)


def _indep(task, rng):
    """A hypothesis-independent probe: it uses no rule, label or site of the task. Half are field-boundary/extreme bytes in a random-length message, half are uniform random bytes."""
    n = rng.randrange(8, task["L"] + 1)
    if rng.random() < 0.5:
        return bytes(rng.choice(BOUNDARY) if rng.random() < 0.5 else rng.randrange(256) for _ in range(n)), "indep:extreme"
    return bytes(rng.randrange(256) for _ in range(n)), "indep:uniform"


def make_part(task, rng, n, eng, ora, indep_share=0.0):
    """n probes of one part (train or holdout). Returns [(bytes, label, tag)]. eng/ora: compiled classify functions."""
    labs = task["labels"]
    out = []
    sites = [labs.index(x["label"]) for x in task["sites"]]
    for k in range(N_SITE):   # the SAME number of site-rule witnesses in every part of every task, whatever it plants: the disagreeing probes come from here, so the extras below almost never trigger
        i = sites[k % len(sites)]
        m = _witness(task, i, rng)
        out.append((m, ora(m), "pos:%s" % labs[i]))
    n_ind = int(round(indep_share * (n - N_SITE)))   # 0 by default: then no extra rng draw is made and every probe set is byte-identical to before
    for _ in range(n_ind):
        m, tag = _indep(task, rng)
        out.append((m, ora(m), tag))
    for _ in range(n - N_SITE - n_ind):
        r = rng.random()
        i = rng.randrange(len(labs))
        if r < 0.20:
            m, tag = _witness(task, i, rng), "pos:%s" % labs[i]
        elif r < 0.62:
            m = bytearray(_witness(task, i, rng))
            for _ in range(rng.randrange(1, 4)):
                m[rng.randrange(len(m))] = rng.randrange(256)
            m, tag = bytes(m), "mut:%s" % labs[i]
        elif r < 0.78:
            m, tag = bytes(rng.randrange(256) for _ in range(rng.randrange(8, task["L"] + 1))), "rand"
        elif r < 0.90:
            w = _witness(task, i, rng)
            m, tag = w[:6] + bytes(rng.randrange(256) for _ in range(rng.randrange(0, task["L"] - 6))), "rand_prefixed"
        else:
            a, b = _witness(task, i, rng), _witness(task, rng.randrange(len(labs)), rng)
            m, tag = a[:len(a) // 2] + b[len(b) // 2:], "splice"
        out.append((bytes(m), ora(bytes(m)), tag))
    dis = sum(1 for m, _, _ in out if eng(m) != ora(m))
    extra = 0
    while dis < MIN_DISAGREE and extra < MAX_EXTRA:
        i = sites[extra % len(sites)]
        m = _witness(task, i, rng)
        out.append((m, ora(m), "pos:%s" % labs[i]))
        dis += eng(m) != ora(m)
        extra += 1
    E.require(dis >= MIN_DISAGREE, "part has only %d disagreeing probes" % dis, E.PlanRefusal)
    make_part.last_extra = extra   # dev diagnostic: how many extra site-rule witnesses this part needed
    return out
