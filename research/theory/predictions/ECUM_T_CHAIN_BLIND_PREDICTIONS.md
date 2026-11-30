# E-CUM T-chain: blind predictions, the updated P(SELF cheaper than SHUFFLED), and what a null means (theorist, 30 Nov 2026, written before any taskgen/2 pool, plan seed or T draw exists)

Inputs read: rev 6 and rev 6.1 (V6, approved), the M3 pilot (chain A, `SELECTION_chainA_E1.json`), the #301 gate (`gate_kentries_1.json`), my power notes, and two external studies relayed by the PI (the operator study's H3 and H6; "Experiment 6"). I have seen no taskgen/2 output. Everything below is a prior, not a result. Two claims are kept apart throughout: **(R)** retained knowledge gives a conditional benefit against a strong fresh solver under full accounting (what E-CUM tests), and **(D)** the discovery mechanism improves (M1, M2; not tested here, and nothing below is evidence about it).

## 1. Gates before the chain is read (rev 6 (c), (d0), (d); tier S checks)
- P(V-tests (i) to (iii) and B-V11T pass on the sealed draw without a generator fix): 0.70 (they are tested on public seeds first, so a failure there is a fix, not a void).
- P(headroom H ≥ 0.80 bit on the decisive chain): 0.75. P(functional relatedness gate (d), matched against mismatched ≥ 0.25 bit with lower bound > 0): 0.60.
- P(all three hold, so the chain is TESTED, not NOT TESTED (design or headroom)): 0.45. P(NOT TESTED): 0.55.
- Tier S: P(P0, marginal floor and rule-recovery checks all pass on the sealed draw): 0.45.

## 2. R: SELF against FRESH (the primary H-CUM, tier R)
- P(H-CUM supported | chain TESTED): 0.80, because the pilot's SELF − FRESH was −4.88 bits and the #301 gate's SELF − IRRELEVANT is 1.31 bits at 360 tasks; unconditional: 0.45 × 0.80 = 0.36. P(tested and not supported): 0.09.
- Median SELF − FRESH on the late tasks, if tested: −2.0 bits (90% interval −5 to −0.4); the pilot's −4.88 was on a different generator and its ORACLE arm matched it, so I shrink hard.
- Against DEV-STORE (secondary): priors as in `SECONDARY_PREREG_DEV_STORE.md` §5: SELF cheaper by ≥ 0.56 bit 0.60; within ±0.56 0.30; DEV-STORE cheaper 0.10; these enter no reading.

## 3. SELF against SHUFFLED, and the update the PI asked for
Before the external studies, P(true D2 on tier R ≤ −0.25 bit) = 0.35 (the pilot's D2 was −0.25, se 0.22, and uninformative; the shuffles keep the edit joint intact). The #301 gate's SELF − SHUFFLED (0.78 rank-gain bits, committed seed; a different estimand, so neither is evidence for the other) does not move it. Two independent external nulls (the operator study's randomized valid-cache order and Experiment 6's shuffled experience, both reported as matching the learned arm) lower it. **After: 0.28.** P(true D2 < 0) stays 0.85 (a store with the right pairing is no worse than one without it, up to noise).
- Tier R, H-CUM-2 (descriptive): P(95% interval entirely below 0 at N = 64) = 0.12; P(point estimate below 0) = 0.70; "underpowered, not no effect" is the likely reading.
- Tier S, if tested: P(upper bound of D2 below 0) = 0.35 (down from the 0.5 to 0.95 power of my §6 prior, because of the external nulls and because a bit of information is not a bit of cost); P(Inconclusive) = 0.55; P(a clear null, half-width ≤ 0.56 and the interval inside ±0.56) = 0.10. Unconditional on the tier being valid: 0.45 × 0.35 = 0.16 for a tier S positive.
- "The edit marginal carries it" (SHUFFLED_S − FRESH ≥ 50% of SELF − FRESH): 0.45.

## 4. What a null means for the long-term objective, stated in advance
- **A tier S null** (valid design, all checks passed, half-width ≤ 0.56, interval inside ±0.56): kentries/1 with this accumulation rule does not exploit joint structure even when the generator guarantees at least 0.9 bit of it per task. It would **support (R) as a base-rate / marginal effect and not as structural knowledge**, and it would **not refute the long-term objective and says nothing about (D)**. Consequence for the programme: it stops claiming that this store representation accumulates structure; the next work is a different representation (kjoint/1, plib/1, or a non-store form), not more tasks for this one. A result with half-width above 0.56 is Inconclusive and is **never** relabelled "null" afterwards, and an Inconclusive is never relabelled "underpowered, so probably true".
- **A tier R H-CUM failure on a TESTED chain** (V-tests, headroom and the relatedness gate passed, SELF not cheaper than FRESH): retained knowledge gave no benefit against a strong fresh solver under full accounting on this chain family. It is not reinterpreted as "the chain was too hard" or "the store was too small", because both were gated; (R) is then false for this family and representation, the E-CUM line closes at this family, and (D) stays untested.
- **NOT TESTED (design or headroom)**: neither claim is touched, no threshold is moved afterwards, and the draw is not repeated to get a different answer.
- In every case, a result against SHUFFLED is a statement about this store's use of structure, and a result against FRESH is a statement about (R). Neither is a statement about (D).
