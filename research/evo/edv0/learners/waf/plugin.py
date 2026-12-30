"""The WAF loop's learner (WAF-8, run unchanged in WAF-10 and WAF-12) as a plug-in of the unified engine, behind the flag "waf_loop".

It is NOT rewritten. The three functions below, top(), fit() and job(), are byte-for-byte the text of newhost/waf10/run.py
(12b82309), the run the WAF replay names; tools/waf_bytediff.py prints their diff against waf8/run.py (c0cdc9df) and waf12/run.py
(e2d891e1) and checks that this file still holds the waf10 text. They read module globals, as in the old script; bind() sets them.
The ONE change of behaviour is where an answer comes from: the old confirm() looked the value up in HIT, a table the old script filled by
running the checker once over every stream value before the jobs; here confirm() asks the unified core's budgeted, ledgered Checker
(role "propose"), so every question is counted and charged. Same checker, same values; see the WAF part-2 addendum.

The learner is an ORDINARY learner (design rev 1.5: the WAF loop's logistic learner is a fallback): it decides every item, it is never
admitted by the engine's check, and candidates() is empty. kind = "fallback". Its own result (model, predictions, counts) is kept."""
# The imports the three functions use, as in the old script.
import hashlib, random, numpy as np
from sklearn.linear_model import SGDClassifier

from core.learners import Learner
from core.scoring import Verdict

sha = lambda s: hashlib.sha256(s.encode("utf-8", "replace")).hexdigest()
G = ("X", "NL", "LEG", "L", "VR", "REQ", "F0", "raw", "split", "OUT", "STEP", "ROUNDS", "FPR", "EPS")   # the old script's globals the functions read


X = NL = LEG = L = VR = REQ = F0 = raw = split = OUT = STEP = ROUNDS = FPR = EPS = None   # set by bind() before a job runs


def bind(**state):
    """Set the module globals the verbatim functions read (as the old script's top level did). Unknown names are refused."""
    bad = set(state) - set(G)
    if bad:
        raise KeyError("not a global of the old script: %s" % sorted(bad))
    globals().update(state)


# ---- verbatim from newhost/waf10/run.py (12b82309): do not edit; tools/waf_bytediff.py checks it ----
def top(s, ix):
    k = [int(np.argmax(s[VR[i]])) for i in ix]; r = np.array([VR[i][j] for i, j in zip(ix, k)], int); return s[r], r, np.array(k)


def fit(old, atk, leg):
    """WAF-5's fit. The line is EPS above the quantile, so a common value exactly on it does not hang on rounding."""
    a, b = np.array(atk, int), np.array(leg, int); wo = NL / len(old) / 2; W = np.r_[np.full(len(old), wo), np.full(len(a), min(5 * wo, NL / 2 / max(len(a), 1))), np.ones(NL), np.full(len(b), 5.)]
    m = SGDClassifier(loss="log_loss", alpha=1e-6, max_iter=8, tol=None, random_state=0).fit(X[np.r_[old, a, LEG, b]], np.r_[np.ones(len(old) + len(a)), np.zeros(NL + len(b))], sample_weight=W / W.mean())
    s = m.decision_function(X); return m, s, float(np.quantile(top(s, L[1])[0], 1 - FPR)) + EPS


def job(j):
    """way: before; judge = the collection's labels; ordinary, silent = the checker, 200 values the learner doubts most; random = silent, but 200 random requests' top values; all = silent, every value of the stream checked."""
    kind, seed, way, src, d = j; old, stream, new, oldt, far = split(kind, seed); P = L[2] + stream; r = random.Random(f"waf10r:{kind}:{seed}"); perm = {i: r.random() for i in P}; truth, ans, done = {}, {}, set()
    m, s, line = fit(old, [], [])
    for k in range(ROUNDS if way not in ("before", "all") else 0):
        h, x, at = top(s, P); v = np.abs(h - line); n = 0
        for q in sorted(range(len(P)), key=lambda q: (0 if way == "random" else v[q], perm[P[q]])):
            if n >= STEP: break
            if x[q] in done: continue
            y = int(x[q]); done.add(y); n += 1; truth[y] = bool(REQ[P[q]]["att"] >= 0 and REQ[P[q]]["at"] == at[q]); c = truth[y] if way == "judge" else confirm(j, y, truth[y])
            if c or way in ("judge", "ordinary"): ans[y] = c
        m, s, line = fit(old, [y for y in ans if ans[y]], [y for y in ans if not ans[y]])
    if way == "all":
        for i in P:
            for n, y in enumerate(VR[i]):
                y = int(y); done.add(y); truth[y] = truth.get(y, False) or bool(REQ[i]["att"] >= 0 and REQ[i]["at"] == n)
                if confirm(j, y, truth[y]): ans[y] = True
        m, s, line = fit(old, list(ans), [])
    np.r_[line, m.intercept_, m.coef_[0]].astype("<f8").tofile(f"{OUT}/{'_'.join(map(str, j))}.model")
    return j, dict(asked=len(done), attacks_asked=sum(truth.values()), confirmed=sum(ans[y] and truth[y] for y in ans), false_confirmed=sum(ans[y] and not truth[y] for y in ans), called_ordinary=sum(truth[y] and not ans[y] for y in ans), pred={REQ[i]["id"]: bool(len(VR[i]) and s[VR[i]].max() > line) for i in new + oldt + F0})

# ---- end of verbatim text ----


_ASK = None   # the checker the current job asks; set by WafLoopLearner.guess()


def confirm(j, y, attack):
    """The checker's word: True = it saw the value attack a target. False = it did not, which it cannot tell from ordinary (UNCONFIRMED,
    never "ordinary": the core ledger records the raw False; what it means is decided here and in job(), as in WAF-8).
    Replaces the old `return HIT[raw[y]]`: the value is asked through the core Checker (counted, ledgered, charged). Every ask of the loop
    happens in an ask-and-refit round (or the "all" arm's sweep), so it carries the role "repair" (Engineer, 29 Dec)."""
    with _ASK.as_role("repair"):
        return _ASK(raw[y])


class WafLoopLearner(Learner):
    """One job of the old script (kind, seed, way, checker label, 0) as a learner run. `checker` is the core Checker; `state` the globals."""
    name = "waf_loop"
    kind = "fallback"

    def __init__(self, checker, j, state, say=lambda *a: None):
        self.checker, self.j, self.state, self.say = checker, tuple(j), dict(state), say
        self.result = None

    def reset(self):
        self.result = None

    def guess(self):
        global _ASK
        bind(**self.state)
        _ASK = self.checker
        try:
            self.checker.phase = "waf_loop:%s" % self.j[2]
            with self.checker.as_role("propose"):   # the first fit asks nothing; every ask is a refit round's, role "repair" (confirm())
                self.result = job(self.j)[1]
        finally:
            _ASK = None

    def candidates(self):
        return []

    def blocks(self, request_id):
        """True = the learned line blocks this request (as the old 'pred'); None if the job did not score the request."""
        return self.result["pred"].get(request_id)

    def verdict(self, request_id):
        """A scoring.Verdict: yes (1.0) = attack, blocked; no (0.0) = let through. decided=True: an ordinary learner decides every item it scores."""
        b = self.blocks(request_id)
        return None if b is None else Verdict.yes_no(1.0 if b else 0.0, decided=True)


def factory(j, state):
    """A LearnerSpec factory for the unified engine: factory(checker, seeds, rng, say) -> WafLoopLearner for job j."""
    return lambda checker, seeds, rng, say: WafLoopLearner(checker, j, state, say)
