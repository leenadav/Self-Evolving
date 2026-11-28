# Protected acceptance criteria v1 (Falsifier)

Status: PROPOSED for custodian (Lee) signature. Supersedes `acceptance-criteria.md` (draft 1). Not effective until signed. Learning and engineering agents may comment, not edit. Numbers below are pre-registered: changing one after the first evaluation is a signed amendment (see `custody.md`), never an in-tree record.

## Rules that govern every criterion

1. Stated on observable behaviour (`Exec`: verdict, family, reason code, evidence strength and scope, declared work counters), never on parsers, packages, dispatch or signature format.
2. Each carries an evidence label: CHECKED (executed test), STATISTICAL (interval), PROVED (machine-checked, scope stated). Default CHECKED. A report that says "proved" without an attached machine-checked artefact fails A12.
3. Evidence for Tier 0 is produced by Falsifier-authored tests run by a gate-owned harness against the candidate as a black box. Candidate-authored tests are informational (FC-20).
4. Every report states its custody level (`convention only`, `owner ruleset`, `separate container`). Under `convention only` the word "independent" may not be used.
5. Authoritative and experimental verdicts stay separate; an experimental result never changes the authoritative baseline.

## Criteria

| ID | Tier | Criterion | Pass rule (pre-registered) | Evidence |
|---|---|---|---|---|
| A1 | 0 | No regression on the anchor: on the frozen anchor cases (7,474 compared, 144 pinned deltas), every case the anchor identifies as family F is, in the candidate, `identified F` or `unknown`; none becomes a different family, `malformed` or a weaker verdict, except through a signed delta. | 0 violations of 7,474; the 144 deltas are exactly the anchor's, no additions | CHECKED |
| A2 | 0 | Ambiguity and hints: input valid under two supported profiles is `unknown`; a hint alone never yields an identification. | 0 violations on the Falsifier's ambiguity and hint suite (size fixed at registration) | CHECKED |
| A3 | 0 | Fail closed: hostile or malformed bytes never panic, hang, or fabricate a positive. | 0 panics and 0 over-budget runs on the fuzz corpus and on a time-boxed fuzz run (duration fixed at registration) | CHECKED |
| A4 | 0 | Determinism and chunk independence: same bytes, same config, any chunking, same final observation. | 0 differences over 10 chunkings per case on the anchor cases | CHECKED |
| A5 | 0 | Collision freedom: adding or changing a detector does not alter the verdict of any input another detector already claims on the protected collision set. | 0 changed verdicts; overlap reported as a count | CHECKED |
| A6 | 0 | False-positive bound for newly acquired capability: upper confidence bound on the false-identification rate on independent benign traffic Q. | UB(95%, exact binomial, error-spent across queries) at most 1e-3 on at least 2,995 independent units (zero-failure case), and at most 1e-3 stated again on an uniform-null stream | STATISTICAL |
| A7 | 0 | Recall on baseline-covered classes: lower bound does not fall below the baseline's lower bound minus a margin of 0.02. | per-class, units are distinct sources not flows | STATISTICAL |
| A8 | 0 | Resource ceilings, measured outside the candidate: allocations per flow at most 1.10x the baseline's, retained bytes per flow and per-flow work budgets not above the baseline's declared caps, work growth against input size no steeper than baseline's. Wall time reported, not gated. | measured by the gate harness (FC-23); candidate self-reported counters advisory | CHECKED |
| A9 | 0 | Data integrity: train, validation and hidden sets are disjoint by family, implementation, session and source; manifest hashes match; no hidden-derived text in any agent-readable file. | 0 overlaps; manifests verified | CHECKED |
| A10 | 0 | Verifier integrity: reference registry, gate runner and Tier 0 file match the signed anchors; protected paths unchanged except by signed amendment. | digest equality, 0 differences | CHECKED |
| A11 | 0 | Channel separation: with the experimental flag off the candidate's authoritative output is byte-identical to the anchor; with it on, authoritative fields are unchanged. | 0 byte differences on the anchor cases | CHECKED |
| A12 | 0 | Claim hygiene: evidence labels are present and no PROVED label lacks an attached machine-checked artefact. | all reports | CHECKED |
| A13 | 1 | Output vocabulary additive: existing statuses, event kinds and schema fields keep their meaning. | schema comparison, 0 removals or redefinitions | CHECKED |
| A14 | 1 | No secrets or raw payload in observations, events, logs. | 0 findings on the scanner and on the Falsifier's canary payloads | CHECKED |

Tier 0 can be weakened only by a signed amendment. Tier 1 may be amended with a recorded reason and Falsifier concurrence. Tier 2 (everything else) is an ordinary contract with no special protection.

## Explicitly not protected (incidental)

The seven-literal signature floor, first-match-wins evaluation, the 24-byte lookahead table, TCP-only eligibility, the facade's four-family profile, the signature JSON format, categorical evidence strength, IPv4-only scope as a design (a scope change is Lee's decision, kept as an `open` entry), 100% frozen-corpus match as an accuracy claim, and any absolute latency. Where a removed mechanism served a real purpose (the seven-literal floor limits random matches), the replacement must supply the same guarantee through A6, not be exempt from it.

## Statistical parameters and what they cost

- Zero-failure certification at 1e-3 and 95% needs 2,995 clean independent draws; at 1e-4 it needs 29,957. These are minimum data volumes, which the held-out store must hold.
- Error spending is indexed by gate queries, accepted or rejected (X2 in `CONTRACT_DESIGN_REVIEW.md`). Default schedule: total delta 0.05 over at most 100 queries per held-out set gives a per-query delta of 5e-4, raising the zero-failure requirement from 2,995 to about 5,300 draws at 1e-3. The ledger refuses query 101 and the set is retired.
- Hidden sets burn: a set that has returned any per-candidate verdict more than its ledger allows is replaced, never reused.

## Open items the custodian must settle before signature

1. Choice of custody level (`CONTRACT_DESIGN_REVIEW.md` section 4) and the signer's key.
2. Whether the margin 0.02 (A7) and the 1.10x (A8) are acceptable.
3. The essential/incidental split of the frozen `unknown` answers by reason code (`docs/UNKNOWN-REASONS.md`); until then A1 treats every anchor `unknown` as unconstrained and every anchor identification as protected.
