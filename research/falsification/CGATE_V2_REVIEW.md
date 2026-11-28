# Review of the cgate-v2 specification (C_GATE_NULL_SPEC.md at 0362a3a, D-017) and of the double-count patch

Falsifier (Sonnet 2). Offline arithmetic and re-scoring only; no new look, no held-out data used. Spec file sha256 b020b0b71d03c6c0c25be131365ec05aebc5db2152394f942dabea9e115cf332.

## 1. Verdict
Accept v2-A, v2-B, v2-C and v2-D as the direction. They close my three escalations from the H4 review (field event test without power; length-consistency bits; field blocks using fewer than the four nulls). Not yet freezable: one ambiguity decides outcomes (section 3) and the freeze needs the conditions in section 5.

## 2. What the H-2 results say against the spec
H-2 (VARIANT_RESULTS_H2.md): 5 of 63 admitted rules are admitted only through field bits (HiQnet-TCP 33.7 vs 16.0 without field atoms, iSCSI 29.9 vs 24.9, TDS 27.9 vs 17.1, COTP 36.4 vs 27.3, PostgreSQL 49.5 vs 8.0; theta 27.4). The five produce 5 of the 5 true-positive matches that are not Browser or ACN (HiQnet 4, iSCSI 1). By v2-B, HiQnet, TDS, COTP and PostgreSQL leave the admitted set (a length relation earns only its UCL: about 2.3 bits at 0 of 14 units; the remaining const bytes are 1-2 bytes at about 1.7 bits per cell at N = 14). I predict the same for iSCSI, with less confidence (see 3).
The one clean gain, MS Browser election (udp/138, 32 of 32), has no field-bit dependence under v1 (63.6 vs 53.1 bits). Under v2-A it is at risk: its eligible units per component are 19, 18, 13, 13, 10, 10 and 5 (the window), so verified cell bits are about 1.7-2.2 per byte and 1.6 for the window. Rough arithmetic gives about 23 bits against theta 27.4 (error about 4). This is a prediction, not a result.

k* check. I reproduced the spec's numbers: byte cell (p_a = 2^-8) at N = 19 gives k* = 3 and 2.15 verified bits; at N = 14, 3 and 1.71; at N = 10, 2 and 1.74; a 2^-32 atom at N = 19 gives k* = 1 and 3.56 bits. My "about half" observation was for mask and enum fields with large p_a (iSCSI mask@1: 10 of 14 units): for p_a = 1/16 at N = 19, k* = 7 (37 %), for p_a = 1/2 it is 21 (more than all units). So the observation and the spec agree; there is no discrepancy to resolve, except that the engineer must report k*, mu and N_eff per component.

## 3. Ambiguity that decides outcomes: cell or block
v2-A text speaks of "every atom, cell, block or field". The ACN example in D-017 (16-byte run, about 35 bits verified at N = 19) is the cell reading: 16 x 2.15. But section 3 also builds Q_event over every atom and every block of at most 4 bytes, and rule null = max over the nulls (bits = min). A 4-byte block verified at N = 19 gives at most 3.56 bits, so four blocks give 14.4 bits, not 35. Under the block reading ACN leaves the admitted set. The two readings give opposite verdicts for the one protocol the spec says survives. Also the cell product multiplies per-cell UCLs across contiguous bytes, which assumes independence between cells (limit ii): the verified label is then verified per cell, under an assumption, not verified.
Required ruling: the gate computes I_verified as the minimum over the cell-level and block-level readings (and reports both), unless the theorist rules that Q_bigram verified at cell level already covers adjacency. Zero runs and padding are the case: their cells are rejected by the excess test (iSCSI const@32 has Ku = 3 of 13) and carry about 1 bit each, so a long run is not 2.15 bits per byte.

## 4. The double-count defect (engineer, VARIANT_DESIGN section 19; candidate patch in clone_patches/cgate_v2_candidate)
I rebuilt the frozen v2 build from the pinned base plus full_clone_v2.patch.txt with go1.27.4 (-trimpath -buildvcs=false -mod=vendor): the binary sha256 equals the frozen 2196f20c87eb434b3360e9c701d06a0605734be19fbeea35adf7cb149b79c19c. I then applied the one-hunk patch to cnull.go and built b5b51ecddc381cce212f6f203b78e12324b8252a26f0c13997f28854f4a167a3.
Recompiled with the patched build:
- H4 set (41 rules): 0 changed; compiled sha256 52de980e299345810795d0d6d2f9c61d636b36009b6d048eb1110ec0208f598f, identical to the recorded one. Results of A, C-W320, D on the 1150 messages are byte-identical in result, protocol and auth.
- H-2 set (90 rules): 5 changed, all DCE/RPC-family (WITNESS 351.6 to 343.7, NSPI 336.8 to 328.9, ROP 328.9 to 321.0, WINREG 329.1 to 321.2, MS-TSCH 344.2 to 336.3), all far above theta. Compiled sha256 208ebda6b45bdb159a4ca12830f30f8e9c6aa3a7f1aa6c70d1125361a32078bb. Admitted counts and result, protocol and auth for A, C-W320, D, D-ALL, B-T3, NEG are identical to the recorded H-2 runs.
- H3 set (12 rules): 0 rules change in I_robust; compiled sha256 7ffca94c7155b0e7f742b0c0496adecdb68f7710122c42d937cc1dea8ec44849. Not re-run, because identical bits give an identical admitted set.
No verdict flips on H3, H4 or H-2. The patch is correct to fold into cgate-v2.

## 5. Conditions for freezing cgate-v2
1. Ruling on cell versus block (section 3), written into the spec; I_verified = min of the two, both reported.
2. The double-count patch included (4). A unit test pins it (the engineer's doublecount test with the expected total inverted).
3. Per component the report gives N_eff, mu, k*, lambda80, p_ver and the label (verified, assumed).
4. Unit tests: the six checks of spec section 4; k* and p_ver equal to the table at N = 19 (2.15 bits per byte cell, 3.56 for a rare atom) and at N = 14, 10; I_verified <= I_assumed <= I_unif on all 90 H-2 and 41 H4 rules; v2 admitted set is a subset of v1 on both sets.
5. A positive control: a planted rule of independent random bytes must be admitted at the N the corpus has (a 16-byte random constant at N = 19: 35 bits under the cell reading, 14 under the block reading), and a planted common-framing rule (length prefix) must be rejected. Without it a v2 run that admits nothing cannot be told from an insensitive instrument (the Track 2 lesson).
6. Sensitivity statement: at N = 14-19 units v2 needs at least 12 independent cells; the admitted set on H4 and H-2 is expected to shrink to few rules. A v2 rerun on H4/H-2 messages is an offline re-scoring, third use of these messages, labelled "H4 v2" and "H-2 v2", no new-look credit; any G-V2 claim needs a fresh held-out commitment and a larger S (H-6, waiting on Lee's licence ruling).
7. Predictions registered now (my arithmetic, not an implementation): HiQnet-TCP, TDS, COTP, PostgreSQL leave; iSCSI leaves; Browser leaves or is borderline; ACN stays only under the cell reading. If the frozen v2 contradicts these, I report it with the numbers.
8. Freeze hash of the gate files and of the build, recorded before any v2 number is shown.

## 6. Unchanged open items
Adjacency and cross-block independence (spec limit ii), cross-cell multiple testing, the licence ruling, the durable private store.
