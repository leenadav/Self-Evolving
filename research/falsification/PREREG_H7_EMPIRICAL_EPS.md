# Preregistration H-7: does at least one C-only protocol survive direct empirical certification at eps = 3e-2 on S6?

Theorist's H-P1 (LIMITS_AND_CERTIFICATION_PATHS.md, 0e2c38f, D-029) at the size S6 allows. Published before any rule hit is counted on S6. cgate-v2 stays frozen and is not used for admission here; no authoritative output changes; this is an offline measurement in the experimental channel.

## Inputs (hashes)
S6-cluster training corpus c434c5fd71dd810478a9c853c5392ceecc74900cc3577bd3b9b065e17625f6be (151 unique cluster units: 91 TCP, 88 UDP, some in both). H-2 description, converted: fb25535f94d02b7ce22db75abb91c33c2c470baf15daec82a187296e9e63208d (from f7aae570..., authored independently before S6 existed). Secondary description: H4 minimal, 68df4d2895fde8d4be7c8837de271662b3de73b628d607a50125e84b6eda4e07. H4 messages 2551c5b85745d7eb49213b5fd91fa4c53d465bb990f8fdffc4e7d23adfa1102a (non-blind, fourth use, only for the non-vacuity check). Build: frozen expvariant 0bfb334a...917c (v1 `specc`, variant NEG-ALL: every supported rule, no bits gate, no empirical gate).

## Partition (fixed now, before any count)
Cluster c is in the selection part S_sel iff int(sha256("h7-partition:" + c), 16) mod 3 = 0, else in the confirmation part V. Result: S_sel 51 clusters, V 100 clusters (TCP 57, UDP 63 per transport; pooled unique units 100). A cluster hit means at least one of its first messages is matched by any rule of the tested set.

## Procedure
1. Candidate set: every supported rule of the H-2 description compiled by `specc` (v1), run as NEG-ALL.
2. Selection on S_sel: drop every rule that matches any S_sel message. Keep only rules the compiler lists as A-inexpressible (C-only). Nothing is selected or tuned on V.
3. Confirmation on V, one look: k = number of V clusters hit by the surviving C-only set. Certified at eps = 3e-2 iff k = 0 (95% one-sided Clopper-Pearson upper limit 1 - 0.05^(1/100) = 2.95%). k >= 1 is not certified (k = 1 would need 157 units); the exact upper limit is reported. No drop-and-retest on V.
4. Non-vacuity: a surviving rule counts as an admitted C-only protocol only if its protocol has at least 2 labelled positives in the H4 messages (labels = the description author's ports) and the rule matches at least 50% of them. Reported as non-blind (fourth use) and descriptive; a rule that never matches anything certifies nothing.
5. Result variable: the number of admitted C-only protocols; also report which surviving rules exist, per-rule S_sel and V hits, and the secondary run on the H4 minimal description. Optional descriptive extra: exact upper limits at k observed.

## Prediction and kill
Prior that at least 1 C-only protocol is admitted: 0.3 (the theorist's prior for the stage; the weak-spec rules of H4 are the candidates, and half of them have 7-byte-free weak bits that real negatives are likely to hit). Kill: 0 admitted means direct certification at eps = 3e-2 and N = 100 does not rescue the C-over-A claim at this data size, and H-P1 (eps = 1e-2, N >= 473) is not supported by this evidence. A positive result is a statement about the S6 mixture (clusters of public captures, equal weight), not about deployment, and is labelled `empirical-eps (mixture)`, never `verified`.

## Limits stated now
Units are clusters of public captures; General/Unsorted files are treated as separate clusters (optimistic). The bound is per cluster of the test mixture, not volume-weighted flow FP. Descriptions are spec-only and from memory. The S6 corpus was seen in the cgate-v2 compile (tiers), not for rule hits. Selection used S_sel only.
