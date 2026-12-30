"""Core v2 item 1: invented rule kinds through a small generic language (ITEM1_PRIMITIVES.md rev 2, sha 874bdff9).

A program is a typed tree built only from the primitives of that list. Terms (integers):
    ("len",)              P1  len(x)
    ("k", i)              P2  a small integer 0 <= i <= KMAX, enumerated, never copied from a file
    ("pos",)                  the walk position (only inside a walk's step or a for-every statement)
    ("u", p, w, e)        P4  unsigned read at position p, width w in W, byte order e in {big, little}
    ("+"|"-"|"*", a, b)   P5  integer arithmetic
    ("//"|"mod", a, b)    P6  floor division and remainder (b > 0); rev 3: round-up is a composite the search builds
Statements (a rule is violated, i.e. fires, when its statement is false on an item):
    ("eq", a, b)          S1  a == b
    ("le", a, b)          S2  a <= b
    ("in", p, V)          S3  the byte at p is in V, V fitted from the seeds (at most VMAX values)
    ("walk", p0, step)    S4  from p0, p <- p + step(p) ends exactly at len(x)
    ("all", p0, step, s)  S5  the walk ends at len(x) and s holds at every position it visits
Every bound is a field config parameter (KindConfig); this module holds no numeric literal except 0, 1, 8 and 256 (a test scans it).
P7 (byte sum/xor) is not here: it is SUPPLIED, in the adapter's menu (rev 2, point 1).

Multiplicity (R2): every program the search evaluates is counted and its text is returned by emitted(), so it counts toward N_max. Over
EVAL_CAP, evaluation stops in ledger order (size, then the fixed enumeration order of this module) and the run is labelled "capped". The learner asks no questions (seeds only)."""
import hashlib
import random

from core.learners import Candidate, Learner

ORDERS = ("big", "little")
BINOPS = ("+", "-", "*", "//", "mod")
DEDUPE_LABEL = "corev2/item1/dedupe/v1"
ACCEPTED_ROLES = ("propose", "repair")  # option B: the roles whose accepted answers a survivor must also hold on


class KindConfig(object):
    """The bounds, all stated per field before a run and reported as SUPPLIED. Defaults live in the field's config, not here."""
    KEYS = ("KMAX", "W", "VMAX", "SIZE_MAX", "EVAL_CAP", "DEDUPE_N", "walks")

    def __init__(self, KMAX, W, VMAX, SIZE_MAX, EVAL_CAP, DEDUPE_N=256, walks=True):
        self.KMAX, self.W, self.VMAX, self.SIZE_MAX, self.EVAL_CAP = KMAX, tuple(W), VMAX, SIZE_MAX, EVAL_CAP
        self.DEDUPE_N, self.walks = DEDUPE_N, walks  # walks=False is the S4/S5 ablation (rev 2, point 4)

    @classmethod
    def load_global(cls, path=None, **ablate):
        """The ONE global set of bounds (core/kinds_bounds.json, frozen by sha with the primitive list), the same for every field. Only the
        declared ablation (walks=False) may be passed; any other change is a new sha and a new look."""
        if set(ablate) - {"walks"}:
            raise ValueError("only the walks ablation may override the global bounds")
        import json
        import os
        with open(path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "kinds_bounds.json")) as f:
            d = json.load(f)
        d.pop("rev", None); d.update(ablate)
        return cls(**d)

    def as_dict(self):
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in ((k, getattr(self, k)) for k in self.KEYS)}


# ---- evaluation ---------------------------------------------------------------------------------------------------------------------------

def term(t, x, pos=None):
    """The integer value of term t on item x, or None where it is undefined (a read past the end, // or mod by b <= 0, pos outside a walk)."""
    op = t[0]
    if op == "len":
        return len(x)
    if op == "k":
        return t[1]
    if op == "pos":
        return pos
    if op == "u":
        _, tp, w, e = t
        p = term(tp, x, pos)
        if p is None or p < 0 or p + w > len(x):
            return None
        return int.from_bytes(x[p:p + w], e)
    _, ta, tb = t
    a, b = term(ta, x, pos), term(tb, x, pos)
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


