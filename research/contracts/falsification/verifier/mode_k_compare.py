#!/usr/bin/env python3
"""Mode K comparison (AMENDMENT_V5_K_MODE_DRAFT.md), logic only, Python 3.9, standard library.
Inputs are answer maps unit_id -> family string or None (None = not identified), for R (reference), T (received tree), C (candidate).
Returns (verdict, reasons, counts). Resource and crash checks are the caller's, as in v5. --self-test runs the planted-defect control."""
import random, sys

FLOOR = 0.995

def compare(R, T, C):
    if set(R) != set(T) or set(R) != set(C):
        return 'REJECT', ['unit sets differ'], {}
    F = {u for u in R if R[u] != T[u]}
    base = [u for u in R if u not in F]
    cnt = dict(units=len(R), flipped=len(F), identified_T=0, lost=0, wrong_relabel=0, new_ident=0, gain=0, wrong_gain=0)
    for u in base:
        if T[u] is not None:
            cnt['identified_T'] += 1
            if C[u] is None: cnt['lost'] += 1
            elif C[u] != T[u]: cnt['wrong_relabel'] += 1
        elif C[u] is not None:
            cnt['new_ident'] += 1                 # T and R both leave it unidentified
    for u in F:
        if C[u] == R[u] and R[u] is not None: cnt['gain'] += 1
        elif C[u] == T[u]: pass                   # unchanged on a flipped unit: no gain
        elif C[u] is not None and C[u] != R[u]: cnt['wrong_gain'] += 1
        elif C[u] is None and T[u] is not None: cnt['lost'] += 1  # candidate drops what T identified
        elif C[u] is not None and R[u] is None: cnt['new_ident'] += 1
    why = []
    ret = (cnt['identified_T'] - cnt['wrong_relabel'] - cnt['lost']) / cnt['identified_T'] if cnt['identified_T'] else 0
    if cnt['identified_T'] == 0: why.append('no identified units to retain')
    if ret < FLOOR: why.append('retention %.4f < %s' % (ret, FLOOR))
    if cnt['wrong_relabel']: why.append('wrong_relabel=%d' % cnt['wrong_relabel'])
    if cnt['wrong_gain']: why.append('wrong_gain=%d' % cnt['wrong_gain'])
    if cnt['new_ident']: why.append('new_identification=%d' % cnt['new_ident'])
    if cnt['gain'] < 1: why.append('no gain')
    return ('REJECT' if why else 'ACCEPT'), why, cnt

def selftest():
    rnd = random.Random(20261129)
    fams = ['a', 'b', 'c', 'd']
    ok = True; counts = {}
    def world():
        n = 4000; R = {}; T = {}
        for i in range(n):
            f = rnd.choice(fams + [None, None])
            R[i] = f; T[i] = f
        F = rnd.sample(range(n), 120)
        for i in F:
            R[i] = rnd.choice(fams); T[i] = rnd.choice([None, 'x'])   # knocked out: unknown or a different family
            if R[i] == T[i]: R[i] = 'a'
        return R, T, set(F)
    def run(kind, want, reps=40):
        nonlocal ok
        bad = 0
        for _ in range(reps):
            R, T, F = world()
            C = dict(R)                                 # the perfect restoration
            ids = [u for u in R if u not in F and T[u] is not None]
            nid = [u for u in R if u not in F and T[u] is None]
            Fl = sorted(F)
            if kind == 'restore': pass
            elif kind == 'partial_gain':
                for u in Fl[1:]: C[u] = T[u]
            elif kind == 'no_gain':
                for u in Fl: C[u] = T[u]
            elif kind == 'lose_one_pct':
                for u in rnd.sample(ids, max(1, len(ids)//100 + 2)): C[u] = None
            elif kind == 'lose_below_floor_ok':         # lose strictly fewer than 0.5%: still accepted
                for u in rnd.sample(ids, max(0, len(ids)//300)): C[u] = None
            elif kind == 'wrong_relabel':
                u = rnd.choice(ids); C[u] = 'zz'
            elif kind == 'new_ident':
                u = rnd.choice(nid); C[u] = 'a'
            elif kind == 'wrong_gain':
                u = rnd.choice(Fl); C[u] = 'zz'
            elif kind == 'gain_but_wrong_elsewhere':
                u = rnd.choice(Fl[1:]); C[u] = 'zz'
            elif kind == 'identify_everything':
                for u in R: C[u] = C[u] if C[u] is not None else 'a'
            elif kind == 'T_itself':
                C = dict(T)
            elif kind == 'unit_set_changed':
                del C[rnd.choice(list(C))]
            elif kind == 'drop_flipped':
                for u in Fl: C[u] = None
            v = compare(R, T, C)[0]
            if v != want: bad += 1
        counts[kind] = (want, reps - bad, reps)
        if bad: ok = False
    rej = ['no_gain', 'lose_one_pct', 'wrong_relabel', 'new_ident', 'wrong_gain', 'gain_but_wrong_elsewhere', 'identify_everything', 'T_itself', 'unit_set_changed', 'drop_flipped']
    acc = ['restore', 'partial_gain', 'lose_below_floor_ok']
    for k in rej: run(k, 'REJECT')
    for k in acc: run(k, 'ACCEPT')
    for k, (w, g, n) in counts.items(): print('%-26s want %-6s agree %d/%d' % (k, w, g, n))
    print('mode K self-test:', 'ok' if ok else 'FAILED'); return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(selftest() if '--self-test' in sys.argv else 2)
