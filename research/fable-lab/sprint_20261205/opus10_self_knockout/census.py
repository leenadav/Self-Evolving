#!/usr/bin/env python3
"""Site-wise identifiability census of bound constants over the 40 world programs (engine view: own program
P, reference R = P's outputs on dev inputs X). Also per-delta reach/selection effect of self-planted tightenings."""
import json, random, sys
from collections import Counter
import selfko as S
out = {'le': Counter(), 'lenge': Counter(), 'per_delta': {}}
if 'flat' in sys.argv: S.NICE[:] = list(range(10, 241))
pdl = {d: Counter() for d in (1, 4, 16, 40)}
for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 40):
    rng = random.Random(1000 + seed); P = S.gen_program(rng); X = S.gen_inputs(rng, P)
    R = [S.run(P, x) for x in X]
    for name in sorted(P['parsers']):
        for j, g in enumerate(P['parsers'][name]):
            if g[0] not in ('le', 'lenge'): continue
            C = S.constraints(P, X, R, (name, j)); c = g[-1]; k = out[g[0]]; k['sites'] += 1
            assert C['lo'] <= c <= C['hi'], (g, C)          # Lemma 1 check: truth inside consistent interval
            k['width0'] += C['hi'] == C['lo']
            for rule in S.RULES: k['rule_exact_' + rule] += S.pick(rule, C, P, (name, j)) == c
            k['unconstrained'] += (C['lo'] == 0 and C['hi'] == (255 if g[0] == 'le' else 64))
            if g[0] == 'le':
                for d in pdl:
                    if c - d < 0: continue
                    Q = S.plant(P, 'tighten_le', (name, j), d); pdl[d]['planted'] += 1
                    if S.gap(Q, X, R):
                        pdl[d]['observed'] += 1
                        r = S.repair(Q, X, R, 'tight'); pdl[d]['tight_exact'] += r['status'] == 'pass' and S.same(r['Q'], P)
                        r = S.repair(Q, X, R, 'nice'); pdl[d]['nice_exact'] += r['status'] == 'pass' and S.same(r['Q'], P)
out['per_delta'] = {d: dict(c) for d, c in pdl.items()}
out['le'] = dict(out['le']); out['lenge'] = dict(out['lenge'])
print(json.dumps(out, indent=1))
