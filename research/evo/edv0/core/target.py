"""F1b's targeting stage (design note F1_SUCCESSOR_DESIGN.md rev 2.3, section 11). Flag Config.target, default OFF.

Run by the engine on the closed list AFTER N_max enforcement (and the repair stage, when on) and BEFORE list_hash and the confirmation draw.
The same code serves every arm and every learner:
- queue: every closed candidate, ordered by (length of its rule text, learner order in the config, index in that learner's candidates);
- a candidate that fires on an accepted targeted copy already asked is dropped (no question);
- otherwise, while fewer than TARGET_Q targeted questions were charged, its TARGETED COPY is built and asked once (role 'propose', phase
  'target'): on the first seed (seed order) where it does not fire, positions are scanned from
  o = int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16) mod len(seed) (seed length in bytes), wrapping around, the SAME wrapped order
  for the traced and the full scan; at each position x[p]+1 then x[p]-1 (mod 256); the first one-byte change on which it fires is the copy.
  The copy changes one position; the scan may test many (positions tried are recorded per candidate). Kinds rules
  scan only the positions their evaluation on that seed READ (same copy, kinds_target.reads); other rules scan every position, 1 work unit
  per evaluation. No change fires: NOT TARGETABLE, the candidate goes on to confirmation unchanged. Accepted copy: dropped. Refused or
  fenced (answered false): kept;
- past TARGET_Q a candidate is UNTESTED and is not admitted;
- at the end every kept candidate is checked against every accepted copy (one copy can drop many).
All rule evaluations are charged to the build's Work counter (the kinds learner's, when on), in two stages printed apart: 'target' (the
scan for copies) and 'target_cache' (every candidate evaluated on the accepted copies so far, and the final pass). If WORK passes WORK_CAP during the stage, the
stage is aborted: kinds candidates are removed and every other candidate goes on UNPRUNED (a capped build: section 10). Targeting
questions are not hypotheses: they never count toward N_max. A checker with a `reserve` attribute (the runners' ReserveChecker) holds
TARGET_Q back from the learners; the stage releases it before asking."""
import hashlib
import json
import os

from core import kinds as K
from core import kinds_target as KT

DEFAULT_BOUNDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "target_bounds.json")


def load_bounds(path=None):
    with open(path or DEFAULT_BOUNDS) as f:
        d = json.load(f)
    return dict(TARGET_Q=int(d["TARGET_Q"]), WORK_CAP=int(d["WORK_CAP"]))


def is_kind(c):
    return isinstance(c.rule, KT.CountingRule)


