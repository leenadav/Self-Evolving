"""I1 engine (phase 4, dev): engine 2 plus what the parser is seen to do with the bytes.

Traced questions (trace_oracle.Traced) cost one question each, from the same 20,000. The trace phase finds typed spans
(i1_trace: input-to-state on engine 2's folds, confirmation by change, compare-guided repair). Version 1 uses them in
one way: the places of confirmed numbers, counted from confirmed starts, are added to the places where engine 2 looks
for a jump (its search otherwise covers +0..+12 and the places its own probing finds). Engine 2 is otherwise unchanged.
"""
import engine2
from engine2 import Engine2, FOLDS
from trace_oracle import Traced
import i1_trace as T

TRACE_SEEDS = 3        # seeds traced
TRACE_SHARE = 1500     # questions at most for the trace phase (all seeds together)
MAX_LO = 1024


class EngineI1:
    def __init__(self, oracle, seeds, r, say=lambda *a: None, structure=False):
        self.o, self.say = oracle, say
        seeds = list(dict.fromkeys(seeds))
        tr = Traced(oracle)
        self.spans = {}
        try:
            per = TRACE_SHARE // max(1, min(TRACE_SEEDS, len(seeds)))
            for i, b in enumerate(seeds[:TRACE_SEEDS]):
                if oracle.left() < per + 2000: break
                ok, recs, _ = tr(b)
                sp = T.shortlist(T.candidates(b, recs))
                T.confirm(tr, b, recs, sp, per - 1)
                self.spans[i] = [s for s in sp if s.confirmed]
        finally:
            tr.close()
        self.los, self.starts = self.places(seeds)
        say('I1 trace: %d traced questions, confirmed spans per seed %s, extra jump places %s, starts %s' % (
            tr.used, [len(v) for v in self.spans.values()], sorted(self.los)[:20], sorted(self.starts)[:10]))
        old = engine2.jumps
        def jumps(S, los, starts, folds=FOLDS):
            if list(los) == list(range(0, 13)) and list(starts) == list(range(0, 49)):
                los = sorted(set(los) | self.los); starts = sorted(set(starts) | self.starts)
            return old(S, los, starts, folds)
        engine2.jumps = jumps
        try:
            self.e = Engine2(oracle, seeds, r, say)
        finally:
            engine2.jumps = old
        self.rules = self.e.rules

    def places(self, seeds):
        """Starts: byte 0 and the starts of confirmed raw strings compared with a constant (magics, signatures), when
        they lie in the first 49 bytes or repeat. Places: confirmed number starts minus a start, below MAX_LO."""
        starts, los = {0}, set()
        for i, sp in self.spans.items():
            mag = [s.start for s in sp if s.fold == -1 and s.consts]
            starts |= {p for p in mag if p < 49}
            for s in sp:
                if s.fold == -1: continue
                for st in starts | set(mag):
                    if 0 <= s.start - st < MAX_LO: los.add(s.start - st)
        return los, starts

    def predict(self, b): return self.e.predict(b)