def walk(x, p0, step, pos=None):
    """The positions a walk visits, or None if it does not end exactly at len(x). A step that is undefined or not positive ends it (false).
    At most len(x) steps are possible (WMAX = len(x), rev 2)."""
    p = term(p0, x, pos)
    if p is None or p < 0 or p > len(x):
        return None
    seen = []
    while p < len(x):
        seen.append(p)
        st = term(step, x, p)
        if st is None or st <= 0:
            return None
        p += st
    return seen if p == len(x) else None


def holds(s, x, pos=None):
    op, first, second, *rest = s
    if op in ("eq", "le"):
        a, b = term(first, x, pos), term(second, x, pos)
        return a is not None and b is not None and (a == b if op == "eq" else a <= b)
    if op == "in":
        p = term(first, x, pos)
        return p is not None and 0 <= p < len(x) and x[p] in second
    ps = walk(x, first, second, pos)
    if ps is None:
        return False
    return op == "walk" or all(holds(rest[0], x, q) for q in ps)


def text(t):
    """The program's text: its identity for N_max, dedupe and the ledger."""
    op = t[0]
    if op in ("len", "pos"):
        return op
    if op == "k":
        return str(t[1])
    if op == "u":
        _, tp, w, e = t
        return "u(%s,%d,%s)" % (text(tp), w, e)
    if op == "in":
        _, tp, vals = t
        if vals is None:
            return "in(%s,V?)" % text(tp)
        return "in(%s,{%s})" % (text(tp), ",".join(str(v) for v in sorted(vals)))
    return "%s(%s)" % (op, ",".join(text(c) for c in t[1:]))


def kind_of(t):
    """The kind: the program with its integer holes and fitted sets left open."""
    op = t[0]
    if op == "k":
        return "k"
    if op in ("len", "pos"):
        return op
    if op == "u":
        _, tp, w, e = t
        return "u(%s,%d,%s)" % (kind_of(tp), w, e)
    if op == "in":
        return "in(%s,V)" % kind_of(t[1])
    return "%s(%s)" % (op, ",".join(kind_of(c) for c in t[1:]))


# ---- enumeration --------------------------------------------------------------------------------------------------------------------------

def terms(cfg, size, with_pos=False, _memo=None):
    """Every term of exactly `size` nodes, in a fixed order."""
    memo = {} if _memo is None else _memo
    key = (size, with_pos)
    if key in memo:
        return memo[key]
    out = []
    if size == 1:
        out = [("len",)] + [("k", i) for i in range(cfg.KMAX + 1)] + ([("pos",)] if with_pos else [])
    elif size > 1:
        for p in terms(cfg, size - 1, with_pos, memo):
            out.extend(("u", p, w, e) for w in cfg.W for e in ORDERS)
        for a in range(1, size - 1):
            for ta in terms(cfg, a, with_pos, memo):
                for tb in terms(cfg, size - 1 - a, with_pos, memo):
                    out.extend((op, ta, tb) for op in BINOPS)
    memo[key] = out
    return out


def pairs(cfg, size, with_pos, memo):
    for a in range(1, size - 1):
        for ta in terms(cfg, a, with_pos, memo):
            for tb in terms(cfg, size - 1 - a, with_pos, memo):
                yield ta, tb


def statements(cfg, size, seeds, with_pos=False, memo=None, inner=True):
    """Every statement of exactly `size` nodes. S3's V is fitted here from the seeds (V = None, 'unfit', if it would exceed VMAX or a read is
    undefined; such a program is still yielded, with its own text, so that it is counted toward N_max)."""
    memo = {} if memo is None else memo
    for ta, tb in pairs(cfg, size, with_pos, memo):
        yield ("eq", ta, tb)
        yield ("le", ta, tb)
    for p in terms(cfg, size - 1, with_pos, memo):
        yield ("in", p, None) if with_pos else fit_in(cfg, p, seeds)  # inside a walk, V is fitted over the visited positions
    if cfg.walks and not with_pos:
        for a in range(1, size - 1):
            for p0 in terms(cfg, a, False, memo):
                for st in terms(cfg, size - 1 - a, True, memo):
                    yield ("walk", p0, st)
        if inner:
            for a in range(1, size - 1):
                for b in range(1, size - 1 - a):
                    c = size - 1 - a - b
                    for p0 in terms(cfg, a, False, memo):
                        for st in terms(cfg, b, True, memo):
                            for s in statements(cfg, c, seeds, True, memo, inner=False):
                                if s[0] == "in":
                                    s = fit_in(cfg, s[1], seeds, (p0, st))
                                yield ("all", p0, st, s)


