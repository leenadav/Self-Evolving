"""The engine looks for its own mistakes: it marks files it doubts, asks the judge about those only, corrects its rules, and looks again.

Doubt comes from the engine alone: its voters (nearly) split, or two formats claimed. No label is read except through `ask`.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "code3")]
import repair  # noqa: E402
import strings  # noqa: E402


def doubt(rules, x):
    """Small = doubtful: distance of the closest vote from a tie, less a half when more than one format got a vote. rules: {format: voters}."""
    n = [(sum(strings.holds(r, x) for r in v), len(v)) for v in rules.values()]
    return min(abs(k - m / 2) for k, m in n) - (.5 if sum(k > 0 for k, _ in n) > 1 else 0)


def most_doubted(rules, X, ids, left, k):
    """The k files of `left` the rules doubt most; ties by a hash of the file's id."""
    return sorted(left, key=lambda i: (doubt(rules, X[i]), hashlib.sha256(("t" + ids[i]).encode()).hexdigest()))[:k]


def correct(old, label, base, asked):
    """base, asked: lists of (bytes, owner, format). Always starts from the old rules, with everything asked so far."""
    D = base + asked
    pos = sum(1 << i for i, d in enumerate(D) if d[2] == label)
    return repair.correct(old, [d[0] for d in D], [d[1] for d in D], pos, ((1 << len(D)) - 1) & ~pos)


def hunt(old, base, X, ids, owners, ask, rounds, k, fit=map):
    """old: {format: voters}; X, ids, owners: the unlabelled pool; ask(i) -> the judge's answer. Returns (new rules, the files asked about, in order)."""
    rules, picked, asked = old, [], []
    for _ in range(rounds):
        new = most_doubted(rules, X, ids, sorted(set(range(len(X))) - set(picked)), k)
        picked += new
        asked += [(X[i], owners[i], ask(i)) for i in new]
        rules = dict(zip(old, fit(_fit, [(old[f], f, base, asked) for f in old])))
    return rules, picked


def _fit(a):
    return correct(*a)
