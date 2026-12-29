"""Rule synthesis as learner plug-ins of the unified engine (UNI-REPAIR, dev only): SYNTH-B behind the flag "synth_b", SYNTH-0 behind "synth0".

Hosted verbatim, not rewritten; every hosted file is pinned in PINS.json and checked before each use, and each hosted module's __file__ must be
the pinned file (a copy already imported from another path is refused).
  synth_b   research/evo/edv0/synth_b/learn.py: configure(...) then profile(rows, label, policy), then to_profile1(...). The settings default to the
            ledgered entrant declaration (edv0/synth_b/ENTRANT_DECLARATION.md e7feb3d0: policy core, tolerance 0, transforms all, min_branch 3,
            library menu). learn.SETTINGS / learn.TRANSFORMS are module globals: saved before and put back after every fit.
  synth0    research/evo/edv0/structure/struct0.py structure_clusters(rows, target, cv=False) -> the structure/1 records, written to a temporary
            file, then research/evo/edv0/run/synth.py synthesize(target, [file], cap) -> up to CAP profile/1 documents (SYNTH0_DESIGN rev 0.6).
Both emit profile/1 documents. The rule is the profile under the ONE shared compiler's reference semantics, research/evo/edv0/profile1/compile.py
matches(prof, transport, data). A candidate's rule FIRES (rejects an item as the target family) when the profile does not match it.
The field supplies `as_message(item) -> (transport, data bytes)`.

LABELS (PI 20:40Z): by default ("acquired") the learner is given ITEMS, not labelled rows. It asks the checker once per item (role "propose",
charged), and builds the rows only from those answers: label = target if the checker accepted the item as the target, else "other" (a non-"!" label,
so it is never tolerated). The number of label questions and rows is in .info. Labelled rows can be given only with labels="supplied"; they are
then marked SUPPLIED in .info and must be reported apart.

COUNTING toward N_max (design rev 1.5; CF tier-1 finding 1, option (i)): every distinct rule text the learner created, plus one placeholder text per
conjunction its greedy search could have scored (an UPPER BOUND, counted from each call's inputs and output by a Tap, results unchanged):
  synth_b   per select(pool, ...) call: 1 (the whole pool) + len(returned rule) x len(pool)   (each greedy step scores every pool atom)
  synth0    per struct0.greedy(ps, ...) call: 1 + (len(returned conjunction) + 1) x len(ps)  (the last pass that finds nothing included)
NOT counted (declared): the atoms that never entered a pool because they failed on a positive (SYNTH-B find_s and menu filter, STRUCT-0's
holds-on-every-positive filter). Their number is bounded by the supplied menu, not by labels of negatives.
A profile the compiler refuses (compile.canonical raises ProfileError) counts as created and is never a candidate; the refusal is in .info.

SIDE EFFECTS (CF finding 4, declared and tested): three module objects hold the same compile.py bytes (struct0 imports `compile` after putting
profile1/ on sys.path; learn.py caches its own copy `_P1`; this plug-in loads `profile1_compile_hosted`). The test checks that all three are the
pinned file. sys.path is restored after every fit; the `compile` module stays in sys.modules. Fits are not thread-safe."""
import json
import os
import shutil
import sys
import tempfile

from core.learners import Candidate, Learner
from learners import hosting as H

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = os.path.join(HERE, "PINS.json")
SYNTH_B_DECLARED = dict(policy="core", tolerance="0", transforms="all", min_branch=3, library="menu")   # ENTRANT_DECLARATION.md e7feb3d0
P1_REL = "research/evo/edv0/profile1/compile.py"
SB_REL = "research/evo/edv0/synth_b/learn.py"
NEG = "other"

_MODS = {}


def compiler():
    if "p1" not in _MODS:
        _MODS["p1"] = H.load_path(P1_REL, "profile1_compile_hosted")
    return _MODS["p1"]


def synth_b_module():
    if "sb" not in _MODS:
        _MODS["sb"] = H.load_path(SB_REL, "synth_b_learn_hosted")
    return _MODS["sb"]


class ProfileRule(object):
    """A profile/1 document under compile.matches. text = canonical form, as a JSON rule text."""
    def __init__(self, doc):
        self.doc = compiler().canonical(doc)
        self.text = H.canon(self.doc)

    def matches(self, transport, data):
        return bool(compiler().matches(self.doc, transport, data))

    def viol(self, item, view):
        return not view[self.text]


class _ProfileLearner(Learner):
    kind = "rules"
    max_rounds = 1

    def __init__(self, checker, data, target, as_message, labels="acquired", say=lambda *a: None):
        if labels not in ("acquired", "supplied"):
            raise ValueError("labels must be 'acquired' (from charged checker answers) or 'supplied'")
        if labels == "acquired" and any(isinstance(x, dict) and "label" in x for x in data):
            raise ValueError("labels 'acquired': give items, not labelled rows (rows are built only from the checker's answers)")
        self.checker, self.data, self.target, self.as_message, self.labels, self.say = checker, list(data), target, as_message, labels, say
        self._emitted, self.rules, self.info, self._slots = set(), [], {}, 0

    def reset(self):
        self.rules, self.info = [], {}

    def rows(self):
        """{"hex", "transport", "label"} rows: from charged checker answers (acquired), or as given (supplied)."""
        if self.labels == "supplied":
            self.info.update(labels="SUPPLIED", rows=len(self.data))
            return [dict(hex=r["hex"], transport=r["transport"], label=r["label"]) for r in self.data]
        with self.checker.as_role("propose"):
            before = self.checker.used
            ans = self.checker.many(self.data)
            asked = self.checker.used - before
        out = []
        for x, a in zip(self.data, ans):
            t, d = self.as_message(x)
            out.append(dict(hex=bytes(d).hex(), transport=t, label=self.target if a else NEG))
        self.info.update(labels="acquired", rows=len(out), label_questions_charged=asked, positives=sum(map(bool, ans)))
        return out

    def _slot(self, n):
        for _ in range(n):
            self._emitted.add(H.canon({"learner": self.name, "search_slot": self._slots})); self._slots += 1

    def candidates(self):
        return [Candidate(r.text, r, self, kind=self.name) for r in self.rules]

    def emitted(self):
        return set(self._emitted) | {r.text for r in self.rules}

    def view(self, item):
        t, d = self.as_message(item)
        return {r.text: r.matches(t, d) for r in self.rules}


