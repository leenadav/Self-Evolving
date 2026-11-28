# Loopback corpus: held-out family draw and custody procedure (falsifier)

Status: procedure, set before the engineer generates any traffic. Authority: Lee (2026-11-28, D-021): the falsifier keeps exclusive control of held-out data. No external or user traffic; IPv4 loopback only. Custody remains "convention only" until an enforced private store exists; this procedure minimises exposure and does not remove the need for one.

## 1. Scope and size (a number the plan must state)
The inventory (4b91044) has 27 independent TCP c2s clusters in tier A and 34 with tier B; only 9-18 have a real session peer. A held-out set of 30 families (NEXT_STEP_PLAN E1) would consume all of it. The loopback held-out is therefore the **session-level** test set for variant E and for controlled positives, about 40 percent of the clusters (12-17 TCP, 3 UDP), not the calibration set. Null calibration (H-N3) uses the S6 partition from public captures.

## 2. Order of operations
1. **Freeze the universe.** The engineer publishes the inventory (families, implementations, cluster map: implementations that share a code base are one cluster) as a file and its sha256. After this hash nothing is added or merged without a new draw.
2. **Spec reader first.** The independent spec reader writes descriptions for the protocols in the universe from public specifications only, and the description hash is published before the draw and before any traffic exists. Descriptions never see the draw.
3. **Seed.** Seed = the commit SHA of the commit that publishes the universe hash (not chosen by the falsifier). Rank clusters by sha256(seed + cluster id). Per transport and direction stratum, the first ceil(0.4 x clusters) are F_V, the rest F_S. At least 3 UDP clusters go to F_V if the universe allows.
4. **Publication.** The falsifier publishes only sha256(F_V list + salt), counts per stratum, and the seed. The engineer can derive F_V by exclusion from F_S (names known; this is accepted, traffic bytes are the protected asset).
5. **Engineer builds F_S only** (recipes, captures, S-LB for nulls and training). The engineer never runs a detector, `specc` or the gate on F_V traffic, never uses F_V families in S, rule fitting, thresholds or descriptions.
6. **F_V traffic** is generated from the same recipes by the engineer in a sandbox directory that is **not** under /mnt/project-files (readable by every thread), encrypted with a key the engineer generates and sends only to the falsifier by direct session message. Ciphertext may travel through project-files; the key never does. The falsifier decrypts in a private workspace, verifies the manifest hash, records the transfer in the custody log, and the engineer deletes the plaintext and the ciphertext. If a private channel for the traffic itself exists, use that instead.
7. **Controls before any look**: a planted 36-byte random constant must be `verified`, a planted 16-byte constant must land in the tier the formula predicts for the corpus N, a planted framing rule must be rejected at both tiers. A failed control stops the look.
8. **Commitment**: before the first run the falsifier publishes hashes of F_V manifests, descriptions, compiled sets, the rule list and the analysis plan. One look per commitment; the F_V traffic is spent for that claim afterwards (non-blind reuse is labelled).

## 3. What F_V contains
- **Sessions, not messages.** For each implementation: at least 5 sessions with different client operations, both directions, up to 4 turns, with capture timestamps and a turn index (turn = a maximal run of bytes in one direction, in arrival order). Interleaved cases are included to test K-E6.
- **Positives:** F_V implementations of protocols that have a hashed description. Recall is per implementation; a protocol with a single implementation is labelled same-implementation generalisation.
- **Negatives:** every other F_V cluster. False-positive counts are per cluster (unit-cluster Wilson), not per message.
- **Unit rule:** the unit is the cluster (shared-code implementations are one). Sessions of one implementation never count as independent units.
- Sink and stub pairs (no real peer) provide only first messages; they are marked as such and never counted toward session N.

## 4. Leakage and custody rules
- Names of F_V clusters may be known; F_V bytes, per-session results and any per-family score are not shared with the engineer, theory, or baseline lanes until the commitment is spent. Results are published at the aggregate level required by the analysis plan.
- The engineering lane does not read F_V files or the B-AGENT rule files.
- All F_V files, manifests and keys stay in the falsifier workspace; only sha256 values are committed. If the workspace is lost, F_V is regenerated with a new seed, the loss is recorded, and any claim that used it is void.
- Dedup and leakage: F_V messages whose first 64 bytes equal an S, S6 or training message are reported, not removed, since they show a shared base; they are flagged per cluster.

## 5. What this does not do
It does not make custody enforced (no private store). It does not create independence among families that share a library beyond the cluster map; the map must be conservative. It does not provide the 73-187 session units that E needs for a verified claim: the inventory gives 9-18 clusters with a session peer. The decision to build E waits for E0b and the public-capture count of flows with both directions (E0c).
