"""The budgeted, counted, cached, ledgered way to ask a field's checker (UNI-1). Target-free: an item is any hashable value.

Every call to the field's checker goes through here (rev 1.4 U4): distinct questions are counted and charged to the budget, repeats are free,
there is no local answer, no cache across runs and no pre-filtering. Each distinct question is ledgered with its ROLE (rev 1.5):
  propose   a learner's questions while it proposes rules
  repair    questions asked while repairing, shrinking or contradiction-checking
  confirm   the confirmation stage: fresh questions no learner saw (charged to the budget)
  fenced    an item the fence refuses (known by its key only): charged, answered refused, never run. The fence holds the adapter's keys, 16 hex digits
            of a sha256 (64 bits), so no judged item is held, only a truncated digest. LATENCY: a fenced item is answered at once, with no sleep and no
            parse, so its answer time differs from a parsed refusal's (I1 matched it to the cost of parsing an all-zero input of the same length). A field
            test with a non-empty fence must either add that latency rule or declare in its prereg that no arm reads timing. The FORMAT-2 replay has an empty fence.
The adapter supplies `raw`: an object with answer(list_of_items) -> list of `answer_type` (default bool) and close()."""
import hashlib

ROLES = ("propose", "repair", "confirm", "fenced")


def default_key(x):
    """A short digest of an item's repr. The adapter may give a cheaper key for its own item type."""
    return hashlib.sha256(repr(x).encode()).hexdigest()[:16]


class QuestionLedger(object):
    """Every distinct question and its answer, one row each, with role and phase. In memory always (digest, counts); in the hash-chained
    Store too when one is given (one verification record per batch sent to the checker)."""
    def __init__(self, store=None, keep_items=False, full_labels=False):
        """full_labels (core v2, item 4; default off = v1): keep each answer as the checker gave it (a string label in a multi-label field),
        not bool(answer). The digest then hashes repr(answer) and the store records the list of answers. Off: rows, digest and store are v1's."""
        self.rows, self.store, self.keep_items, self._h, self.notes = [], store, keep_items, hashlib.sha256(), []
        self.full_labels = full_labels

    def add_batch(self, role, phase, keys, answers, items=None):
        if self.full_labels:
            for i, (k, a) in enumerate(zip(keys, answers)):
                self.rows.append((len(self.rows), role, phase, k, a) + ((items[i],) if self.keep_items and items else ()))
                self._h.update(("%d|%s|%s|%s|%r\n" % (len(self.rows) - 1, role, phase, k, a)).encode())
            if self.store is not None and keys:
                self.store.append("verification", "acquired", {"stage": "questions", "role": role, "phase": phase, "n": len(keys), "keys": list(keys), "labels": list(answers)})
            return
        for i, (k, a) in enumerate(zip(keys, answers)):
            self.rows.append((len(self.rows), role, phase, k, bool(a)) + ((items[i],) if self.keep_items and items else ()))
            self._h.update(("%d|%s|%s|%s|%d\n" % (len(self.rows) - 1, role, phase, k, bool(a))).encode())
        if self.store is not None and keys:
            self.store.append("verification", "acquired", {"stage": "questions", "role": role, "phase": phase, "n": len(keys), "keys": list(keys), "answers": "".join("1" if a else "0" for a in answers)})

    def labels(self):
        """Per label, how many distinct questions got it (full_labels only; in v1 mode the labels are True/False)."""
        out = {}
        for r in self.rows:
            out[r[4]] = out.get(r[4], 0) + 1
        return out

    def note(self, what):
        self.notes.append((len(self.rows), what))
        if self.store is not None:
            self.store.append("verification", "acquired", {"stage": "question_note", "at": len(self.rows), "note": what})

    def __len__(self):
        return len(self.rows)

    def digest(self):
        return self._h.hexdigest()

    def by_role(self):
        out = {}
        for _, role, _, _, a, *_ in self.rows:
            c = out.setdefault(role, [0, 0]); c[0] += 1; c[1] += bool(a)
        return {k: dict(questions=v[0], accepted=v[1]) for k, v in out.items()}

    def by_phase(self):
        out = {}
        for _, _, ph, _, a, *_ in self.rows:
            c = out.setdefault(ph, [0, 0]); c[0] += 1; c[1] += bool(a)
        return {k: dict(questions=v[0], accepted=v[1]) for k, v in out.items()}


