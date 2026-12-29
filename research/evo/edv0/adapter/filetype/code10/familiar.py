"""Has the engine seen this before? A text is familiar as a kind if it looks as much like the kind's own texts as they look like each other.

Two signs, each as a rank among the kind's own texts: how many of its four-character sequences the kind's texts hold, and how near the nearest of them is. Each of the kind's own
texts is compared only with those of *other* owners. A new text whose mean rank is among the lowest TOO_STRANGE of the kind's own is not familiar: it gets no name ("I do not know
this"), and the engine asks about such texts first. No unknown text, and no label of one, is needed for that.
"""
import collections

TOO_STRANGE, OWNERS, LENGTH, ROUNDS = 0.05, 3, 4, 3                   # share of a kind's own texts that may be refused; owners that a kind needs before it can be judged


def sequences(X):
    """Per text (bytes) the numbers of its different four-character sequences; how many there are in all."""
    import numpy as np
    at = {}
    return [np.array(sorted({at.setdefault(x[i:i + LENGTH], len(at)) for i in range(len(x) - LENGTH + 1)}), dtype=np.int32) for x in X], len(at)


def place(own, x):
    """Share of own that is no higher than x."""
    import numpy as np
    return np.searchsorted(np.sort(own), x, side="right") / len(own)


def ranks(mine, owners, new, seqs, total, A, B):
    """mine: the kind's texts, A their rows of weighted character sequences (length 1); new: texts to judge, B their rows. Per new text (final rank, rank by sequences, rank by the
    nearest text), all -1 when the kind has too few owners."""
    import numpy as np
    o = np.array([owners[i] for i in mine])
    if len(set(o.tolist())) < OWNERS or not len(new):
        return [(-1.0, -1.0, -1.0)] * len(new)
    count = np.zeros(total, np.int32)
    by = collections.defaultdict(list)
    for i in mine:
        by[owners[i]].append(seqs[i])
    for v in by.values():
        count[np.unique(np.concatenate(v))] += 1
    share = lambda i, least: float((count[seqs[i]] > least).mean()) if len(seqs[i]) else 0.0  # noqa: E731
    near = np.asarray((A @ A.T).todense())
    near[o[:, None] == o[None, :]] = 0
    own = np.array([share(i, 1) for i in mine]), near.max(1)
    got = np.array([share(i, 0) for i in new]), np.asarray((B @ A.T).todense()).max(1)
    a, b = place(own[0], got[0]), place(own[1], got[1])
    last = place((place(own[0], own[0]) + place(own[1], own[1])) / 2, (a + b) / 2)
    return list(zip(((last * len(mine) + 1) / (len(mine) + 1)).tolist(), a.tolist(), b.tolist()))          # the new text counts too: a kind with few texts has shown too little to refuse by


def judge(kind, names, texts, rows, F, G, owners, seqs, total):
    """kind: {text: its kind} in memory; names: the name each of texts would get. rows: {text: its row in F}, for the memory; G: the rows of texts. Per text its three ranks."""
    mine, new, out = collections.defaultdict(list), collections.defaultdict(list), [(-1.0, -1.0, -1.0)] * len(texts)
    for i in sorted(kind):
        mine[kind[i]].append(i)
    for j, k in enumerate(names):
        new[k].append(j)
    for k, J in sorted(new.items()):
        for j, r in zip(J, ranks(mine[k], owners, [texts[j] for j in J], seqs, total, F[[rows[i] for i in mine[k]]], G[J])):
            out[j] = r
    return out


def remember(kind, heard, names, sure, rows, F, owners, seqs, total):
    """The memory after a cycle: {text: kind}. An answer always wins; a name that the guesser has changed leaves; then what the guesser is sure of and is familiar comes in, in rounds,
    because what came in makes more familiar."""
    kind = {i: k for i, k in kind.items() if i not in heard and names.get(i) == k}
    kind.update(heard)
    for _ in range(ROUNDS):
        new = [i for i in sorted(sure) if i not in kind]
        r = judge(kind, [sure[i] for i in new], new, rows, F, F[[rows[i] for i in new]], owners, seqs, total) if new else []
        good = {i: sure[i] for i, x in zip(new, r) if x[0] > TOO_STRANGE}
        if not good:
            break
        kind.update(good)
    return kind


def ask(space, strange, owners, n, seed):
    """n questions about the unfamiliar texts (strange: their rows in space): they are grouped as on the first day, and the groups take turns, each with its most typical texts, one per owner."""
    import discover
    groups = min(discover.TYPICAL * 4, len(strange) // discover.TYPICAL)
    if groups < 2:
        return strange[:n]
    from sklearn.cluster import KMeans
    Z = space[strange]
    km = KMeans(groups, n_init=4, random_state=seed).fit(Z)
    near = (Z @ km.cluster_centers_.T).tolist()
    of = km.labels_.tolist()
    turns = [discover.typical(near, of, g, [owners[j] for j in strange], n) for g in sorted(range(groups), key=lambda g: (-of.count(g), g))]
    out = [t[r] for r in range(n) for t in turns if r < len(t)]
    return [strange[j] for j in out[:n]]


def self_test():
    """On invented texts; needs numpy, so by hand and not among the tests."""
    import scipy.sparse as sp
    X = [b"abcdefgh%d" % (i % 10) * 3 for i in range(40)] + [b"zyxwvuts"]
    seqs, total = sequences(X)
    F = sp.csr_matrix([[1.0, 0.0]] * 40 + [[0.0, 1.0]])
    own = list(range(41))
    r = judge({i: "a" for i in range(30)}, ["a", "a", "b"], [35, 40, 35], {i: i for i in range(30)}, F, F[[35, 40, 35]], own, seqs, total)
    assert r[0][0] > TOO_STRANGE and r[1][0] <= TOO_STRANGE and r[2] == (-1.0, -1.0, -1.0), r
    few = judge({i: "a" for i in range(5)}, ["a"], [40], {i: i for i in range(5)}, F, F[[40]], own, seqs, total)
    assert few[0][0] > TOO_STRANGE                                        # five texts have shown too little to refuse by
    assert judge({i: "a" for i in range(30)}, ["a"], [35], {i: i for i in range(30)}, F, F[[35]], [0] * 41, seqs, total)[0][0] == -1
    m = remember({}, {i: "a" for i in range(25)}, {}, {30: "a", 40: "a"}, {i: i for i in range(41)}, F, own, seqs, total)
    assert m == {**{i: "a" for i in range(25)}, 30: "a"}, m
    assert remember(m, {3: "b"}, {i: "a" for i in range(20)}, {}, {}, F, own, seqs, total) == {**{i: "a" for i in range(20)}, 3: "b"}
    print("familiar: ok")


if __name__ == "__main__":
    self_test()
