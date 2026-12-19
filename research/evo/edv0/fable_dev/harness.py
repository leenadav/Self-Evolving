#!/usr/bin/env python3
"""Evaluation harness: grouped 5-fold CV per family on the project's NEAR+stem units, optionally inside a reduced universe
(rows of an outer held-out family and of its shared units removed), which is how every development number is produced.

A LEARNER is a function task -> rule (see core.py for rules). The task never exposes a label string: rows carry only
  pos   training positives of the family being learned (bitmask)
  neg   training negatives (bitmask): '!' rows and rows of other labels
  bang  mask of '!' rows; cls[i] an opaque small int per distinct label; unit[i] the opaque group id of row i
"""
import hashlib
import sys

from core import Universe, bits
from fdata import Data, FOLDS, TARGET_TOKENS, tok


class Guard:
    """Read guard over a per-row list (labels as opaque ints, group ids, per-group row masks are guarded by GuardMasks):
    only the rows of `rows` (a bitmask) may be read. A learner or miner that touches a held-out row fails loudly instead
    of leaking silently."""
    __slots__ = ("_a", "_rows")

    def __init__(self, a, rows):
        self._a, self._rows = a, rows

    def __getitem__(self, i):
        if not isinstance(i, int) or i < 0 or not (self._rows >> i) & 1:
            raise LookupError("row %r is outside the rows this task may read" % (i,))
        return self._a[i]

    def __len__(self):
        return len(self._a)

    def __iter__(self):
        raise LookupError("iteration over all rows is not available to a task")


class GuardMasks:
    """Per-group row masks restricted to the rows of `rows`."""
    __slots__ = ("_a", "_rows")

    def __init__(self, a, rows):
        self._a, self._rows = a, rows

    def __getitem__(self, u):
        return self._a[u] & self._rows

    def __len__(self):
        return len(self._a)


class GuardU:
    """The universe as a miner may see it: payload and transport of the rows of `rows` only."""
    __slots__ = ("msgs", "trs")

    def __init__(self, U, rows):
        self.msgs, self.trs = Guard(U.msgs, rows), Guard(U.trs, rows)


class Task:
    __slots__ = ("U", "pos", "neg", "train", "bang", "cls", "unit", "unit_mask", "seed", "ctx")

    def __init__(self, U, pos, neg, train, bang, cls, unit, unit_mask, seed, ctx=None):
        self.U, self.pos, self.neg, self.train, self.bang = U, pos, neg, train, bang
        self.cls, self.unit, self.unit_mask, self.seed, self.ctx = cls, unit, unit_mask, seed, ctx


