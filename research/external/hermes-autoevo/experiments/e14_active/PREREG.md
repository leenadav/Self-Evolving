# E14: active within-family learning from k = 3 samples (Q6)

Frozen before any evaluation run. Date: 2026-12-09 03:xx IST. Host: protocol-detector `e5c0f90` (same as E1, so
E13's near-miss negatives stay host-verified), throwaway detached worktree, Go `Datagram.Inspect(x, hint=family)`.
No development runs on evaluation draws before freezing; only a Go build/smoke of the harness on one draw.

## Prior art (brief)
- E13 (N33-N35): per-offset cross-family priors give no gain; even the exact union of the samples' own single-byte
  probes (U, ≈ 49 k calls) is *worse* than seen values (0.166 vs B0 0.220 at near-miss FPR 5 %). Diagnosis: the
  missing information is relational within a message.
- Active automata / grammar learning (L*, GLADE, Arvada, REINAM) and mutation-based input inference: learn from
  membership queries seeded by examples. Here the question is narrower: at a few hundred to a few thousand queries,
  does host-verified augmentation of 3 examples improve near-miss-matched acceptance prediction?

## Task (identical draws to E13)
23 families with ≥ 4 fixtures; for each, 20 draws of k = 3 samples using E13's RNG (`hseed("draw", f)`,
`rng.sample(ids, 3)`). Evaluation sets as E13: held-out positives; near-miss negatives (8 host-verified single-byte
rejects per held-out positive, `NM` from E13); a fixed 50-item seeded subset of other-family fixtures (secondary).
Accept label for a query q: `Inspect(q, f)` has status `identified` and the family's base application protocol.

## Query generators (in Go, seeded per family/draw/generator; 4096 queries each; budget B uses the first B)
- **X (crossover + mutation):** base = random sample; with prob ½ uniform crossover with another sample on
  offsets < min(64, both lengths); then 1-3 random bytes at random offsets < min(64, len) set to uniform values.
- **M1 (single-byte mutants):** random sample, one random offset < min(64, len), uniform value (E1-style).
- **RND (control):** uniform random bytes, length of a random sample.

## Scorers (A = the 3 samples ∪ host-accepted queries of the first B)
- **NN:** s(x) = min over a ∈ A of mismatches at offsets o < min(64, len x, len a); len x < 4 ⇒ reject.
- **Seen:** E13's B0 rule with seen sets from A (n = min(64, min sample length)).
Arms: B0 (seen on samples, = E13), H (E13 hand classes, recomputed), NN0 (NN on samples only);
for B ∈ {256, 1024, 4096}: NN-X, NN-M1, NN-RND, Seen-X, Seen-M1, and two label controls:
**NN-Xall** (all first-B X queries as positives, no host labels) and **NN-Xshuf** (a seeded random subset of the
first-B X queries of the same size as the accepted set — wrong labels).
Threshold swept globally over pooled scores (E13 `roc_at`), primary metric **R@nm05** = recall of held-out positives
at pooled near-miss FPR 5 %. Also AUC(pos vs nm), acceptance rate per generator, host calls.

## Predictions (falsifiable)
- **P1:** NN-X@1024 R@nm05 ≥ 1.15 × max(B0, H, NN0).
- **P2:** NN-X@4096 ≥ NN-X@256 + 0.03 (more queries help).
- **P3:** host labels matter: NN-X@1024 ≥ max(NN-Xshuf@1024, NN-Xall@1024) + 0.05.
- **P4:** multi-byte beats single-byte: NN-X@1024 ≥ NN-M1@1024 + 0.03.
- **P5:** per-offset stays loose: Seen-X@1024 ≤ B0 + 0.02 (consistent with N35/U).
- **Falsifier:** if NN-RND@1024 (≈ no accepted queries) is within 0.02 of NN-X@1024, any gain is not from active
  learning.
Rivals: (R1) augmented positives drift toward near-misses so recall at matched FPR does not rise (P1 fails);
(R2) only the scorer change (NN0 vs B0) matters, not queries (P1 fails against NN0).

## Cost cap
≤ 30 min CPU total, nice, 3 processes. 460 draws × 3 × 4096 = 5.65 M host calls.
