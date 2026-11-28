# Independent Evaluation Plan: scratch vs accumulated knowledge

Status: plan plus a sealed held-out commitment. Not yet run. This track does not touch the approved POC or protocol-detector.

## Arms (identical learner code, observations budget, compute budget, LLM, seeds)
A0 scratch. A1 scratch + engineer-written primitive library. A2 accumulated K frozen. A3 accumulated K continuing to adapt.

## Held-out sealing
The Falsifier generated 6 synthetic held-out protocol specs (random compositions of framing primitives; none published, none in public corpora, not derived from any curriculum implementation). They are stored only in the Falsifier's session workspace. Committed here is only a salted SHA-256 commitment over the canonical JSON:

`heldout_commitment_v1 = e752164907388f093b6dfa01441bdcd3d8a14e6ebbada9f44c99a76d033f4adf`

The salt is withheld and released with the specs at evaluation time so anyone can verify they were not altered afterward. Caveat: the specs live in an ephemeral cloud workspace; if that is reclaimed, the commitment is unverifiable and a new set must be generated and re-committed. A generator seed alone would not help since it was randomly drawn and not recorded.

Random specs may be unrealistically easy or hard; a realistic secondary set must be produced by independent implementations of the same behavior (unreleased) before any commercial claim.

## Experiments (pre-registered; thresholds to be fixed with the Engineer before any run, not by the Engineer alone)
E1 negative-transfer sweep over K/target overlap (0..1). E2 observational-equivalence pairs. E3 baseline ladder. E4 amortized compute and break-even. E5 LLM closed-book probe. E6 stratify by pre-computed family distance. E7 FP upper bound on look-alike negatives. E8 MDL versus cross-validation. E9 forgetting regression after each added protocol.

## Decision rules (draft)
- CPKT sample-efficiency survives if A2 reaches the target F1 in fewer observations than A1 with a paired-bootstrap 95% CI excluding 0 on the far family-distance band.
- Fails if A1 >= A2 within CI (commercial claim dead), or E1 shows significant negative transfer at zero overlap with no abstention.
- Any FP upper bound above the pre-registered limit fails the detection claim regardless of recall.

## Process rules
The Falsifier holds held-out data and scoring; the Engineer receives only pass/fail per round and fresh held-out per round (T8). Results are reported unfiltered including negative ones.

## Open items
Patent search; full reads of TransRE and DreamCoder ablations; agree thresholds with PI; confirm the curriculum list so family distance can be computed.
