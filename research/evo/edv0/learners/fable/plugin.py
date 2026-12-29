"""Fable's learner (FABLE-BASE-1, fable_dev at main, unchanged) as a plug-in of the unified engine, behind the flag "fable".

It is not rewritten: the code is the files of research/evo/edv0/fable_dev, listed with their sha256 in PINNED and checked before every run. This class only
hosts it: guess() starts run_nested.py (the old run_nested, in its own process because fable_dev's module `core` is not this package's `core`) on the traffic
file the adapter filtered, and keeps the result. It asks no checker (the field has none in this replay), so the question ledger stays empty; candidates()
is empty, so the engine's admission check has nothing to admit. The result is the learner's own scoring (picks, outer points, curve, controls)."""
import hashlib
import json
import os
import subprocess
import sys

from core.learners import Learner

HERE = os.path.dirname(os.path.abspath(__file__))
RUNNER = os.path.join(HERE, "run_nested.py")
PINNED = {"learn.py": "bab836f3", "core.py": "a981da45", "run.py": "ba824ca6"}   # first 8 hex of sha256, as FABLE-BASE-1 / REPLAY_PROTOCOL name them


def pinned_ok(fable_dev):
    bad = []
    for name, want in PINNED.items():
        with open(os.path.join(fable_dev, name), "rb") as f:
            got = hashlib.sha256(f.read()).hexdigest()
        if not got.startswith(want):
            bad.append((name, got[:8], want))
    return bad


class FableLearner(Learner):
    name = "fable"
    kind = "rules"

    def __init__(self, fable_dev, traffic, targets, out_json, procs=4, controls=True, say=lambda *a: None, python=None):
        self.fable_dev, self.traffic, self.targets, self.out_json = os.path.abspath(fable_dev), traffic, list(targets), out_json
        self.procs, self.controls, self.say, self.python = procs, controls, say, python or sys.executable
        self.result = None

    def reset(self):
        self.result = None

    def guess(self):
        bad = pinned_ok(self.fable_dev)
        if bad:
            raise SystemExit("fable_dev files differ from the pin: %s" % bad)
        cmd = [self.python, "-B", RUNNER, self.fable_dev, self.traffic, self.out_json, str(self.procs), "1" if self.controls else "0"] + self.targets
        r = subprocess.run(cmd, cwd=self.fable_dev)
        if r.returncode != 0:
            raise SystemExit("fable learner failed, rc %d" % r.returncode)
        with open(self.out_json) as f:
            self.result = json.load(f)

    def candidates(self):
        return []
