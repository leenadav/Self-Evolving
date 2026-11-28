# L1 learner (LEARNER_L1_SPEC rev 2 + D-036 rulings), implementation and dev run

Author: Sonnet 3 (Experimental Engineer). Experimental code, no authoritative path, Python 3 stdlib. `learner.py` implements P1-P6, the risk score of section 4, the risk buckets and weights of rev 2 section 10, the reach table
(counts only) and the hashed list. `test_learner.py` (8 tests, `python3 -B -m unittest -q test_learner`) checks: a clean rule survives and a hit-prone one is cut, deterministic list and weights hashes, the reach cap removes unreachable rungs,
near-miss cut, weights sum to M with buckets in thirds, and **changing the content of V units does not change the list** (only their count enters the reach table).

## Reading of the spec, with the D-036 rulings applied (theory confirmed items 1, 5, 6, 8, 9 and corrected 2, 3, 4, 7)
1. **Atoms** come from the description fields of the message (const, enum, mask, range, length_of); `any`, `from_end` and floating `window` atoms constrain nothing at a fixed offset and are skipped.
2. **Rarity** (D-036 corrected) = frequency among S_learn negatives that **reach the atom's position** (eligible negatives), other label, DPI-labelled. Fewer than 30 eligible: Wilson upper limit and the rung is 'thin'. Ladder: rarest first, ties by offset.
3. **Reach (P3)** = share of S_learn units whose first message reaches the rung's extent, times N_cert, at least N_req = 60. **Real run: N_cert must be the falsifier's cluster units eligible for the extent (`--ncert-tcp`, `--ncert-udp`), not capture files**; the dev counts (TCP 177, UDP 128) are lineage-inflated.
4. **Near miss** = negatives with exactly one mismatching byte over the rung's const bytes (typed atoms count as one), counted as **distinct units** (D-036), not flows; more than 1 cuts the rung.
5. **Frequent-cell share** = share of rung atoms whose negative frequency is at least 2^-8; at least 0.5 cuts. **Header screen**: header atoms (ending within the first 4 bytes) whose joint values among negatives number at most 16 cut the rung unless it has at least 2 rare atoms beyond the header.
6. **Risk score** p-hat = 1 - prod(1 - q), adjacent atoms merged into one cell (joint frequency, no double count), q = Wilson upper 95 % bound of the cell's negative frequency, floored at 2^-8 for header cells and for cells where one value holds at least 2^-4 of the negatives. A ranking score, never printed as a probability.
7. **P5** (D-036 corrected): j_min = smallest surviving reachable rung, plus the margin rung j_min+1 when it also survives and is reachable; S = 1 - p-hat of the proposed rung only ranks protocols for the M_s cut (**P6**: one rule per protocol and stratum, M_s = min(30, protocols with a surviving rule)).
8. **Buckets**: lowest third of p-hat w = 1.5, middle 1.0, highest 0.5, rescaled to sum M_s; `weights.json` is the input of the D2 weighted e-BH (`Config.Weights`). List and weights are hashed together with the config (`LIST_HASH.txt`); K-P3 and K-P7 are hash checks.
9. Labelled negatives are flows labelled by the DPI labeller only (own family excluded). Spec negatives (pruning half) and engine-fixture negatives are not available to me here and are **not used** in the dev run; the real run adds them (the code reads one more flows file in the same format). Warning (D-036): certification counts unlabelled fires as hits, so the real rho is expected below what the dev run suggests.

## Dev run (public nDPI captures; S_learn = frozen partition, unit = capture file; NOT blind, no rho is computed)
`dev_run/` holds the candidates, weights, descriptions and hashes. List sha256 `aaf59a00075680dae75d2d8ed17682a019d186c6daa04a063b2e7d1070cad587`, weights sha256 `e10daef7bf062509d96635c4478817d020fe1f80592ba7252e79b9feede222c6`. Certification units (counts only): TCP 177, UDP 128.
Stratum | protocols described | with a surviving reachable rung (M_s) | rungs cut by hits | near miss | frequent cell | reach | header
---|---|---|---|---|---|---|---
tcp-c2s | 25 | 13 | 8 | 21 | 3 | 0 | 0
udp-c2s | 22 | 5 | 24 | 14 | 1 | 0 | 0

- **K-P5 (reach cap removes more than half)**: not triggered by P3 on this corpus (0 rungs cut for reach: dev first messages are long enough for the shallow rungs, and N_cert is large). But 12 of 25 TCP and 17 of 22 UDP protocols end with **no surviving rung** because of hits, near misses and frequent cells (UDP: 77 %), which is the same information limit the oracle track found: first-message constants of many protocols are shared with other traffic. M_s = 5 for UDP is below the M_s >= 8 that T-LP1 needs for the rho test: **the UDP stratum cannot support a rho test with this description set**.
- s2c is not covered: the dev corpus keeps the client-to-server first message only.
- Nothing here is blind: the author has seen the H-7 hit list and the oracle descriptions; the dev run is a plausibility check of the mechanics (T-LP3-style checks belong to the falsifier on the test half of spec negatives).
- Not done: T-LP2 ablation outputs (the code records `jmin`, the chosen rung, the margin flag and `jmax` per candidate, so the three ladders can be emitted on request), the fitted-logistic secondary (H-LP2, needs >= 100 blind hit outcomes), s2c.


## Rulings applied (D-036) and readout
UDP: M_s = 5 < 8, so **no rho and no limits for UDP**; hit counts only. TCP M_s = 13 >= 8 is testable but a non-kill is not support (effective n = 13). Weights are informative only for M_s >= 6 (the output carries `weights_informative`; below that the weighted e-BH reduces to e-BH). Yield ceiling for the GO bar P >= 8: 13 + 5 = 18 candidates (`yield_ceiling`). The survival fraction (TCP 13/25, UDP 5/22) is reported as a result, not a kill.
