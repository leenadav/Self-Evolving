# L1 learner (LEARNER_L1_SPEC rev 2, D-032/D-034), implementation and dev run

Author: Sonnet 3 (Experimental Engineer). Experimental code, no authoritative path, Python 3 stdlib. `learner.py` implements P1-P6, the risk score of section 4, the risk buckets and weights of rev 2 section 10, the reach table
(counts only) and the hashed list. `test_learner.py` (5 tests, `python3 -B -m unittest -q test_learner`) checks: a clean rule survives and a hit-prone one is cut, deterministic list and weights hashes, the reach cap removes unreachable rungs,
near-miss cut, weights sum to M with buckets in thirds, and **changing the content of V units does not change the list** (only their count enters the reach table).

## Frozen reading of the spec where it was ambiguous (the falsifier and theory may overrule before the real run)
1. **Atoms** come from the description fields of the message (const, enum, mask, range, length_of); `any`, `from_end` and floating `window` atoms constrain nothing at a fixed offset and are skipped.
2. **Rarity** = number of S_learn negatives (other label, DPI-labelled) matching the atom, among all S_learn flows of the stratum (shorter messages count as non-matches). Ladder: rarest first, ties by offset.
3. **Reach (P3)** = share of S_learn units whose first message reaches the rung's extent, times the count of V units of the stratum (count only), must be at least N_req = 60.
4. **Near miss** = negatives with exactly one mismatching byte over the rung's const bytes (typed atoms count as one unit each); more than 1 near miss cuts the rung.
5. **Frequent-cell share** = share of rung atoms whose negative frequency is at least 2^-8; at least 0.5 cuts. **Header screen**: header atoms (ending within the first 4 bytes) whose joint values among negatives number at most 16 cut the rung unless it has at least 2 rare atoms beyond the header.
6. **Risk score** p-hat = 1 - prod(1 - q), adjacent atoms merged into one cell (joint frequency, no double count), q = Wilson upper 95 % bound of the cell's negative frequency, floored at 2^-8 for header cells and for cells where one value holds at least 2^-4 of the negatives. A ranking score, never printed as a probability.
7. **P5**: best S = 1 - p-hat, ties to the smaller extent, then the margin rung (next rarer atom) when it also survives. **P6**: one rule per (protocol, stratum) (best message alternative), M_s = min(30, protocols with a surviving rule).
8. **Buckets**: lowest third of p-hat w = 1.5, middle 1.0, highest 0.5, rescaled to sum M_s; `weights.json` is the input of the D2 weighted e-BH (`Config.Weights`). List and weights are hashed together with the config (`LIST_HASH.txt`); K-P3 and K-P7 are hash checks.
9. Labelled negatives are flows labelled by the DPI labeller only (own family excluded). Spec negatives (pruning half) and engine-fixture negatives are not available to me here and are **not used** in the dev run; the real run adds them (the code reads one more flows file in the same format).

## Dev run (public nDPI captures; S_learn = frozen partition, unit = capture file; NOT blind, no rho is computed)
`dev_run/` holds the candidates, weights, descriptions and hashes. List sha256 `8f49cd7995e04bd430ec1aa400cff617e8a072007800749fca7f37a3119d03e1`, weights sha256 `e10daef7bf062509d96635c4478817d020fe1f80592ba7252e79b9feede222c6`. Certification units (counts only): TCP 177, UDP 128.
Stratum | protocols described | with a surviving reachable rung (M_s) | rungs cut by hits | near miss | frequent cell | reach | header
---|---|---|---|---|---|---|---
tcp-c2s | 25 | 13 | 8 | 21 | 3 | 0 | 0
udp-c2s | 22 | 5 | 24 | 14 | 1 | 0 | 0

- **K-P5 (reach cap removes more than half)**: not triggered by P3 on this corpus (0 rungs cut for reach: dev first messages are long enough for the shallow rungs, and N_cert is large). But 12 of 25 TCP and 17 of 22 UDP protocols end with **no surviving rung** because of hits, near misses and frequent cells (UDP: 77 %), which is the same information limit the oracle track found: first-message constants of many protocols are shared with other traffic. M_s = 5 for UDP is below the M_s >= 8 that T-LP1 needs for the rho test: **the UDP stratum cannot support a rho test with this description set**.
- s2c is not covered: the dev corpus keeps the client-to-server first message only.
- Nothing here is blind: the author has seen the H-7 hit list and the oracle descriptions; the dev run is a plausibility check of the mechanics (T-LP3-style checks belong to the falsifier on the test half of spec negatives).
- Not done: T-LP2 ablation outputs (the code records `jmin`, the chosen rung, the margin flag and `jmax` per candidate, so the three ladders can be emitted on request), the fitted-logistic secondary (H-LP2, needs >= 100 blind hit outcomes), s2c.
