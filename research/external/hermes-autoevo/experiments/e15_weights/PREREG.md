# E15 pre-registration: offset-weighted scoring from host rejection rates (Q7)

Frozen before any evaluation run. Offline: reuses E14 raw queries `q.bin` (sha256 c9ade7cf…575463499),
no new host calls. Same 460 E13 draws (k = 3), held-out positives, near-misses (NM), 50 cross-family negatives.

**Hypothesis.** Host labels on single-byte mutants (E14 M1) tell *where* a family is constrained. Weighting each
offset by its smoothed M1 rejection rate w_o = (rej_o + 1)/(n_o + 2) (prior 0.5 where untried) makes a scorer that
ignores free offsets (where real positives differ from the samples) and penalises constrained ones (where
near-misses differ), beating B0/H at matched near-miss FPR.

**Rivals.** R1: any down-weighting of disagreeing offsets does the same without queries (data-free).
R2: the gain is from weight variance, not location (shuffled weights). R3: NM are drawn at constrained offsets by
construction, so the gain is an artefact that costs recall on accepted mutants at random offsets.

**Arms** (score = Σ_o<n w_o · [x_o unseen] for Seen tables; weighted Hamming min over samples for NN):
B0 (w = 1), H (E13), Seen-Wrej@{256,1024,4096}, Seen-Wdis (data-free: w_o = 1 if all 3 samples agree at o, else
0.1), Seen-Wshuf@4096 (Wrej permuted across o < n, seeded), Seen-Wrej-M1@4096 (Wrej on the Seen-M1@4096 table),
NN-Wrej@4096, NN-Wdis, NN0 (unweighted). M1 offset of a query = the single differing byte vs its nearest sample
(queries equal to a sample are skipped).

**Extra sets (R3 check).** AMUT: per held-out positive up to 8 random offsets o < min(64, len) with a known E1
acceptance set and a value v ≠ x_o in it → accepted single-byte mutants. Report AMUT recall at τ05.

**Predictions** (R@nm05, pooled):
- P1: Seen-Wrej@4096 ≥ 0.26 (B0 0.220, H 0.236).
- P2: Seen-Wrej@4096 ≥ Seen-Wshuf@4096 + 0.03.
- P3: Seen-Wrej@4096 ≥ Seen-Wdis + 0.02.
- P4: NN-Wrej@4096 ≥ 0.22 (NN0 0.166).
- P5: Seen-Wrej@4096 fam-negative FPR at τ05 ≤ B0's + 0.05, and AMUT recall ≥ B0's.
- Falsifier: if Seen-Wshuf@4096 is within 0.01 of Seen-Wrej@4096, the gain is not from offset location.
