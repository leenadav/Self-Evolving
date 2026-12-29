"""Wires a field's adapter to the unified engine: the learner plug-ins and the config. Not part of any adapter (an adapter holds no learning code)."""
from core.engine import Config, LearnerSpec, UnifiedEngine
from learners.composition.byte_rules import ByteRuleLearner


def composition_spec(adapter):
    return LearnerSpec("composition", lambda checker, seeds, rng, say: ByteRuleLearner(checker, seeds, rng, say, menu=adapter.menu, mutate=adapter.mutate))


def format_engine(adapter, checker, cfg, say=lambda *a: None, store=None):
    return UnifiedEngine([composition_spec(adapter)], Config(**cfg), checker, make_changed=adapter.mutate, say=say, store=store)
