"""Freshly invented formats for the LLM proof of concept. Each: 2-4 fixed bytes, free header bytes, a body, one last byte, and TWO hidden relations drawn from the families below.
None of the relations is in the format adapter's menu as such. Families D1-D4 are for tuning the prompt; T1-T12 are for the comparison and were written before any model output was seen."""
import random


class Rel:
    """tgt: positions the relation determines. calc(b) -> the values they must have. late: covers other bytes, so it is set last."""
    def __init__(self, name, text, tgt, calc, late=0):
        self.name, self.text, self.tgt, self.calc, self.late = name, text, tgt, calc, late

    def ok(self, b): return all(b[p] == v for p, v in zip(self.tgt, self.calc(b)))

    def set(self, b):
        for p, v in zip(self.tgt, self.calc(b)): b[p] = v


def xr(s):
    c = 0
    for x in s: c ^= x
    return c


def family(name, d, h, H):
    """h: unused header positions (popped as they are taken); H: where the body starts"""
    t = lambda: h.pop(d.randrange(len(h)))
    if name == "D1": p, q, k = t(), t(), d.randrange(1, 256); return Rel(name, "b[%d]==b[%d]^%d" % (p, q, k), [p], lambda b: [b[q] ^ k])
    if name == "D2": k = d.randrange(1, 256); a = d.randrange(0, 4); return Rel(name, "b[-1]==xor(b[%d:-1])^%d" % (a, k), [-1], lambda b: [xr(b[a:-1]) ^ k], 2)
    if name == "D3": p, k = t(), d.randrange(256); return Rel(name, "b[%d]==(len*3+%d)%%256" % (p, k), [p], lambda b: [(len(b) * 3 + k) % 256])
    if name == "D4": p, q, k = t(), t(), d.randrange(1, 256); return Rel(name, "b[%d]==(b[%d]+%d)%%256" % (p, q, k), [p], lambda b: [(b[q] + k) % 256])
    if name == "T1": p, q, r = t(), t(), t(); return Rel(name, "b[%d]==b[%d]^b[%d]" % (p, q, r), [p], lambda b: [b[q] ^ b[r]])
    if name == "T2": p, q, k = t(), t(), d.randrange(256); return Rel(name, "(b[%d]+b[%d])%%256==%d" % (p, q, k), [p], lambda b: [(k - b[q]) % 256])
    if name == "T3": m, c, a = d.choice([3, 5, 7, 9]), d.randrange(256), d.randrange(0, 4); return Rel(name, "b[-1]==(sum(b[%d:-1])*%d+%d)%%256" % (a, m, c), [-1], lambda b: [(sum(b[a:-1]) * m + c) % 256], 2)
    if name == "T4": p, k = t(), d.randrange(1, 256); return Rel(name, "b[%d]==len^%d" % (p, k), [p], lambda b: [len(b) ^ k])
    if name == "T5": p, q = t(), t(); return Rel(name, "b[%d]==b[-2] and b[%d]==b[-3]" % (p, q), [p, q], lambda b: [b[-2], b[-3]], 1)
    if name == "T6": a = d.randrange(0, 4); return Rel(name, "b[-1]==sum(b[%d:-1:2])%%256" % a, [-1], lambda b: [sum(b[a:-1:2]) % 256], 2)
    if name == "T7": p = t(); return Rel(name, "b[%d]==max(b[%d:-1])" % (p, H), [p], lambda b: [max(b[H:-1])], 1)
    if name == "T8": p = t(); return Rel(name, "b[%d]==count of body bytes > 127" % p, [p], lambda b: [sum(x > 127 for x in b[H:-1])], 1)
    if name == "T9": p, q, r = t(), t(), t(); return Rel(name, "b[%d]==b[%d]*b[%d]%%256" % (p, q, r), [p], lambda b: [b[q] * b[r] % 256])
    if name == "T10": p, q, r = t(), t(), t(); return Rel(name, "b[%d]==(b[%d]+b[%d])%%256" % (p, q, r), [p], lambda b: [(b[q] + b[r]) % 256])
    if name == "T11": p = t(); return Rel(name, "b[%d]==(max(body)-min(body))" % p, [p], lambda b: [max(b[H:-1]) - min(b[H:-1])], 1)
    if name == "T12": p = t(); return Rel(name, "b[%d]==number of different body bytes" % p, [p], lambda b: [len(set(b[H:-1]))], 1)
    raise ValueError(name)


LAST = ("D2", "T3", "T6")
TEST = ["T%d" % i for i in range(1, 13)]


class Format:
    def __init__(self, seed, fams):
        d = random.Random("format %s" % seed); self.magic = [d.randrange(256) for _ in range(d.randint(2, 4))]; self.H = len(self.magic) + d.randint(7, 10)
        h = list(range(len(self.magic), self.H)); self.rels = sorted((family(f, d, h, self.H) for f in fams), key=lambda k: k.late); self.seed, self.fams = seed, fams

    def make(self, r, broken=None):
        """A valid file; with broken=i, relation i is broken and every other relation is right."""
        while True:
            b = self.magic + [r.randrange(256) for _ in range(self.H - len(self.magic) + r.randint(10, 60))] + [r.randrange(256)]
            for i, k in enumerate(self.rels):
                k.set(b)
                if i == broken: b[r.choice(k.tgt)] ^= r.randrange(1, 256)
            if [k.ok(b) for k in self.rels] == [i != broken for i in range(len(self.rels))]: return bytes(b)

    def ok(self, x):
        b = list(x); return len(b) >= self.H + 4 and b[:len(self.magic)] == self.magic and all(k.ok(b) for k in self.rels)


class Raw:
    """The checker: the format's strict reader. Answers yes or no, nothing else."""
    def __init__(self, f): self.f = f
    def answer(self, xs): return [self.f.ok(x) for x in xs]
    def close(self): pass


def test_formats(first, rounds):
    """Each round uses every test family twice: 12 formats, two different families each, at most one of them on the last byte."""
    out = []
    for z in range(rounds):
        d = random.Random("round %d" % (first + z))
        while True:
            L = TEST * 2; d.shuffle(L); P = [tuple(L[i:i + 2]) for i in range(0, 24, 2)]
            if all(a != b and not (a in LAST and b in LAST) for a, b in P): break
        out += [Format("%d-%d" % (first + z, i), p) for i, p in enumerate(P)]
    return out


def dev_formats(first, n):
    P = [("D1", "D2"), ("D3", "D4"), ("D1", "D3"), ("D2", "D4")]
    return [Format("dev%d" % (first + i), P[i % 4]) for i in range(n)]
