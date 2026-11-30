"""Refusals as explicit exceptions. The safety checks of the generator and its V-tests must survive `python -O`, which strips `assert`, so they are never asserts."""


class Refusal(Exception):
    """The generator or a test refuses to run or to emit."""


class SpecRefusal(Refusal):
    pass


class FrozenFileMismatch(Refusal):
    pass


class PlanRefusal(Refusal):
    pass


class RedrawExceeded(Refusal):
    pass


class VocabularyRefusal(Refusal):
    pass


class TooFewTasks(Refusal):
    pass


def require(cond, msg, exc=Refusal):
    if not cond:
        raise exc(msg)
