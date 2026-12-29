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
PINS = os.path.join(HERE, "PINS.json")    # every .py file of fable_dev (any depth) -> full sha256; learn.py bab836f3, core.py a981da45, run.py ba824ca6 are among them


def listing(fable_dev):
    """{relative path: sha256} of every file of fable_dev (any depth, __pycache__ excluded), to show that a run wrote nothing into it."""
    out = {}
    for d, ds, fs in os.walk(fable_dev):
        ds[:] = sorted(x for x in ds if x != "__pycache__")
        for f in sorted(fs):
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, fable_dev)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def pinned_ok(fable_dev):
    """Mismatches between fable_dev's .py files and PINS.json: a changed, missing or extra file. Empty list = every file is the pinned one."""
    with open(PINS) as f:
        want = json.load(f)
    have = {k: v for k, v in listing(fable_dev).items() if k.endswith(".py")}
    return sorted([(k, have.get(k, "missing")[:8], want.get(k, "extra")[:8]) for k in set(want) | set(have) if have.get(k) != want.get(k)])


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
        r = subprocess.run(cmd, cwd=self.fable_dev)   # cwd = fable_dev and -B: nothing is written into it (the runner lists it before and after)
        if r.returncode != 0:
            raise SystemExit("fable learner failed, rc %d" % r.returncode)
        with open(self.out_json) as f:
            self.result = json.load(f)

    def candidates(self):
        return []
