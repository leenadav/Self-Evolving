"""Fable's learner as a RULE-EMITTING plug-in of the unified engine, flag "fable" (RULE rev 0.42, arm 1): "Fable atoms learned without test bytes; evaluated per item (new evaluator)".
The learner itself is fable_dev, unchanged and pinned (plugin.pinned_ok); it runs in its own process (server.py: fable_dev's module `core` is not this package's `core`), on the
TRAIN-HALF rows of every family (KH row labels, SUPPLIED; it asks the checker nothing, so the question ledger gets no entry from it). server.py's per-item evaluator is new code
outside fable_dev; its self-test (rule mask over the universe == per-row AND of holds) is in .info. This class only starts the process, keeps the pipe, and turns the rule into a
Candidate: the rule FIRES (rejects the item as the target family) when some atom does not hold. `emitted()` = every distinct text the learner built (cross-validation and final fits),
as in the dry run's bound."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

from core.learners import Candidate, Learner
from learners.fable import plugin as FP

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(HERE, "server.py")


class FableRule(object):
    def __init__(self, text):
        self.text = text

    def viol(self, item, view):
        return not view[self.text]


class FableRulesLearner(Learner):
    name = "fable"
    kind = "rules"
    max_rounds = 1

    def __init__(self, fable_dev, rows, target_token, as_message, python=None, say=lambda *a: None, cache=None, targets=None):
        """rows: [(token, transport, bytes)] train-half originals of every family. target_token: the opaque family token (the learner's own sha8 of it is its target)."""
        self.fable_dev, self.rows, self.target, self.as_message = os.path.abspath(fable_dev), list(rows), target_token, as_message
        self.python, self.say, self.info, self.p, self.text, self._emitted = python or sys.executable, say, {}, None, None, set()
        self.targets = list(targets) if targets else [target_token]      # every family under test: the inner families of Fable's cross-validation (as in nested.run)
        self.cache, self.owner = cache, False     # the fit does not depend on the build (no seed, no question): builds of one family share one process

    def reset(self):
        self.text, self.info, self._emitted = None, {}, set()      # (a started server is closed by close())

    def guess(self):
        if self.cache is not None and self.target in self.cache:
            o = self.cache[self.target]; self.p, self.text, self.info, self._emitted = o.p, o.text, dict(o.info), set(o._emitted)
            return
        bad = FP.pinned_ok(self.fable_dev)
        if bad:
            raise SystemExit("fable_dev files differ from the pin: %s" % bad)
        before = FP.listing(self.fable_dev)
        d = tempfile.mkdtemp(prefix="fable_rows_")
        path = os.path.join(d, "train_half.jsonl")
        try:
            with open(path, "w") as f:
                for i, (t, tr, data) in enumerate(self.rows):
                    f.write(json.dumps(dict(hex=bytes(data).hex(), transport=tr, label=t, source="%s-%d" % (t, i))) + "\n")
            self.p = subprocess.Popen([self.python, "-B", SERVER, self.fable_dev, path, hashlib.sha256(self.target.encode()).hexdigest()[:8]] + [hashlib.sha256(t.encode()).hexdigest()[:8] for t in self.targets], cwd=self.fable_dev,
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, universal_newlines=True, bufsize=1)
            line = self.p.stdout.readline()
            if not line:
                raise SystemExit("fable server ended before its result")
            res = json.loads(line)
        finally:
            try:
                os.remove(path)          # the rows hold messages: never left behind
            except OSError:
                pass
            os.rmdir(d)
        if FP.listing(self.fable_dev) != before:
            raise SystemExit("fable_dev changed during the fit")
        self._emitted = set(res["emitted"]); self.text = res["text"]
        self.info = dict(rows=res["rows"], picked=res["picked"], n_atoms=res["n_atoms"], selftest_mismatches=res["selftest_mismatches"], abstain=res["abstain"], label_questions_charged=0,
                         labels="SUPPLIED (KH row labels, train half)", evaluator="new per-item evaluator, outside fable_dev")
        if res["selftest_mismatches"]:
            raise SystemExit("fable evaluator self-test: %d rows differ from fable_dev's own mask: refused" % res["selftest_mismatches"])
        if self.cache is not None:
            self.cache[self.target] = self; self.owner = True

    def candidates(self):
        return [Candidate(self.text, FableRule(self.text), self, kind="fable")] if self.text else []

    def emitted(self):
        return set(self._emitted)

    def view(self, item):
        t, d = self.as_message(item)
        self.p.stdin.write(json.dumps(dict(hex=bytes(d).hex(), transport=t)) + "\n"); self.p.stdin.flush()
        return {self.text: self.p.stdout.readline().strip() == "1"} if self.text else {}

    def close(self):
        if self.p is not None and (self.cache is None or self.owner):
            try:
                self.p.stdin.close(); self.p.wait(timeout=30)
            except Exception:
                self.p.kill()
            self.p = None
        elif self.cache is not None:
            self.p = None
