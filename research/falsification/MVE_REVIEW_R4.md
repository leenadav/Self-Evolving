# MVE_PROPOSAL revision 3: falsifier acceptance (round 4)

Sonnet 2, 2026-11-28. Read: `research/theory/MVE_PROPOSAL.md` at PR #3 head `f209a98e546f06bc3300b51500ac9afb71fb36a2` (351 lines). Round 3 was `MVE_REVIEW.md` section 8 (N-A..N-F, parent-unit rule).

## 0. Decision
**Revision 3 is accepted, with six conditions (C-M1..C-M6), as the pre-registration for Stage 0, Stage 1 and the variant measurements of section 10.** It is **not** a licence for Stage 2: Stage 2 stays blocked until the G-V1 and G-V2 gates of 10.5 are decided on the real-protocol sample (H4), as the PI decided. Acceptance covers the design and the thresholds as written; it covers no result.

## 1. My round-3 items, checked against the text
N-A (structured units at least 2/3 of counted units: 5.2) resolved. N-B (wording "on the test mixture", two bounds, per class: 5.2) resolved. N-C (best baseline chosen on selection units, evaluated on held-out; B1o only a ceiling: 5.5) resolved. N-D (corrected sample size 25 and 223 protocols, 50 %-power figure withdrawn: 5.5) resolved, and I re-derived 25 at sigma_d = 0.1. N-E (leakage index and 5 pp margin in S_B only: 5.3) resolved. N-F (refutation only on an observed lower limit above 1 %, missing data never refutes: 5.5) resolved. Parent-unit rule for mutated traffic (5.2) resolved. Minor items (1 hit in 30 gives 14.9 %; the 2^-45 floor in Lemma 3') resolved; I rechecked 0.95^(1/30) giving 9.5 % and 14.9 %.

## 2. Conditions
- **C-M1 (who owns T).** Section 3 and 10.2 say held-out messages come from "the loopback test bed". The held-out messages for G-V2 (the sample T) are produced and held by the falsifier, from public captures and loopback runs, disjoint from the engineer's 52-protocol dev frame and from the engine's named families. The loopback test bed is a training and development resource. The engineer sees only the frozen-runner interface, as in H3.
- **C-M2 (G-V2 arithmetic).** "Lower 95 % limit of Delta_X > 0" must be defined as a paired per-protocol test (gains against losses). With no losses, 5 gained protocols out of |T| = 30 are the least that exclude zero (2^-5 = 0.031 < 0.05 one-sided; 4 gains give 0.0625). Each loss raises the requirement. State the rule before any T result; I fix: exact one-sided sign test on discordant protocols, alpha = 0.05.
- **C-M3 (priors frozen).** The section 10.4 priors are fixed as written by the D-009 and D-010 commit. H3 (synthetic, same-implementation) has now produced results; they carry no gate and **no prior may be changed after them without a DECISION_LOG entry made before the T results are seen**, with the reason stated.
- **C-M4 (V14 wording).** "Byte-identical authoritative event streams" must include the emission index (which Feed call produced each event), the flag-off run and the cap-edge cases, as in VARIANT_REVIEW_R2 K-3. Final status alone is non-evidence (section 4, T10 applies).
- **C-M5 (V15 conflicts).** The conflict rate uses the signed `relations.json` (sha256 `8cf03b4b...`, `RELATIONS_SIGNOFF.md`) and reports the unlabelled count and the worst case that counts unlabelled as conflicts, next to the headline.
- **C-M6 (coverage reporting).** Cov_X is reported per protocol with the number of independent captures; single-capture protocols are labelled same-capture generalisation (VARIANT_REVIEW_R2 K-5). With |T| = 30 and gains rare, the expected outcome for G-V2 may be `inconclusive`, and `inconclusive` is a result.

## 3. Remarks (no action required)
- V18 (segmentation independence for fixed-offset atoms) is consistent with H3 (0 of 1960 messages differ) but H3 did not contain a non-monotone rule; H4 adds it.
- V17 (UDP multiplicity within a factor 2) and V13 (indexed prefilter overhead) are untested so far.
- The statement in 5.2 that independent real unknown-path units will number roughly 10-25 and the FP criterion will end `inconclusive` is correct; public captures (authorised by Lee, with provenance and leakage checks) may raise the count, and H4 records the count achieved.
