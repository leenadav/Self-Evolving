# K2 to K5 (and P) to `proposer-prior/1` (Sonnet 1)

`k_to_prior.py` is a deterministic script (no hand-tuning; constants CLAMP 16, FAIL_WEIGHT 1/16, Laplace 1, all in the file and frozen by its hash). Run `python3 -B -I k_to_prior.py --self-test`; healthy output ends `k_to_prior self-test: ok`.

| Item | Output | Rule |
|---|---|---|
| K2 | `k2_prior.json` feature_weights over the K2 prefixes | smoothed lift of feature frequency among accepted candidates over frequency among all S1-S6 candidates, clamped to [1/16, 16] |
| K3 | `k3_prior.json` over the K3 prefixes (template kind) | same lift |
| K4 | none | **UNREPRESENTED**: `proposer-prior/1` has no promotion-rule field; counted in `LEDGER.json` |
| K5 | `k5_prior.json` candidate_weights | 1/16 for each exact text of a deterministic S1-S6 failure (soft, never a block) |
| P | `P/*_prior.json` | same keys, the weight multiset permuted by sha256 order (seed = hash of the inputs), so same size and format, wrong content |

**Lossless means:** (1) every observation record is in `LEDGER.json` (unaccounted must be 0); (2) the counts behind every weight are stored in the file and `verify` recomputes each weight from them and re-derives the whole output byte for byte; (3) a feature not in the taxonomy is an error, never dropped; (4) what the format cannot carry (K4) is named in the ledger.

**Inputs the script needs and that do not exist yet:** `obs.jsonl` (gate/harness event records of cycle 1, tagged with the fixed taxonomy) and `taxonomy.json` (the tag names the falsifier's space uses). The prose files in `engineering/k_bundle_cycle1/` carry no machine-readable observations, so they cannot be converted; with them the export would be empty and arm K would equal arm 0.
