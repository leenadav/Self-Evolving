"""One engine that starts knowing no kind of file and gets better cycle by cycle: it groups new files and asks what typical ones are (discover), asks about files it
doubts or on which its two halves disagree, adds a kind as soon as it was named, and writes all its rules anew from everything it has heard (correct).

Two halves: a *guesser* (logistic regression on character n-grams, ordinary) that puts names on unlabelled files, and *rules* in the engine's own language, learned from
the answers and the guesser's sure names. They answer together (`together`), in the host program too.
"""
import collections
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FT = os.path.dirname(HERE)
sys.path[:0] = [FT, os.path.join(FT, "code7")]
import discover  # noqa: E402
import strings  # noqa: E402

ASK, FIRST_GROUPS, SURE = 100, 20, 0.6                 # answers per cycle; groups of the first cycle (five typical files each); the guesser's name counts as sure from here
WEIGHT, LEVEL = 0.5, 0.3                               # how much the rules add to the guesser; no name below this score
POS, NEG, MIN_FILES, MAJORITY = 500, 1500, 25, 3       # files a rule is learned from at most; a kind gets rules from this many named files; votes of five


def pick(votes, n, least=MAJORITY):
    """votes: {kind: votes per file}. The kind with the most votes for each file, the first in alphabetical order when equal, or None."""
    out, top = [None] * n, [least - 1] * n
    for k in sorted(votes):
        for i, v in enumerate(votes[k]):
            if v > top[i]:
                top[i], out[i] = v, k
    return out


def together(names, P, votes):
    """Both halves answer: the guesser's probability of a kind and WEIGHT times the share of its five rules that say yes. names: the guesser's kinds; P: its probabilities,
    a row per file; votes: {kind: votes per file}. Returns the scores, a row per file, on the same scale as P."""
    W, at = [list(row) for row in P], {k: j for j, k in enumerate(names)}
    for k, v in votes.items():
        for row, n in zip(W, v):
            row[at[k]] += WEIGHT * n / 5
    return [[x / (1 + WEIGHT) for x in row] for row in W]


def say(names, W, level):
    """The best name of each file, or None below the level and for 'txt'."""
    out = []
    for row in W:
        q = max(row)
        k = names[row.index(q)]
        out.append(k if q >= level and k != "txt" else None)
    return out


def first_questions(space, owners, seed):
    """Discover: five typical files, of five owners, of each of 20 groups. Returns indices."""
    G = discover.Grouping(space, FIRST_GROUPS, seed)
    return [i for j in range(FIRST_GROUPS) for i in discover.typical(G.near, G.of, j, owners)]


def doubtful(W):
    """Files (rows of scores) in order of doubt: the two best names closest together first."""
    m = [sorted(p)[-2:] for p in W]
    return sorted(range(len(m)), key=lambda i: (m[i][-1] - m[i][0] if len(m[i]) > 1 else 0, i))


def questions(ruled, guessed, order, seed, n=ASK):
    """Half of the questions on files drawn from those where rules and guesser disagree, the rest on the most doubtful. ruled, guessed: a name per file."""
    split = [i for i, (a, b) in enumerate(zip(ruled, guessed)) if a != b and not (a is None and b == "txt")]
    out = random.Random("ask%s" % seed).sample(split, min(n // 2, len(split)))
    have = set(out)
    return out + [i for i in order if i not in have][:n - len(out)], len(split)


def lessons(heard, sure, seed):
    """heard: {file: answer}; sure: {file: the guesser's sure name}, an answer always wins. Returns [(kind, positives, negatives)], heard files first; 'txt' is no kind, only a counterexample."""
    r = random.Random("learn%s" % seed)
    named = {i: y for i, y in sure.items() if i not in heard}
    out = []
    for k, n in sorted(collections.Counter(list(heard.values()) + list(named.values())).items()):
        if k == "txt" or n < MIN_FILES or k not in heard.values():
            continue
        side = []
        for want, most in ((True, POS), (False, NEG)):
            a, b = [i for i in sorted(heard) if (heard[i] == k) == want], [i for i in sorted(named) if (named[i] == k) == want]
            side.append(a + r.sample(b, min(max(0, most - len(a)), len(b))))
        out.append((k, side[0], side[1]))
    return out


def learn(a):
    """a: (files, owners, how many of the first are of the kind). Five rules, each from other fifths of the owners; always from scratch."""
    X, own, n = a
    return strings.learn_vote(X, own, (1 << n) - 1, ((1 << len(X)) - 1) & ~((1 << n) - 1))


def votes(a):
    rules, X = a
    return [sum(strings.holds(r, x) for r in rules) for x in X]
