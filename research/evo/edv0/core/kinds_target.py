"""F1b (design note F1_SUCCESSOR_DESIGN.md rev 2.2+): the counting evaluator and the read trace for kinds-language programs.

kinds.py is NOT changed (F1's frozen sha stays); this module re-states its evaluation with two additions:
- WORK: every call of term() adds one to a counter (the NOMINAL COST). The walk early exit is part of the spec: a walk stops as soon as a
  step is undefined or not positive, or it passes len(x); an S5 ("all") stops at the first visited position where its inner statement is
  false. Both give the same boolean as kinds.holds (a test checks this on the whole enumerated space of small sizes).
- a (program, item) pair counts its nominal cost the FIRST time the pipeline needs it, in ledger order, and 0 at any later need
  (Work.holds). "Needed" is defined by the caller's order, not by the memo, so a cache or a rerun cannot change the count.
- reads: the byte positions an evaluation read. A byte not read cannot change the evaluation's result, so a scan over the read positions
  gives the same first falsifying single-byte change as a scan over every position (used only as a speedup by the targeting stage).
Python 3.9, standard library only."""


class Work(object):
    """The deterministic work counter of one build (CF condition 3). n is the total nominal cost; by_stage splits it for the print."""

    def __init__(self, cap=None):
        self.n, self.cap, self.by_stage, self.stage = 0, cap, {}, "seeds"
        self._memo, self._items, self._progs = {}, {}, {}

    def set_stage(self, stage):
        self.stage = stage

    def over(self):
        return self.cap is not None and self.n > self.cap

    def _add(self, k):
        self.n += k
        self.by_stage[self.stage] = self.by_stage.get(self.stage, 0) + k

    def _key(self, s, x):
        pi = self._progs.setdefault(id(s), (len(self._progs), s))[0]   # s is kept alive in the value, so id() stays unique
        xi = self._items.setdefault(x, len(self._items))
        return pi, xi

    def holds(self, s, x):
        """The statement's truth on x; its nominal cost is charged on the first need of the pair only."""
        k = self._key(s, x)
        r = self._memo.get(k)
        if r is None:
            ev = Eval()
            r = ev.holds(s, x)
            self._memo[k] = r
            self._add(ev.n)
        return r

    def charge(self, units):
        """A non-kinds rule's evaluation (composition): one unit each, printed on its own line."""
        self._add(units)
        self.by_stage["units_" + self.stage] = self.by_stage.get("units_" + self.stage, 0) + units


class Eval(object):
    """One evaluation: n counts term() calls; reads (when a set) collects the byte positions read."""

    def __init__(self, reads=None):
        self.n, self.reads = 0, reads

    def term(self, t, x, pos=None):
        self.n += 1
        op = t[0]
        if op == "len":
            return len(x)
        if op == "k":
            return t[1]
        if op == "pos":
            return pos
        if op == "u":
            _, tp, w, e = t
            p = self.term(tp, x, pos)
            if p is None or p < 0 or p + w > len(x):
                return None
            if self.reads is not None:
                self.reads.update(range(p, p + w))
            return int.from_bytes(x[p:p + w], e)
        _, ta, tb = t
        a = self.term(ta, x, pos)
        b = self.term(tb, x, pos)
        if a is None or b is None:
            return None
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if b <= 0:
            return None
        return a // b if op == "//" else a % b

    def walk(self, x, p0, step, pos=None, inner=None):
        """True iff the walk ends exactly at len(x) (and, with inner, inner holds at every visited position). No position list is kept."""
        p = self.term(p0, x, pos)
        if p is None or p < 0 or p > len(x):
            return False
        while p < len(x):
            if inner is not None and not self.holds(inner, x, p):
                return False
            st = self.term(step, x, p)
            if st is None or st <= 0:
                return False
            p += st
        return p == len(x)

    def holds(self, s, x, pos=None):
        op = s[0]
        if op in ("eq", "le"):
            a = self.term(s[1], x, pos)
            b = self.term(s[2], x, pos)
            return a is not None and b is not None and (a == b if op == "eq" else a <= b)
        if op == "in":
            p = self.term(s[1], x, pos)
            ok = p is not None and 0 <= p < len(x)
            if ok and self.reads is not None:
                self.reads.add(p)
            return ok and x[p] in s[2]
        if op == "walk":
            return self.walk(x, s[1], s[2], pos)
        return self.walk(x, s[1], s[2], pos, inner=s[3])


def reads(s, x):
    """The sorted byte positions one evaluation of s on x reads, and its nominal cost."""
    ev = Eval(reads=set())
    ev.holds(s, x)
    return sorted(ev.reads), ev.n
