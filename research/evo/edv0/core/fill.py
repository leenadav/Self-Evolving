"""D2 (design note corev2/D2_FILL_CHECK.md rev 1.1): far-from-seed FILLS as evidence against invented kinds. Flag Config.fill, default OFF.

Run by the engine on the closed list after N_max (and repair / targeting, when on) and before list_hash and the confirmation draw:
- R_c = the closed candidates that are not kinds rules (composition's): the only structure used. No kinds rule enters the generator.
- FREE positions of a seed: p is constrained if s[p]+1 or s[p]-1 (mod 256) makes any rule of R_c fire; every other position is free
  (each R_c evaluation is 1 work unit).
- a FILL: from seeds in round-robin order, every free position gets a random byte from the stage's OWN rng,
  random.Random(int(sha256(("corev2/d2/fill/v1 " + confirm_label).encode("utf-8")).hexdigest(), 16)) - never the confirmation
  Random(confirm_label) and never a learner's rng; kept only if no R_c rule fires on it, at most FILL_TRIES draws (free); else counted
  as failed.
- fills are asked one at a time (role propose, phase 'fill', fenced like every question): FILL_Q charged questions at most (cached fills
  are free). A fill whose bytes this stage already made is SKIPPED, gets no index and is counted as a duplicate (CF tier 2), so no item
  sits in both halves. At most 4 * FILL_Q fills are made and 8 * FILL_Q generation attempts run, so a stream of cached or duplicate
  fills cannot loop.
- accepted fills are split by ask index: EVEN index fills prune (every kinds rule that fires on one is dropped), ODD index fills are held
  out (holdout_fires() counts the admitted kinds that fire on them, after confirmation; RT59 bar 2b). Refused fills drop nothing.
- composition's rules are never pruned here. All kinds evaluations go to the build's Work counter (stage 'fill'; 'fill_holdout' for the
  held-out count); over WORK_CAP the stage aborts: kinds candidates are removed, the others go on unchanged.
A checker with a `reserve` attribute (the runners' ReserveChecker) holds FILL_Q back from the learners; the stage releases it first."""
import hashlib
import json
import os
import random

from core import kinds_target as KT
from core.target import is_kind

DEFAULT_BOUNDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fill_bounds.json")
LABEL = "corev2/d2/fill/v1"


def load_bounds(path=None):
    with open(path or DEFAULT_BOUNDS) as f:
        d = json.load(f)
    return dict(FILL_Q=int(d["FILL_Q"]), FILL_TRIES=int(d["FILL_TRIES"]), WORK_CAP=int(d["WORK_CAP"]))


def fill_rng(confirm_label):
    return random.Random(int(hashlib.sha256(("%s %s" % (LABEL, confirm_label or "")).encode("utf-8")).hexdigest(), 16))


