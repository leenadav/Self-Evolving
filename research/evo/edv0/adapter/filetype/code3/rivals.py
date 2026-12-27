"""The two rivals of FILETYPE-2 that matter, rewritten to fit larger training sets in memory. Need numpy and scikit-learn."""
import collections
from array import array

SIEVE = 26


def _hashes(x, np, ns=(3, 5, 8)):
    return np.array([hash(x[i:i + n]) for n in ns for i in range(len(x) - n + 1)] or [0], np.int64)


def nearest(X, Z):
    """[(Jaccard similarity, index of the nearest training file)] on byte sequences 3/5/8, as simple.nearest_grams (64-bit hashes)."""
    import numpy as np
    G = [np.unique(_hashes(x, np)) for x in X]
    size = np.array([len(g) for g in G])
    h = np.concatenate(G)
    row = np.repeat(np.arange(len(G), dtype=np.int32), size)
    o = np.argsort(h, kind="stable")
    h, row, out = h[o], row[o], []
    for z in Z:
        g = np.unique(_hashes(z, np))
        a, b = np.searchsorted(h, g, "left"), np.searchsorted(h, g, "right")
        c = np.zeros(len(G), np.int64)
        for i, j in zip(a, b):
            if i < j:
                c[row[i:j]] += 1
        s = c / (len(g) + size - c)
        k = int(np.argmax(s))
        out.append((float(s[k]), k))
    return out


def forest(X, Y, labels, Z):
    """simple.forest with a counting sieve: the same 6,000 byte sequences (2/3/4) and the same trees."""
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier

    def grams(x):
        return {x[i:i + n] for n in (2, 3, 4) for i in range(len(x) - n + 1)}
    n, seen, c = len(X), array("H", bytes(2 << SIEVE)), collections.Counter()
    for x in X:
        for g in grams(x):
            seen[hash(g) & (1 << SIEVE) - 1] += 1
    for x in X:
        c.update(g for g in grams(x) if seen[hash(g) & (1 << SIEVE) - 1] >= .03 * n)
    v = sorted((g for g, k in c.items() if .03 * n <= k <= .97 * n), key=lambda g: (-min(c[g], n - c[g]), g))[:6000]
    a, b = (np.array([[g in s for g in v] for s in map(grams, H)], np.uint8) for H in (X, Z))
    y = np.array(Y)
    return {f: [bool(p) for p in RandomForestClassifier(300, class_weight="balanced_subsample", random_state=0, n_jobs=1).fit(a, y == f).predict(b)] for f in labels}
