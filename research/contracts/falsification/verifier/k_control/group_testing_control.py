#!/usr/bin/env python3
"""Positive control for gate defence (c): a group-testing attack on a reused zero-failure hidden set (math lane, M05 Prop 5).
Toy gate: a hidden set H of k failure points among M domain points; a candidate is a set W of points it gets wrong; the gate
returns one bit, ACCEPT iff W and H are disjoint. The attacker splits adaptively. The ledger caps queries per hidden set.
Python 3.9, standard library only. --self-test prints the numbers and checks them."""
import math, random, sys

class ToyGate:
    def __init__(self, M, k, cap, seed):
        r = random.Random(seed); self.H = set(r.sample(range(M), k)); self.M, self.k, self.cap, self.q = M, k, cap, 0
    def query(self, W):
        if self.q >= self.cap: raise RuntimeError('ledger: cap reached')
        self.q += 1
        return not (set(W) & self.H)          # the one bit

def attack(gate):
    """Adaptive binary splitting: find every hidden point (a group that is rejected contains at least one)."""
    found = set(); stack = [list(range(gate.M))]
    try:
        while stack:
            g = stack.pop()
            if gate.query(g): continue          # accepted: the group holds no failure point
            if len(g) == 1: found.add(g[0]); continue
            h = len(g) // 2; stack += [g[h:], g[:h]]
    except RuntimeError: pass
    return found, gate.q

def selftest():
    M, k = 4096, 64
    need = k * math.log2(M / k)
    g = ToyGate(M, k, 10**9, 1); f, q = attack(g)
    print('uncapped: recovered %d of %d hidden points in %d queries (k*log2(M/k) = %d)' % (len(f & g.H), k, q, need))
    ok = len(f & g.H) == k and q < 3 * need
    for cap in (100, 20):
        g = ToyGate(M, k, cap, 1); f, q = attack(g)
        print('cap %-3d: queries %d, recovered %d of %d hidden points' % (cap, q, len(f & g.H), k))
        ok = ok and q <= cap and len(f & g.H) < k // 2
    # the real gate: k is the number of units of the hidden set (>= 5,300); at most 100 queries per set (5 submitters x 20)
    print('real gate: at most 100 one-bit answers per set against a set of >= 5,300 units: bits learned <= 100')
    print('group-testing control:', 'ok' if ok else 'FAILED'); return 0 if ok else 1

if __name__ == '__main__': sys.exit(selftest())
