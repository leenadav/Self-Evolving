#!/usr/bin/env python3
"""The simple methods a learned rule must beat. Each: fit(X, Y, S, idx, label, siblings) -> predicate over bytes; S = sites.

String methods: one_string / three_strings take the widest-covering strings with almost no training false positives (the strongest
single string FILETYPE-0's correction found); *_sites count SITES (at least 4, the engine's own rule) instead of files; five_sites
allows as many alternatives as the engine; best_margin is FILETYPE-0's first choice, recall minus false-positive rate.
"""
import collections

NS = (3, 4, 5, 8)


def _grams(x):
    return {x[i:i + n] for n in NS for i in range(len(x) - n + 1)}


def _strings(X, Y, S, idx, label, sib, k, by_site=False):
    G = {i: _grams(X[i]) for i in idx}
    pos = [i for i in idx if Y[i] == label]
    neg = [i for i in idx if Y[i] != label]
    sb = [i for i in neg if Y[i] in sib]

    def cover(rows):
        if by_site:
            by = collections.defaultdict(set)
            for i in rows:
                by[S[i]] |= G[i]
            return collections.Counter(g for v in by.values() for g in v)
        return collections.Counter(g for i in rows for g in G[i])
    a = cover(pos)
    b, s = (collections.Counter(g for i in rows for g in G[i]) for rows in (neg, sb))
    low = 4 if by_site else 5
    ok = [g for g in a if a[g] >= low and b[g] <= 0.01 * len(neg) and s[g] <= 0.025 * max(1, len(sb))]
    left, chosen = set(pos), []
    for _ in range(k):
        c = cover(left)
        g = max(ok, key=lambda g: (c[g], g), default=None)
        if g is None or c[g] < low:
            break
        chosen.append(g)
        left = {i for i in left if g not in G[i]}
    return lambda x: any(g in x for g in chosen)


def one_string(*a):
    return _strings(*a, k=1)


def three_strings(*a):
    return _strings(*a, k=3)


def one_sites(*a):
    return _strings(*a, k=1, by_site=True)


def three_sites(*a):
    return _strings(*a, k=3, by_site=True)


def five_sites(*a):
    return _strings(*a, k=5, by_site=True)


def best_margin(X, Y, S, idx, label, sib):
    a, b = collections.Counter(), collections.Counter()
    for i in idx:
        (a if Y[i] == label else b).update(_grams(X[i]))
    n = sum(Y[i] == label for i in idx)
    g = max(a, key=lambda g: (a[g] / n - b[g] / (len(idx) - n), g))
    return lambda x: g in x


def prefix(X, Y, S, idx, label, sib):
    P = [X[i] for i in idx if Y[i] == label]
    n = 0
    while n < min(map(len, P)) and len({p[n] for p in P}) == 1:
        n += 1
    return lambda x, h=P[0][:n]: bool(h) and x.startswith(h)


def mask(X, Y, S, idx, label, sib):
    P = [X[i] for i in idx if Y[i] == label]
    con = [(k, P[0][k]) for k in range(min(map(len, P))) if len({p[k] for p in P}) == 1]
    return lambda x: bool(con) and all(k < len(x) and x[k] == v for k, v in con)


def _nn(X, Y, idx, label, n):
    T = [(X[i][:n], Y[i] == label) for i in idx]

    def f(x):
        x = x[:n]
        # differing positions, the shorter one zero-padded: xor as integers, then count nonzero bytes
        def d(t):
            m = max(len(t), len(x))
            v = int.from_bytes(t.ljust(m, b"\0"), "big") ^ int.from_bytes(x.ljust(m, b"\0"), "big")
            return m - v.to_bytes(m, "big").count(0)
        return min(T, key=lambda t: d(t[0]))[1]
    return f


def nearest512(X, Y, S, idx, label, sib):
    return _nn(X, Y, idx, label, 512)


def nearest4096(X, Y, S, idx, label, sib):
    return _nn(X, Y, idx, label, 4096)


def nearest_grams(X):
    """x -> (Jaccard similarity, index) of the training file closest to x, on the learner's own byte sequences (3/5/8)."""
    def grams(x):
        return {x[i:i + n] for n in (3, 5, 8) for i in range(len(x) - n + 1)}
    G = [grams(x) for x in X]
    where = collections.defaultdict(list)
    for i, g in enumerate(G):
        for s in g:
            where[s].append(i)

    def f(x):
        g, c = grams(x), collections.Counter()
        for s in g:
            c.update(where.get(s, ()))
        return max(((n / (len(g) + len(G[i]) - n), -i) for i, n in c.items()), default=(0.0, 0))
    return lambda x: (lambda j, i: (j, -i))(*f(x))


def forest(X, Y, labels, Z):
    """A generic classifier, not a simple method: FILETYPE-0's random forest (presence of 6,000 byte sequences). Needs scikit-learn."""
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier

    def grams(x):
        return {x[i:i + n] for n in (2, 3, 4) for i in range(len(x) - n + 1)}
    G, c = [grams(x) for x in X], collections.Counter()
    for g in G:
        c.update(g)
    n = len(X)
    v = sorted((g for g, k in c.items() if .03 * n <= k <= .97 * n), key=lambda g: (-min(c[g], n - c[g]), g))[:6000]
    a, b = (np.array([[g in s for g in v] for s in H], np.uint8) for H in (G, map(grams, Z)))
    y = np.array(Y)
    return {f: [bool(p) for p in RandomForestClassifier(300, class_weight="balanced_subsample", random_state=0, n_jobs=1)
                .fit(a, y == f).predict(b)] for f in labels}


ALL = {"one_string": one_string, "three_strings": three_strings, "one_sites": one_sites, "three_sites": three_sites,
       "five_sites": five_sites, "best_margin": best_margin, "prefix": prefix, "mask": mask, "nearest512": nearest512,
       "nearest4096": nearest4096}
