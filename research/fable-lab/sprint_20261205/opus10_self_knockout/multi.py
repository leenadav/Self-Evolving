#!/usr/bin/env python3
"""OPEN-item probe: two simultaneous hidden faults (outside the single-site hypothesis class).
Iterative repair: accept a candidate if it strictly shrinks the gap without new failures; strict claim
(exact iff site-local consistent set is a singleton) per accepted edit. Is the strict claim still sound?"""
import json, random, sys
from collections import Counter
import selfko as S
T = Counter()
for seed in range(40):
    rng = random.Random(1000 + seed); P0 = S.gen_program(rng); X = S.gen_inputs(rng, P0); Y = [S.run(P0, x) for x in X]
    r2 = random.Random(9000 + seed)
    for trial in range(5):
        c1, c2 = r2.choice(S.CLASSES), r2.choice(S.CLASSES)
        s1 = r2.choice(S.sites(P0, c1)) if S.sites(P0, c1) else None; s2 = r2.choice(S.sites(P0, c2)) if S.sites(P0, c2) else None
        if not s1 or not s2 or s1 == s2: continue
        d = lambda c: {'tighten_le': r2.randint(1, 40), 'tighten_len': r2.randint(1, 4), 'const': r2.randint(1, 255), 'set_remove': r2.randint(0, 4), 'unregister': 0}[c]
        Pb = S.plant(S.plant(P0, c1, s1, d(c1)), c2, s2, d(c2))
        if S.same(Pb, P0): continue
        G = S.gap(Pb, X, Y); T['pairs'] += 1
        if not G: T['unobserved'] += 1; continue
        T['observed'] += 1; P = Pb; claims = []; edited = []
        for it in range(4):
            G = set(S.gap(P, X, Y))
            if not G: break
            acc = None
            for site in S.localize(P, X, Y, sorted(G))[:8]:
                Q, info = S.propose(P, X, Y, site, 'tight')
                if Q is None: continue
                T['checks'] += 1; G2 = set(S.gap(Q, X, Y))
                if G2 < G: acc = (Q, info.get('width', 0)); edited.append(site); break
            if not acc: break
            P = acc[0]; claims.append(acc[1] == 0)
        closed = not S.gap(P, X, Y); exact = S.same(P, P0)
        T['closed'] += closed; T['exact'] += closed and exact
        allclaim = closed and claims and all(claims)
        T['strict_claims_exact'] += bool(allclaim)
        T['FALSE_strict_exact'] += bool(allclaim and not exact)
        def site_ok(st):
            if st[0] == 'dispatch': return P['dispatch'].get(st[1], []) == P0['dispatch'].get(st[1], [])
            return P['parsers'][st[0]][st[1]] == P0['parsers'][st[0]][st[1]]
        sx = all(site_ok(st) for st in edited)
        T['FALSE_strict_site_exact'] += bool(allclaim and not sx)
        T['false_due_to_latent_unrepaired_fault'] += bool(allclaim and sx and not exact)
        T['edits_1_only_closed_gap'] += bool(closed and len(edited) == 1)
print(json.dumps(dict(T), indent=1))
