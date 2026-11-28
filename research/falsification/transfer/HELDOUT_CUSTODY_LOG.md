# Held-out custody log (Falsifier)

No durable private store is available (coordinator, 2026-11-28), so custody uses salted hash commitments with the data in the Falsifier's session workspace only. Entries are append-only.

| Date (UTC) | Event | Commitment |
|---|---|---|
| 2026-11-28 | v1 sealed: 6 synthetic specs, idiom-pool method (high overlap with the theory's primitives) | `e752164907388f093b6dfa01441bdcd3d8a14e6ebbada9f44c99a76d033f4adf` = sha256(salt + canonical spec JSON) |
| 2026-11-28 | v2 sealed: 6 specs from a random low-level wire-op generator (low overlap; two specs carry one idiom) | `e1b8ce141725a7ea98764969d152552efd6a608700e9f39dc645e7fe7b84acc2` = sha256(salt + sha256(generator source) + canonical spec JSON) |
| 2026-11-28 | Integrity check: both commitments recomputed from the workspace files and match | v1 and v2 as above |

## Procedure if the workspace is lost
Regenerate the affected set with a new seed and salt, publish the new commitment as a new row here (the old one is marked void, not removed), and note that any result that used the old set is unverifiable. Do not reconstruct a lost set from memory. Any set already used in a round is not reused (T8).

## Reveal
At evaluation time the Falsifier releases the specs (and for v2 the generator source) and salt so that anyone can recompute the hash. Until then the Engineer and the baseline author receive only pass/fail per round.
