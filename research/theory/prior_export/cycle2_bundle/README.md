# Cycle-2 K bundle and placebos P0 to P4 (empty, as expected)

Produced by `k_to_prior.py` (sha256 `d286ed18…`, the #108 converter) from the falsifier's 18 cycle-1 events (`contracts/falsification/cycle1_events/obs.jsonl`), the frozen taxonomy v1 and the cycle-2 space (`space_c2/space.json`), `verify` ok. **All 18 events are outside the cycle-2 space, so K2, K3 and K5 hold no weights and every placebo is empty: arm K equals arm 0 for cycle 2** (the proposer's null-bundle equivalence, verified by the falsifier, #107 v2). This is the recorded cycle-2 baseline, not a failure of K. The files are committed so that the arm run has real inputs and the hashes are on record.
- `k2_prior.json`, `k3_prior.json`, `k5_prior.json`: the K bundle (`proposer-prior/1`, all weight maps empty).
- `P0/` to `P4/`: the five placebos (K5 rebuilt on 0 texts because K5 is empty; the placebo of an empty prior is empty).
- `LEDGER.json`: 18 records, 18 outside the space, 0 with an exported feature, unaccounted 0, K4 unrepresented (0 S7 records).
- `MANIFEST.json`: sha256 of every file and the inputs; the bundle hash is the sha256 of the manifest.
Caveat: K and P are indistinguishable here (both empty), so a K-over-P contrast cannot be non-zero in cycle 2; cycle 3 uses K of cycles 1 and 2.