def fit_in(cfg, p, seeds, in_walk=None):
    """S3's fitted set: the byte values at p on the seeds (at every visited position when inside a walk). V = None (unfit: counted, texted, never kept) if a
    read is undefined, a walk does not end at len(x), or more than VMAX values are seen."""
    vals = set()
    for x in seeds:
        where = [None] if in_walk is None else walk(x, in_walk[0], in_walk[1])
        if where is None:
            return ("in", p, None)
        for q in where:
            v = term(p, x, q)
            if v is None or v < 0 or v >= len(x):
                return ("in", p, None)
            vals.add(x[v])
            if len(vals) > cfg.VMAX:
                return ("in", p, None)
    return ("in", p, frozenset(vals))


def count_formula(cfg):
    """The counts the enumerator must produce per size (rev 2, point 5), computed without enumerating; T counts terms, Tp terms with pos."""
    L = cfg.KMAX + 1 + 1
    R, B = len(ORDERS) * len(cfg.W), len(BINOPS)
    T, Tp = {1: L}, {1: L + 1}
    for s in range(1, cfg.SIZE_MAX + 1):
        if s > 1:
            T[s] = R * T[s - 1] + B * sum(T[a] * T[s - 1 - a] for a in range(1, s - 1))
            Tp[s] = R * Tp[s - 1] + B * sum(Tp[a] * Tp[s - 1 - a] for a in range(1, s - 1))

    def flat(s, tt):
        if s <= 1:
            return 0
        return len(("eq", "le")) * sum(tt[a] * tt[s - 1 - a] for a in range(1, s - 1)) + tt[s - 1]

    out = {}
    for s in range(1, cfg.SIZE_MAX + 1):
        n = flat(s, T)
        if cfg.walks:
            n += sum(T[a] * Tp[s - 1 - a] for a in range(1, s - 1))
            n += sum(T[a] * Tp[b] * flat(s - 1 - a - b, Tp) for a in range(1, s - 1) for b in range(1, s - 1 - a))
        out[s] = n
    return out


def dry_run(cfg, seeds):
    """Counts-only dry run (rev 3): enumerates every program in ledger order without evaluating it on any item beyond S3's fit, and prints
    the exact count beside the formula's per size. A mismatch stops it (raises). Returns {size: (exact, formula)} and the capped total."""
    want, memo, out, total = count_formula(cfg), {}, {}, 0
    for size in range(1, cfg.SIZE_MAX + 1):
        n = sum(1 for _ in statements(cfg, size, seeds, memo=memo))
        out[size] = (n, want[size])
        if n != want[size]:
            raise AssertionError("dry run: size %d enumerates %d programs, formula says %d" % (size, n, want[size]))
        total += n
    return out, min(total, cfg.EVAL_CAP), total > cfg.EVAL_CAP


# ---- the learner --------------------------------------------------------------------------------------------------------------------------

def dedupe_strings(cfg, seeds):
    """DEDUPE_N fixed random byte strings (rng label corev2/item1/dedupe/v1), with lengths drawn from the seeds' lengths."""
    r = random.Random(int.from_bytes(hashlib.sha256(DEDUPE_LABEL.encode()).digest(), "big"))
    lens = sorted({len(x) for x in seeds}) or [0]
    return [bytes(r.randrange(256) for _ in range(r.choice(lens))) for _ in range(cfg.DEDUPE_N)]


def changed_items(cfg, seeds, make_changed):
    """DEDUPE_N items changed from the seeds by the field's make_changed(x, seeds, rng), fixed rng label; [] without a change maker."""
    if make_changed is None or not seeds:
        return []
    r = random.Random(int.from_bytes(hashlib.sha256((DEDUPE_LABEL + "/changed").encode()).digest(), "big"))
    return [make_changed(r.choice(seeds), seeds, r) for _ in range(cfg.DEDUPE_N)]


