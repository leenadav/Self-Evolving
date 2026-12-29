"""Learner interface and the loop that drives it (UNI-1): guess -> ask -> check -> correct. Target-free.

A learner proposes rules from the examples in hand. It asks the field's checker only through the budgeted `questions.Checker` it was given,
so every question is counted and ledgered with its role. The core owns the order of the steps:

    for each round (at most learner.max_rounds):
        learner.reset(); learner.guess(); learner.check()
        d = learner.disagreement()        # None: nothing disagrees, stop
        learner.correct(d)                # localise the disagreement, repair or drop, then the next round

Several learners plug in side by side (rev 1.3), each behind a flag; none replaces another. What a learner emits is a list of `Candidate`s; one
admission check, the same for all, decides (core/engine.py)."""
import abc


class Candidate(object):
    """One rule a learner emits. `rule` is the learner's own object with .text and .viol(item, view); `learner` evaluates the view it needs.
    polarity (core v2, item 4): 'reject' (v1, the default): when the rule fires, the item is refused. 'accept': when it fires, the item is
    accepted (a recogniser). Accept-firing candidates are only used by the engine when Config.two_sided is on."""
    def __init__(self, text, rule, learner, kind="", polarity="reject"):
        if polarity not in ("reject", "accept"):
            raise ValueError("polarity must be 'reject' or 'accept'")
        self.text, self.rule, self.learner, self.kind, self.polarity = text, rule, learner, kind, polarity
        self.proposers = [learner.name]


class Learner(abc.ABC):
    name = "learner"
    kind = "rules"          # 'rules' | 'trace' | 'teacher' (admitted by the check); fallbacks use FallbackLearner and are never admitted
    max_rounds = 1

    @abc.abstractmethod
    def reset(self): ...
    @abc.abstractmethod
    def guess(self): ...

    def check(self):
        """Default: no check of its own."""
        return None

    def disagreement(self):
        return None

    def correct(self, disagreement):
        """Default: nothing to repair."""
        return None

    @abc.abstractmethod
    def candidates(self):
        """The rules this learner stands behind after its own check: a list of Candidate."""

    def emitted(self):
        """Every distinct rule text this learner ever created, including those it pruned internally (counts toward N_max)."""
        return {c.text for c in self.candidates()}

    def view(self, item):
        """What a rule needs to be evaluated on an item (a parse, a walk); None if nothing."""
        return None

    def fit(self):
        for _ in range(self.max_rounds):
            self.reset(); self.guess(); self.check()
            d = self.disagreement()
            if d is None:
                break
            self.correct(d)
        return self


class FallbackLearner(abc.ABC):
    """An ordinary learner (forest, nearest neighbour, logistic) that decides every item it is shown. It is never admitted by the check, kept apart,
    and its wins never count for the rules."""
    name = "fallback"
    kind = "fallback"

    @abc.abstractmethod
    def fit(self, items, labels): ...
    @abc.abstractmethod
    def verdict(self, item): ...
