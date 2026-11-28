# Held-out custody log (Falsifier)

No durable private store is available (coordinator, 2026-11-28), so custody uses salted hash commitments with the data in the Falsifier's session workspace only. Entries are append-only.

| Date (UTC) | Event | Commitment |
|---|---|---|
| 2026-11-28 | v1 sealed: 6 synthetic specs, idiom-pool method (high overlap with the theory's primitives) | `e752164907388f093b6dfa01441bdcd3d8a14e6ebbada9f44c99a76d033f4adf` = sha256(salt + canonical spec JSON) |
| 2026-11-28 | v2 sealed: 6 specs from a random low-level wire-op generator (low overlap; two specs carry one idiom) | `e1b8ce141725a7ea98764969d152552efd6a608700e9f39dc645e7fe7b84acc2` = sha256(salt + sha256(generator source) + canonical spec JSON) |
| 2026-11-28 | Integrity check: both commitments recomputed from the workspace files and match | v1 and v2 as above |
| 2026-11-28 | Transfer track closed (Phase F, F-14). v1 and v2 were never opened or used in any round; no result depends on them. Tier 2 captures (feasibility data, commitment `17458b861f0ebff69c7acc34c0af1ef9f162f150a523116060883b84c12f2bcf`) were not used either; T-2 is shelved and D is not run. If the track reopens, regenerate with new seeds and salts if the workspace is gone (procedure below) | no new commitment |
| 2026-11-28 (17:20 UTC) | Workspace check after closure: the v1 and v2 files (specs, salts, v2 generator and seed) still exist in the Falsifier's session workspace, and both commitments recompute from them. The workspace is ephemeral and is lost when the session container is reclaimed; at that point both commitments become unverifiable and are to be marked void under the procedure below | v1 and v2 as above: still valid |

## Procedure if the workspace is lost
Regenerate the affected set with a new seed and salt, publish the new commitment as a new row here (the old one is marked void, not removed), and note that any result that used the old set is unverifiable. Do not reconstruct a lost set from memory. Any set already used in a round is not reused (T8).

## Reveal
At evaluation time the Falsifier releases the specs (and for v2 the generator source) and salt so that anyone can recompute the hash. Until then the Engineer and the baseline author receive only pass/fail per round.
