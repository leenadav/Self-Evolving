"""Detection of family-assumption violation (out-of-family targets) by extra charged
verification queries after CERTIFY-EXTEND reports a unique survivor. Deterministic
verification order: unqueried inputs in index order. Exhaustive over the same
out-of-family sample as certify_extend.py (every 97th function not in H)."""
import json, certify_extend as ce
H = set(ce.H); out = {}
targets = [t for t in range(0, 1 << ce.M, 97) if t not in H]
for V in (0, 1, 2, 4, 8, 16):
    det = wrong = q_total = 0
    for t in targets:
        vs = [h for h in ce.H if (h ^ t) & ce.devmask == 0]
        asked = ce.devmask; q = 0
        while len(vs) > 1 and q < 8:
            best, bx = -1, None
            for k in range(ce.M):
                if asked >> k & 1: continue
                c1 = sum(1 for h in vs if h >> k & 1); s = min(c1, len(vs) - c1)
                if s > best: best, bx = s, k
            if best <= 0: break
            asked |= 1 << bx; q += 1; vs = [h for h in vs if (h >> bx & 1) == (t >> bx & 1)]
        v = 0; caught = not vs
        for k in range(ce.M):
            if caught or v >= V: break
            if asked >> k & 1: continue
            asked |= 1 << k; v += 1
            if vs and (vs[0] >> k & 1) != (t >> k & 1): caught = True
        q_total += q + v
        if caught: det += 1
        else: wrong += 1
    out['V=%d' % V] = dict(n=len(targets), violation_detected=det, silent_wrong=wrong, mean_charged_queries=round(q_total / len(targets), 3))
json.dump(out, open('verify_family_violation.json', 'w'), indent=1); print(json.dumps(out))
