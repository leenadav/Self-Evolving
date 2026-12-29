"""Core v2 item 3: locate and repair from a wrong answer (ITEM3_DESIGN.md rev 1, sha 81083503). Flag Config.repair, default OFF.

Two wrong answers, taken ONLY from items first asked with role 'propose' or 'repair' (never from confirmation answers, R3/R5):
  W1 false reject: a closed reject rule fires on x and the checker accepted x;
  W2 miss:         the checker refused x and no closed rule fires on it.
A  shrink: ddmin over the byte edits from x's parent seed to x, keeping the wrong answer. Every checker call is a charged question with role
   'repair' (R4); answers already cached cost nothing and are counted apart. At most SHRINK_MAX charged per repair, REPAIR_Q per build.
B  locate (programs of core/kinds.py): the smallest subtree whose reads, traced on the shrunk item, cover the positions the kept edits touch.
C  repair: W1 replaces only the located part (an S3 set is refitted over the seeds plus the accepted counterexamples; any other part is
   replaced by every term or statement of its type up to its size + 1). A repair is kept if it holds on every seed, does not fire on any
   accepted counterexample, and still fires on at least one refused item the old rule fired on (else it is printed as vacuous).
   W2 runs item 1's enumeration filtered to programs that read a located position of the shrunk refused item (counted = visited) and keeps
   those that hold on every seed and fire on the refused item.
Every program visited by C is a new text counted toward the 'repair' share of N_max (check_shares); over the share: capped, ledger order.
Repaired candidates are added beside the old ones and go through the same confirmation stage. Items answered in a shrink may serve as
counterexamples for later repairs of the same rule only. A repair never reads a confirm-role or fenced cache entry (RT54 K1): only items
whose FIRST role is propose or repair are counterexamples. W2 runs only when Config.two_sided is on (RT54 J1b); every repair carries a
seed-value-pin flag (J1a/c). Part D (probe-and-prune) is ProbeStage, its own flag Config.probe (F3b)."""
import difflib
import json
import os

from core import kinds as K
from core.learners import Candidate

LEN = "len"          # the read marker of the len leaf: in the located set whenever an edit changes the length
ASKED_ROLES = ("propose", "repair")


class RepairConfig(object):
    KEYS = ("REPAIR_Q", "SHRINK_MAX", "PROBE_N", "PROBE_TRIES", "PROBE_TOL")

    def __init__(self, REPAIR_Q, SHRINK_MAX, PROBE_N=None, PROBE_TRIES=None, PROBE_TOL=None):  # values: repair_bounds.json
        self.REPAIR_Q, self.SHRINK_MAX = REPAIR_Q, SHRINK_MAX
        self.PROBE_N, self.PROBE_TRIES, self.PROBE_TOL = PROBE_N, PROBE_TRIES, PROBE_TOL

    @classmethod
    def load_global(cls, path=None):
        with open(path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "repair_bounds.json")) as f:
            d = json.load(f)
        return cls(**{k: d[k] for k in cls.KEYS})

    def as_dict(self):
        return {k: getattr(self, k) for k in self.KEYS}


# ---- A: edits and shrink ------------------------------------------------------------------------------------------------------------------

def edits(s, x):
    """The byte edits from s to x as units: an equal-length replacement is split into single bytes; an insertion, deletion or unequal
    replacement is one unit. Each unit is (i1, i2, new_bytes) over s."""
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, s, x, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and i2 - i1 == j2 - j1:
            out.extend((i1 + d, i1 + d + 1, x[j1 + d:j1 + d + 1]) for d in range(i2 - i1))
        else:
            out.append((i1, i2, x[j1:j2]))
    return out


def apply(s, units):
    """s with the given edit units applied (units from edits(s, ...), any subset)."""
    out, at = [], 0
    for i1, i2, new in sorted(units):
        out.append(s[at:i1]); out.append(new); at = i2
    out.append(s[at:])
    return b"".join(out)


def touched(s, units):
    """The positions (over the shrunk item) the units touch; LEN too when the length changes."""
    P, shift = set(), 0
    for i1, i2, new in sorted(units):
        P.update(range(i1 + shift, i1 + shift + max(len(new), 1)))
        if len(new) != i2 - i1:
            P.add(LEN)
        shift += len(new) - (i2 - i1)
    return P


