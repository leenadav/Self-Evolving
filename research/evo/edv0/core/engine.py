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

from core import scoring as SC


class NMaxExceeded(Exception):
    pass


class Config(object):
    def __init__(self, flags, combine=SC.RULES_FIRST, K=0, N_max=None, tolerance=0.0, min_fire=1, check="mostly_accepted"):
        self.flags, self.combine, self.K, self.N_max, self.tolerance, self.min_fire, self.check = dict(flags), combine, K, N_max, tolerance, min_fire, check

    def as_dict(self):
        return dict(flags=self.flags, combine=self.combine, K=self.K, N_max=self.N_max, tolerance=self.tolerance, min_fire=self.min_fire, check=self.check)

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
        self.admitted = self._confirm(seeds, rng) if self.cfg.K > 0 else list(self.closed)
        self._record("closed_list", dict(candidates=len(self.closed), emitted=len(self.emitted), admitted=len(self.admitted),
                                         proposers={c.text[:80]: c.proposers for c in self.closed}, config_sha=self.cfg.sha()))
        return self

    def _confirm(self, seeds, rng):
        """K fresh changed items (not asked before in any role), asked once with role 'confirm'. Each candidate sees the same K."""
        xs, tries = [], 0
        while len(xs) < self.cfg.K and tries < 20 * self.cfg.K:
            tries += 1; x = self.make_changed(rng.choice(seeds), seeds, rng)
            if not self.checker.seen(x) and x not in xs:
                xs.append(x)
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
        self._record("confirm", dict(K=len(xs), asked=len(xs), admitted=len(out), of=len(self.closed)))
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
