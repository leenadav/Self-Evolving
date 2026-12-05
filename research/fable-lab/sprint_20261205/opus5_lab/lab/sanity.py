"""Scorer sanity learners (not candidates): admit the deficient program; abstain with a fixed reason."""
from .task_api import Result, ADMIT, ABSTAIN
def admit_deficient(task):
    return Result(ADMIT, task.program, 'exact', meter=task.meter)
def abstain_lang(task):
    return Result(ABSTAIN, abstain_reason='language_insufficient', meter=task.meter)
def abstain_unid(task):
    return Result(ABSTAIN, abstain_reason='unidentifiable_on_channel', meter=task.meter)
def abstain_insuf(task):
    return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