class TargetStage(object):
    def __init__(self, bounds=None):
        b = bounds or load_bounds()
        self.TARGET_Q, self.WORK_CAP = b["TARGET_Q"], b["WORK_CAP"]
        self.records, self.charged, self.aborted, self.work, self.queued = [], 0, False, None, []

    # -- evaluation, every call charged --
    def fires(self, c, x):
        if is_kind(c):
            return not self.work.holds(c.rule.prog, x)
        self.work.charge(1)
        return bool(c.rule.viol(x, c.learner.view(x)))

    def copy(self, c, seeds):
        """The targeted copy, or None (not targetable). Charged evaluations only. self.tried = positions tried for this candidate."""
        self.tried = 0
        for seed in seeds:
            if self.work.over():
                return None
            if self.fires(c, seed):
                continue
            if not seed:
                return None
            n = len(seed)
            o = int(hashlib.sha256(c.text.encode("utf-8")).hexdigest(), 16) % n
            order = [(o + i) % n for i in range(n)]
            if is_kind(c):
                rd = set(KT.reads(c.rule.prog, seed)[0])
                order = [p for p in order if p in rd]
            for p in order:
                self.tried += 1
                for d in (1, -1):
                    y = bytearray(seed); y[p] = (y[p] + d) % 256; y = bytes(y)
                    if self.fires(c, y):
                        return y
                    if self.work.over():
                        return None
            return None
        return None

    def queue(self, engine):
        lidx = {id(ln): i for i, ln in enumerate(engine.learners)}
        pos, per = [], {}
        for c in engine.closed:
            li = lidx.get(id(c.learner), len(lidx))
            pos.append((len(c.text), li, per.get(li, 0), c)); per[li] = per.get(li, 0) + 1
        return [t[-1] for t in sorted(pos, key=lambda t: t[:3])]

    def run(self, engine, seeds):
        chk = engine.checker
        kl = [ln for ln in engine.learners if isinstance(getattr(ln, "work", None), KT.Work)]
        self.work = kl[0].work if kl else KT.Work(self.WORK_CAP)
        if self.work.cap is None:
            self.work.cap = self.WORK_CAP
        self.work.set_stage("target")
        if hasattr(chk, "reserve"):
            chk.reserve = max(0, chk.reserve - self.TARGET_Q)
        accepted, keep = [], []
        self.queued = self.queue(engine)
        for c in self.queued:
            if self.work.over():
                self.aborted = True
                break
            rec = dict(rule=c.text[:120], learner=getattr(c.learner, "name", "?"), kind=is_kind(c))
            self.work.set_stage("target_cache")
            hit = any(self.fires(c, z) for z in accepted)
            self.work.set_stage("target")
            if hit:
                rec["outcome"] = "dropped_by_other_copy"; self.records.append(rec); continue
            if self.charged >= self.TARGET_Q or chk.left() < 1:
                rec["outcome"] = "untested"; self.records.append(rec); continue
            z = self.copy(c, seeds)
            rec["tried"] = self.tried
            if self.work.over():
                self.aborted = True
                break
            if z is None:
                rec["outcome"] = "not_targetable"; keep.append(c); self.records.append(rec); continue
            cached = chk.seen(z)
            with chk.as_role("propose"):
                chk.phase = "target"
                a = chk.many([z])[0]
            if not cached:
                self.charged += 1
            rec.update(cached=cached, fenced=chk.first_role.get(z) == "fenced", accepted=bool(a))
            if a:
                accepted.append(z); rec["outcome"] = "dropped_by_own_copy"
            else:
                keep.append(c); rec["outcome"] = "survived"
            self.records.append(rec)
        if not self.aborted:
            self.work.set_stage("target_cache")
            final = []
            for c in keep:
                if any(self.fires(c, z) for z in accepted):
                    for r in self.records:
                        if r["rule"] == c.text[:120] and r["outcome"] in ("survived", "not_targetable"):
                            r["outcome"] = "dropped_by_other_copy"; break
                else:
                    final.append(c)
                if self.work.over():
                    self.aborted = True
                    break
            keep = final
        if self.aborted:
            keep = [c for c in engine.closed if not is_kind(c)]
        self.work.set_stage("confirm")
        engine._record("target", self.stats())
        return keep

    def stats(self):
        tried = [r["tried"] for r in self.records if "tried" in r]
        out = dict(positions_tried=dict(candidates=len(tried), total=sum(tried), max=max(tried) if tried else 0), TARGET_Q=self.TARGET_Q, WORK_CAP=self.WORK_CAP, charged=self.charged, aborted=self.aborted,
                   accepted_copies=sum(bool(r.get("accepted")) for r in self.records), work=self.work.n if self.work else 0,
                   work_by_stage=dict(self.work.by_stage) if self.work else {}, per_learner={})
        for r in self.records:
            d = out["per_learner"].setdefault(r["learner"], dict(candidates=0, targeted=0, not_targetable=0, untested=0, cached=0, fenced=0,
                                                               accepted=0, refused=0, dropped_by_own_copy=0, dropped_by_other_copy=0,
                                                               survived=0))
            d["candidates"] += 1
            if "accepted" in r:
                d["targeted"] += 1; d["cached"] += r["cached"]; d["fenced"] += r["fenced"]
                d["accepted" if r["accepted"] else "refused"] += 1
            d[r["outcome"]] += 1
        return out
