"""Experiment E driver (learner v3). Exploratory (amendment T-1, F-7); v2c stays primary."""
import random

from . import arms, ecert, kb3, learner3, run, stats, learner
from .run import split, seed_of, N_RESAMPLE, R_DRAWS

_src = {}


def clear_cache():
    _src.clear()


def src_model(fam, fams):
    if fam not in _src:
        _src[fam] = learner3.source_model3(fams[fam])
    return _src[fam]


def recall3(model, test):
    if model is None or not test:
        return 0.0
    return sum(ecert.accepts(model, m) for m in test) / float(len(test))


def run_scratch3(fams, targets, order="uniform", grid=stats.GRID):
    out = {}
    E = kb3.KB3()
    for t in targets:
        rec = {n: [] for n in grid}
        ab = {n: 0 for n in grid}
        ev = []
        cpu = 0.0
        for n in grid:
            for j in range(N_RESAMPLE):
                train, test = split(fams[t], t, n, j)
                mod, st = learner3.learn3(train, E, order)
                rec[n].append(recall3(mod, test))
                ab[n] += mod is None
                ev.append(st["evals"])
                cpu += st.get("cpu", 0.0)
        r = {n: sum(v) / len(v) for n, v in rec.items()}
        out[t] = {"recall": r, "aulc": stats.aulc(r), "abstain": {n: ab[n] / float(N_RESAMPLE) for n in grid},
                  "evals_mean": sum(ev) / len(ev), "cpu_s": cpu}
    return out


def _kb(arm, srcs, fams, rng, target):
    models = [m for m in (src_model(f, fams) for f in srcs) if m is not None]
    if arm in ("PC1", "PC2"):
        base = kb3.build_kb3(models, arm)
        return kb3.with_bytes(base, models, randomise=rng if arm == "PC2" else None)
    a1 = kb3.build_kb3(models, "A1-expr")
    if arm == "A1":
        return a1
    if arm == "A3":
        return kb3.shuffled(a1, rng)
    if arm == "A4":
        return kb3.randomised(a1, rng)
    if arm == "A7":
        return kb3.with_bytes(kb3.KB3("A7-expr"), models)
    raise ValueError(arm)


def run_arm3(fams, fam2c, targets, pool_families, m, arm, order="kb", grid=stats.GRID):
    """pool_families: allowed KB sources (tuning half while tuning). A2 arms are not run (H-X-10 not testable)."""
    out = {}
    for t in targets:
        pool = sorted(f for f in pool_families if fam2c[f] != fam2c[t])
        draws = 1 if arm in ("PC1", "PC2") else (R_DRAWS if (m is not None and m < len(pool)) else 1)
        rec = {n: [] for n in grid}
        per_draw = []
        ab = {n: 0 for n in grid}
        cnt = {n: 0 for n in grid}
        ev = []
        cpu = 0.0
        for d in range(draws):
            src = [t] if arm in ("PC1", "PC2") else run.draw_sources(pool, fam2c, m, t, d)
            rng = random.Random(seed_of("arm3", arm, t, m, d))
            kb = _kb(arm, src, fams, rng, t)
            dr = {n: [] for n in grid}
            for n in grid:
                for j in range(N_RESAMPLE):
                    train, test = split(fams[t], t, n, j)
                    mod, st = learner3.learn3(train, kb, "uniform")   # base order is uniform; KB re-orders it
                    r = recall3(mod, test)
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
