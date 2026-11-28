"""Experiment driver: sampling, arms, AULC. Dev protocols only until the PI opens targets."""
import hashlib
import random
import time

from . import arms, learner, kb as kbm, stats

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


def clear_cache():
    _src_cache.clear()


def source_model(fam, msgs):
    if fam not in _src_cache:
        mod, _ = learner.learn(msgs, kbm.KB())
        _src_cache[fam] = mod
    return _src_cache[fam]


def build_a1(sources, fams, fam2c, name="A1", min_clusters=2):
    sm = []
    for f in sources:
        mod = source_model(f, fams[f])
        if mod is not None:
            sm.append((f, fam2c[f], mod))
    return kbm.build_kb(sm, name, min_clusters)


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


ARMS = ("A1", "A2", "A2+", "A3", "A4", "A5", "A6", "A7")


def _make_kb(arm, sources, fams, fam2c, rng):
    if arm == "PC":      # positive control: KB built from the target's own model (leak on purpose)
        return build_a1(sources, fams, fam2c, "PC", min_clusters=1)
    a1 = build_a1(sources, fams, fam2c, "A1")
    if arm == "A1":
        return a1
    if arm == "A2":
        return arms.A2KB()
    if arm == "A2+":
        return arms.a2_plus(a1)
    if arm == "A3":
        return kbm.shuffled_kb(a1, rng)
    if arm == "A4":
        return arms.random_kb(a1, rng)
    if arm == "A6":
        return arms.a6_kb(sources, fams)
    if arm == "A7":
        return arms.a7_kb(a1)
    raise ValueError(arm)


def run_arm(fams, fam2c, targets, m, arm="A1", grid=stats.GRID, order="uniform"):
    """Per target: mean recall over R draws x N resamples, paired with run_scratch by split seed.
    A2 does not depend on sources (one draw). Also returns per-draw AULC for null calibration."""
    out = {}
    for t in targets:
        pool = pool_for(t, fams, fam2c)
        draws = R_DRAWS if (m is not None and m < len(pool) and arm not in ("A2", "PC")) else 1
        rec = {n: [] for n in grid}
        per_draw = []
        ab = {n: 0 for n in grid}
        cnt = {n: 0 for n in grid}
        ev = []
        cpu = 0.0
        for d in range(draws):
            src = [t] if arm == "PC" else draw_sources(pool, fam2c, m, t, d)
            rng = random.Random(seed_of("arm", arm, t, m, d))
            if arm == "A5":
                smods = [source_model(f, fams[f]) for f in src]
                smods = [x for x in smods if x is not None]
                kb = None
            else:
                kb = _make_kb(arm, src, fams, fam2c, rng)
            dr = {n: [] for n in grid}
            for n in grid:
                for j in range(N_RESAMPLE):
                    train, test = split(fams[t], t, n, j)
                    if arm == "A5":
                        mod, st = arms.a5_learn(train, smods)
                    else:
                        mod, st = learner.learn(train, kb, order)
                    r = recall(mod, test)
                    rec[n].append(r)
                    dr[n].append(r)
                    ab[n] += mod is None
                    cnt[n] += 1
                    ev.append(st["evals"])
                    cpu += st.get("cpu", 0.0)
            per_draw.append(stats.aulc({n: sum(v) / len(v) for n, v in dr.items()}))
        r = {n: sum(v) / len(v) for n, v in rec.items()}
        out[t] = {"recall": r, "aulc": stats.aulc(r), "aulc_draws": per_draw,
                  "abstain": {n: ab[n] / float(cnt[n]) for n in grid},
                  "evals_mean": sum(ev) / len(ev), "cpu_s": cpu, "draws": draws}
    return out


def run_a1(fams, fam2c, targets, m, grid=stats.GRID, order="uniform"):
    return run_arm(fams, fam2c, targets, m, "A1", grid, order)
