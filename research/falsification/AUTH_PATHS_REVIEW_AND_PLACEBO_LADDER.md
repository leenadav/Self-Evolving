# Falsifier review of AUTHORITATIVE_CERTIFICATION_PATHS (PR #27, 93c3dfa, D-036); locked scoring; placebo-placement ladder

Document review plus a dry run on existing local data. **No contract check applied** to any L1 statement. Any claim from this track is a claim about benign traffic under printed assumptions, labelled **mechanism-bound under named assumptions**, never `verified`.

## 1. Review: accepted with amendments P1-P7
The arithmetic of section 1 checks (theta = log2(2R/eps): 10.97 bits at R = 1, eps = 1e-3; 27.4 at R = 90, eps = 1e-6; per-rule 5.6e-9 at R = 90, eps = 1e-6). The decomposition into structural collisions (enumerable) and random collisions (2^-k by algebra) is the right split, and so is the ordering (a) > (d) > (b) > (c) > (e). Amendments:

**P1. A_a2 is not testable at the claimed level; the label must say so.** The enumeration assumption ("no non-target lineage implements the same check at the same placement") can be verified only for the lineages that are listed and sampled. For unseen lineages the Good-Turing missing-mass bound at 179 clusters is about N1/N + O(1/sqrt(N)), i.e. of order 1e-2 to 5e-3, seven orders above 5.6e-9. So the certificate cannot say "unseen structural-collision mass <= eps/(2R)"; it says "no listed lineage collides, and the unseen-lineage term is an assumption audited in shadow". The label prints: **"structural-collision mass of unseen lineages not bounded statistically"**. This is the real difference between mechanism-bound and verified, and it is why the L1 audit and the one-hit demotion of section 5 are required, not optional.
**P2. The placebo ladder as written tests only A_a1 (alignment independence), not A_a2.** Placebo alignments measure whether the check holds by accident at the wrong place. Structural collisions are at the *right* place in *other* protocols. Add a second ladder, the **true-placement ladder** (section 3): evaluate the check at the rule's exact placement on every message of its stratum, per lineage, and compare with 2^-j. Resolution is by independent lineage (about 179), so it reaches about 7 bits and detects only gross structural sharing; it never certifies 2^-32.
**P3. "2e4 placebo trials from 179 clusters" overstates independence.** Overlapping alignments and near-duplicate messages are dependent. Use distinct content only (key = covered bytes + field bytes), count trials after that dedup, and report the effective depth as j_max with T*2^-j_max >= 10; see the dry run (T = 2.3e5 distinct trials at an 8-byte coverage gives a resolvable depth of about 14 bits at the trial level, about 8-10 bits after discounting dependence).
**P4. K-A1 needs one reading.** "k >= 28, or k >= 16 and at least 2 fresh rare blocks left at the chosen R and eps" is scored at **both** (1e-6, R = 10) and (1e-4, R = 10), never at the more favourable of the two; K-AUTH is scored at (1e-6, R = 10) as the theorist says, and the (1e-4, R = 10) result is reported beside it.
**P5. Censuses are agent-authored reading, not data.** E0-I, E0-D, E0-G entries carry the spec section they cite. I will verify a hash-chosen sample of 10 entries per census against the primary specification text (not memory); 2 or more wrong entries in a sample return that census. Counts are reported as "entries supported by a cited spec section" and "unverified" separately.
**P6. (c) and (e) cannot carry a claim.** Agreed as the theorist ranks them; I add that any composite claim needs the independence of R_str given R_emp tested on the hard negatives, which is a Q6-type test with F_V-level power (only gross dependence is detectable).
**P7. P4 monitor.** One hit demotes. The false-demotion rate is bounded by N * (true p), so one hit on a labelled non-target unit is, as the theorist says, strong evidence that an assumption failed; the incident report must name which of A_a1, A_a2, A_a3, A_a4 failed before any re-promotion.

## 2. What I will score (locked before any census result)
- **K-A1, K-D1, K-B1** with the definitions in the theorist's text, read per P4; I count only entries with a cited spec section (P5).
- **K-A2** on the two ladders of section 3, using the factor-3 band (observed/expected outside [1/3, 3]) at j in 4..10, after the degenerate-content screen below, and requiring expected count >= 10 at each j used.
- **K-AUTH** at (1e-6, R = 10), plus the (1e-4, R = 10) readout.
- Not scored here: any adversarial claim (A_a4); any statement about protocols outside the 40-sample.
Each positive finding carries "mechanism-bound under named assumptions", the assumption list, and P1's sentence.

