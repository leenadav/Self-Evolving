# F-10 C4: independent check of the RANGE certificate (falsifier)

Date: 2026-11-28. Code checked: PR #7 head dce4891 (`transferx/learner.py`, `uniform_bits`, `accepts`, variants v4b/v4c). Result: **PASS**.

Claim under test: for every template the learner can emit, P(accept | uniform random bytes, any fixed length) <= 2^-uniform_bits(template), with a RANGE segment worth 8 - log2(hi - lo + 1) bits.

My check does not reuse the engineer's validation tool, its model list or its matcher. Scripts: `tools/c4_check/` (my_c4.py parts 1-2, part3.py, helper c4lib.py).

| Part | What | Result |
|---|---|---|
| 1 | Every 1- and 2-slot model from my own grammar (4 constants, 21 ranges over edge values {0,1,2,100,254,255}, 1 variable byte, 10 length fields), tested on all 256^1 and 256^2 strings | 1,368 model-length cases, 0 violations; 1,154 are exactly tight |
| 2 | Random 3-slot models, all 256^3 strings | 250 models, 0 violations |
| 3 | 2,904 certified, RANGE-bearing models actually returned by `learner.learn` (v4b and v4c) on 11 dev families (n = 2, 3, 4, 6, 40 draws each) and 800 synthetic low-entropy samples | 0 tiling failures, 0 bit-identity failures, minimum certified bits 20.0 (above 19.93); 2e6 uniform strings per model gave at most 4 acceptances (bound 2000) |
| x | learner.accepts vs my matcher on 15,000 strings | 0 mismatches |

Part 3 relies on the segments of a fitted model covering disjoint bytes (checked: segment widths sum to the window), so acceptance probability is the product of per-segment probabilities, each verified by enumeration over its own byte values. Length fields of width 4 are covered by the structural argument (one satisfying value per length) rather than enumeration.

Limits: window <= 24 only; a longer window (Phase F proposal F8) needs the check repeated, since long LEN offsets and many RANGE segments change the cases. The certificate is the uniform-null one (F-1). It says nothing about the frequency null (F-11 C1) or look-alike traffic; those are separate.
