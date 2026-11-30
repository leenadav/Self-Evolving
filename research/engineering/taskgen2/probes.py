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
    free = task.get("parity_free", False)
    if free and "parity_agree_share" in task:   # tier S graded control: this fraction of witnesses is agreement-conditioned (the old leak)
        free = rng.random() >= task["parity_agree_share"]
    return EM.build_witness(task["rules_oracle"][i][1], task["L"], rng, free_parity=free)


INDEP_LEN = (8, 48)


def indep_probes(part_seed, count):
    """Hypothesis-independent probes: a pure function of (part_seed, count). It reads no engine, oracle, rule, label, site, gap or declared set, and not even the task's L,
    so two tasks with different gaps and the same part seed get byte-identical independent probes.
    Half 'indep:extreme': one boundary value v is written at several (>= 2) random positions of an otherwise uniform message; half 'indep:uniform'."""
    rng = random.Random("taskgen2:indep:%s" % part_seed)
    out = []
    for k in range(count):
        n = rng.randrange(INDEP_LEN[0], INDEP_LEN[1] + 1)
        m = bytearray(rng.randrange(256) for _ in range(n))
        if k % 2 == 0:
            v = rng.choice(BOUNDARY)
            for p in rng.sample(range(n), rng.randrange(2, min(n, 8) + 1)):
                m[p] = v
            out.append((bytes(m), "indep:extreme"))
        else:
            out.append((bytes(m), "indep:uniform"))
    return out


def make_part(task, rng, n, eng, ora, indep_share=0.0, part_seed=""):
    """n probes of one part (train or holdout). Returns [(bytes, label, tag)]. eng/ora: compiled classify functions."""
    labs = task["labels"]
    out = []
    sites = [labs.index(x["label"]) for x in task["sites"]]
    for k in range(N_SITE):   # the SAME number of site-rule witnesses in every part of every task, whatever it plants: the disagreeing probes come from here, so the extras below almost never trigger
        i = sites[k % len(sites)]
        m = _witness(task, i, rng)
        out.append((m, ora(m), "site"))   # label-free tag: a pos:<label> tag here would make the gap's label the most tagged one (c_L of B-V11T-p) in 114 of 128 tasks
    n_ind = int(round(indep_share * (n - N_SITE)))   # 0 by default: then no extra rng draw is made and every probe set is byte-identical to before
    for m, tag in indep_probes(part_seed, n_ind):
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
