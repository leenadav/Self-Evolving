# Experiment E (amendment T-1, exploratory) — result on the tuning half (2026-11-28)

**Outcome: E stops. P-E1a was not met, and the F-8 positive control PC1 also fails. Recorded as "not run: instrument insensitive". No reporting-half run was made and no learner hash was frozen.** v2c remains the pre-registered primary result and is not pooled with anything here. All E numbers are labelled **"gate pending"** (no usable structured-negative set exists) and **exploratory**.

## What was built (learner v3, one configuration)
E1 LENREL (up to 2), E2 TLV (fixed-width tags), E3 VARINT, E4 COUNTED, on top of the v2c segments (CONST, VAR, window 24, no SET). Same code for every arm; KB = counts of E types and parameter values (Laplace alpha 1, mixed with the uniform prior); no byte prior except in A7-expr and the labelled content leaks. Implementation limits (Theorist accepted both in T-1b): varints only where they end the structured prefix; fixed-width TLV tags. Further limits stated in `transferx/learner3.py`: E candidates need >= 2 distinct message lengths in the training samples; certificate range L <= 512. The candidate space is 2804 against a budget of 400, so search order matters (no budget confound).

## Certificate validation (F-7.3, done before any arm number was used)
`tools/validate_cert.py` (numpy, validation only; `results/ecert_validation.json`): an independent vectorised acceptance function matches the shipped python `accepts` on 832,000 strings (0 mismatches, 351,487 accepted); brute force over every byte string of length 1, 2, 3 for 110 (model, length) cases agrees exactly with the formula; Monte Carlo at 1e7 uniform strings per template at the worst-case length, 12 templates (E1, E2, E3, E4, with and without constants): largest |z| 1.82 (worst-case lengths), 2.34 over the 24 additional 1e6-string checks at other lengths. Note the TLV certificate: a TLV with 1-byte tags and lengths accepts 1.0 % of random 257-byte strings, so it abstains at 19.93 bits; the permissive-TLV risk is real and shows up as abstention, not as a certified model.
Limit: certified for message lengths up to 512 only.

## P-E1a (tuning half, before any freeze): not met
| Family | A0 (v2c) | A0-expr uniform | A0-expr freq |
|---|---|---|---|
| giop | 0.634 | 0.627 | 0.637 |
| kerberos | 0.779 | 0.803 | 0.779 |
| ldap | 0.344 | 0.376 | 0.425 |
| onc-rpc | 0.742 | 0.742 | 0.742 |
| rdp | 0.643 | 0.627 | 0.710 |
| smb1 | 0.870 | 0.870 | 0.870 |
| smb2 | 0.859 | 0.859 | 0.859 |
Mean difference: **+0.005 (uniform), +0.022 (freq)**; the registered bar is +0.05. Per T-1b: "If P-E9 or P-E1a fails the E experiment stops and is reported as an instrument limit." Data: `results/e_tuning_p_e1a.json`.

## PC1 / PC2 (F-8, tuning half, descriptive because E had already stopped)
No cluster is at ceiling (largest A0-expr AULC 0.870), so C = 4. Comparator A0-expr uniform; freq beside it.
| Control | vs A0-expr uniform | vs A0-expr freq |
|---|---|---|
| PC1 (own model, with byte counts) | mean +0.025, 1 of 4 positive | mean -0.035, 0 of 4 |
| PC2 (structure kept, CONST values randomised) | mean +0.028, 2 of 4 positive | mean -0.032, 1 of 4 |
Rule: PC1 passes iff mean >= 0.25 and positive in >= 3 of 4. **PC1 fails.** Even a KB built from the target's own model does not move recall, so the instrument is insensitive to the KB under E as well, and the F-4 vacuity guard applies. Under the F-8 reading, PC2 below 0.05 would be the expected null for structure-only transfer, but with PC1 failing no reading of PC2 or of any A1-expr result is licensed. Only C-TPKT responds (rdp +0.16 uniform).
**RETRACTED AS STATED (2026-11-28, see `STAGE0_PREREGISTRATION.md`; amended again after Stage 0):** the paragraph below overgeneralised. I verified the length mismatch only for smb1 and smb2; the Falsifier's check finds the relation holds for most messages in most families, so the "initial chunks" explanation is not established. What is established is narrower: the all-messages source builder found no E field in smb1, smb2, giop, ldap and postgresql.

Original text (retracted): why PC1 cannot respond, from the data: **the engine fixtures are initial chunks, not whole messages.** For smb1 and smb2 the 4-byte NetBIOS length field disagrees with the fixture's byte count in every message (deltas range from -343 to -92), so no LENREL relation holds, and the exhaustive source search finds no E field in smb1, smb2, giop, ldap or postgresql. A leak of "the target's model" therefore carries no usable length structure for most families. Whether real complete first messages would behave differently is exactly what the loopback sources (not yet ingested) could show.

## Other recorded facts
- **A2 under E:** the Falsifier's table gives 9 of 25 primitives mapped (8 under v2c), below the registered 12, so **H-X-10 (learned vs authored) is not testable under E** and I ran no A2 arm for E. The harness A2 arm (v2c) now prices only the Falsifier-mapped primitives and reads only id and cost_bits; its codebook copy was replaced by the PR #6 head blob (git blob 35ed06cc, verified). The pricing of the mapped primitives is unchanged, so the earlier v2c C1 A2 numbers stand.
- **Not run:** A1-expr, A3-expr, A4-expr, A7-expr on any half (code exists in `run3.py`, unexecuted by design because E stopped); no null calibration for E; H-X-06 and H-X-12 for E (no negative set; acceptance on the touched engine-fixture negatives was not computed).
- Ledger `results/run_ledger.json` has no entry: the reporting half was never touched.

## Reading
Two independent routes (P-E1a, PC1) say the same thing at this scale and on these fixtures: adding length, count and TLV structure to the template class does not change held-out recall enough to measure a KB effect. This is an instrument limit and is not evidence for or against cross-protocol transfer. Data of the kind that could change it: complete first messages (loopback software), which need a falsifier cluster assignment first.

## Amendment after Stage 0 (2026-11-28)
Stage 0 (`STAGE0_RESULT.md`) shows the dominant causes of A0's missed recall are constants that were constant in few training messages and abstention (uncertified templates), with length/E-field causes under 20 % on 10 of 11 families (v2c) and 8 of 11 (A0-expr uniform; marginal). This replaces the retracted 'initial chunks' explanation: E adds length, count and TLV structure, which are a minor share of the misses, so P-E1a and PC1 failed for that reason. The pre-registered stop condition holds, so T-2 capture is not worth running on the current learner; re-scoping is the PI's.
