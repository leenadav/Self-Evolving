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


V2_DEFAULTS = dict(two_sided=False, choice="random", over_cap="raise", repair=False, probe=False, target=False, fill=False)  # core v2 flags; all OFF reproduces core v1 exactly


class Config(object):
    """Core v2 flags, each OFF by default (then the engine and its Config sha are those of core v1):
      two_sided    (item 4) the confirmation stage also checks accept-firing candidates: one is admitted only if it fires on at least
                   min_fire confirmation items and the checker REFUSED at most `tolerance` of them (a too-loose recogniser is caught); the
                   verdict accepts, as decided, an item on which an admitted accept-firing rule fires and no admitted reject rule fires.
      choice       (item 2) the question-choice policy for PROPOSE and REPAIR questions, given to the checker (Checker.choose): 'random' (v1)
                   keeps the learner's own order; 'split' asks the items that split the learner's current candidate rules most evenly.
                   It never touches the confirmation set, which stays non-adaptive (CF rule R3): fresh changed items in the maker's order.
      over_cap     (item 1, COMPARE rev 0.2 rule) what happens when the learners emit more than N_max distinct rule texts: 'raise' (v1)
                   raises NMaxExceeded; 'cap' keeps the first N_max texts of the emission ledger (learner order, then each learner's own
                   emission order: emitted_order() if it has one, else its texts sorted), drops every other candidate BEFORE confirmation,
                   labels the run capped and records the overflow. No re-run.
      repair       (item 3) after the list is closed and before confirmation, the engine's repair_stage (core/repair.py) shrinks, locates
                   and repairs wrong answers taken from propose/repair questions; repaired candidates join the list beside the old ones,
                   go through the same confirmation, and their texts count toward N_max under the stage's own stated share.
      probe        (F3b) probe-and-prune (core/repair.py ProbeStage) on the closed list, before over_cap, repair and confirmation:
                   rules whose fired probes are accepted beyond PROBE_TOL are dropped; probes are charged propose questions.
      target       (F1b, design rev 2.3) the targeting stage (core/target.py) on the closed list, after N_max and repair and before list_hash and the
                   confirmation draw: one targeted one-byte copy per candidate, asked as a propose question; a candidate that fires on an accepted
                   copy is dropped, past TARGET_Q a candidate is untested and not admitted. If the build's WORK passes WORK_CAP by the end of
                   confirmation, kinds candidates are not admitted (a capped build: the other learners' rules go on as usual).
      fill         (D2, corev2/D2_FILL_CHECK.md rev 1.1) the fill stage (core/fill.py), after targeting and before list_hash and the draw: random
                   far-from-seed fills that keep every non-kinds rule silent; an accepted even-index fill drops every kinds rule that fires on it.
      With a counted kinds learner (F1b, core/kinds_target.py) on, kinds candidates are not admitted when its WORK passes its cap by the end
      of confirmation."""
    def __init__(self, flags, combine=SC.RULES_FIRST, K=0, N_max=None, tolerance=0.0, min_fire=1, check="mostly_accepted", confirm_label=None,
                 two_sided=False, choice="random", over_cap="raise", repair=False, probe=False, target=False, fill=False):
        self.flags, self.combine, self.K, self.N_max, self.tolerance, self.min_fire, self.check = dict(flags), combine, K, N_max, tolerance, min_fire, check
        self.confirm_label = confirm_label    # v1.1: the adapter-supplied label of the confirmation draw's own rng; required when K > 0
        if choice not in ("random", "split"):
            raise ValueError("choice must be 'random' or 'split'")
        if over_cap not in ("raise", "cap"):
            raise ValueError("over_cap must be 'raise' or 'cap'")
        self.two_sided, self.choice, self.over_cap, self.repair, self.probe = two_sided, choice, over_cap, repair, probe
        self.target, self.fill = target, fill

    def as_dict(self):
        d = dict(flags=self.flags, combine=self.combine, K=self.K, N_max=self.N_max, tolerance=self.tolerance, min_fire=self.min_fire, check=self.check)
        if self.confirm_label is not None:       # absent when unset, so a K = 0 config keeps its v1 sha
            d["confirm_label"] = self.confirm_label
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
    def __init__(self, specs, config, checker, make_changed=None, say=lambda *a: None, store=None, repair_stage=None, probe_stage=None, target_stage=None, fill_stage=None):
        self.specs, self.cfg, self.checker, self.make_changed, self.say, self.store = specs, config, checker, make_changed, say, store
        self.repair_stage, self.probe_stage, self.target_stage, self.fill_stage = repair_stage, probe_stage, target_stage, fill_stage
        if config.repair and repair_stage is None:
            raise ValueError("Config.repair needs a repair_stage")
        if config.probe and probe_stage is None:
            raise ValueError("Config.probe needs a probe_stage")
        if config.target and target_stage is None:
            raise ValueError("Config.target needs a target_stage")
        if config.fill and fill_stage is None:
            raise ValueError("Config.fill needs a fill_stage")
        self.learners, self.closed, self.admitted, self.emitted, self.confirm_stats = [], [], [], set(), {}
        self.capped, self.overflow = False, 0

    def run(self, seeds, rng):
        seeds = list(seeds)
        if self.cfg.choice != "random":  # item 2: the policy learners get through Checker.choose (propose/repair only)
            self.checker.choice = self.cfg.choice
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
        if self.cfg.probe:  # F3b: before over_cap, repair and confirmation
            self.closed = self.probe_stage.run(self, seeds)
            if self.repair_stage is not None:
                self.repair_stage.charged += self.probe_stage.charged  # probes are charged inside REPAIR_Q
        self._enforce_n_max()
        if self.cfg.repair:  # item 3
            before = len(self.emitted)
            have = {c.text for c in self.closed}
            for c in self.repair_stage.run(self, seeds):
                if c.text not in have:
                    c.proposers = ["repair"]; self.closed.append(c); have.add(c.text)
            self.emitted |= set(self.repair_stage.emitted_order())
            self._record("repair_emitted", dict(before=before, after=len(self.emitted), N_max=self.cfg.N_max))
            self._enforce_n_max(after_repair=True)  # RT55 C2: repair's texts are checked against N_max too, before confirmation
        if self.cfg.target:  # F1b: after N_max (and repair), before list_hash and the draw; its questions never count toward N_max
            self.closed = self.target_stage.run(self, seeds)
        if self.cfg.fill:  # D2: after targeting, before list_hash and the draw; its questions never count toward N_max
            self.closed = self.fill_stage.run(self, seeds)
        self.admitted = self._confirm(seeds) if self.cfg.K > 0 else list(self.closed)
        works = [ln.work for ln in self.learners if getattr(ln, "work", None) is not None and hasattr(ln.work, "over")]
        if self.cfg.target and self.target_stage.work is not None:
            works.append(self.target_stage.work)
        if any(w.over() for w in works):  # a counted kinds learner (F1b) past its cap by the end of confirmation: no kind is admitted
            from core.target import is_kind
            self.admitted = [c for c in self.admitted if not is_kind(c)]
            self._record("work_capped", dict(work=works[0].n, cap=works[0].cap, admitted=len(self.admitted)))
        self._record("closed_list", dict(candidates=len(self.closed), emitted=len(self.emitted), admitted=len(self.admitted),
                                         proposers={c.text[:80]: c.proposers for c in self.closed}, config_sha=self.cfg.sha()))
        return self

    def _enforce_n_max(self, after_repair=False):
        """N_max over every distinct rule text emitted so far. 'raise' (v1): NMaxExceeded. 'cap': keep the first N_max texts of the emission
        ledger (learner order, then each learner's emission order; the repair stage's texts come last) and drop the other candidates."""
        if self.cfg.N_max is None or len(self.emitted) <= self.cfg.N_max:
            return
        if self.cfg.over_cap == "cap":
            ledger = {}
            sources = list(self.learners) + ([self.repair_stage] if after_repair else [])
            for ln in sources:
                order = ln.emitted_order() if hasattr(ln, "emitted_order") else sorted(ln.emitted())
                for t in order:
                    ledger.setdefault(t, None)
            keep = set(list(ledger)[:self.cfg.N_max])
            self.capped, self.overflow = True, len(self.emitted) - self.cfg.N_max
            self.closed = [c for c in self.closed if c.text in keep]
            rec = dict(emitted=len(self.emitted), N_max=self.cfg.N_max, capped=True, overflow=self.overflow, candidates_kept=len(self.closed))
            if after_repair:
                rec["after_repair"] = True
            self._record("n_max", rec)
            return
        self._record("n_max", dict(emitted=len(self.emitted), N_max=self.cfg.N_max))
        raise NMaxExceeded("%d distinct rule texts emitted, N_max is %d" % (len(self.emitted), self.cfg.N_max))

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
            accept = self.cfg.two_sided and getattr(c, "polarity", "reject") == "accept"
            bad = sum((not a) if accept else a for _, a in fired)  # a recogniser is wrong where the checker refused
            ok = len(fired) >= self.cfg.min_fire and bad <= self.cfg.tolerance * len(fired)
            st = dict(fired=len(fired), accepted=bad, admitted=ok)
            if accept:
                st = dict(fired=len(fired), refused=bad, admitted=ok, polarity="accept")
            self.confirm_stats[c.text] = st
            if ok:
                out.append(c)
        rec = dict(K=len(xs), asked=len(xs), admitted=len(out), of=len(self.closed), drawn=len(self.confirm_drawn), skipped_already_asked=self.confirm_skipped,
                   drawn_sha=hashlib.sha256(repr(self.confirm_drawn).encode()).hexdigest())
        if self.cfg.two_sided:  # RT54 J1b: the share of accepted changed copies in the confirmation draw is printed (v1.1 record unchanged)
            rec["accepted_in_draw"] = sum(bool(a) for a in y)
        self._record("confirm", rec)
        return out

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