class SynthBLearner(_ProfileLearner):
    name = "synth_b"

    def __init__(self, checker, data, target, as_message, settings=None, labels="acquired", say=lambda *a: None):
        _ProfileLearner.__init__(self, checker, data, target, as_message, labels, say)
        self.settings = dict(SYNTH_B_DECLARED, **(settings or {}))

    def guess(self):
        H.verify(PINS)
        L = synth_b_module()
        H.verify_module(L, SB_REL)
        H.verify_module(compiler(), P1_REL)
        s = self.settings
        rows = [{"data": bytes.fromhex(r["hex"]), "transport": r["transport"], "label": r["label"]} for r in self.rows()]   # as learn.load builds them
        saved = (dict(L.SETTINGS), L.TRANSFORMS)
        cur = {"t": None}
        seen, calls = [], []

        def on_select(a, kw, r):
            pool = a[0]
            calls.append(1 + (len(r[0]) * len(pool) if r is not None else 0))
            if r is not None:
                seen.append(H.canon({"transport": cur["t"], "preds": r[0]}))

        orig_lr = L.learn_rules

        def learn_rules(pos, negs, policy):     # records which transport the select() calls inside belong to; result unchanged
            cur["t"] = pos[0]["transport"] if pos else None
            return orig_lr(pos, negs, policy)
        try:
            L.configure(tolerance=s["tolerance"], transforms=s["transforms"], min_branch=s["min_branch"], library=s["library"])
            L.learn_rules = learn_rules
            with H.Tap(L, "select", on_select):
                prof = L.profile(rows, self.target, policy=s["policy"])
        finally:
            L.learn_rules = orig_lr
            L.SETTINGS.clear(); L.SETTINGS.update(saved[0]); L.TRANSFORMS = saved[1]
        if L._P1 is not None:
            H.verify_module(L._P1, P1_REL)
        self._emitted |= set(seen)
        self._slot(sum(calls))
        self.info.update(train=prof["train"], supplied=prof["supplied"], settings=prof["settings"], select_calls=len(calls),
                         select_returned=len(set(seen)), search_bound=sum(calls))
        if prof["rules"]:
            doc = L.to_profile1(prof)
            try:
                self.rules = [ProfileRule(doc)]
            except compiler().ProfileError as e:      # the one compiler refuses it: counted as created, never a candidate
                self._emitted.add(H.canon(doc)); self.info["refused"] = str(e)
        self.say("synth_b: %d select calls (search bound %d), %d profile(s)" % (len(calls), sum(calls), len(self.rules)))


class Synth0Learner(_ProfileLearner):
    name = "synth0"

    def __init__(self, checker, data, target, as_message, cap=None, labels="acquired", say=lambda *a: None):
        _ProfileLearner.__init__(self, checker, data, target, as_message, labels, say)
        self.cap = cap

    def guess(self):
        H.verify(PINS)
        from structure import struct0 as S0
        from run import synth as SY
        H.verify_module(S0, "research/evo/edv0/structure/struct0.py"); H.verify_module(SY, "research/evo/edv0/run/synth.py")
        H.verify_module(compiler(), P1_REL)
        cap = SY.CAP if self.cap is None else self.cap
        rows = self.rows()
        built, calls = [], []
        path0 = list(sys.path)
        d = tempfile.mkdtemp(prefix="synth0_")
        try:
            with H.Tap(S0, "greedy", lambda a, kw, r: calls.append(1 + (len(r[0]) + 1) * len(a[0]))):
                recs = S0.structure_clusters(rows, self.target, cv=False)
            p = os.path.join(d, "structure.json")
            with open(p, "w") as f:
                json.dump(recs, f)
            try:
                with H.Tap(SY, "to_profile", lambda a, kw, r: built.append(r[0])):
                    out = SY.synthesize(self.target, [p], cap)
            except SY.Abstain as e:
                out = []; self.info["abstain"] = e.args[0]
        finally:
            shutil.rmtree(d, ignore_errors=True)
            sys.path[:] = path0
        if "compile" in sys.modules:
            H.verify_module(sys.modules["compile"], P1_REL)
        self._slot(sum(calls))
        for doc in built:
            try:
                self._emitted.add(ProfileRule(doc).text)
            except compiler().ProfileError:
                self._emitted.add(H.canon(doc))      # a document the compiler refuses still counts as created
        seen = set()
        for c, doc, dropped in out:
            r = ProfileRule(doc)
            if r.text not in seen:
                seen.add(r.text); self.rules.append(r)
        self.info.update(built=len(built), candidates=len(self.rules), cap=cap, greedy_calls=len(calls), search_bound=sum(calls))
        self.say("synth0: %d greedy calls (search bound %d), %d profiles built, %d candidates" % (len(calls), sum(calls), len(built), len(self.rules)))
