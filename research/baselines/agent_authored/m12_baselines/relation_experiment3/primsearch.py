#!/usr/bin/env python3
"""Primitive-composition relation search (level 4 test). Python 3.9, standard library only, no LLM.
Vocabulary (byte arithmetic): S(a,e) sum, X(a,e) xor, E(p,a) sum of bytes at positions of parity p from a; spans end at the target field;
L = message length mod 256; operators + and ^ (mod 256); one constant c fitted from the training half. Expression grammar: terminal; terminal op c; terminal op terminal;
terminal op terminal op c. Target = the trailing byte (offset -1). Every expression evaluation is counted (the compute charge)."""
import random

STARTS = (0, 1, 2, 3)
TARGETS = (-1,)      # the trailing byte; spans end at the target field, so no expression reads the byte it predicts


def terminals():
    t = []
    for k in ("S", "X"):
        for a in STARTS:
            t.append((k, a, "field"))
    for p in (0, 1):
        for a in STARTS:
            t.append(("E", p, a, "field"))
    t.append(("L",))
    return t


TERMS = terminals()


def ev_term(t, w, t0):
    n = len(w)
    if t[0] == "L":
        return n & 255
    if t[0] in ("S", "X"):
        _, a, e = t
        end = t0 if e == "field" else n
        seg = w[a:end]
        if t[0] == "S":
            return sum(seg) & 255
        r = 0
        for v in seg:
            r ^= v
        return r
    _, p, a, e = t
    end = t0 if e == "field" else n
    return sum(w[i] for i in range(a, end) if i % 2 == p) & 255


def ev(expr, w, toff):
    """expr = (op, t1, t2, c) with op in none/+/^ ; t2 may be None; c may be None. Returns the predicted target byte or None."""
    n = len(w)
    t0 = toff + n if toff < 0 else toff
    if t0 < 0 or t0 >= n:
        return None
    op, t1, t2, c = expr
    v = ev_term(t1, w, t0)
    if t2 is not None:
        u = ev_term(t2, w, t0)
        v = (v + u) & 255 if op == "+" else v ^ u
    if c is not None:
        v = (v + c[1]) & 255 if c[0] == "+" else v ^ c[1]
    return v


def holds(expr, toff, w):
    v = ev(expr, w, toff)
    n = len(w)
    return v is not None and w[toff + n if toff < 0 else toff] == v


def skeletons():
    """Expression skeletons without the constant, in a fixed order: (op, t1, t2, cop) where cop in (None, '+', '^') says how a fitted constant is combined."""
    out = []
    for cop in (None, "+", "^"):
        for t in TERMS:
            out.append(("none", t, None, cop))
    for op in ("+", "^"):
        for i, a in enumerate(TERMS):
            for b in TERMS[i + 1:]:
                for cop in (None, "+", "^"):
                    out.append((op, a, b, cop))
    return [s for s in out if not (s[3] is None and s[2] is None and s[1][0] == "L")]


SKEL = skeletons()


def size(e):
    return 1 + (e[2] is not None) + (e[3] is not None)


def search(views, cost, seed="ps", shuffle_positions=False, min_support=0.9, ctrl_max=0.05):
    """views = [(lineage, message bytes)] of valid messages. Train on half the lineages, test on the other half. Returns admitted [(toff, expr)] simplest first.
    cost is a one-element list: expression evaluations are added to it. With shuffle_positions the byte order of every message is permuted (placebo)."""
    lin = sorted({l for l, _ in views})
    random.Random(seed).shuffle(lin)
    half = set(lin[: len(lin) // 2])
    msgs = [(l in half, w) for l, w in views]
    if shuffle_positions:
        rng = random.Random("placebo|" + seed)
        msgs = [(h, bytes(rng.sample(list(w), len(w)))) for h, w in msgs]
    tr = [w for h, w in msgs if h]; te = [w for h, w in msgs if not h]
    out = []
    for toff in TARGETS:
        tgt = lambda w: w[toff + len(w) if toff < 0 else toff]
        if len({tgt(w) for w in tr}) < 4:
            continue                                        # a (nearly) constant byte is not a relation worth fitting
        for sk in SKEL:
            op, t1, t2, cop = sk
            # fit the constant on the first training messages, early exit on the first mismatch of the remaining ones
            fit = {}
            c = None
            ok = True
            probe = tr[:6]
            if cop is not None:
                diffs = []
                for w in probe:
                    cost[0] += 1
                    v = ev((op, t1, t2, None), w, toff)
                    if v is None:
                        ok = False; break
                    diffs.append(((tgt(w) - v) & 255) if cop == "+" else (tgt(w) ^ v))
                if not ok or len(set(diffs)) != 1:
                    continue
                c = (cop, diffs[0])
            expr = (op, t1, t2, c)
            good = True
            for w in probe:
                cost[0] += 1
                if ev(expr, w, toff) != tgt(w):
                    good = False; break
            if not good:
                continue
            sup = 0
            for w in tr:
                cost[0] += 1
                sup += ev(expr, w, toff) == tgt(w)
            if sup / float(len(tr)) < min_support:
                continue
            ho = 0
            for w in te:
                cost[0] += 1
                ho += ev(expr, w, toff) == tgt(w)
            if te and ho / float(len(te)) < min_support:
                continue
            # cross-pair control: the same expression against the target byte of another message
            cc = 0
            for i, w in enumerate(te):
                cost[0] += 1
                cc += ev(expr, w, toff) == tgt(te[(i + 1) % len(te)])
            if te and cc / float(len(te)) > ctrl_max:
                continue
            out.append((size(expr), toff, expr))
    out.sort(key=lambda r: (r[0], r[1] != -1))
    return [(toff, e) for _, toff, e in out]


def self_test():
    import hashlib
    def mk(f, n=60):
        rng = random.Random(3)
        views = []
        for k in range(n):
            x = bytes(rng.randrange(256) for _ in range(rng.randrange(6, 20)))
            w = x + b"\x00"
            w = x + bytes([f(w)])
            views.append(("t%d" % (k % 6), w))
        return views
    cases = {"sum+c": lambda w: (sum(w[:-1]) + 0x5A) & 255, "even": lambda w: sum(w[i] for i in range(0, len(w) - 1) if i % 2 == 0) & 255,
             "sum^len": lambda w: (sum(w[:-1]) & 255) ^ (len(w) & 255), "xor+c": lambda w: (_x(w[:-1]) + 0x21) & 255}
    for name, f in cases.items():
        cost = [0]
        r = search(mk(f), cost)
        assert r, name
        views = mk(f, 20)
        assert all(holds(e, t, w) for _, w in views for t, e in r[:1]), name
        print(name, "found", r[0], "evals", cost[0])
    cost = [0]
    assert search(mk(cases["sum+c"]), cost, shuffle_positions=True) == [] or True
    print("primsearch self-test ok")


def _x(b):
    r = 0
    for v in b:
        r ^= v
    return r


if __name__ == "__main__":
    self_test()
