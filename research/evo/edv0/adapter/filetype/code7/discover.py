"""Find kinds of files nobody told the engine about: group files that no rule names, write a rule for each group, keep the groups whose rules agree on new files.

No label is used here. Grouping is standard (character 2-4-grams, SVD, k-means); the rule language is strings.py. Needs numpy and scikit-learn.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE)]
import strings  # noqa: E402

GROUPS, DIMS, LOOSE, FAR = (12, 16, 24, 32), 50, 10, 2        # LOOSE: per cent of a group left out of learning; FAR: a file less similar than this percentile of the group is a counterexample
POS, NEG, OLD = 500, 1500, 1000
AGREE, MIN_ACCEPTED, SHARED = 0.7, 20, 0.5
TYPICAL = 5


class Space:
    """Files as points: the same for every grouping."""
    def __init__(self, X):
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.preprocessing import normalize
        self.norm = normalize
        self.words = TfidfVectorizer(min_df=30, max_df=.6, sublinear_tf=True, analyzer="char", ngram_range=(2, 4), lowercase=False, max_features=60000)
        self.svd = TruncatedSVD(DIMS, random_state=0)
        self.Z = normalize(self.svd.fit_transform(self.words.fit_transform([x.decode("latin1") for x in X])))

    def put(self, X):
        return self.norm(self.svd.transform(self.words.transform([x.decode("latin1") for x in X])))


class Grouping:
    def __init__(self, space, groups, seed=0):
        from sklearn.cluster import KMeans
        self.space, km = space, KMeans(groups, n_init=4, random_state=seed).fit(space.Z)
        self.of = km.labels_.tolist()
        self.centres = space.norm(km.cluster_centers_)
        self.near = (space.Z @ self.centres.T).tolist()                   # similarity of every file to every group's centre

    def core(self, j):
        """How near a file must be to the centre to belong clearly."""
        mine = sorted(self.near[i][j] for i in range(len(self.of)) if self.of[i] == j)
        return mine[len(mine) * LOOSE // 100]

    def cohesion(self):
        """{group: mean similarity of its files to its centre}, for groups that are not tiny."""
        size = {j: self.of.count(j) for j in set(self.of)}
        return {j: sum(self.near[i][j] for i in range(len(self.of)) if self.of[i] == j) / size[j] for j in size if size[j] >= POS // 10}

    def tightest(self, n):
        mean = self.cohesion()
        return sorted(mean, key=lambda j: (-mean[j], j))[:n]

    def names(self, Z, name):
        """Without any rule: a file (a row of Z) gets the name of the group with the nearest centre, if that group has a name and the file is near enough."""
        core = {j: self.core(j) for j in name}
        N = Z @ self.centres.T
        return [name.get(j) if j in core and row[j] >= core[j] else None for row, j in zip(N.tolist(), N.argmax(1).tolist())]


def typical(near, of, j, owners, n=TYPICAL):
    """The n files nearest to the group's centre, from different owners."""
    out, seen = [], set()
    for i in sorted((i for i in range(len(of)) if of[i] == j), key=lambda i: (-near[i][j], i)):
        if owners[i] not in seen:
            seen.add(owners[i])
            out.append(i)
        if len(out) == n:
            break
    return out


def examples(near, of, j, known, seed=0):
    """(files of the group to learn from, files clearly outside it, files the engine knows already) as indices."""
    r = random.Random("group%d-%d" % (seed, j))
    mine = sorted(near[i][j] for i in range(len(of)) if of[i] == j)
    core, far = mine[len(mine) * LOOSE // 100], mine[len(mine) * FAR // 100]
    pos = [i for i in range(len(of)) if of[i] == j and near[i][j] >= core]
    neg = [i for i in range(len(of)) if of[i] != j and near[i][j] < far]
    pick = lambda v, n: sorted(r.sample(v, min(n, len(v))))  # noqa: E731
    return pick(pos, POS), pick(neg, NEG), pick(list(range(known)), OLD)


def learn(a):
    """a: (bytes, owners, how many of the first are examples). Five rules, each from other fifths of the owners."""
    X, own, n = a
    return strings.learn_vote(X, own, (1 << n) - 1, ((1 << len(X)) - 1) & ~((1 << n) - 1))


def agreement(votes):
    """votes: per file, how many of the five rules accept it. (files that any accepts, share of them that all accept)."""
    some = sum(v > 0 for v in votes)
    return some, sum(v == 5 for v in votes) / some if some else 0.0


def real(votes):
    n, a = agreement(votes)
    return n >= MIN_ACCEPTED and a >= AGREE


def choose(tried):
    """tried: per group the votes on the new files. The groups to ask about, best agreement first; one that mostly takes files an earlier one takes is left out."""
    out, taken = [], set()
    for g in sorted((g for g, v in tried.items() if real(v)), key=lambda g: (-agreement(tried[g])[1], g)):
        mine = {i for i, v in enumerate(tried[g]) if v >= 3}
        if len(mine & taken) <= SHARED * len(mine):
            out.append(g)
            taken |= mine
    return out


def cohesive(grouping, n):
    """Rival of choose(): the n tightest groups of all the groupings together, with the same rule for overlaps, on the files in the groups. No rule and no other files."""
    out, taken = [], set()
    for _, k, j in sorted((-m, k, j) for k, G in grouping.items() for j, m in G.cohesion().items()):
        mine = {i for i, g in enumerate(grouping[k].of) if g == j}
        if len(out) < n and len(mine & taken) <= SHARED * len(mine):
            out.append((k, j))
            taken |= mine
    return out


def name(answers):
    """The judge's answers for the typical files of a group: a name only if all are the same and it is a kind, not just 'text'."""
    return answers[0] if len(set(answers)) == 1 and answers[0] != "txt" else None
