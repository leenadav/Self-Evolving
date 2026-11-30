# E-CUM harm stop: false-stop and miss probabilities (theorist draft, not a registered text)

Rule (PREREG_E_CUM section 5): after each completed cycle j >= 2, stop a chain if the one-sided 95% lower bound (family bootstrap) of the mean of D_t = log2 cost_SELF - log2 cost_FRESH over that cycle's 32 tasks exceeds 1 bit. Cost is the uncharged query count.

## 1. False stop: exactly 0 while the guard holds (not 5%)
The store-first interleave gives D_t <= log2(2r/r) = 1 pointwise. A percentile-bootstrap lower bound of the mean cannot exceed the largest resampled mean, and every resampled mean is <= max D_t <= 1. So **P(stop | guard holds) = 0, for any number of looks, any family clustering, any sigma**; the multiple looks spend no alpha (this is why section 5 can say the stop does not spend H-CUM's alpha). A normal model would give about 0.05 at mean 1 exactly; the bound removes even that. `harmstop_power.py --self-test` checks the bootstrap claim on 300 random bounded draws. **Conditions (CF):** FRESH's cost is the cold-half cost r of the same interleave run, bit-identical (same task, seed, deterministic solver), else the claim is "small", not 0; the bound is the plain percentile bound (BCa, studentized or normal bounds can exceed max D); D > 1 is tested as the exact integer comparison cost_SELF > 2·cost_FRESH; the cap Q is per arm-run, so a task censored in both arms gives D = 0, D ≤ 1 holds and D ≥ −log2 Q. Caveat: it needs D computed on uncharged queries with the interleave actually implemented; the audit of section 1 (cost <= 2r on every development task) is what licenses it.

## 2. Miss: the stop is a breach alarm, so it sees only means above 1 bit
Per-look stop probability p at n = 32 (normal model, DE = family design effect):

| sigma, DE | mu = 1.2 | 1.5 | 2.0 | 3.0 | mean needed for p = 0.8 |
|---|---|---|---|---|---|
| 1, 1 | 0.30 | 0.88 | 1.00 | 1.00 | 1.44 |
| 2, 1 | 0.14 | 0.41 | 0.88 | 1.00 | 1.88 |
| 3, 1 | 0.10 | 0.24 | 0.60 | 0.98 | 2.32 |
| 2, 2 | 0.11 | 0.26 | 0.64 | 0.99 | 2.24 |
| 3, 2 | 0.08 | 0.16 | 0.38 | 0.85 | 2.86 |

Reading: **any real harm up to 1 bit is by design never detected** (it is not harm by the registered definition); a breach of the guard is detected within one cycle if the true mean is about 1.4 to 2.9 bits above FRESH, depending on sigma and DE.

## 3. Cycles to detect (looks are after cycles 2..K; K = 4, 5, 6 cycles = 128, 160, 192 tasks, so 3, 4, 5 looks)
Cumulative P(stop at some look) for mean 1.5, sigma 2, DE 1: 0.79 / 0.88 / 0.93. For DE 2: 0.59 / 0.70 / 0.78. Mean 2.0, sigma 2, DE 2: 0.95 / 0.98 / 0.99. Mean 1.2, sigma 3, DE 2: 0.23 / 0.30 / 0.36 (a mild breach is mostly missed). A stop only takes effect for the next cycle, so a breach always costs at least the cycle in which it appeared (cycle 1 has an empty store, so no harm there).

## 4. What this means for the registration
- The stop can never create a false "harm" reading: a chain with a stop has, by the proof, a real breach (a bug in the guard or the audit), so the registered consequence (H-CUM not supported for that chain, later cycles run as FRESH) is safe.
- Do not read "no stop fired" as "no harm". It means the mean excess was below about 1.4 to 2.9 bits. Harm between 0 and 1 bit is bounded by the guard, and that is reported by the per-layer M11 rule (mean D <= +0.1), not by the stop.
- The T supply (250 in-space of 640) fixes K at 4 to 6 cycles, so the stop has 3 to 5 looks; below K = 4 there would be fewer than 3 looks and the cumulative detection figures above would drop (K = 3: 2 looks).
- Model limits: normal approximation for the miss side, family correlation as a design effect, and D bounded by log2 Q (about 11 bits) which makes the true tails lighter than normal. No simulation of the actual solver was run.
