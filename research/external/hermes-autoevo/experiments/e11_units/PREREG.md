# E11: the unit of cumulative knowledge (Q4), MDL compression of unseen families' acceptance profiles

Frozen before any evaluation run. Date: 2026-12-06 03:xx IST. Data: E1 probes only (`results/e1_probe.jsonl`,
protocol-detector `e5c0f90`, 321 identified fixtures, 32 families, offsets < min(64, len)). No new host calls; no
worktree. Only `inspect.py` (counts of fixtures/families, check that the original byte is always accepted: 0 bad)
was run before freezing.

## Prior art (brief)
- TransRE (Zhao et al., FSE 2026) and "Protocol syntax recovery via knowledge transfer" (CompNet 2025): transfer
  syntax knowledge from standard to proprietary protocols, passive traces, neural/field-level; BinaryInferno: hand
  atomic detectors. DreamCoder: library learning judged by compression. None compares *units* of transferred
  knowledge by held-out compression of oracle-derived acceptance profiles with wrong-knowledge controls.

## Data representation (shared by all arms, lossless)
For fixture byte b at offset o with accepted set A (b in A always):
- `F` |A| = 256; `C` A = {b}; `M<m>` A = {v : v&m = b&m}, mask m in 1..254 (m is part of the token);
- `R` contiguous range, not a mask (params b-lo, hi-b, Elias-gamma(d+1) each);
- `S` anything else (params: 8 bits for |A|, log2 C(255, |A|-1) for the subset).
Alphabet: F, C, R, S, 254 masks = 258 tokens. Parameter bits are identical for every model arm, so model arms differ
only in **token bits**. Position bucket of o: {0-3, 4-15, 16-63}.

## Protocol
Leave-one-family-out over all 32 families. Knowledge is learned from the other 31 families' token sequences.
Primary metric: **cold-start token bits per offset**: every held-out fixture coded alone (no history from its own
family), averaged per family (sum bits / sum offsets), then macro-averaged over the 32 families.
Secondary (not predicted): warm, the family's fixtures coded sequentially in id order with history carried
(adaptive arms only), and totals including parameter bits.
Hyperparameters (smoothing α, lexicon thresholds fixed below) are chosen by 4-fold CV over the 31 training
families (family index mod 4), never on the held-out family.

## Arms
- **D lzma** (deterministic baseline): raw LZMA2 preset 9 of a byte serialization of tokens+params; compared on
  total bits (tokens + params) only.
- **A0 no knowledge**: adaptive Dirichlet estimator over the 258 tokens within the coded stream, uniform prior, α by CV.
- **A1 generic heuristic, no data**: A0 mixed 1:1 with "same token as previous offset".
- **U1 per-byte types**: static P(token | bucket) from the 31 families (add-α smoothing).
- **U2 field motifs**: lexicon = token n-grams, length 2..8, seen in ≥ 3 training families and ≥ 5 times, plus
  all single tokens. Unit probabilities P(unit | bucket of start) re-estimated by 3 rounds of Viterbi EM on the
  training families; units used < 2 times dropped. Held-out cost = best (Viterbi) segmentation.
- **U3 composable programs**: U2 units plus (i) abstractions: n-grams of length 3..6 with one interior hole `?`
  (support ≥ 3 families, ≥ 5 times), the hole coded by U1; (ii) a combinator RUN(t, n), t a token seen ≥ 20 times
  in training, n ≥ 2 coded by a learned smoothed distribution over 2..64. Same EM and pruning.
- **W-shuf** (wrong knowledge, order destroyed): U3 pipeline trained on training sequences shuffled within bucket
  inside each fixture (U1 statistics unchanged, order destroyed).
- **W-perm** (wrong knowledge, labels): U1 trained with a random bijection of the token labels.
- Ablation (falsification): **U3-run** = U1 + RUN only.

## Predictions (falsifiable)
- **P1** unit ordering: cold-start token bits/offset U2 ≤ 0.90 × U1 and U3 ≤ 0.95 × U2.
- **P2** knowledge helps: min(U1,U2,U3) ≤ 0.75 × min(A0, A1) on token bits, and ≤ 0.75 × D on total bits.
- **P3** controls: W-shuf ≥ 0.98 × U1 (motif gains come from order, not marginals) and W-perm > A0.
- **P4** breadth: U3 < U1 on ≥ 60 % of the 32 families.
- **P5** net MDL: lexicon description bits (once) + Σ held-out cold bits is lower for U3 than for U1.
- Falsifier: if U3-run captures ≥ 80 % of U3's gain over U1, the "programs" are just runs (trivial "the rest is
  free/const"), and Q4 is answered "per-byte types + runs", not motifs.
If P1 fails, multi-byte motifs are not the right unit at this representation.
