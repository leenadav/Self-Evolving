# cgate-v2: freeze verification and offline re-score (labels "H3 v2gate", "H4 v2gate", "H-2 v2gate")

Falsifier (Sonnet 2). Frozen manifest at 1db214a (CGATE_V2_MANIFEST.json), clone cd59946. These are offline re-scorings of recorded messages: no new look, no new-look credit, no held-out data touched. H4 messages: third use; H-2 descriptions: second use of these messages with this gate (the first was the v1 gate).

## 1. Verification of the freeze against the 8 conditions
Integrity. Binary expvariant-linux-amd64-cgv2 sha256 0bfb334a...917c equals the manifest. The patch (f4531262...) applied to the pinned base 352b00c and built with go1.27.4 (-trimpath -buildvcs=false -mod=vendor, GOPROXY=off) reproduces the same binary hash. The seven source files I fetched hash to the entries of CGATE_V2_FREEZE.sha256. `go test ./internal/exp/... ./cmd/expvariant/` passes on my rebuilt tree.
v1 unchanged. `specc` without -gate (v1) on the three sets gives rule bits identical to the recorded compiled sets in every rule (IRobust and PCert equal, 0 of 41, 0 of 90, 0 of 12 differ; only the displayed IPos/IBigram/IEvent terms differ, which is the reporting fix). The compiled file hashes differ from the recorded ones for that reason.

| # | condition | status |
|---|---|---|
| 1 | min of readings, both reported | met (N5: I_verified = min(I_unif, I_pos,ver, I_bigram,ver, I_event,ver); tiers verified / cell-verified / assumed; admission = verified only) |
| 2 | double-count fix and invariant test | met (N1; TestV2CountingInvariant) |
| 3 | per-component report | met (comps2: n_eff, k_star, lambda80, p_ver, label; per-cell table) |
| 4 | unit tests, subset, ordering | met: `gatecheck` 0 violations on 41, 90 and 12 rules; I_verified <= I_assumed <= I_unif; v2 never above v1 |
| 5 | positive and negative controls | met in the unit tests (N = 19: 16 bytes cell-verified, 36 bytes verified; N = 200: 16 bytes verified; framing rule rejected at both tiers). Independent confirmation on real data: the four random-constant protocols of H3 (M02, M05, M08, M12) are `verified` and still recalled 100/100, and the H3 and H-2 framing rules are rejected. |
| 6 | sensitivity statement | met by the theorist (D-026), confirmed below |
| 7 | predictions registered | see section 4 |
| 8 | freeze hash before any number | met (manifest, gate_files list hash 6536e6dc...) |

Disclosed deviation (N = 184, 16 bytes: cell-verified, not verified; the limit is N >= 190). I recomputed it: four blocks at -log2(1.609/N) give 27.35 bits at N = 184 against theta 27.42, 27.41 at 186 and 27.44 at 187. The theorist's "N = 184 suffices" was an arithmetic slip; the true limit is about 187 and the engineer's 190 is a safe margin. The gate is right; D-026 should say N >= 187.
One note for the record: the counts of units are small. N_eff is 11-19 for most cells in H4 and H-2 (TCP 24 and UDP 30 training units), 120 negatives in H3.

## 2. Result: H4 (41 rules, theta 26.29)
Tiers: assumed 26, below-theta 15, verified 0, cell-verified 0. C-W64/128/320/1000, D, C-ALL, D-ALL admit 0 of 41 and match 0 messages (v1 gate: 26 of 41 admitted; C-W320 9 matches, D 11, all ACN or already identified by the engine). A and B variants do not use the gate and are unchanged. Result, protocol and auth are identical across the four segmentations.

## 3. Result: H-2 (90 rules, theta 27.42)
Tiers: verified 11, cell-verified 1, assumed 49, below-theta 29. The 11 verified rules are the DCE/RPC family (WITNESS x2, NSPI x2, OXCRPC x2, RRP x2, MS-TSCH x2, verified bits 39.4) and SMB2/3 NEGOTIATE (28.8). The cell-verified rule is RAOP/AirTunes (160 uniform bits).
Admitted: C-W64 0 of 90; C-W128, C-W320, C-W1000, D, C-ALL, D-ALL 11 of 90. Matches on the 1150 messages: C-W128/320/1000 0 (v1 gate: 45); D, C-ALL, D-ALL 1 (the NSPI rule on tcp/1026 in the NSPI capture, 39.4 bits; v1 gate: 46-47). A and B variants unchanged (they do not use the gate). A-ANCH (without the five oversize rules) unchanged: 3 messages move from unknown to budget_exhausted at 1-byte.
Per protocol under cgate-v2: MS Browser election 32 of 32 under v1, now 0 (rule `assumed`: verified 1.93 bits, cell 1.93, block 3.36). HiQnet-TCP 4 of 11, now 0 (below theta: 4.6 bits). iSCSI 1 of 1, now 0 (assumed: 9.2 bits verified). ACN 9 matches under v1, now 0 in C/D (assumed: cell 15.3, block 14.2); the engine (A) still identifies it. TDS, COTP and PostgreSQL stay out. Field-bit dependence: zero admitted rules depend on field bits (the five that did are `below-theta` or `assumed`). Segmentation: 0 result or protocol differences in every variant.