def unfit(s):
    """An S3 (or an S5 over S3) whose V could not be fitted: counted and texted, never evaluated as a rule."""
    while s[0] == "all":
        s = s[-1]
    return s[0] == "in" and s[-1] is None


class Rule(object):
    def __init__(self, prog):
        self.prog, self.text = prog, text(prog)

    def viol(self, item, view=None):
        return not holds(self.prog, item)


class KindLearner(Learner):
    """Enumerates programs by size and keeps those whose statement holds on every seed. Asks no questions."""
    name = "kinds"
    kind = "rules"

    def __init__(self, checker, seeds, rng, say, cfg, make_changed=None, share=None, library=None):
        self.checker, self.seeds, self.say, self.cfg, self.make_changed = checker, list(seeds), say, cfg, make_changed
        self.library = library  # item 5 (core/library.py): kinds from a frozen field-A library, evaluated first; None or empty = off
        self.cap = cfg.EVAL_CAP if share is None else min(cfg.EVAL_CAP, share)  # this learner's stated share of N_max
        self.stats = {}

    def reset(self):
        self.evaluated, self.texts, self.survivors, self.capped = 0, {}, [], False
        self.by_size = {}

    def _library_pass(self):
        """Item 5: every instance of every library kind, in library order, before the ordinary enumeration. Counted like any program."""
        from core import library as LIB
        st = dict(planned=LIB.planned(self.library, self.cfg), evaluated=0, extension_evaluated=0, kinds_not_reached=0, admissible=0,
                  extension_admissible=0)
        self.from_extension = set()
        st["share"] = self.cap
        st["capped_before_start"] = st["planned"] > self.cap   # CF: planned alone exceeds the share; the cap applies in ledger order
        self.say("kinds library: planned %d instances against a share of %d%s" % (st["planned"], self.cap,
                 " (capped before start)" if st["capped_before_start"] else ""))
        for e in self.library["kinds"]:
            reached = True
            for s in LIB.instances(e["tree"], self.cfg, self.seeds):
                if self.evaluated >= self.cap:
                    self.capped, reached = True, False
                    break
                t = text(s)
                if t in self.texts:
                    continue
                self.evaluated += 1; st["evaluated"] += 1; st["extension_evaluated"] += bool(e["extension"])
                self.texts.setdefault(t, None)
                if not unfit(s) and all(holds(s, x) for x in self.seeds):
                    self.survivors.append(s); self.from_library.add(t); st["admissible"] += 1
                    if e["extension"]:                          # RT: reach beyond SIZE_MAX, reported apart from reordering
                        self.from_extension.add(t); st["extension_admissible"] += 1
            st["kinds_not_reached"] += not reached
        self.library_stats = st

    def guess(self):
        memo = {}
        self.from_library, self.library_stats = set(), None
        if self.library and self.library.get("kinds"):
            self._library_pass()
        for size in range(1, self.cfg.SIZE_MAX + 1):
            n = 0
            for s in statements(self.cfg, size, self.seeds, memo=memo):
                if self.evaluated >= self.cap:
                    self.capped = True
                    break
                if self.library_stats is not None and text(s) in self.texts:
                    continue  # RT56 L2: a text the library pass evaluated counts once
                self.evaluated += 1; n += 1
                self.texts.setdefault(text(s), None)  # every evaluated program, fitted or not, counts toward N_max (CF finding 1)
                if unfit(s):
                    continue
                if all(holds(s, x) for x in self.seeds):
                    self.survivors.append(s)
            self.by_size[size] = n
            if self.capped:
                break
        self._accepted_filter()
        self._dedupe()

    def _accepted_filter(self):
        """PI option B (30 Dec, after a dev smoke on invented seeds 200/201): a survivor of the seeds must also hold on EVERY item the shared
        checker has already ACCEPTED in this build's propose and repair questions, at the moment this pass runs (so it depends on the learners
        listed before 'kinds' and on their questions). Read from the core ledger's cache in ledger order; no question is asked, and nothing
        from confirmation, fencing or test is used. It changes survivors, never the count: every evaluated program stays counted toward N_max.
        With no accepted item yet (kinds alone, or no checker) the filter is empty and stats say so."""
        chk = self.checker
        acc = [] if chk is None else [x for x, a in chk.cache.items() if a is True and chk.first_role.get(x) in ACCEPTED_ROLES and isinstance(x, bytes)]
        before = len(self.survivors)
        if acc:
            self.survivors = [s for s in self.survivors if all(holds(s, x) for x in acc)]
        self.accepted_stats = dict(accepted_items=len(acc), accepted_sha=hashlib.sha256(b"".join(hashlib.sha256(x).digest() for x in acc)).hexdigest(),
                                   survivors_before_accepted=before, dropped_by_accepted=before - len(self.survivors))

    def _dedupe(self):
        """Two survivors are one kind when they agree on the probe: the seeds, DEDUPE_N items changed from the seeds by the field's own
        make_changed (no question asked, rng label corev2/item1/dedupe/v1; CF finding 2) and DEDUPE_N random strings. A survivor true on the
        whole probe never fires there (e.g. an empty walk from len): it is dropped as vacuous (CF finding 3). All of them stay counted."""
        probe = self.seeds + changed_items(self.cfg, self.seeds, self.make_changed) + dedupe_strings(self.cfg, self.seeds)
        keep, vacuous = {}, 0
        for s in self.survivors:
            sig = tuple(holds(s, x) for x in probe)
            if all(sig):
                vacuous += 1
                continue
            if sig not in keep or len(text(s)) < len(text(keep[sig])):
                keep[sig] = s
        self.kept = sorted(keep.values(), key=lambda s: (len(text(s)), text(s)))
        self.stats = dict(evaluated=self.evaluated, emitted=len(self.texts), by_size=dict(self.by_size),
                          survivors_seeds=getattr(self, "accepted_stats", {}).get("survivors_before_accepted", len(self.survivors)),
                          survivors_after_accepted=len(self.survivors), vacuous=vacuous, kinds_after_dedupe=len(self.kept),  # survivors per million evaluated: computed by the report
                          capped=self.capped, config=self.cfg.as_dict())
        self.stats.update(getattr(self, "accepted_stats", {}))
        if self.library_stats is not None:
            off_capped = sum(count_formula(self.cfg).values()) > self.cap   # would the library-off run have been capped?
            out = dict(self.library_stats, sha=_lib_sha(self.library), kinds=len(self.library["kinds"]), off_capped=off_capped)
            if not off_capped and not self.library_stats["extension_evaluated"]:
                out["outcome"] = "could not differ from library-off (order only)"   # COMPARE rev 0.20 section 4 string
            self.stats["library"] = out
        self.say("kinds: %s" % self.stats)

    def candidates(self):
        out = [Candidate(text(s), Rule(s), self, kind=kind_of(s), polarity="reject") for s in self.kept]
        if self.library_stats is not None:
            for c in out:
                c.from_library, c.from_extension = c.text in self.from_library, c.text in self.from_extension
        return out

    def emitted(self):
        return set(self.texts)

    def emitted_order(self):
        """The emission ledger in ledger order (size, then enumeration order), for the engine's over_cap='cap' rule."""
        return list(self.texts)


