"""Wires the traffic adapter to the unified engine: Fable's learner plug-in and the config. Not part of any adapter."""
from core.engine import Config, LearnerSpec, UnifiedEngine
from learners.fable.plugin import FableLearner


def fable_spec(fable_dev, targets, out_json, procs, controls, python=None):
    """seeds[0] is the filtered traffic path the adapter's rows were written to by the runner."""
    return LearnerSpec("fable", lambda checker, seeds, rng, say: FableLearner(fable_dev, seeds[0], targets, out_json, procs=procs, controls=controls, say=say, python=python))


def traffic_engine(fable_dev, targets, out_json, cfg, procs, controls=True, python=None, say=lambda *a: None, store=None):
    return UnifiedEngine([fable_spec(fable_dev, targets, out_json, procs, controls, python)], Config(**cfg), None, make_changed=None, say=say, store=store)
