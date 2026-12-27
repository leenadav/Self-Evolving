#!/usr/bin/env python3
"""The simple methods a learned rule must beat. Each: fit(X, Y, idx, label, siblings) -> predicate over bytes."""
import collections

NS = (3, 4, 5, 8)


def _grams(x):
    return {x[i:i + n] for n in NS for i in range(len(x) - n + 1)}


def _strings(X, Y, idx, label, sib, k):
    G = {i: _grams(X[i]) for i in idx}
    pos = [i for i in idx if Y[i] == label]
    neg = [i for i in idx if Y[i] != label]
    sb = [i for i in neg if Y[i] in sib]
    a, b, s = (collections.Counter(g for i in I for g in G[i]) for I in (pos, neg, sb))
    ok = [g for g in a if a[g] >= 5 and b[g] <= 0.01 * len(neg) and s[g] <= 0.025 * max(1, len(sb))]
    left, chosen = set(pos), []
    for _ in range(k):
        c = collections.Counter(g for i in left for g in G[i])
        g = max(ok, key=lambda g: (c[g], g), default=None)
        if g is None or c[g] < 5:
            break
        chosen.append(g)
        left = {i for i in left if g not in G[i]}
    return lambda x: any(g in x for g in chosen)


def one_string(*a):
    return _strings(*a, k=1)


def three_strings(*a):
    return _strings(*a, k=3)


def prefix(X, Y, idx, label, sib):
    P = [X[i] for i in idx if Y[i] == label]
    n = 0
    while n < min(map(len, P)) and len({p[n] for p in P}) == 1:
        n += 1
    return lambda x, h=P[0][:n]: bool(h) and x.startswith(h)


def mask(X, Y, idx, label, sib):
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


def nearest512(X, Y, idx, label, sib):
    return _nn(X, Y, idx, label, 512)


def nearest4096(X, Y, idx, label, sib):
    return _nn(X, Y, idx, label, 4096)


ALL = {"one_string": one_string, "three_strings": three_strings, "prefix": prefix, "mask": mask, "nearest512": nearest512,
       "nearest4096": nearest4096}
