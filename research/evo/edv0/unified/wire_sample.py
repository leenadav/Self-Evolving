"""Wires the sample adapter to the unified engine: a pinned old run (FILETYPE-10) as a flagged plug-in, and the config. Not part of any adapter."""
import os

from core.engine import Config, LearnerSpec, UnifiedEngine
from learners.process.plugin import ProcessLearner

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = os.path.join(os.path.dirname(HERE), "learners", "process", "PINS_filetype.json")


def filetype10_spec(root, sample, out_json, procs, say=lambda *a: None):
    cmd = [os.path.join("code10", "run.py"), "--sample", sample, "--out", out_json, "--procs", str(procs)]
    return LearnerSpec("filetype10", lambda checker, seeds, rng, s: ProcessLearner("filetype10", root, PINS, cmd, out_json, say=s))


def sample_engine(root, sample, out_json, cfg, procs, say=lambda *a: None, store=None):
    return UnifiedEngine([filetype10_spec(root, sample, out_json, procs, say)], Config(**cfg), None, make_changed=None, say=say, store=store)
