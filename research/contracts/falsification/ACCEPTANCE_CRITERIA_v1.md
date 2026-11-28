> **SUPERSEDED by `ACCEPTANCE_CRITERIA_v1_1.md`. Do not sign or cite this file.** (v1.1 rewrites A1 and A8 and adds A1h and A15.)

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

This file's remaining sections (not protected items, statistical parameters, open items) are carried into v1.1.
