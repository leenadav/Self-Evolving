# E12: value-set vocabulary (Q4b), held-out compression of S value sets

Frozen before any evaluation run. Date: 2026-12-07 03:xx IST. Data: E1 probes only (`results/e1_probe.jsonl`,
protocol-detector `e5c0f90`), tokenized exactly as E11 (`e11_eval.tokenize`). No new host calls; no worktree.
Only `e12_inspect.py` (counts) was run before freezing: 1161 S tokens, 273 distinct S sets, only 5 distinct sets
occur in ≥ 2 families; size histogram bimodal (≤ 95 values: 1013; ≥ 224 values: 147).

## Prior art (brief)
- Krimp / Slim (Vreeken et al.): code tables of itemsets chosen by MDL; here an "item" is a byte value and an
  itemset is an accepted value set.
- BinaryInferno / FieldHunter: hand atomic value-type detectors (ASCII, counters, enums), no learned transfer.
- E11 (N28): parameters are 87 % of the description, almost all in S sets; lzma beats every model on totals.
No study found that compares a cross-family *learned* value-set vocabulary against hand and wrong vocabularies on
held-out families of oracle-derived acceptance sets.

## Coding model (shared by all arms; two-part code, valid upper bound)
Each S set A (byte b of the fixture is known to the decoder, b ∈ A) is coded with the cheapest available mode:
- **explicit**: 8 + log2 C(255, |A|−1) (= E11).
- **base + exceptions**: choose a base set V from the arm's candidate pool, then the symmetric difference
  D = A Δ V: gamma(|D|) + log2 C(256, |D|) (gamma = Elias gamma of |D|+1). Base cost depends on the pool:
  - cache (within the current fixture only, cold start; every coded S set is appended): log2(cache size);
  - vocabulary: −log2 P(V).
- Mode cost: log2(number of modes the arm has) per S set.
Only S-parameter bits differ between arms. Totals = E11 best token arm (U1 adaptive + run, κ=4, per family from
`e11_explore.json`) + E11 non-S parameter bits + arm's S bits.

## Arms (leave-one-family-out over the families with ≥ 1 S token; cold start per fixture)
- **X explicit** (deterministic baseline, = E11 parameter code).
- **D lzma** (deterministic baseline): E11 per-fixture LZMA2 of the full serialization, compared on total bits.
- **A0 no knowledge**: explicit + cache (generic, data-free within-fixture reuse; the analogue of what lzma exploits).
- **H hand vocabulary, no data**: A0 + vocabulary of hand classes, uniform P: ∅, all-256, ASCII printable
  0x20–0x7E, digits, upper, lower, alpha, alnum, hex digits, whitespace {09,0A,0D,20}, 7-bit 0–0x7F, high-bit
  0x80–0xFF, even, odd, multiples of 4, powers of two, {0} ∪ powers of two, [0, 2^k−1] for k = 1..7, and the
  complement of each.
- **L learned vocabulary**: A0 + all distinct S sets observed in the 31 training families,
  P(V) ∝ number of training families in which V occurs exactly.
- **LH**: A0 + L ∪ H (mixed 1:1 in probability).
- **W-perm** (wrong knowledge): L with every training set mapped through one fixed random bijection of 0..255
  (seed 12), same probabilities and sizes, value structure destroyed.
- **W-fam** (wrong knowledge, mismatch): L built from a single random *other* training family only (seed 12 per
  fold) — narrow-source control, reported, not predicted.

## Metrics
Primary: S-parameter bits per S token, per family (sum/sum), macro over families with S tokens.
Secondary: total bits per offset (macro over all 32 families), net MDL.

## Predictions (falsifiable)
- **P1** learned helps beyond generic reuse: L ≤ 0.85 × A0 (primary metric).
- **P2** learned beats hand: L ≤ 0.95 × H.
- **P3** controls: W-perm ≥ 0.98 × A0 (permuted vocabulary does not help), and L < W-perm on ≥ 60 % of the
  families with S tokens.
- **P4** totals: best arm total < D lzma total (macro bits/offset; E11: 8.87).
- **P5** net MDL: (mean over folds of L's vocabulary description bits, each entry coded explicitly) + Σ held-out L
  S bits < Σ held-out A0 S bits.
- **Falsifier:** if A0 captures ≥ 80 % of the best arm's gain over X, value-set compression is within-fixture
  repetition, not cross-family knowledge, and Q4b is answered "no transferable value-set unit at this data".
