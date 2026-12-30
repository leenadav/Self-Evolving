"""The unified engine's run (UNI-1): learners side by side behind flags, one closed candidate list, one admission check, counted candidates.
Target-free: a field supplies an adapter (reading, checker, copy makers, rule-kind menu) and learner plug-ins; the engine knows neither.

run(seeds, rng):
  1. every ENABLED learner fits (its own guess/ask/check/correct rounds, through the shared budgeted Checker);
  2. the candidate list is CLOSED: the union of what the learners stand behind, one entry per distinct rule text, with every proposer named;
  3. N_max (declared) bounds the number of distinct rule texts any learner emitted, pruned ones included;
  4. confirmation stage (K fresh questions no learner saw, role 'confirm', charged to the budget). K = 0 is OFF: every candidate is admitted
     (this reproduces a learner's own result, as the FORMAT-2 replay needs). With K > 0 a candidate is admitted only if it fires on at least
     `min_fire` confirmation items and the checker accepted at most `tolerance` of them.
Per field, in the adapter config: combine mode, contradiction tolerance, learner flags, K, N_max, tolerance, min_fire. They are fixed by sha in the field's
prereg before its first scored run and reported as SUPPLIED."""
import hashlib
import json
import random

from core import scoring as SC


class NMaxExceeded(Exception):
    pass


class Config(object):
    def __init__(self, flags, combine=SC.RULES_FIRST, K=0, N_max=None, tolerance=0.0, min_fire=1, check="mostly_accepted", confirm_label=None):
        self.flags, self.combine, self.K, self.N_max, self.tolerance, self.min_fire, self.check = dict(flags), combine, K, N_max, tolerance, min_fire, check
        self.confirm_label = confirm_label    # v1.1: the adapter-supplied label of the confirmation draw's own rng; required when K > 0

    def as_dict(self):
        d = dict(flags=self.flags, combine=self.combine, K=self.K, N_max=self.N_max, tolerance=self.tolerance, min_fire=self.min_fire, check=self.check)
        if self.confirm_label is not None:       # absent when unset, so a K = 0 config keeps its v1 sha
            d["confirm_label"] = self.confirm_label
        return d

    def sha(self):
        return hashlib.sha256(json.dumps(self.as_dict(), sort_keys=True).encode()).hexdigest()


class LearnerSpec(object):
    """A plug-in: a name and a factory(checker, seeds, rng, say) -> Learner. The flag in Config.flags[name] turns it on."""
    def __init__(self, name, factory):
        self.name, self.factory = name, factory


class UnifiedEngine(object):
    def __init__(self, specs, config, checker, make_changed=None, say=lambda *a: None, store=None):
        self.specs, self.cfg, self.checker, self.make_changed, self.say, self.store = specs, config, checker, make_changed, say, store
        self.learners, self.closed, self.admitted, self.emitted, self.confirm_stats = [], [], [], set(), {}

    def run(self, seeds, rng):
        seeds = list(seeds)
        on = [sp for sp in self.specs if self.cfg.flags.get(sp.name, False)]
        self.learners = [sp.factory(self.checker, seeds, rng, self.say).fit() for sp in on]
        merged = {}
        for sp, ln in zip(on, self.learners):
            self.emitted |= ln.emitted()
            for c in ln.candidates():
                if c.text in merged:
                    if sp.name not in merged[c.text].proposers:
                        merged[c.text].proposers.append(sp.name)
                else:
                    c.proposers = [sp.name]; merged[c.text] = c
        self.closed = list(merged.values())
        if self.cfg.N_max is not None and len(self.emitted) > self.cfg.N_max:
            self._record("n_max", dict(emitted=len(self.emitted), N_max=self.cfg.N_max))
            raise NMaxExceeded("%d distinct rule texts emitted, N_max is %d" % (len(self.emitted), self.cfg.N_max))
        self.admitted = self._confirm(seeds) if self.cfg.K > 0 else list(self.closed)
        self._record("closed_list", dict(candidates=len(self.closed), emitted=len(self.emitted), admitted=len(self.admitted),
                                         proposers={c.text[:80]: c.proposers for c in self.closed}, config_sha=self.cfg.sha()))
        return self

    def list_hash(self):
        """sha256 of the closed candidate list: the distinct rule texts in closed order (v1.1: fixed before the confirmation draw)."""
        return hashlib.sha256("\n".join(c.text for c in self.closed).encode()).hexdigest()

    def _confirm(self, seeds):
        """K fresh changed items (not asked before in any role), asked once with role 'confirm'. Each candidate sees the same K.
        v1.1 (RT55): the draw uses its OWN rng, created here, seeded from the adapter-supplied label ALONE (it names field, family and build), so the drawn
        candidates do not depend on the candidate list (D1: a list edited or ground until confirmation comes out kind would re-draw the set). The closed list is
        hashed and the hash recorded BEFORE the draw, in the ledger notes and the store (C3): a commit-before-draw audit, not a seed. The already-asked filter
        (disjointness from every earlier question) can skip draws; their number is recorded (D2)."""
        if not self.cfg.confirm_label:
            raise ValueError("K > 0 needs an adapter-supplied confirm_label (core v1.1)")
        h = self.list_hash(); rng = random.Random(self.cfg.confirm_label)
        if hasattr(self.checker, "ledger"):
            self.checker.ledger.note("closed list %s (%d candidates) fixed before the confirmation draw, label %s" % (h, len(self.closed), self.cfg.confirm_label))
        self._record("confirm_rng", dict(label=self.cfg.confirm_label, list_hash=h, candidates=len(self.closed)))
        xs, tries, self.confirm_drawn, skipped = [], 0, [], 0
        while len(xs) < self.cfg.K and tries < 20 * self.cfg.K:
            tries += 1; x = self.make_changed(rng.choice(seeds), seeds, rng); self.confirm_drawn.append(x)
            if not self.checker.seen(x) and x not in xs:
                xs.append(x)
            else:
                skipped += 1
        self.confirm_skipped = skipped
        with self.checker.as_role("confirm"):
            self.checker.phase = "confirm"; y = self.checker.many(xs)
        out = []
        for c in self.closed:
            fired = [(x, a) for x, a in zip(xs, y) if c.rule.viol(x, c.learner.view(x))]
            bad = sum(a for _, a in fired)
            ok = len(fired) >= self.cfg.min_fire and bad <= self.cfg.tolerance * len(fired)
            self.confirm_stats[c.text] = dict(fired=len(fired), accepted=bad, admitted=ok)
            if ok:
                out.append(c)
        self._record("confirm", dict(K=len(xs), asked=len(xs), admitted=len(out), of=len(self.closed), drawn=len(self.confirm_drawn), skipped_already_asked=self.confirm_skipped,
                                     drawn_sha=hashlib.sha256(repr(self.confirm_drawn).encode()).hexdigest()))
        return out

    def _record(self, stage, payload):
        if self.store is not None:
            self.store.append("verification", "acquired", dict(payload, stage=stage))

    def views(self, item):
        return {id(ln): ln.view(item) for ln in self.learners}

    def verdict(self, item):
        """Reject (0.0) iff an admitted rule fires; 'decided' says whether one did."""
        V = self.views(item); why = [c.text for c in self.admitted if c.rule.viol(item, V[id(c.learner)])]
        return SC.Verdict.yes_no(0.0 if why else 1.0, decided=bool(why), why=why)
