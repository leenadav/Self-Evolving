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


V2_DEFAULTS = dict(two_sided=False, choice="random", choice_pool=4)  # core v2 flags; all OFF reproduces core v1 exactly


class Config(object):
    """Core v2 flags, each OFF by default (then the engine and its Config sha are those of core v1):
      two_sided    (item 4) the confirmation stage also checks accept-firing candidates: one is admitted only if it fires on at least
                   min_fire confirmation items and the checker REFUSED at most `tolerance` of them (a too-loose recogniser is caught); the
                   verdict accepts, as decided, an item on which an admitted accept-firing rule fires and no admitted reject rule fires.
      choice       (item 2) 'random' (v1): the K confirmation items are the first K fresh changed items. 'split': choice_pool x K fresh changed
                   items are made (no question asked) and the K that split the closed candidates most evenly are asked."""
    def __init__(self, flags, combine=SC.RULES_FIRST, K=0, N_max=None, tolerance=0.0, min_fire=1, check="mostly_accepted",
                 two_sided=False, choice="random", choice_pool=4):
        self.flags, self.combine, self.K, self.N_max, self.tolerance, self.min_fire, self.check = dict(flags), combine, K, N_max, tolerance, min_fire, check
        if choice not in ("random", "split"):
            raise ValueError("choice must be 'random' or 'split'")
        self.two_sided, self.choice, self.choice_pool = two_sided, choice, choice_pool

    def as_dict(self):
        d = dict(flags=self.flags, combine=self.combine, K=self.K, N_max=self.N_max, tolerance=self.tolerance, min_fire=self.min_fire, check=self.check)
        for k, v in V2_DEFAULTS.items():  # a v2 flag enters the sha only when it is not its default, so v1 configs keep v1 shas
            if getattr(self, k) != v:
                d[k] = getattr(self, k)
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
        self.admitted = self._confirm(seeds, rng) if self.cfg.K > 0 else list(self.closed)
        self._record("closed_list", dict(candidates=len(self.closed), emitted=len(self.emitted), admitted=len(self.admitted),
                                         proposers={c.text[:80]: c.proposers for c in self.closed}, config_sha=self.cfg.sha()))
        return self

    def _confirm(self, seeds, rng):
        """K fresh changed items (not asked before in any role), asked once with role 'confirm'. Each candidate sees the same K."""
        want = self.cfg.K * (self.cfg.choice_pool if self.cfg.choice == "split" else 1)
        xs, tries = [], 0
        while len(xs) < want and tries < 20 * want:
            tries += 1; x = self.make_changed(rng.choice(seeds), seeds, rng)
            if not self.checker.seen(x) and x not in xs:
                xs.append(x)
        if self.cfg.choice == "split":
            xs = self._split_choice(xs, rng)
        with self.checker.as_role("confirm"):
            self.checker.phase = "confirm"; y = self.checker.many(xs)
        out = []
        for c in self.closed:
            fired = [(x, a) for x, a in zip(xs, y) if c.rule.viol(x, c.learner.view(x))]
            accept = self.cfg.two_sided and getattr(c, "polarity", "reject") == "accept"
            bad = sum((not a) if accept else a for _, a in fired)  # a recogniser is wrong where the checker refused
            ok = len(fired) >= self.cfg.min_fire and bad <= self.cfg.tolerance * len(fired)
            st = dict(fired=len(fired), accepted=bad, admitted=ok)
            if accept:
                st = dict(fired=len(fired), refused=bad, admitted=ok, polarity="accept")
            self.confirm_stats[c.text] = st
            if ok:
                out.append(c)
        rec = dict(K=len(xs), asked=len(xs), admitted=len(out), of=len(self.closed))
        if self.cfg.choice == "split":
            rec.update(choice="split", pool=self._pool)
        self._record("confirm", rec)
        return out

    def _split_choice(self, pool, rng):
        """Core v2 item 2: from the pool (nothing asked yet), take the K items that split the closed candidates most evenly: an item's score
        is min(fire, not fire) over the candidates, so an item that every candidate agrees on teaches least. Greedy, with ties broken by the
        pool order (itself random); an item whose firing pattern was already taken counts only half, so the K items differ."""
        self._pool = len(pool)
        if not self.closed:
            return pool[:self.cfg.K]
        pats = []
        for x in pool:
            pats.append(tuple(bool(c.rule.viol(x, c.learner.view(x))) for c in self.closed))
        n, taken, out = len(self.closed), {}, []
        order = sorted(range(len(pool)), key=lambda i: -min(sum(pats[i]), n - sum(pats[i])))
        while len(out) < min(self.cfg.K, len(pool)):
            best = max((i for i in order if i not in out), key=lambda i: min(sum(pats[i]), n - sum(pats[i])) / (2.0 ** taken.get(pats[i], 0)))
            out.append(best); taken[pats[best]] = taken.get(pats[best], 0) + 1
        return [pool[i] for i in sorted(out)]

    def _record(self, stage, payload):
        if self.store is not None:
            self.store.append("verification", "acquired", dict(payload, stage=stage))

    def views(self, item):
        return {id(ln): ln.view(item) for ln in self.learners}

    def verdict(self, item):
        """Reject (0.0) iff an admitted rule fires; 'decided' says whether one did. With two_sided, an admitted accept-firing rule that fires
        (and no reject rule) gives an accept (1.0) that counts as decided."""
        V = self.views(item)
        if not self.cfg.two_sided:
            why = [c.text for c in self.admitted if c.rule.viol(item, V[id(c.learner)])]
            return SC.Verdict.yes_no(0.0 if why else 1.0, decided=bool(why), why=why)
        rej = [c.text for c in self.admitted if getattr(c, "polarity", "reject") == "reject" and c.rule.viol(item, V[id(c.learner)])]
        if rej:
            return SC.Verdict.yes_no(0.0, decided=True, why=rej)
        acc = [c.text for c in self.admitted if getattr(c, "polarity", "reject") == "accept" and c.rule.viol(item, V[id(c.learner)])]
        return SC.Verdict.yes_no(1.0, decided=bool(acc), why=acc)
