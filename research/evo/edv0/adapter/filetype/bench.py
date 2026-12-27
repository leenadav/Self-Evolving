#!/usr/bin/env python3
"""File-type host: the frozen few-groups learner (fable_dev, unchanged) on file heads instead of first messages.

A row is {id, y (format), site, fold, msg (first HEAD bytes)}. The independent unit is the SITE a file was downloaded from, so a
fold holds out whole sites. The learner never sees an id, a site name or a format name: it gets the same guarded Task as in
the protocol domain. Nothing in fable_dev is edited; this class only fills the attributes harness.Bench reads.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FABLE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "fable_dev")
if FABLE not in sys.path:
    sys.path.insert(0, FABLE)

import harness  # noqa: E402
import nested  # noqa: E402
from core import Universe  # noqa: E402

HEAD = 4096                          # mimetype's default read limit
FOLDS = 5
FROZEN = ("own-plain", 2, 0.05)      # engine, cover, tau: the pick of fable_dev/result.json, balanced point, carried over untuned


class _Data:
    def __init__(self, rows):
        self.rows = rows


class FileBench(harness.Bench):
    def __init__(self, rows):
        rows = [dict(r, i=i, unit=r["site"], label=r["y"], transport="file", bang=False, msg=bytes(r["msg"][:HEAD]))
                for i, r in enumerate(rows)]
        self.data, self.U, self.n = _Data(rows), Universe(rows), len(rows)
        uid = {}
        self.unit = [uid.setdefault(r["unit"], len(uid)) for r in rows]
        self.unit_mask = [0] * len(uid)
        for i, u in enumerate(self.unit):
            self.unit_mask[u] |= 1 << i
        self.bang = 0
        labels = sorted({r["label"] for r in rows})
        cid = {lab: j for j, lab in enumerate(labels)}
        self.cls = [cid[r["label"]] for r in rows]
        self.label_mask = {lab: sum(1 << i for i, r in enumerate(rows) if r["label"] == lab) for lab in labels}
        self.targets, self._rel = labels, {}
        fm = [0] * FOLDS
        for i, r in enumerate(rows):
            fm[r["fold"]] |= 1 << i
        self._fm = {lab: fm for lab in labels}

    def related(self, label):
        """Only the format's own rows. In the protocol domain a unit also ties near-miss '!' rows to a family; here a site
        hosts many unrelated formats, and removing them all would empty the prior."""
        return self.label_mask[label]


def site_fold(site):
    return int(hashlib.sha256(("fold:" + site).encode()).hexdigest(), 16) % FOLDS


def _spec(miners):
    kind, base, kw = nested.ENGINES[FROZEN[0]]
    return kind, tuple(base) + tuple(miners or ()), kw


def engine(bench, miners=None):
    """The frozen engine on this bench; miners: extra (module, function) pairs appended to its menu."""
    if nested._W["B"] is not bench:
        nested._W["B"], nested._W["E"] = bench, {}
    name = FROZEN[0]
    if miners:
        name = "file+" + "+".join(f for _, f in miners)
        nested.ENGINES[name] = _spec(miners)
    return nested.engine(name)


def learn(bench, train, label, miners=None, cfg=FROZEN, pool=None):
    """One rule for `label` from the rows of the mask `train` only (prior included: fold-clean)."""
    _, cover, tau = cfg
    e = engine(bench, miners)
    seed_stats(bench, train, label, miners, pool)
    pos = bench.label_mask[label] & train
    seed = int(hashlib.sha256(label.encode()).hexdigest()[:8], 16)
    task = harness.Task(bench.U, pos, train & ~pos, train, 0, harness.Guard(bench.cls, train), harness.Guard(bench.unit, train),
                        harness.GuardMasks(bench.unit_mask, train), seed)
    return nested.make_learner(e, tau, cover, clean=(label,))(task) if pos else []


def _stat(rows, spec):
    """Reliability table of one format's rows, computed in a bench that holds ONLY those rows. A table reads no other row, so
    this equals XEngine.stat / own_stat on the full bench (tests/test_bench.py) and avoids evaluating every atom on every file."""
    import importlib

    import xc_prior
    b = FileBench(rows)
    fs = [getattr(importlib.import_module(m), f) for m, f in spec[1]]
    e = xc_prior.XEngine(b, fs, **spec[2])
    return xc_prior.TabStat(e._build_table(None, b.U.all).get("gt", {}))


def seed_stats(bench, train, label, miners=None, pool=None):
    """Fill the engine's table caches for one training mask: every other format's table, and the format's own."""
    e = engine(bench, miners)
    keys, jobs = [], []
    for lab, m in bench.label_mask.items():
        pos = m & train
        cache, k = (e._own, pos) if lab == label else (e._stats, (lab, pos))
        if pos and k not in cache:
            keys.append((cache, k))
            jobs.append(([bench.data.rows[i] for i in harness.bits(pos)], _spec(miners)))
    for (cache, k), s in zip(keys, pool.starmap(_stat, jobs, chunksize=1) if pool else [_stat(*j) for j in jobs]):
        cache[k] = s


def cross(bench, label, miners=None, cfg=FROZEN, pool=None):
    """Held-out prediction mask over all folds, and the rules."""
    out, rules = 0, []
    for test in bench.fold_masks(label):
        rule = learn(bench, bench.U.all & ~test, label, miners, cfg, pool)
        rules.append(rule)
        out |= bench.U.rule_mask(rule, test) if rule else 0
    return out, rules
