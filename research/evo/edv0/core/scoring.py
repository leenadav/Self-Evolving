"""Scoring and the two ways to combine learners (UNI-1). Target-free.
Every score is printed three ways: by the rules alone, by the fallback alone, and combined, with the share each decided, and (rev 1.4 U6) an
ADAPTER-ABLATED score beside the full one. Labels are sets, so yes/no, one-of-many and many-of-many items are all handled; yes/no is {True, False}."""
from dataclasses import dataclass, field

RULES_FIRST, AVERAGING = "rules_first", "averaging"


@dataclass
class Verdict:
    scores: dict                      # label -> score in [0, 1]
    decided: bool = True              # did a rule decide the item (fired)? False: only a default was left
    why: tuple = field(default=())    # rule texts that decided

    @staticmethod
    def yes_no(p, decided=True, why=()):
        return Verdict({True: float(p), False: 1.0 - float(p)}, decided, tuple(why))

    def p_yes(self):
        return self.scores.get(True, 0.0)

    def labels(self, thr=.5):
        top = max(self.scores, key=self.scores.get)
        s = {l for l, v in self.scores.items() if v >= thr}
        return s or {top}


def combine(mode, rules_v, fallback_vs=(), weights=None):
    """rules_first: the rules' verdict where they decided, else the first fallback's. averaging: mean of every learner's scores.
    With no fallback both return the rules' verdict. Returns (Verdict, who) with who in {'rules', 'fallback'}."""
    fallback_vs = list(fallback_vs)
    if not fallback_vs:
        return rules_v, "rules"
    if mode == RULES_FIRST:
        return (rules_v, "rules") if rules_v.decided else (fallback_vs[0], "fallback")
    if mode == AVERAGING:
        vs = [rules_v] + fallback_vs; w = weights or [1.0] * len(vs); labs = {l for v in vs for l in v.scores}
        sc = {l: sum(wi * v.scores.get(l, 0.0) for wi, v in zip(w, vs)) / sum(w) for l in labs}
        return Verdict(sc, True, rules_v.why), "rules" if rules_v.decided else "fallback"
    raise ValueError("unknown combine mode %r" % (mode,))


def balanced(y, p):
    """(balanced accuracy, recall of yes, recall of no) for yes/no. The same numbers as the format judge's bal()."""
    P = sum(y); N = len(y) - P
    tp = sum(a and b for a, b in zip(y, p)); tn = sum((not a) and (not b) for a, b in zip(y, p))
    return (tp / max(P, 1) + tn / max(N, 1)) / 2, tp / max(P, 1), tn / max(N, 1)


def labelset_metrics(truth, pred):
    tp = sum(len(t & p) for t, p in zip(truth, pred)); fp = sum(len(p - t) for t, p in zip(truth, pred)); fn = sum(len(t - p) for t, p in zip(truth, pred))
    pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1)
    return dict(precision=pr, recall=rc, f1=2 * pr * rc / max(pr + rc, 1e-12), exact=sum(t == p for t, p in zip(truth, pred)) / max(len(truth), 1))


def metrics(truth, verdicts, multi, thr=.5):
    if not multi:
        b, tp, tn = balanced(truth, [v.p_yes() >= thr for v in verdicts]); return dict(balanced=b, recall_yes=tp, recall_no=tn)
    return labelset_metrics(truth, [v.labels(thr) for v in verdicts])


def evaluate(truth, rules_vs, fallback_vs=None, mode=RULES_FIRST, multi=False, thr=.5, weights=None):
    """rules_vs: Verdicts of the rule learners. fallback_vs: Verdicts of one ordinary learner, or None. Returns the three-way report with shares."""
    fb = fallback_vs; comb, who = [], []
    for i, r in enumerate(rules_vs):
        v, w = combine(mode, r, [fb[i]] if fb else (), weights); comb.append(v); who.append(w)
    n = max(len(rules_vs), 1)
    out = dict(rules=metrics(truth, rules_vs, multi, thr), fallback=metrics(truth, fb, multi, thr) if fb else None, combined=metrics(truth, comb, multi, thr),
               share=dict(rules_decided=sum(r.decided for r in rules_vs) / n, combined_by_rules=sum(w == "rules" for w in who) / n, combined_by_fallback=sum(w == "fallback" for w in who) / n, mode=mode))
    out["combined_verdicts"] = comb
    return out


def ablation_report(full, ablated, key="combined"):
    """U6: the result with the adapter's rule kinds and field-aimed copy makers (full) beside the result with them removed (ablated).
    A claim that the engine learned a field rests on the ablated number. Returns a dict that a RESULT prints as two columns."""
    return dict(full=full[key], ablated=ablated[key], note="a claim of learning rests on 'ablated'; 'full' includes what the adapter supplies")
