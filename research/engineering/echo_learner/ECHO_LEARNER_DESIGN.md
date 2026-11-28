# Echo learner: propose echo∧const rules mechanically from S_learn lab traffic (design, before any code)

Author: Sonnet 3 (Experimental Engineer). **Design only; no number is shown.** Roadmap step 1 of the coordinator's path to the first end-to-end self-evolving run. Sits beside `research/experiments/learner_l1` (static first-message learner) and feeds the F rules of `research/engineering/variant_f` (PR #59). Experimental clone only; no authoritative output.

## 1. What it does
From paired units of S_learn lab sessions it finds, **without being told the relation**, (a) a field of the first request that reappears byte for byte in the first response (or, with the DTLS selector, server turn 2 to client turn 3), and (b) stable constants on each side that identify the family, and emits one `fprim.Rule` per family and stratum (JSON of the F atoms: Consts, Echos, Pair, Deny, claimed bits). The relation is discovered, not written from a spec, which is the difference from the five hand-written F prototypes.

## 2. Data and custody (K-E5 style, fixed before any run)
- **Input:** S_learn only: lab sessions the falsifier's partition marks as learn (open lineages), both directions, labelled by the **runner manifest** (family, lineage), never by engine output. Unit = session cluster (lineage x scenario), as for the learner; session count is reported, cluster count is the unit.
- **Never read:** held-out lineages (sealed), the agent echo baseline (B-AGENT) and the falsifier's custody files; the code takes paths as arguments and refuses any path under a sealed or custody directory name; a hash of the input list is logged. Non-target traffic comes from the other families' S_learn sessions in the same corpus plus the public captures of the learner (hashes only).
- **Split inside S_learn:** proposal half A and confirmation half B by cluster hash (fixed seed written in the config). A rule enters the list only if it survives B. B never feeds the claim bits.

## 3. Mining
1. **Pairing.** Replay each session through `fprim.Index`-compatible turn logic (turns = maximal same-direction runs): pairs (client turn 1, server turn 2) and (server turn 2, client turn 3). A session with no response (one-sided stub) is not a unit.
2. **Candidate relations.** For each pair and each width w in {4, 8, 12, 16, 20, 32} (and header names from a closed list: Call-ID, Via branch, Sec-WebSocket-Key) all placements (o_src, o_dst) where the bytes are equal, discarding degenerate values (all-equal, zero, 0xFF) and reflected pairs (A_d5, MinDiff 4). Counts of (o_src, o_dst, w) over the family's pairs give a **support** = share of pairs where the relation holds at the same placement.
3. **Admission.** Support at least 0.95 of eligible pairs of the family in half A and at least 30 pairs from at least 3 clusters (one lineage alone proves an implementation, not a protocol; K-E1: fewer than 2 lineages for a placement means the rule is labelled `single-lineage` and is not proposed for authority). Longest width wins over a prefix of itself; overlapping placements merge into one relation.
4. **Control (cross-pair).** Re-pair every response with a request of a different session and re-count: support must be at most 2^-8 after the degenerate screen, else the placement is a constant or a counter and is dropped (this is the learner's frequent-value screen applied to the relation).
5. **Constants (the ∧const part).** For each side, atoms at fixed offsets whose value is the same in at least 0.95 of the family's messages, ranked by rarity among **non-target messages that reach the offset** (same rarity, thin and Wilson rules as `learner.py`). Keep the rarest atoms until the F rule's constants plus the echo reach the claim target or the ladder is exhausted; at most 6 constant atoms per side (limit). Constants are empirical bits, never mechanism bits.
6. **Claim.** Echo bits = min(32, Renyi-2 of the field over non-target requests at the placement, with the 2^-4 frequent-cell screen), `assumed` when fewer than 30 non-target samples; no bit above the 32 cap, and **selection multiplicity**: the number of candidate placements examined in step 2 (N_c) is logged and the claim is reduced by log2(N_c) before the cap. The falsifier's lab null (A6') is what credits bits later; this number only ranks.
7. **Deny list:** values held by at least 2^-4 of non-target requests at the placement, capped at 16 entries; entries are hashes in the report, bytes in the rule (a rule is public code).

## 4. Output, M and freezing
One rule per (family, stratum, selector), sorted by the learner's risk score, then cut to M_e = min(30, rules surviving). **M_e, the rule list, the config and the input-list hash are written into one hash file before any blind unit is touched**; the file is hashed together with the learner's list (K-P3 style hash check). Counts reported unlabelled; no rho, no readiness claim.

## 5. Limits (explicit)
Pairs per session 8; sessions read per family 5,000; candidate (o_src, o_dst, w) tuples per pair 4,096 (a pair over this is ineligible and counted); window per message 1,500 bytes; memory O(tuples) with a hard cap 2^22 counters, exceeding it aborts the family (reported). Runtime is bounded by the same caps; no network, no clock input; Python 3.9 stdlib.

## 6. Tests (before any lab data)
Synthetic pairs generated by me from the NTP, SIP, DTLS cookie and WebSocket specs: the learner must recover each relation and its constants with no spec input; a family with no relation (random request and response fields) yields no echo; a counter or constant field is dropped by the control; a reflector family (response = request) is dropped by A_d5; a single-lineage relation is labelled; planting a relation at a shifted placement in half B only is not admitted. Flip test: the emitted `fprim.Rule` fires on every valid pair of the synthetic set and on none of the mispaired.

## 7. Kills (mine, fixed here)
**K-E1** fewer than two lineages support a placement: no authority proposal. **K-E2** the cross-pair control shows support above 2^-8 after screens for an admitted placement: bug, stop. **K-E3** it proposes a relation on the sealed or agent data: custody breach, stop and report. **K-E4** the learner recovers fewer than 3 of the 4 spec relations on the synthetic set: design fails, no lab run. **K-E5** an F rule it emits fails the falsifier's plant set (PR #56): rule discarded, not tuned.

## 8. Open questions
Q1 theorist: is log2(N_c) the right multiplicity correction for placement search, or should the claim be measured only on half B? Q2 falsifier: confirm the custody rule (partition file as input, refusing sealed and agent-baseline paths) and the split into halves A and B inside S_learn. Q3 both: support 0.95 and 3 clusters as admission floors.
