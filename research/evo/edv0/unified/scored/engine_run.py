"""One family-build of the PROTOCOL field on the ONE unified engine (RULE rev 0.39, A1/A3): learners side by side, one shared budgeted checker, one closed list,
the confirmation layer with core v1.1. This file wires; it holds no learning code and no test item.

Engine item = (transport, bytes) (the synthesis learners read both transports of the closed source list). The byte-rule learner reads bytes on X's primary transport: a thin
view maps its questions to (transport, bytes) on the SAME shared checker (one cache, one ledger) and its rules' violations to the byte part. Every learner gets its OWN rng,
seeded from a label (field, learner, family, build), so switching a learner off (arm 2) leaves the others' draws unchanged.
The learners see `left()` reduced by K and cannot spend the confirmation reserve (RULE: 19,775 for the learners at K = 225); confirmation is asked after they finish.
Ablation arms draw their OWN confirmation sets (rule): the confirm label is the family-build label plus the arm tag ("off <learner>", "ablated"); arm 1 has no tag.
Arms (RULE A3): ARM1 K=225 all learners on; ARM7 the same with K=0; ARM3 'silent' = learners on the seeds only (no questions); ARM2 = ARM1 minus one learner."""
import contextlib
import hashlib
import random

from adapter.format.adapter import mutate
from adapter.format.menu import ablated_menu, build_menu
from adapter.pchk import view as V
from adapter.pchk.config import confirm_label
from adapter.pchk.maker import ConfirmMaker
from core.engine import Config, LearnerSpec, NMaxExceeded, UnifiedEngine
from core.learners import Candidate
from core.questions import Checker, SilentChecker

SEEDS, DRAWS, BUILDS = 5, 20, 3


def item_key(x):
    """Ledger key of a question: sha256 of the message bytes alone (the fence's convention), transport dropped."""
    return hashlib.sha256(x[1]).hexdigest()[:16]


class Reserve(object):
    """The learners' view of the shared checker: the last K questions of the budget are not theirs (hidden counter: they see only left())."""
    def __init__(self, checker, reserve):
        self.c, self.reserve = checker, reserve

    def many(self, xs):
        new = len([x for x in dict.fromkeys(xs) if not self.c.seen(x)])
        if new > self.left():
            raise RuntimeError("budget")
        return self.c.many(xs)

    def left(self):
        return self.c.left() - self.reserve

    def seen(self, x):
        return self.c.seen(x)

    def as_role(self, role):
        # the core's SilentChecker (arm 3) has no roles and counts nothing: a learner asking for one gets a context that does nothing
        return self.c.as_role(role) if hasattr(self.c, "as_role") else contextlib.nullcontext()

    @property
    def phase(self):
        return self.c.phase

    @phase.setter
    def phase(self, v):
        self.c.phase = v

    @property
    def used(self):
        return self.c.used


class OnTransport(object):
    """The byte-rule learner's checker: bytes in, (transport, bytes) asked on the shared checker."""
    def __init__(self, inner, transport):
        self.i, self.tr = inner, transport

    def many(self, xs):
        return self.i.many([(self.tr, x) for x in xs])

    def left(self):
        return self.i.left()

    def seen(self, x):
        return self.i.seen((self.tr, x))

    def as_role(self, role):
        return self.i.as_role(role)

    @property
    def phase(self):
        return self.i.phase

    @phase.setter
    def phase(self, v):
        self.i.phase = v


class _ItemRule(object):
    def __init__(self, rule):
        self.rule, self.text = rule, rule.text

    def viol(self, item, view):
        return self.rule.viol(item[1], view)


class ByteRuleOnItems(object):
    """ByteRuleLearner (unchanged) hosted behind the engine's (transport, bytes) items."""
    name = "composition"
    kind = "rules"
    max_rounds = 1

    def __init__(self, inner, transport):
        self.inner, self.tr = inner, transport

    def fit(self):
        self.inner.fit(); return self

    def candidates(self):
        return [Candidate(c.text, _ItemRule(c.rule), self, kind=c.kind) for c in self.inner.candidates()]

    def emitted(self):
        return self.inner.emitted()

    def view(self, item):
        return self.inner.view(item[1])

    def __getattr__(self, k):
        return getattr(self.inner, k)


def _rng(kind, token, build):
    return random.Random("protocol-checker %s %s %d" % (kind, token, build))


def draw_seeds(token, pool_bytes, tr, build, ck):
    """RULE 'seeds': 5 draws with replacement from X's train-half originals by rng label 'protocol-checker seeds <X> <build>'; each asked (charged, propose) and kept if accepted; at most 20 draws."""
    r = random.Random("protocol-checker seeds %s %d" % (token, build)); seeds, draws = [], 0
    while len(seeds) < SEEDS and draws < DRAWS:
        s = r.choice(pool_bytes); draws += 1
        if ck.many([(tr, s)])[0]:
            seeds.append((tr, s))
    return seeds, draws


