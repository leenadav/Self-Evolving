"""A pinned old run, hosted by the unified engine as a plug-in (UNI-1 step 3), the same way step 2 hosts Fable's learner: the old code is NOT copied or rewritten. Every .py of its
tree is listed with its sha256 in a pins file and checked before each run; the command is the old path's own command, run in its own process (cwd = the old tree, python -B),
and the tree is listed before and after to show that the run wrote nothing into it. It asks no checker, so the question ledger stays empty and `candidates()` is empty:
this shows that the engine hosts the old run and reproduces its result, nothing about the engine's loop or admission check."""
import hashlib
import json
import os
import subprocess
import sys

from core.learners import Learner


def listing(root, suffixes=None):
    """{relative path: sha256} of every file under root (any depth, __pycache__ excluded); only the given suffixes if set."""
    out = {}
    for d, ds, fs in os.walk(root):
        ds[:] = sorted(x for x in ds if x != "__pycache__")
        for f in sorted(fs):
            if suffixes is None or f.endswith(suffixes):
                p = os.path.join(d, f)
                with open(p, "rb") as fh:
                    out[os.path.relpath(p, root)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def pinned_ok(root, pins_path):
    """Mismatches between the .py files under root and the pins file: a changed, missing or extra file. Empty list = every file is the pinned one."""
    with open(pins_path) as f:
        want = json.load(f)
    have = listing(root, (".py",))
    return sorted([(k, have.get(k, "missing")[:8], want.get(k, "extra")[:8]) for k in set(want) | set(have) if have.get(k) != want.get(k)])


class ProcessLearner(Learner):
    kind = "rules"

    def __init__(self, name, root, pins_path, cmd, out_path, say=lambda *a: None):
        self.name, self.root, self.pins_path, self.cmd, self.out_path, self.say = name, os.path.abspath(root), pins_path, list(cmd), out_path, say
        self.before = self.after = self.rc = None

    def reset(self):
        self.before = self.after = self.rc = None

    def guess(self):
        bad = pinned_ok(self.root, self.pins_path)
        if bad:
            raise SystemExit("%s: files differ from the pin: %s" % (self.name, bad[:5]))
        self.before = listing(self.root)
        r = subprocess.run([sys.executable, "-B"] + self.cmd, cwd=self.root)
        self.rc = r.returncode
        self.after = listing(self.root)
        if self.rc != 0:
            raise SystemExit("%s failed, rc %d" % (self.name, self.rc))

    def unchanged(self):
        return self.before == self.after

    def candidates(self):
        return []