class Checker(object):
    BATCH = 64  # items per call to the field's checker

    def __init__(self, raw, budget=None, key=None, ledger=None, answer_type=bool, fence=None):
        self.raw, self.budget, self.used, self.cache = raw, budget, 0, {}
        self.key = key or default_key
        self.ledger = ledger if ledger is not None else QuestionLedger()
        self.answer_type, self.fence = answer_type, frozenset(fence or ())
        self.phase, self.role, self.fenced = "?", "propose", 0
        self.first_role = {}

    def as_role(self, role):
        """with checker.as_role('confirm'): ... sets the role of the questions asked inside."""
        if role not in ROLES:
            raise ValueError("unknown role %r" % (role,))
        return _Role(self, role)

    def many(self, xs):
        todo = [x for x in dict.fromkeys(xs) if x not in self.cache]
        if self.budget is not None and self.used + len(todo) > self.budget:
            self.ledger.note("budget: %d asked, %d left" % (len(todo), self.budget - self.used))
            raise RuntimeError("budget")
        keys = {x: self.key(x) for x in todo}
        fenced = [x for x in todo if keys[x] in self.fence]
        for x in fenced:  # never run: charged, refused
            self.cache[x] = False; self.fenced += 1; self.first_role[x] = "fenced"
        if fenced:
            self.ledger.add_batch("fenced", self.phase, [keys[x] for x in fenced], [False] * len(fenced))
        todo = [x for x in todo if keys[x] not in self.fence]
        for i in range(0, len(todo), self.BATCH):
            part = todo[i:i + self.BATCH]; got = list(self.raw.answer(part))
            if len(got) != len(part) or any(not isinstance(a, self.answer_type) for a in got):
                raise TypeError("the checker must return one %s per item" % self.answer_type.__name__)
            for x, a in zip(part, got):
                self.cache[x] = a; self.first_role[x] = self.role
            self.ledger.add_batch(self.role, self.phase, [keys[x] for x in part], got)
        self.used += len(todo) + len(fenced)
        return [self.cache[x] for x in xs]

    def __call__(self, x):
        return self.many([x])[0]

    choice = "random"  # core v2 item 2; the engine sets it from Config.choice
    choose_calls = choose_evals = 0  # compute spent choosing (rule evaluations), reported beside the questions

    def choose(self, pool, k, rules, view=lambda x: None):
        """Core v2 item 2, for a learner's PROPOSE or REPAIR questions (never the confirmation set, R3): which k items of `pool` to ask next.
        'random' (v1): the first k of the pool exactly as given (no dedup, no cache filter). 'split': the k items that split `rules` (objects with .viol(item, view)) most
        evenly; an item's score is min(fire, not fire), an item whose firing pattern was already taken counts half, ties keep the pool order.
        Nothing is asked here and nothing is charged; the learner then asks the chosen items through many(), in its own role."""
        if self.role == "confirm":
            raise ValueError("the confirmation set is not chosen adaptively (R3)")
        if self.choice != "split" or not rules:
            return list(pool)[:k]  # exactly the learner's own order, untouched (v1)
        pool = [x for x in dict.fromkeys(pool) if x not in self.cache]
        pats = [tuple(bool(r.viol(x, view(x))) for r in rules) for x in pool]
        self.choose_calls += 1; self.choose_evals += len(pool) * len(rules)  # R3: the choice's compute is counted and printed
        n, taken, out = len(rules), {}, []
        score = lambda i: min(sum(pats[i]), n - sum(pats[i])) / (2.0 ** taken.get(pats[i], 0))
        while len(out) < min(k, len(pool)):
            best = max((i for i in range(len(pool)) if i not in out), key=lambda i: (score(i), -i))
            out.append(best); taken[pats[best]] = taken.get(pats[best], 0) + 1
        return [pool[i] for i in sorted(out)]

    def left(self):
        return 1 << 60 if self.budget is None else self.budget - self.used

    def seen(self, x):
        """Was this item asked already, in any role (so it is not fresh)?"""
        return x in self.cache

    def close(self):
        self.raw.close()


class _Role(object):
    def __init__(self, c, role):
        self.c, self.role = c, role

    def __enter__(self):
        self.old = self.c.role; self.c.role = self.role

    def __exit__(self, *a):
        self.c.role = self.old


class SilentChecker(object):
    """Stands in for the checker when nothing may be asked: the examples are accepted, every change is refused. Nothing is counted."""
    used = 0

    def __init__(self, examples):
        self.ok = set(examples); self.ledger = QuestionLedger(); self.phase, self.role = "?", "propose"

    def many(self, xs):
        return [x in self.ok for x in xs]

    def left(self):
        return 1 << 60

    def seen(self, x):
        return x in self.ok

    def close(self):
        pass
