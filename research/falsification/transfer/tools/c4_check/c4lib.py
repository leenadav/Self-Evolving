"""Falsifier's own C4 check of the RANGE certificate (F-10). Own matcher, own model grammar, own tiling check.
Part 1: exhaustive, all models of <=2 slots from a grammar I chose (not the engineer's list), lengths 1..2 (all 256^L strings).
Part 2: exhaustive length 3 for a random sample of 3-slot models.
Part 3: models actually returned by learner.learn under v4b/v4c on random + real-fixture samples: tiling, per-segment brute force, bits identity.
Claim: P_uniform(accept at length Ln) <= 2^-uniform_bits(model) (ceil: equality except L offsets that can't be met).
"""
import itertools, json, math, os, random, sys
import numpy as np

def match(model_segs, arr):           # arr: (N,Ln) uint8 ; my own implementation
    N, Ln = arr.shape
    ok = np.ones(N, bool); o = 0
    for s in model_segs:
        if s[0] == "C":
            for i, b in enumerate(s[1]):
                if o + i >= Ln: return np.zeros(N, bool)
                ok &= arr[:, o+i] == b
            o += len(s[1])
        elif s[0] == "R":
            if o >= Ln: return np.zeros(N, bool)
            ok &= (arr[:, o] >= s[1]) & (arr[:, o] <= s[2]); o += 1
        elif s[0] == "V":
            o += s[1]
            if o > Ln: return np.zeros(N, bool)
        elif s[0] == "L":
            w, e, d = s[1], s[2], s[3]
            if o + w > Ln: return np.zeros(N, bool)
            v = np.zeros(N, np.int64)
            for i in range(w):
                v = (v << 8) | arr[:, o + (i if e == "big" else w - 1 - i)].astype(np.int64)
            ok &= v == (Ln - o - w + d); o += w
    return ok

def width(segs):
    return sum({"C": lambda s: len(s[1]), "R": lambda s: 1, "V": lambda s: s[1], "L": lambda s: s[1]}[s[0]](s) for s in segs)

def allstr(Ln):
    g = np.indices((256,) * Ln, dtype=np.uint8).reshape(Ln, -1).T if Ln <= 2 else None
    return g