## 3. Placebo-placement ladder (design)
**Population.** All natural S6 messages (class N), reported alone; the released loopback first messages (class L) and the Wireshark test batch (class D) reported separately, never pooled. Messages that are identical over the covered range and the field are one trial.
**Placebo ladder (A_a1).** For each algorithm in the census (algorithm, coverage length n, field width k, byte order, init and final-xor fixed by the spec): for every alignment a in every message, trial = (covered bytes [a, a+n), the next k bytes); statistic = the number of matching low-order bits j' of the field against the check value; for j = 1..k count trials with j' >= j and compare with T * 2^-j. Exactness: Poisson interval at expected count >= 10; factor-3 deviations count as K-A2 hits at j in 4..10.
**Degenerate-content screen (A_a3).** Drop trials whose covered range is entirely one repeated byte or that equals the previous trial's coverage shifted by one (run-lengths of 8 or more); report how many were dropped.
**True-placement ladder (A_a2).** For a rule at fixed placement f: for every message of its stratum and transport, evaluate the check at exactly that placement; report passes by lineage (cluster) and the pass rate for j = 1..7 against 2^-j. A pass at j >= 8 in any non-target lineage is a **structural collision**: list it; it blocks the rule unless the lineage is excluded by enumeration (and then A_a2 names it).
**Dependence guard.** Report the effective number of independent trials as the number of distinct clusters for the true-placement ladder and as distinct (covered, field) pairs for the placebo ladder; do not claim depth beyond the j at which expected count falls below 10.

## 4. Dry run on existing local data (exploratory, not a result)
CRC-16/DNP (8-byte coverage, 2-byte field) and CRC-32 (zlib, 8-byte coverage, 4-byte field), every alignment, distinct (covered, field) pairs; observed / expected count of trials whose first j check bits match.
| algorithm, population | trials T | j = 4 | j = 8 | j = 10 | j = 12 | j = 14 | j = 16 |
|---|---|---|---|---|---|---|---|
| CRC-16/DNP, S6 natural | 230 122 | 14441 / 14383 | 964 / 899 | 234 / 225 | 70 / 56 | 19 / 14 | **10 / 3.5** |
| CRC-16/DNP, Wireshark test (D) | 216 468 | 13365 / 13529 | 820 / 846 | 214 / 211 | 53 / 53 | 12 / 13 | 6 / 3.3 |
| CRC-16/DNP, loopback (L) | 4 058 | 274 / 254 | 17 / 16 | 6 / 4.0 | 1 / 1.0 | 0 / 0.2 | 0 / 0.1 |
| CRC-32, S6 natural | 239 298 | 14839 / 14956 | 938 / 935 | 240 / 234 | 57 / 58 | 11 / 15 | 3 / 3.7 |
| CRC-32, Wireshark test (D) | 245 391 | 15528 / 15337 | 928 / 959 | 258 / 240 | 65 / 60 | 17 / 15 | 5 / 3.7 |
In the K-A2 band (j = 4..10) every ratio is within 1.07 of 1. At depth the S6 CRC-16 row shows 10 observed against 3.5 expected at j = 16 (2.9x, Poisson tail about 0.005, outside the j <= 10 band and with dependent trials, so only a flag to re-run with the degenerate screen). This shows the machinery and the resolvable depth (about 8-10 bits after dependence discounting); it does not test the true-placement ladder, which needs the census protocols' actual placements, and says nothing about 2^-32.

## 5. Design requests
1. Census authors: for each entry give algorithm parameters exactly (polynomial, init, reflect, final xor, byte order, coverage, field placement) so the ladders can be run mechanically, and the unseen-lineage assumption in P1's wording.
2. Engine lane (if (a) proceeds): a bounded checksum primitive; its own test vectors from the spec.
3. No new traffic is needed for the ladders: S6 (class N), released loopback (class L), Wireshark test batch (class D) are enough for the placebo ladder; the true-placement ladder needs the placements from the census.