class Bench:
    def __init__(self, path, check_sha=True, permute_seed=None):
        self.data = d = Data(path, check_sha, permute_seed)
        rows = d.rows
        self.U = Universe(rows)
        self.n = len(rows)
        uid = {}
        self.unit = [uid.setdefault(r["unit"], len(uid)) for r in rows]
        self.unit_mask = [0] * len(uid)
        for i, u in enumerate(self.unit):
            self.unit_mask[u] |= 1 << i
        self.bang = sum(1 << i for i, r in enumerate(rows) if r["bang"])
        labels = sorted(d.labels, key=tok)
        cid = {l: j for j, l in enumerate(labels)}
        self.cls = [cid[r["label"]] for r in rows]
        self.label_mask = {l: sum(1 << i for i, r in enumerate(rows) if r["label"] == l) for l in labels}
        self.targets = [l for l in labels if tok(l) in TARGET_TOKENS]
        if len(self.targets) != len(TARGET_TOKENS):
            raise SystemExit("target list mismatch")
        self._fm = {}
        self._rel = {}

    def related(self, label):
        """rows labelled `label` plus every row sharing a unit with one of them."""
        if label not in self._rel:
            m = 0
            for i in bits(self.label_mask[label]):
                m |= self.unit_mask[self.unit[i]]
            self._rel[label] = m
        return self._rel[label]

    def fold_masks(self, label):
        if label not in self._fm:
            f = self.data.folds(label)
            fm = [0] * FOLDS
            for i, k in enumerate(f):
                fm[k] |= 1 << i
            self._fm[label] = fm
        return self._fm[label]

    def task(self, label, k, removed=0, ctx=None, keep_units=None):
        """Training task for fold k of `label` inside universe minus `removed`. keep_units: optional mask restricting the
        TRAINING positives' units (data-efficiency curve); negatives are unaffected."""
        live = self.U.all & ~removed
        test = self.fold_masks(label)[k] & live
        train = live & ~test
        pos = self.label_mask[label] & train
        if keep_units is not None:
            drop = pos & ~keep_units
            for i in bits(drop):
                train &= ~self.unit_mask[self.unit[i]]   # the dropped unit leaves training entirely (its '!' mates too)
            pos &= keep_units
        seed = int(hashlib.sha256(("%s:%d" % (tok(label), k)).encode()).hexdigest()[:8], 16)
        # label and group information is handed out for the TRAINING rows only (read guards; a held-out row raises)
        return Task(self.U, pos, train & ~pos, train, self.bang & train, Guard(self.cls, train), Guard(self.unit, train),
                    GuardMasks(self.unit_mask, train), seed, ctx), test

    def cv(self, label, learner, removed=0, ctx=None, detail=False, keep=None):
        """Grouped CV of `learner` on family `label`. keep: optional function (task_pos_mask, k) -> mask of positives kept."""
        posm = self.label_mask[label]
        res = {"tp": 0, "n": 0, "fpb": 0, "nb": 0, "fpo": 0, "no": 0, "fpb_own": 0, "units": 0, "abst": 0, "folds": []}
        fp_rows, miss_rows, rules = [], [], []
        rel = self.related(label)
        for k in range(FOLDS):
            task, test = self.task(label, k, removed, ctx)
            if keep is not None:
                ku = keep(self, task, k)
                task, test = self.task(label, k, removed, ctx, keep_units=ku)
            rule = learner(task) if task.pos else []
            m = self.U.rule_mask(rule, test) if rule else 0
            tpos = test & posm
            tb = test & self.bang
            to = test & ~self.bang & ~posm
            res["tp"] += (m & tpos).bit_count()
            res["n"] += tpos.bit_count()
            res["fpb"] += (m & tb).bit_count()
            res["nb"] += tb.bit_count()
            res["fpo"] += (m & to).bit_count()
            res["no"] += to.bit_count()
            res["fpb_own"] += (m & tb & rel).bit_count()
            res["abst"] += 0 if rule else 1
            res["folds"].append(((m & tpos).bit_count(), tpos.bit_count(), (m & tb).bit_count(), (m & to).bit_count()))
            if detail:
                fp_rows += list(bits(m & (tb | to)))
                miss_rows += list(bits(tpos & ~m))
                rules.append(rule)
        res["units"] = len({self.unit[i] for i in bits(posm & ~removed)})
        if detail:
            res["fp_rows"], res["miss_rows"], res["rules"] = fp_rows, miss_rows, rules
        return res

    def dev_removed(self, label):
        """The development universe for `label`: the rows related to the NEXT target (token order, cyclic) are removed, so
        that every development number is an inner number of that other family's leave-one-family-out split."""
        t = self.targets
        other = t[(t.index(label) + 1) % len(t)]
        return self.related(other)


def summarize(per, title="", out=sys.stdout):
    """per: {label: cv result}. Prints one line per family (opaque tokens) and the pooled line with both criteria."""
    tp = n = fpb = fpo = nb = no = fam = units = 0
    print("%s" % title, file=out)
    print("  token     n  un   TP  rec   !FP(own)  oFP  abst", file=out)
    for l in sorted(per, key=tok):
        r = per[l]
        ok = r["n"] and r["tp"] >= 0.9 * r["n"] and r["fpb"] == 0 and r["fpo"] == 0
        fam += bool(ok)
        tp, n, fpb, fpo, nb, no, units = tp + r["tp"], n + r["n"], fpb + r["fpb"], fpo + r["fpo"], nb + r["nb"], no + r["no"], units + r["units"]
        print("  %s %3d %3d  %3d  %.2f  %3d(%3d)  %3d   %d %s" % (tok(l), r["n"], r["units"], r["tp"], r["tp"] / max(1, r["n"]),
                                                               r["fpb"], r["fpb_own"], r["fpo"], r["abst"], "*" if ok else ""), file=out)
    print("  POOLED recall %d/%d (%d units)  '!'FP %d/%d  otherFP %d/%d  families>=0.90&0FP: %d/%d" % (
        tp, n, units, fpb, nb, fpo, no, fam, len(per)), file=out)
    return {"tp": tp, "n": n, "fpb": fpb, "fpo": fpo, "fam": fam}


def run_dev(bench, learner, ctx=None, detail=False, labels=None):
    per = {}
    for l in (labels or bench.targets):
        per[l] = bench.cv(l, learner, removed=bench.dev_removed(l), ctx=ctx, detail=detail)
    return per
