"""EDv0 rule repair as a learner plug-in of the unified engine, behind the flag "repair" (UNI-REPAIR, dev only).

Hosted verbatim, not rewritten: the construction step is the EDv0 driver's own code, called unchanged.
  Run.localize(m1, gid)                 research/evo/edv0/run/edv0.py      family-aware site order (run/localize.py)
  Run.operator_candidates(m1, know)     research/evo/edv0/run/edv0.py      one_atom_replace, host_mask_refit, value_set_extend,
                                                                           library_register (run/operators.py), in the driver's order
Both are called as plain functions on a small host object that gives them exactly the attributes they read (ad, labels, store, cur,
localize_mode, loc_widen, edit = Run.edit itself). Every hosted file is pinned in PINS.json and checked before each use.

NOT hosted here (the core does it, or it stays off as in the frozen default): the driver's loop, its charge and cap, the dev check, the gate
(the core's closed list, budgeted Checker and confirmation stage replace them); and the opt-ins that were off by default in EDv0 (threshold
search, route search, hook, synthesis inside the driver, widening, M2 templates from adapter.candidates).

What the field gives (`RepairTask`), all field operations, no search in them:
  tree      .file_text(rel), .library_files() -> {rel: text}, .apply_text_edit(rel, old, new) -> unified diff (ValueError if it does not apply),
            .evaluate(diff, items) -> [bool]: does the tree with this diff accept each item (one build + replay; a checker-like field call)
  m1        the localiser's report for the disagreement: {"gap_id", "sites": [{"path", "start_line", "end_line"}]}
  knowledge the acquisition records of the gap ([{"kind", "payload", "provenance"}]), as EDv0's adapter.acquire gives them
  observations  (optional) what the detector answered on the gap's inputs (for gap_family), as adapter.observations gives them
  items     the gap's inputs and the regression items the repair must keep right
The learner's own check (role "repair"): the checker answers each item once; a candidate is kept only if the edited tree agrees with the checker
on EVERY item (EDv0's dev check is exact). Every distinct diff the hosted code emitted is counted toward N_max, kept or not.
A candidate's rule fires (rejects an item) when the edited tree does NOT accept it."""
import os

from core.learners import Candidate, Learner
from learners import hosting as H

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = os.path.join(HERE, "PINS.json")


class RepairTask(object):
    def __init__(self, tree, m1, knowledge, items, observations=(), labels="supplied", gid=None):
        self.tree, self.m1, self.knowledge, self.items = tree, dict(m1), list(knowledge), list(items)
        self.observations, self.labels, self.gid = list(observations), labels, gid or m1.get("gap_id", "gap")


class _Ad(object):
    """The adapter surface Run.localize / Run.operator_candidates read, and nothing else."""
    def __init__(self, task):
        self._t = task

    def file_text(self, rel):
        return self._t.tree.file_text(rel)

    def library_files(self):
        return self._t.tree.library_files()

    def apply_text_edit(self, rel, old, new):
        return self._t.tree.apply_text_edit(rel, old, new)

    def observations(self, m1):
        return list(self._t.observations)


class _Store(object):
    def __init__(self):
        self.rows = []

    def append(self, kind, prov, rec):
        self.rows.append((kind, prov, rec))


def _host(task, E):
    h = type("EDv0Host", (object,), {"edit": E.Run.edit})()   # Run.edit itself, unchanged
    h.ad, h.labels, h.store, h.cur, h.localize_mode, h.loc_widen = _Ad(task), task.labels, _Store(), {}, "add", "none"
    return h


def construct(task):
    """(candidates, host): the EDv0 driver's construction for one gap, unchanged: localize, then operator_candidates on the localised m1."""
    from run import edv0 as E, localize as LZ, operators as OP
    for m, rel in ((E, "run/edv0.py"), (LZ, "run/localize.py"), (OP, "run/operators.py")):
        H.verify_module(m, "research/evo/edv0/" + rel)
    if E.LZ is not LZ or E.OP is not OP:
        raise H.PinMismatch("run.edv0 does not use the pinned localize/operators modules")
    h = _host(task, E)
    m1 = E.Run.localize(h, task.m1, task.gid)
    ops, _lib = E.Run.operator_candidates(h, m1, task.knowledge)
    return ops, h


class _RepairRule(object):
    def __init__(self, diff):
        self.text = diff

    def viol(self, item, view):
        return not view[self.text]


class RepairLearner(Learner):
    name = "repair"
    kind = "rules"
    max_rounds = 1      # EDv0 constructs once per gap; there is no second round in the original

    def __init__(self, checker, task, say=lambda *a: None):
        self.checker, self.task, self.say = checker, task, say
        self._emitted, self._kept, self.ops, self.stats, self._views = set(), [], [], {}, {}

    def reset(self):
        self._kept, self.ops, self._views = [], [], {}

    def guess(self):
        H.verify(PINS)
        self.ops, self.host = construct(self.task)
        self._emitted |= {c["diff"] for c in self.ops}

    def check(self):
        with self.checker.as_role("repair"):
            truth = self.checker.many(self.task.items)
        builds = 0
        for c in self.ops:
            got = self.task.tree.evaluate(c["diff"], self.task.items); builds += 1
            if list(got) == list(truth):
                self._kept.append(c)
        self.stats = dict(emitted=len(self.ops), kept=len(self._kept), check_builds=builds, view_builds=0, builds=builds, items=len(self.task.items))
        self.say("repair: %d diffs emitted, %d agree with the checker on %d items" % (len(self.ops), len(self._kept), len(self.task.items)))

    def candidates(self):
        return [Candidate(c["diff"], _RepairRule(c["diff"]), self, kind="repair:" + c["template"]) for c in self._kept]

    def emitted(self):
        return set(self._emitted)

    def view(self, item):
        """{diff: accepted} for each kept diff (one field evaluation, a build, per diff and item, cached; counted in stats view_builds and builds)."""
        if item not in self._views:
            self._views[item] = {c["diff"]: bool(self.task.tree.evaluate(c["diff"], [item])[0]) for c in self._kept}
            self.stats["view_builds"] = self.stats.get("view_builds", 0) + len(self._kept)
            self.stats["builds"] = self.stats.get("check_builds", 0) + self.stats["view_builds"]
        return self._views[item]