def check_shares(N_max, shares):
    """The field RULE states each learner's share of N_max (learner name -> number of rule texts). Refuse when the shares sum past N_max,
    or when N_max is not stated."""
    if N_max is None or "kinds" not in shares:
        raise ValueError("the kinds learner needs a stated N_max and its own share of it")
    if sum(shares.values()) > N_max:
        raise ValueError("stated shares %s sum to %d, past N_max %d" % (shares, sum(shares.values()), N_max))


def _lib_sha(lib):
    from core import library as LIB
    return LIB.sha(lib)


def factory(cfg, make_changed=None, N_max=None, shares=None, library=None):
    """A LearnerSpec factory for UnifiedEngine: LearnerSpec('kinds', factory(cfg, adapter.make_changed, N_max, shares)), turned on by
    Config.flags['kinds'] (default off). make_changed is the field adapter's own change maker, used only to build the dedupe probe.
    N_max and shares come from the field RULE; the plug-in refuses to run if the shares sum past N_max, and evaluates at most
    min(EVAL_CAP, its share) programs (over that: capped, in ledger order)."""
    check_shares(N_max, shares or {})
    share = shares["kinds"]
    return lambda checker, seeds, rng, say: KindLearner(checker, seeds, rng, say, cfg, make_changed, share, library)
