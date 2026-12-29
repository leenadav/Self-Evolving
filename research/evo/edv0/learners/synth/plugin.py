"""Rule synthesis as learner plug-ins of the unified engine (UNI-REPAIR, dev only): SYNTH-B behind the flag "synth_b", SYNTH-0 behind "synth0".

Hosted verbatim, not rewritten; every hosted file is pinned in PINS.json and checked before each use.
  synth_b   research/evo/edv0/synth_b/learn.py: configure(...) then profile(rows, label, policy), then to_profile1(...). The settings default to the
            ledgered entrant declaration (edv0/synth_b/ENTRANT_DECLARATION.md e7feb3d0: policy core, tolerance 0, transforms all, min_branch 3,
            library menu). learn.SETTINGS is a module global: it is saved before and put back after every fit.
  synth0    research/evo/edv0/structure/struct0.py structure_clusters(rows, target, cv=False) -> the structure/1 records, written to a temporary
            file, then research/evo/edv0/run/synth.py synthesize(target, [file], cap) -> up to CAP profile/1 documents (SYNTH0_DESIGN rev 0.6).
Both emit profile/1 documents. The rule is the profile under the ONE shared compiler's reference semantics, research/evo/edv0/profile1/compile.py
matches(prof, transport, data); it is what the compiled Go decides. A candidate's rule FIRES (rejects an item as the target family) when the
profile does not match it. The field supplies `as_message(item) -> (transport, data bytes)`.

Counting (design rev 1.5): every distinct rule text a learner created counts toward N_max, including the ones it pruned. SYNTH-B: every
conjunction its select() returned for a transport during sequential covering (counted by a Tap, results unchanged), plus each profile.
SYNTH-0: every profile document its to_profile() built, including those synthesize() then drops because a clause lost every atom.
A profile the compiler refuses (compile.canonical raises ProfileError) counts as created and is never a candidate; the refusal is in .info.
Neither learner asks the checker: both learn from the labelled rows they are given (as in EDv0), so their question ledger is empty. Rows are
{"hex", "transport", "label"}; nothing else is passed to the hosted code."""
import json
import os
import shutil
import tempfile

from core.learners import Candidate, Learner
from learners import hosting as H

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = os.path.join(HERE, "PINS.json")
SYNTH_B_DECLARED = dict(policy="core", tolerance="0", transforms="all", min_branch=3, library="menu")   # ENTRANT_DECLARATION.md e7feb3d0

_MODS = {}


def compiler():
    if "p1" not in _MODS:
        _MODS["p1"] = H.load_path("research/evo/edv0/profile1/compile.py", "profile1_compile_hosted")
    return _MODS["p1"]


def synth_b_module():
    if "sb" not in _MODS:
        _MODS["sb"] = H.load_path("research/evo/edv0/synth_b/learn.py", "synth_b_learn_hosted")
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

    def __init__(self, checker, rows, target, as_message, say=lambda *a: None):
        self.checker, self.rows, self.target, self.as_message, self.say = checker, [dict(hex=r["hex"], transport=r["transport"], label=r["label"]) for r in rows], target, as_message, say
        self._emitted, self.rules, self.info = set(), [], {}

    def reset(self):
        self.rules, self.info = [], {}

    def candidates(self):
        return [Candidate(r.text, r, self, kind=self.name) for r in self.rules]

    def emitted(self):
        return set(self._emitted) | {r.text for r in self.rules}

    def view(self, item):
        t, d = self.as_message(item)
        return {r.text: r.matches(t, d) for r in self.rules}


class SynthBLearner(_ProfileLearner):
    name = "synth_b"

    def __init__(self, checker, rows, target, as_message, settings=None, say=lambda *a: None):
        _ProfileLearner.__init__(self, checker, rows, target, as_message, say)
        self.settings = dict(SYNTH_B_DECLARED, **(settings or {}))

    def guess(self):
        H.verify(PINS)
        L = synth_b_module()
        s = self.settings
        rows = [{"data": bytes.fromhex(r["hex"]), "transport": r["transport"], "label": r["label"]} for r in self.rows]   # as learn.load builds them
        saved = (dict(L.SETTINGS), L.TRANSFORMS)
        cur = {"t": None}
        seen = []

        def on_select(a, kw, r):
            if r is not None:
                seen.append(H.canon({"transport": cur["t"], "preds": r[0]}))

        orig_lr = L.learn_rules

        def learn_rules(pos, negs, policy):     # sets the transport the select() calls inside belong to; result unchanged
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
        self._emitted |= set(seen)
        self.info = dict(train=prof["train"], supplied=prof["supplied"], settings=prof["settings"], select_texts=len(set(seen)))
        if prof["rules"]:
            doc = L.to_profile1(prof)
            try:
                self.rules = [ProfileRule(doc)]
            except compiler().ProfileError as e:      # the one compiler refuses it: counted as created, never a candidate
                self._emitted.add(H.canon(doc)); self.info["refused"] = str(e)
        self.say("synth_b: %d conjunctions created, %d profile(s)" % (len(set(seen)), len(self.rules)))


class Synth0Learner(_ProfileLearner):
    name = "synth0"

    def __init__(self, checker, rows, target, as_message, cap=None, say=lambda *a: None):
        _ProfileLearner.__init__(self, checker, rows, target, as_message, say)
        self.cap = cap

    def guess(self):
        H.verify(PINS)
        from structure import struct0 as S0
        from run import synth as SY
        cap = SY.CAP if self.cap is None else self.cap
        recs = S0.structure_clusters(self.rows, self.target, cv=False)
        built = []
        d = tempfile.mkdtemp(prefix="synth0_")
        try:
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
        self.info.update(built=len(built), candidates=len(self.rules), cap=cap)
        self.say("synth0: %d profiles built, %d candidates" % (len(built), len(self.rules)))