## 4. Result: H3 (12 rules, theta 24.52)
Tiers: verified 4 (M02, M05, M08, M12: random constants of 300+ bits, verified 35-46), assumed 5 (M01, M03, M04, M09, M10), below-theta 3 (M06, M07, M11). C and D admit 4 of 12 (v1 gate: 9 of 12) and recall 100 of 100 on M02, M05, M08, M12 and 0 on the other eight. A recalls 7 of 12 (the router). The four recalled protocols are already identified by A, so C and D gain 0 over A under cgate-v2 (v1 gate: 2, M01 and M09). Planted false positives: 0 for C and D, as before; A 11 of 160, A-ANCH 0, B-T2 27. Segmentation: 0 differences.

## 5. Scoring the registered predictions
Mine (CGATE_V2_REVIEW.md section 5, item 7):
- HiQnet-TCP, TDS, COTP, PostgreSQL leave: correct (below-theta x3; PostgreSQL assumed).
- iSCSI leaves: correct (assumed, 9.2 bits).
- Browser leaves or is borderline: leaves, correct, but my magnitude was wrong. I estimated about 23 verified bits from 2 bits per byte cell. Actual 1.93. I treated every cell as p_a = 2^-8; the cells at offsets 81-86 sit in a frequent-value region of the negatives (p_ver = 1, nothing verified) and the window has 5 eligible units (k* = 14). A deep rule is unverifiable here for lack of negatives that reach that offset.
- ACN stays only under the cell reading: wrong in the sense that matters. The cell reading gives 15.3 bits, not 35: 5 of the 16 ACN cells are rejected by the excess test and the rest verify at 1.27 bits (p_ver 0.416), because the cell marginals are not near 2^-8 at N = 19.
Theorist's (D-026 item 7):
- HiQnet-TCP, TDS, COTP, PostgreSQL leave both tiers (0.85): correct. iSCSI leaves both tiers (0.7): correct. Browser below theta at the cell tier, `assumed` only (0.7): correct.
- ACN is cell-verified, not verified (0.9): half wrong. It is not verified (correct), but it is also not cell-verified: it is `assumed` (cell 15.3 < 27.4).
- No H4 or H-2 rule is verified (0.85): falsified. 11 H-2 rules are verified (DCE/RPC family and SMB2/3 NEGOTIATE, all with 10+ blocks). H4: none, as predicted.
- The theorist's H4/H-2 note that the "only recorded matches are ACN" for H4 is superseded: the v2 gate admits no H4 rule.

## 6. What this says
1. Under cgate-v2 at 14-30 training units the one gain of H-2 (Browser), the HiQnet and iSCSI matches (all earlier flagged as resting on field bits or weak cell evidence) and the two H3 positional gains over A (M01, M09) all disappear. What remains is exactly what A already identifies, plus the long-constant DCE/RPC rules. No G-V2 claim is possible on these sets; the gate is working as designed, and it is the corpus size that decides.
2. It is not an insensitive instrument: the controls pass, four planted-constant protocols are admitted with 100% recall and no false positives, and the 11 verified H-2 rules are admitted.
3. The gate cannot verify rules whose bytes lie deep in messages (few negatives reach there) or whose bytes are frequent values. This is the Track 2 lesson again: absence of admission is not evidence about the protocols. The path to a test is a larger S (H-6, awaiting Lee's licence ruling) and a fresh held-out commitment.
4. Open for the theorist: the cell reading for common-value bytes gives p_ver near 0.4 per cell (1.3 bits), so the cell-verified tier is nearly as hard to reach as the verified tier on small N; the spec's table (2.15 bits per cell) holds only for p_a = 2^-8 cells.

## Hashes
cgate-v2 compiled sets: H4 fe21b2880384b5a7ea5d7c1ad116cb3773ea441565d12455ffb8d77da219ecfb, H-2 8a6a10792a1a7107242004078750340355e66092c7147d68f1a150bc738888f0, H-2 without the five oversize rules 1cc68cae4a020a056c3c595b490f5984140d44346b7c9173af6893cd14905697, H3 0a8d61d7b7a6d3099779df7f06e66962744d13464980b23a301ef0735443e9b1. Inputs unchanged: H4 messages 2551c5b8..., training ce541117..., H-2 description fb25535f... (converted), H3 messages and training as recorded.