def build_specs(token, build, tr, source_items, own_bytes, on, K, learner_modules, ablated=False):
    """LearnerSpecs for the learners switched on. learner_modules: {'synth': (SynthBLearner, Synth0Learner, as_message)} supplied by the caller (they import the pinned hosts)."""
    specs = []
    if "composition" in on:
        def make_byte(c, seeds, _engine_rng, say):
            from learners.composition.byte_rules import ByteRuleLearner     # numpy: imported only when this learner is ON
            rv = Reserve(c, K); r = _rng("learner composition", token, build)
            b = ByteRuleLearner(OnTransport(rv, tr), [s[1] for s in seeds if s[0] == tr], r, say, menu=(ablated_menu() if ablated else build_menu()), mutate=mutate)
            return ByteRuleOnItems(b, tr)
        specs.append(LearnerSpec("composition", make_byte))
    if "menu_only" in on:
        def make_menu(c, seeds, _engine_rng, say):
            from learners.composition.menu_only import MenuOnlyByteRule
            rv = Reserve(c, K); r = _rng("learner menu_only", token, build)
            b = MenuOnlyByteRule(OnTransport(rv, tr), [s[1] for s in seeds if s[0] == tr], r, say, menu=build_menu(), mutate=mutate)
            return ByteRuleOnItems(b, tr)
        specs.append(LearnerSpec("menu_only", make_menu))
    if "fable" in on:
        fable_dev, rows, cache, targets = learner_modules["fable"]

        def make_fable(c, seeds, _engine_rng, say):
            from learners.fable.rules_plugin import FableRulesLearner      # asks the checker nothing: c is not passed
            return FableRulesLearner(fable_dev, rows, token, lambda x: x, say=say, cache=cache, targets=targets)
        specs.append(LearnerSpec("fable", make_fable))
    if "synth_b" in on or "synth0" in on:
        SB, S0, as_message = learner_modules["synth"]
        if "synth_b" in on:
            specs.append(LearnerSpec("synth_b", lambda c, s, _r, say: SB(Reserve(c, K), source_items, token, as_message)))
        if "synth0" in on:
            specs.append(LearnerSpec("synth0", lambda c, s, _r, say: S0(Reserve(c, K), source_items, token, as_message)))
    return specs


def run_build(token, build, tr, own_bytes, other_bytes, source_items, make_oracle, on, K, N_max, budget, learner_modules, silent=False, say=lambda *a: None, ablated=False, arm_tag="", counts_only=False):
    """Returns (engine, checker, info). counts_only: the learners get exactly the real wiring (budget minus the K reserve, own rngs, fence on) but the engine runs with K = 0 (no confirmation question is asked, no draw made): the counts-only bound run. on: the set of learner flag names. K = 0 is OFF (arm 7). `silent` (arm 3): no question is asked after the seeds (the checker answers from the seeds alone)."""
    raw = make_oracle(); ck = Checker(raw, budget, item_key)
    info = dict(token=token, build=build, transport=tr, on=sorted(on), ablated=ablated, confirm_label=(confirm_label(token, build) + (" " + arm_tag if arm_tag else "")) if (K > 0 and not counts_only) else None, K=K, N_max=N_max, budget=budget, learner_budget=budget - K)
    try:
        seeds, draws = draw_seeds(token, own_bytes, tr, build, ck)
        info.update(seeds=len(seeds), distinct_seeds=len(set(seeds)), draws=draws)
        if silent:      # arm 3: the learners get the seeds and nothing else; every change is refused and nothing is counted (core SilentChecker); K = 0
            if K:
                raise ValueError("the no-questions arm has no confirmation (K = 0)")
            ck_seed, ck = ck, SilentChecker(set(seeds)); info["seed_questions"] = ck_seed.used
            ck.close = ck_seed.close        # closing the silent stand-in closes the real oracle that drew the seeds
        maker = ConfirmMaker(own_bytes, other_bytes)
        mc = lambda seed, seeds_, rng: (tr, maker(None, None, rng))
        cfg = Config({n: True for n in on}, K=(0 if counts_only else K), N_max=(None if counts_only else N_max), confirm_label=(confirm_label(token, build) + (" " + arm_tag if arm_tag else "")) if (K > 0 and not counts_only) else None)
        eng = UnifiedEngine(build_specs(token, build, tr, source_items, own_bytes, on, K, learner_modules, ablated), cfg, ck, make_changed=mc, say=say)
        try:
            eng.run(seeds, _rng("engine", token, build))
        except NMaxExceeded as e:
            info["n_max_exceeded"] = str(e)
        info.update(emitted=len(eng.emitted), closed=len(eng.closed), admitted=len(eng.admitted), counts_only=counts_only,
                    emitted_by_learner={ln.name: len(ln.emitted()) for ln in eng.learners}, candidates_by_learner={ln.name: len(ln.candidates()) for ln in eng.learners})
        info.update(list_hash=eng.list_hash(), closed_candidates=len(eng.closed))      # on every path, counts-only included: the reference digest the scored run must match
        if K > 0 and not counts_only and not info.get("n_max_exceeded"):
            info.update(confirm_skipped=getattr(eng, "confirm_skipped", None),
                        confirm_drawn_sha=hashlib.sha256(repr(eng.confirm_drawn).encode()).hexdigest(), admits=len(eng.admitted))
        info["by_role"] = {r: v["questions"] for r, v in ck.ledger.by_role().items()}
        info["questions"] = ck.used if not silent else info["seed_questions"]
        jf = getattr(raw, "judge_fenced_total", None)      # the oracle's private count of questions the fence held (answered false); the arms never see it, the judge prints it
        info["fenced"] = jf() if jf else None
        info["fenced_share"] = (info["fenced"] / float(max(1, ck.used if not silent else info["seed_questions"]))) if jf else None
        return eng, ck, info
    except BaseException:
        ck.close(); raise