class _Stop(Exception):
    pass


def ddmin(n, test):
    """Zeller's ddmin over unit indices 0..n-1: a 1-minimal subset on which test holds (test(all) is assumed true). test may raise _Stop;
    then the smallest subset found so far is returned with capped=True."""
    c, gran, capped = list(range(n)), 1 + 1, False
    try:
        while len(c) >= 1 + 1:
            size = max(len(c) // gran, 1)
            parts = [c[i:i + size] for i in range(0, len(c), size)]
            done = False
            for p in parts:
                if test(p):
                    c, gran, done = p, 1 + 1, True
                    break
            if not done:
                for p in parts:
                    rest = [i for i in c if i not in p]
                    if rest and test(rest):
                        c, gran, done = rest, max(gran - 1, 1 + 1), True
                        break
            if not done:
                if gran >= len(c):
                    break
                gran = min(len(c), gran * (1 + 1))
    except _Stop:
        capped = True
    return c, capped


# ---- B: traced reads and locate -----------------------------------------------------------------------------------------------------------

def _read(acc, path, ps):
    acc.setdefault(path, set()).update(ps)


def _tterm(t, x, pos, path, acc):
    op = t[0]
    if op == "len":
        _read(acc, path, [LEN]); return len(x)
    if op in ("k", "pos"):
        return K.term(t, x, pos)
    if op == "u":
        _, tp, w, e = t
        p = _tterm(tp, x, pos, path + (1,), acc)
        if p is None or p < 0 or p + w > len(x):
            return None
        _read(acc, path, range(p, p + w))
        return int.from_bytes(x[p:p + w], e)
    _, ta, tb = t
    a, b = _tterm(ta, x, pos, path + (1,), acc), _tterm(tb, x, pos, path + (1 + 1,), acc)
    if a is None or b is None:
        return None
    return K.term((op, ("k", a), ("k", b)), x)


def _twalk(x, p0, step, pos, path, acc):
    p = _tterm(p0, x, pos, path + (1,), acc)
    if p is None or p < 0 or p > len(x):
        return None
    seen = []
    while p < len(x):
        seen.append(p)
        st = _tterm(step, x, p, path + (1 + 1,), acc)
        if st is None or st <= 0:
            return None
        p += st
    return seen if p == len(x) else None


def reads(prog, x, pos=None, path=(), acc=None):
    """{node path: positions read by that node} for statement prog on item x; children are numbered from 1 as in the tuple."""
    acc = {} if acc is None else acc
    op = prog[0]
    if op in ("eq", "le"):
        _tterm(prog[1], x, pos, path + (1,), acc); _tterm(prog[-1], x, pos, path + (1 + 1,), acc)
    elif op == "in":
        p = _tterm(prog[1], x, pos, path + (1,), acc)
        if p is not None and 0 <= p < len(x):
            _read(acc, path, [p])
    else:
        ps = _twalk(x, prog[1], prog[1 + 1], pos, path, acc)
        if op == "all" and ps:
            for q in ps:
                reads(prog[-1], x, q, path + (len(prog) - 1,), acc)
    return acc


def nodes(prog, path=(), in_pos=False):
    """Every (path, node, may_use_pos) in prog. The S3 set is part of its node, not a child."""
    yield path, prog, in_pos
    op = prog[0]
    if op in ("len", "k", "pos"):
        return
    kids = [prog[1]] if op in ("u", "in") else list(prog[1:])
    for i, kid in enumerate(kids, 1):
        yield from nodes(kid, path + (i,), in_pos or (op in ("walk", "all") and i > 1))


def size(node):
    op = node[0]
    if op in ("len", "k", "pos"):
        return 1
    kids = [node[1]] if op in ("u", "in") else list(node[1:])
    return 1 + sum(size(k) for k in kids)


def replace(prog, path, new):
    if not path:
        return new
    i, rest = path[0], path[1:]
    lst = list(prog)
    lst[i] = replace(prog[i], rest, new)
    return tuple(lst)


def locate(prog, x, P):
    """The path of the smallest subtree whose reads on x cover every touched position it can see; the root if no read touches P."""
    acc = reads(prog, x)
    allr = set().union(*acc.values()) if acc else set()
    want = P & allr
    if not want:
        return ()
    best = ()
    for path, node, _ in nodes(prog):
        sub = set()
        for q, ps in acc.items():
            if q[:len(path)] == path:
                sub |= ps
        if want <= sub and size(node) < size(_node(prog, best)):
            best = path
    return best


def _node(prog, path):
    for i in path:
        prog = prog[i]
    return prog


# ---- C: the repair stage ------------------------------------------------------------------------------------------------------------------

def is_pin(prog):
    """RT54 J1: a seed-value pin is an S3 statement (or an S5 over one): 'the byte at p is one of the fitted values'. Pins are counted,
    flagged on their candidate, and the report prints a row with them removed."""
    while prog[0] == "all":
        prog = prog[-1]
    return prog[0] == "in"


def _cand(prog, learner):
    c = Candidate(K.text(prog), K.Rule(prog), learner, kind=K.kind_of(prog), polarity="reject")
    c.pin = is_pin(prog)
    return c


def _sha(x):
    import hashlib
    return hashlib.sha256(x).hexdigest()


def is_term(node):
    return node[0] in ("len", "k", "pos", "u", "+", "-", "*", "//", "mod")


class ProbeStage(object):
    """F3b, probe-and-prune (COMPARE rev 0.8/0.10; ITEM3_DESIGN Part D). Flag Config.probe, default OFF. Run by the engine on the closed list
    before over_cap, repair and confirmation. For each rule, PROBES are changed items made from the seeds by the field's make_changed (fixed
    rng label corev2/item3/probe/v1) on which the rule fires: at most PROBE_N per rule, from at most PROBE_TRIES draws (free: no question).
    The probes are asked with role 'propose', phase 'probe', charged inside REPAIR_Q (the repair stage continues from this count). A rule
    is pruned when more than PROBE_TOL of its fired probes are accepted. Probes are cached, so the confirmation draw (unseen items only)
    is disjoint from them. Probes and pruned rules are printed per build."""
    LABEL = "corev2/item3/probe/v1"

    def __init__(self, rcfg, make_changed):
        self.rcfg, self.make_changed = rcfg, make_changed
        self.charged, self.records = 0, []

    def run(self, engine, seeds):
        import hashlib
        import random
        chk = engine.checker
        r = random.Random(int.from_bytes(hashlib.sha256(self.LABEL.encode()).digest(), "big"))
        keep = []
        for c in engine.closed:
            probes, tries = [], 0
            while len(probes) < self.rcfg.PROBE_N and tries < self.rcfg.PROBE_TRIES and seeds:
                tries += 1
                z = self.make_changed(r.choice(seeds), seeds, r)
                if z not in probes and c.rule.viol(z, c.learner.view(z)):
                    probes.append(z)
            new = [z for z in probes if not chk.seen(z)]
            if self.charged + len(new) > self.rcfg.REPAIR_Q:
                keep.append(c); self.records.append(dict(rule=c.text, probes=0, skipped="REPAIR_Q")); continue
            with chk.as_role("propose"):
                chk.phase = "probe"
                ans = chk.many(probes) if probes else []
            self.charged += len(new)
            fenced = sum(chk.first_role.get(z) == "fenced" for z in probes)  # CF: a fenced probe reads as refused, so it can only fail to prune
            acc = sum(bool(a) for a in ans)
            pruned = bool(probes) and acc > self.rcfg.PROBE_TOL * len(probes)
            self.records.append(dict(rule=c.text, probes=len(probes), charged=len(new), accepted=acc, pruned=pruned, fenced=fenced))
            if not pruned:
                keep.append(c)
        engine._record("probe", self.stats())
        return keep

    def stats(self):
        rs = self.records
        return dict(rules=len(rs), unprobed=sum(x["probes"] == 0 and "skipped" not in x for x in rs),
                    skipped_repair_q=sum("skipped" in x for x in rs), probes=sum(x["probes"] for x in rs), charged=self.charged,
                    fence_touched=sum(bool(x.get("fenced")) for x in rs),
                    pruned=sum(bool(x.get("pruned")) for x in rs), records=rs,
                    config=dict(PROBE_N=self.rcfg.PROBE_N, PROBE_TRIES=self.rcfg.PROBE_TRIES, PROBE_TOL=self.rcfg.PROBE_TOL))


class _Owner(object):
    """The learner a W2 repair is filed under when the kinds learner is off: it needs no view."""
    name = "repair"

    def view(self, item):
        return None


class RepairStage(object):
    """Run by the engine after the candidate list is closed and before confirmation, when Config.repair is on."""

    def __init__(self, rcfg, kcfg, N_max, shares):
        if N_max is None or "repair" not in shares:
            raise ValueError("the repair stage needs a stated N_max and its own share of it")
        if sum(shares.values()) > N_max:
            raise ValueError("stated shares %s sum to %d, past N_max %d" % (shares, sum(shares.values()), N_max))
        self.rcfg, self.kcfg, self.share = rcfg, kcfg, shares["repair"]
        self.texts, self.records, self.charged, self.cached, self.capped, self.stop = {}, [], 0, 0, False, False
        self.two_sided = False

    # -- counting
    def _visit(self, prog):
        if len(self.texts) >= self.share:
            self.capped = True
            raise _Stop()
        self.texts.setdefault(K.text(prog), None)

    # -- asking
    def _ask(self, checker, x, rec):
        if checker.seen(x):
            self.cached += 1; rec["cached"] += 1
            a = checker.many([x])[0]
            self._items.append((x, a))
            return a
        if rec["charged"] >= self.rcfg.SHRINK_MAX or self.charged >= self.rcfg.REPAIR_Q:
            raise _Stop()
        with checker.as_role("repair"):
            checker.phase = "repair"
            try:
                a = checker.many([x])[0]
            except RuntimeError:
                raise _Stop()
        self.charged += 1; rec["charged"] += 1
        if checker.first_role.get(x) == "fenced":         # RT54 K2: a fenced item reads as refused by design
            rec["fenced"] += 1; rec["fence_touched"] = True
        else:
            self._items.append((x, a))
        return a

    def shrink(self, checker, seeds, x, keep):
        """keep(item, answer) -> bool. Returns (shrunk item, touched positions, record)."""
        self._items = []                                   # this shrink's answered items: reused for this rule's repair only (CF b)
        s = min(seeds, key=lambda z: len(edits(z, x)))
        D = edits(s, x)
        rec = dict(edits=len(D), charged=0, cached=0, fenced=0, fence_touched=False,
                   parent="nearest_seed", counterexample=_sha(x))  # RT54 K3: the parent is always the nearest seed
        kept, capped = ddmin(len(D), lambda idx: keep(apply(s, [D[i] for i in idx]),
                                                       self._ask(checker, apply(s, [D[i] for i in idx]), rec)))
        E = [D[i] for i in kept]
        rec.update(kept=len(E), shrink_capped=capped)
        return apply(s, E), touched(s, E), rec

    def run(self, engine, seeds):
        chk, closed = engine.checker, engine.closed
        asked = [(x, a) for x, a in chk.cache.items() if chk.first_role.get(x) in ASKED_ROLES and isinstance(x, bytes)]
        progs = [c for c in closed if hasattr(c.rule, "prog")]
        new = []
        for c in progs:
            if self.stop or self.charged >= self.rcfg.REPAIR_Q:
                break
            w1 = [x for x, a in asked if a and c.rule.viol(x)]
            if w1:
                new.extend(self._repair_w1(c, seeds, w1, asked, chk))
        misses = [x for x, a in asked if not a and not any(c.rule.viol(x, c.learner.view(x)) for c in closed)]
        owner = progs[0].learner if progs else _Owner()       # a W2 repair is a kinds program, whichever learners are on
        self.w2_skipped, self.two_sided = 0, bool(engine.cfg.two_sided)
        if not engine.cfg.two_sided:                          # RT54 J1b: W2 repair only with the two-sided check (F4) on
            self.w2_skipped, misses = len(misses), []
        for x in misses:
            if self.stop or self.charged >= self.rcfg.REPAIR_Q:
                break
            new.extend(self._repair_w2(x, seeds, chk, owner, [z for z, a in asked if a]))
        engine._record("repair", self.stats())
        return new

    def _repair_w1(self, c, seeds, w1, asked, chk):
        prog = c.rule.prog
        xm, P, rec = self.shrink(chk, seeds, w1[0], lambda z, a: bool(a) and not K.holds(prog, z))
        path = locate(prog, xm, P)
        node = _node(prog, path)
        own = [(z, a) for z, a in self._items if chk.first_role.get(z) in ASKED_ROLES]
        accepted = [x for x, a in asked if a] + [z for z, a in own if a]
        refused_old = [x for x, a in asked + own if not a and not K.holds(prog, x)]
        rec.update(kind="W1", rule=c.text, located=K.text(node), located_size=size(node), repairs=0, vacuous=0, pins=0)
        out = []
        try:
            for alt in self._alternatives(prog, path, node, seeds, accepted):
                self._visit(alt)
                if K.unfit(alt) or not all(K.holds(alt, z) for z in seeds) or not all(K.holds(alt, z) for z in accepted):
                    continue
                if not any(not K.holds(alt, z) for z in refused_old):
                    rec["vacuous"] += 1                       # CF (a): never counted as a repair that survived
                    continue
                rec["repairs"] += 1; rec["pins"] += is_pin(alt)
                out.append(_cand(alt, c.learner))
        except _Stop:
            self.stop = True
        self.records.append(rec)
        return out

    def _alternatives(self, prog, path, node, seeds, accepted):
        ctx = dict((p, ip) for p, _, ip in nodes(prog))[path]
        if node[0] == "in":
            outer = [n for p, n, _ in nodes(prog) if n[0] == "all" and path[:len(p)] == p and p != path]
            walk_ctx = (outer[-1][1], outer[-1][1 + 1]) if outer else None
            yield replace(prog, path, K.fit_in(self.kcfg, node[1], list(seeds) + list(accepted), walk_ctx))
        memo = {}
        for sz in range(1, size(node) + 1 + 1):
            if is_term(node):
                for t in K.terms(self.kcfg, sz, ctx, memo):
                    if t != node:
                        yield replace(prog, path, t)
            elif not path:
                for s in K.statements(self.kcfg, sz, seeds, memo=memo):
                    if s != node:
                        yield s

    def _repair_w2(self, x, seeds, chk, learner, accepted):
        xm, P, rec = self.shrink(chk, seeds, x, lambda z, a: not a)
        accepted = list(accepted) + [z for z, a in self._items if a and chk.first_role.get(z) in ASKED_ROLES]
        rec.update(kind="W2", located=sorted(p for p in P if p != LEN), repairs=0, pins=0)
        out, memo = [], {}
        try:
            for sz in range(1, self.kcfg.SIZE_MAX + 1):
                for s in K.statements(self.kcfg, sz, seeds, memo=memo):
                    self._visit(s)                               # counted = visited (CF, rev 1 point 1)
                    if K.unfit(s):
                        continue
                    acc = reads(s, xm)
                    if not (set().union(*acc.values()) & P if acc else False):
                        continue
                    if all(K.holds(s, z) for z in seeds) and not K.holds(s, x) and all(K.holds(s, z) for z in accepted):  # CF 4
                        rec["repairs"] += 1; rec["pins"] += is_pin(s)
                        out.append(_cand(s, learner))
        except _Stop:
            self.stop = True
        self.records.append(rec)
        return out

    def stats(self):
        rs = self.records
        return dict(variant="W1+W2" if self.two_sided else "W1 only",       # CF 1: which F3 variant ran (J1b)
                    charged=self.charged, cached=self.cached, visited=len(self.texts), share=self.share, capped=self.capped,
                    W1=sum(r["kind"] == "W1" for r in rs), W2=sum(r["kind"] == "W2" for r in rs),
                    w2_skipped_two_sided_off=getattr(self, "w2_skipped", 0),
                    repairs=sum(r["repairs"] for r in rs), pins=sum(r["pins"] for r in rs), vacuous=sum(r.get("vacuous", 0) for r in rs),
                    counterexamples=len({r["counterexample"] for r in rs if r["repairs"]}),      # RT54 J2
                    fenced=sum(r["fenced"] for r in rs), fence_touched=sum(r["fence_touched"] for r in rs),
                    parent_nearest_seed=sum(r["parent"] == "nearest_seed" for r in rs), records=rs, config=self.rcfg.as_dict())

    def emitted_order(self):
        return list(self.texts)