class FillStage(object):
    def __init__(self, bounds=None):
        b = bounds or load_bounds()
        self.FILL_Q, self.FILL_TRIES, self.WORK_CAP = b["FILL_Q"], b["FILL_TRIES"], b["WORK_CAP"]
        self.work, self.aborted, self.charged = None, False, 0
        self.free, self.made, self.failed, self.cached, self.fenced, self.duplicates = [], 0, 0, 0, 0, 0
        self.even, self.odd, self.asked, self.dropped, self.items = [], [], [], {}, []
        self.rng_label = None

    def _fires_rc(self, rc, x):
        self.work.charge(1)
        return bool(rc.rule.viol(x, rc.learner.view(x)))

    def _any_rc(self, R, x):
        return any(self._fires_rc(c, x) for c in R)

    def free_positions(self, R, seed):
        out = []
        for p in range(len(seed)):
            hit = False
            for d in (1, -1):
                y = bytearray(seed); y[p] = (y[p] + d) % 256
                if self._any_rc(R, bytes(y)):
                    hit = True
                    break
            if not hit:
                out.append(p)
        return out

    def run(self, engine, seeds):
        chk = engine.checker
        kl = [ln for ln in engine.learners if isinstance(getattr(ln, "work", None), KT.Work)]
        self.work = kl[0].work if kl else KT.Work(self.WORK_CAP)
        if self.work.cap is None:
            self.work.cap = self.WORK_CAP
        self.work.set_stage("fill")
        self.rng_label = "%s %s" % (LABEL, engine.cfg.confirm_label or "")
        rng = fill_rng(engine.cfg.confirm_label)
        R = [c for c in engine.closed if not is_kind(c)]
        kinds = [c for c in engine.closed if is_kind(c)]
        if hasattr(chk, "reserve"):
            chk.reserve = max(0, chk.reserve - self.FILL_Q)
        if self.work.over():
            self.aborted = True
        else:
            self.free = [self.free_positions(R, s) for s in seeds]
        i, seen = 0, set()
        while (not self.aborted and self.charged < self.FILL_Q and self.made < 4 * self.FILL_Q and i < 8 * self.FILL_Q and seeds
               and chk.left() >= 1):
            si = i % len(seeds); seed, fp = seeds[si], self.free[si]; i += 1
            z = None
            for _ in range(self.FILL_TRIES):
                y = bytearray(seed)
                for p in fp:
                    y[p] = rng.randrange(256)
                y = bytes(y)
                if not self._any_rc(R, y):
                    z = y
                    break
            if self.work.over():
                self.aborted = True
                break
            if z is None:
                self.failed += 1
                continue
            if z in seen:
                self.duplicates += 1
                continue
            seen.add(z)
            idx = self.made; self.made += 1
            cached = chk.seen(z)
            with chk.as_role("propose"):
                chk.phase = "fill"
                a = chk.many([z])[0]
            self.charged += not cached; self.cached += cached
            self.fenced += chk.first_role.get(z) == "fenced"
            self.asked.append(bool(a)); self.items.append(z)
            if a:
                (self.even if idx % 2 == 0 else self.odd).append(z)
        keep = list(R)
        if not self.aborted:
            for c in kinds:
                n = 0
                for z in self.even:
                    n += not self.work.holds(c.rule.prog, z)
                if n:
                    self.dropped[c.text] = n
                else:
                    keep.append(c)
                if self.work.over():
                    self.aborted = True
                    break
        if self.aborted:
            keep = list(R)
        keep_set = {id(c) for c in keep}
        out = [c for c in engine.closed if id(c) in keep_set]   # closed order kept
        self.dropped_fire_on_seed = sum(any(not self.work.holds(c.rule.prog, s) for s in seeds) for c in kinds if c.text in self.dropped)
        self.work.set_stage("confirm")
        engine._record("fill", self.stats())
        return out

    def holdout_fires(self, admitted):
        """RT59 bar 2b: how many admitted kinds fire on at least one ODD-index accepted fill (charged, stage 'fill_holdout')."""
        if self.work is None:
            return 0
        st = self.work.stage; self.work.set_stage("fill_holdout")
        n = sum(any(not self.work.holds(c.rule.prog, z) for z in self.odd) for c in admitted if is_kind(c))
        self.work.set_stage(st)
        return n

    def stats(self):
        per = sorted(self.dropped.values())
        return dict(FILL_Q=self.FILL_Q, FILL_TRIES=self.FILL_TRIES, rng_label=self.rng_label, charged=self.charged, made=self.made,
                    failed_all_tries=self.failed, duplicates_skipped=self.duplicates, even_odd_overlap=len(set(self.even) & set(self.odd)), cached=self.cached, fenced=self.fenced, accepted=sum(self.asked),
                    acceptance_rate=(sum(self.asked) / len(self.asked)) if self.asked else None, accepted_even=len(self.even),
                    accepted_odd=len(self.odd), kinds_dropped=len(self.dropped), dropped_fire_on_seed=getattr(self, "dropped_fire_on_seed", 0),
                    fills_per_dropped_kind=dict(min=per[0], median=per[len(per) // 2], max=per[-1]) if per else None,
                    free_positions=[len(f) for f in self.free], aborted=self.aborted,
                    work=self.work.n if self.work else 0, work_by_stage=dict(self.work.by_stage) if self.work else {})
