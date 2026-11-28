"""Experiment driver: sampling, arms, AULC. Dev protocols only until the PI opens targets."""
import hashlib
import random
import time

from . import learner, kb as kbm, stats

N_RESAMPLE = 20
R_DRAWS = 10


def seed_of(*parts):
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(h[:8], "big")


def split(msgs, target, n, j):
    rng = random.Random(seed_of("split", target, n, j))
    idx = list(range(len(msgs)))
    rng.shuffle(idx)
    train = [msgs[i] for i in idx[:n]]
    test = [msgs[i] for i in idx[n:]]
    return train, test


def recall(model, test):
    if model is None or not test:
        return 0.0
    return sum(learner.accepts(model, m) for m in test) / float(len(test))


def pool_for(target, fams, fam2c):
    c = fam2c[target]
    return sorted(f for f in fams if fam2c[f] != c)


def draw_sources(pool, fam2c, m, target, d):
    """m families from the pool; 'mixed' stratum needs >= min(3, m) clusters."""
    if m is None or m >= len(pool):
        return list(pool)
    rng = random.Random(seed_of("draw", target, m, d))
    need = min(3, m)
    for _ in range(1000):
        pick = rng.sample(pool, m)
        if len({fam2c[f] for f in pick}) >= need:
            return sorted(pick)
    raise RuntimeError("no mixed draw")


_src_cache = {}


def source_model(fam, msgs):
    if fam not in _src_cache:
        mod, _ = learner.learn(msgs, kbm.KB())
        _src_cache[fam] = mod
    return _src_cache[fam]


def build_a1(sources, fams, fam2c, name="A1"):
    sm = []
    for f in sources:
        mod = source_model(f, fams[f])
        if mod is not None:
            sm.append((f, fam2c[f], mod))
    return kbm.build_kb(sm, name)


def run_scratch(fams, targets, grid=stats.GRID, order="uniform"):
    """Per target: recall by n, abstain rate, evals, cpu. KB-independent."""
    out = {}
    empty = kbm.KB()
    for t in targets:
        rec = {n: [] for n in grid}
        ab = {n: 0 for n in grid}
        ev = []
        cpu = 0.0
        for n in grid:
            for j in range(N_RESAMPLE):
                train, test = split(fams[t], t, n, j)
                mod, st = learner.learn(train, empty, order)
                rec[n].append(recall(mod, test))
                ab[n] += mod is None
                ev.append(st["evals"])
                cpu += st.get("cpu", 0.0)
        r = {n: sum(v) / len(v) for n, v in rec.items()}
        out[t] = {"recall": r, "aulc": stats.aulc(r), "abstain": {n: ab[n] / float(N_RESAMPLE) for n in grid},
                  "evals_mean": sum(ev) / len(ev), "cpu_s": cpu}
    return out


def run_a1(fams, fam2c, targets, m, grid=stats.GRID, order="uniform", arm="A1", make_kb=None):
    """Per target: mean recall over R draws x N resamples. Paired with run_scratch by split seed."""
    out = {}
    for t in targets:
        pool = pool_for(t, fams, fam2c)
        draws = R_DRAWS if (m is not None and m < len(pool)) else 1
        rec = {n: [] for n in grid}
        ab = {n: 0 for n in grid}
        cnt = {n: 0 for n in grid}
        ev = []
        cpu = 0.0
        libs = []
        for d in range(draws):
            src = draw_sources(pool, fam2c, m, t, d)
            kb = build_a1(src, fams, fam2c, arm)
            if make_kb:
                kb = make_kb(kb, random.Random(seed_of("kbtransform", arm, t, m, d)))
            libs.append(len(kb.lib))
            for n in grid:
                for j in range(N_RESAMPLE):
                    train, test = split(fams[t], t, n, j)
                    mod, st = learner.learn(train, kb, order)
                    rec[n].append(recall(mod, test))
                    ab[n] += mod is None
                    cnt[n] += 1
                    ev.append(st["evals"])
                    cpu += st.get("cpu", 0.0)
        r = {n: sum(v) / len(v) for n, v in rec.items()}
        out[t] = {"recall": r, "aulc": stats.aulc(r), "abstain": {n: ab[n] / float(cnt[n]) for n in grid},
                  "evals_mean": sum(ev) / len(ev), "cpu_s": cpu, "lib_size_mean": sum(libs) / len(libs), "draws": draws}
    return out
