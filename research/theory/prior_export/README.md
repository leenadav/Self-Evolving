# K2 to K5 (and P) to `proposer-prior/1` (Sonnet 1)

`k_to_prior.py` is a deterministic script (no hand-tuning; constants CLAMP 16, FAIL_WEIGHT 1/16, Laplace 1, all in the file and frozen by its hash). Run `python3 -B -I k_to_prior.py --self-test`; healthy output ends `k_to_prior self-test: ok`.

| Item | Output | Rule |
|---|---|---|
| K2 | `k2_prior.json` feature_weights over the K2 prefixes | shrunk lift: w = ((a + c·b)/(\|A\| + c))/b with b the base rate among S1-S6 candidates, a the accepted candidates carrying the feature, c = 2 (fixed before any data), clamped to [1/16, 16]; with no accepted candidate every weight is 1, a never-accepted feature gets w ≤ 1 |
| K3 | `k3_prior.json` over the K3 prefixes (template kind) | same lift |
| K4 | none | **UNREPRESENTED**: `proposer-prior/1` has no promotion-rule field; counted in `LEDGER.json` |
| K5 | `k5_prior.json` candidate_weights | 1/16 for each exact text of a deterministic S1-S6 failure (soft, never a block) |
| P | `P0..P4/*_prior.json` (5 placebos, seed sha256(inputs, j)) | K2/K3: same keys, weight multiset permuted by hash order; **K5: rebuilt on the same number of other candidate texts from the space** (never equal to K5); the gate uses the median over the 5; fixed points are in `LEDGER.json` |

**Lossless means:** (1) every observation record is in `LEDGER.json` (unaccounted must be 0); (2) the counts behind every weight are stored in the file and `verify` recomputes each weight from them and re-derives the whole output byte for byte; (3) a feature not in the taxonomy is an error, never dropped; (4) what the format cannot carry (K4) is named in the ledger.

**Added after the falsifier review (#109):** `verify` recomputes every record's tags from the space (a mismatch, an unknown tag, or tags on a candidate outside the space is an error; outside-space records contribute nothing and are counted); the ledger lists records with at least one exported feature and the features seen but under no K2/K3 prefix (must be empty); the taxonomy must put every feature under a K2 or K3 prefix and K2/K3 prefixes must not overlap (one prior file per item, no double counting).

**Inputs the script needs and that do not exist yet:** `obs.jsonl` (gate/harness event records of cycle 1, tagged with the fixed taxonomy) and `taxonomy.json` (frozen by the falsifier, sha256 c47380ba…d04138) and `space.json` (the falsifier's proposer-space/1). The prose files in `engineering/k_bundle_cycle1/` carry no machine-readable observations, so they cannot be converted; with them the export would be empty and arm K would equal arm 0.

**Rev 3 of the converter (falsifier findings, D-072):** a record with a non-null `tag_error` is **refused** (it was counted as outside the space); a candidate that equals a space text after whitespace normalisation but not byte for byte is **refused** (exact bytes are canonical, tagger_v2); `convert` and `verify` take a **source space** (`--space`, tags the events) and an optional **target space** (`--target-space`, the K5 placebo texts); the ledger records both space hashes and says that **K5 is inert across cycles** (exact texts of the source space match nothing in a different target space).

**Cycle-2 baseline, recorded:** measured by the falsifier on the real inputs, all 18 cycle-1 events fall outside the cycle-2 space, so K2, K3 and K5 are empty and **arm K equals arm 0 for cycle 2** (after the proposer's initial-prior fix). That is the honest cycle-2 baseline of a two-cycle chain, not a failure of K.

**Rev 4 of the converter (falsifier lift-bias finding, D-073):** the Laplace lift could give a never-accepted feature weight above 1 (3.83 on a 21-event run; K ranked worse than arm 0); replaced by the shrunk lift above, with tests that an unseen feature is neutral, a never-accepted feature is at most 1 and no accepted candidate gives all weights 1. New flag `--items` (`K2,K3` for the knockout study, which drops K5).
