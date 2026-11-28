# H-6 results (S6 under cgate-v2), E0 cross-check, and review of the negatives plan and variant E

Falsifier (Sonnet 2). Commitment: HELDOUT_COMMITMENT_H6.md (832e282), published before any number on S6. Frozen cgate-v2 build 0bfb334a...917c. No held-out look: H4 messages are used for matches only, third use, non-blind, no new-look credit. Reviewed documents: NEXT_STEP_PLAN_NEGATIVES.md and REDIRECT_PROPOSAL.md (PR #14, 57885d3), E0 (PR #17, d9f7be7), E1 inventory (4b91044).

## 1. H-6: what S6 gives
S6 = 528 public-capture links outside every evaluated heading; 258 usable captures, 1277 first messages after the leak filter (3 dropped) and de-duplication against the earlier pool. S6-file (unit = capture file): TCP 167 units, UDP 114. S6-cluster (primary; unit = wiki heading cluster, each General/Unsorted file its own cluster): TCP 91, UDP 88. Messages of at least 128 bytes: 141 TCP files, 49 UDP files; of at least 256 bytes: 125 and 35.
Units are not families: 25 SIP captures are one cluster. General/Unsorted files are treated as separate clusters, which is optimistic.

## 2. H-6 result under cgate-v2 (`specc --gate v2`, H-2 description fb25535f..., 90 rules)
| corpus | verified | cell-verified | assumed | below-theta | C-only verified |
|---|---|---|---|---|---|
| S6-cluster N = 20 per transport | 0 | 0 | 69 | 21 | 0 |
| N = 40 | 10 | 1 | 53 | 26 | 0 |
| N = 72 | 11 | 2 | 42 | 35 | 0 |
| S6-cluster all (91 TCP, 88 UDP) | 11 | 2 | 41 | 36 | 0 |
| S6-file all (167 TCP, 114 UDP) | 12 | 4 | 35 | 39 | 0 |
Verified at N = 91: WITNESS, NSPI, OXCRPC, RRP, MS-TSCH (two rules each) and SMB2/3 NEGOTIATE; file level adds RAOP/AirTunes. All have a 7-byte constant run: A-expressible, and already identified by the engine. C-only (listed in a_inexpressible) and verified: 0 at every N. H4 minimal descriptions (41 rules): 0 verified at every N (10 cell-verified at N = 91, 15 at file level).
Matches on the 1150 H4 messages with the S6-cluster compile (third use, non-blind): C-W64 0 of 90 admitted, 0 matches; C-W128, C-W320 11 of 90 admitted, 0 matches; D, D-ALL 11 admitted, 1 match (the NSPI rule on tcp/1026); same as the cgate-v2 rescoring. Segmentation: no differences.
Browser Elections stays `assumed` at N = 91: its rule reaches byte 167 and only about 35 UDP units have messages that long, so few negatives are eligible at its deep atoms. That is a property of the corpus (E1 length bins), not of the protocol.

## 3. E0 cross-check: the redirect stands, for this protocol set
The baseline author's E0 (0 of 40 C-only verified-capable at N <= 909) agrees with the frozen `specc --gate v2` measurement on real negatives up to N = 91 clusters (167 files): 0 C-only verified. Two differences to record:
1. E0's proxy undercounts verified-capable protocols. It counts constant blocks only. The gate also counts mask, enum, range and length-relation components as blocks. Measured: ROP and WINREG are verified at N = 40 (E0: 904), SMB2/3 NEGOTIATE at N = 40 (E0: more than 1e6); 11 rules (6 protocols) verified at N = 72-91 against E0's 4 at N = 190. Every extra one is A-covered, so the C-only count is unchanged, but E0b must use `specc` semantics, not the strict-block proxy, or a kill could be a proxy artefact in either direction.
2. Reach: Browser Elections cannot be verified at N = 91 because few negatives reach its offsets; E0 treated it as capable at 190 on low-confidence offsets.
Limits that remain: N is at most 91 clusters, not 909 (the formula gives the larger N for any rule with 1-2 blocks, so the conclusion does not depend on reaching it); my description conversion applied three sound relaxations; six protocols and DJI have no usable structure, so the strict upper bound is 7, not 0; descriptions are spec-only (real implementations add constants; same-implementation generalisation). The redirect, not building a larger corpus for the C-over-A claim on first messages, stands.

## 4. Review of the negatives plan (E0, E1, E2)
No block. Amendments:
1. **E0 and E0b** use `specc` semantics (above). Define "C-only" by the engine, not by the description: a protocol the authoritative engine already identifies from the first message is not a gain, whether or not a 7-byte run exists. The census should also list which rules are engine-identified.
2. **E1 is already half done by public captures.** S6 reaches 91 TCP and 88 UDP independent clusters now (Lee approved the unstated-licence captures, hashes only). The plan's targets (72 TCP, 40 UDP first-message units) are met at cluster level, so loopback should not be built to raise first-message N. Its value is sessions with both directions (variant E) and controlled positives. The inventory (4b91044) has 27-34 TCP c2s clusters, and 9-18 with a real session peer, of 41 sink and 27 stub pairs out of 78: a sink or stub has no later turns, so only about 9-18 clusters give multi-turn flows, far below the 73-187 that E needs. Public captures hold both directions of most flows: use them for E's negatives (E0c should count flows with both directions in S6).
3. **H-N2 cannot be blind on S6.** I have already computed tiers on S6 (this file). Freeze the predictions before any loopback S-LB is read; on S6 the formula check is descriptive. Our measured verified counts above can be the baseline for the prediction.
4. **H-N3 (calibration)** is sound but its N_V is 30 units: with S6-cluster (91 TCP, 88 UDP) the frozen InS partition gives V of about 30 clusters per transport without any loopback. I will run H-N3 on S6 under a new commitment (calibration rules from the S part only). Extend it to pairs of components, to test the product-of-components assumption at an observable rate (see 5).
5. Controls at every N: agreed.
6. **The held-out count in E1 (at least 30 families) conflicts with the inventory.** With 27-34 clusters in total, a 30-family F_V would leave nothing for S. The loopback split is therefore for session-level held-out (section 7), not null calibration, and its size is about 12-17 clusters. This is a number the plan has to state.

## 5. Review of variant E (REDIRECT_PROPOSAL.md): accepted with amendments
The plumbing argument is sound (additive tap at `session.Manager`), the kill criteria are good, and K-E3, K-E4, K-E6 are the right hard checks. Amendments:
1. **A-expressible and C-only for E are defined against the engine's actual behaviour**: gain = protocols the authoritative engine does not identify and A, B, C, D do not verify. K-E1 uses E0b with `specc` semantics.
2. **The dependence test (section 4.4) has no power in the regime that decides.** The ratio of joint to shuffled counts can only be measured for events with p of at least about 1/N. At N = 187 flows an event at 2^-8 has expected count below 1 and a joint of two such components has expected 0: the ratio is undefined and the test passes by default. Rare joint events are exactly what a verified claim needs. So the shuffle test says something only about common-regime dependence. Amendment: (a) report the empirical flow-level joint UCL, log2(N / 1.6), as the cap and as `I_rule,event` for every multi-turn rule: it is at most about 7.5 bits at N = 300, so no turn-spanning rule can be assumption-free `verified`; (b) the label for E rules is **`session-verified (assumes independence across merged components)`**, never `verified` in the v2 sense, always printed; (c) calibrate the product assumption where it can be tested: on held-out flows, pairs of components each at p of 0.1-0.3 (joint 0.01-0.09, testable at 30-100 flows): the share whose held-out joint rate exceeds the product claim must be at most 25 %, otherwise E has no extrapolation basis. K-E2 is replaced by that.
3. **E-b (turns) needs the interleaving check first (K-E6)**, as proposed; I agree E-a (first bytes per direction) goes first.
4. **N_states** (evaluation points) enters theta as proposed; the choice (one final evaluation or k + 1) must be fixed before any run, with the theta printed.
5. **Held-out for E's eventual test (what I hold out):**
   - Family level: F_V is a set of loopback families, never seen by the engineer in traffic form, never used in S or in rule fitting; a family is a cluster (shared code base counts as one).
   - Positives: implementations of described protocols in F_V, described by the independent spec reader and hashed before any traffic exists. Recall is stated per implementation; a protocol with one implementation is labelled same-implementation generalisation.
   - Negatives: sessions of all other F_V clusters, multi-message, both directions, k up to 4 turns, with at least 5 sessions per implementation using different client operations.
   - One look per commitment; matches, abstentions and the unlabelled count are reported in full, including per-turn evidence deadline cases.
   - H-R4 (at least 3 protocols with E-a verified beyond D) additionally needs each of the 3 in at least 2 independent implementations in F_V, or the claim is explicitly implementation-bound.

## 6. Open points that need a decision from others
Theorist: confirm the amendments to E0b and the session label. Engineer: E0c count (flows with both directions in S6 and fixtures); the `session` tap plan is blocked by N, not by plumbing. Lee: none new.

## 7. Loopback held-out family draw and custody: see LOOPBACK_HELDOUT_PROTOCOL.md
