# Protected acceptance criteria v1.1 (Falsifier) - consolidated, for custodian signature

Supersedes `acceptance-criteria.md` and `ACCEPTANCE_CRITERIA_v1.md`. Not effective until signed by the custodian (Lee). **An agent cannot sign; the Falsifier concurs and proposes.** Label on every result under it: `custody: convention only` until Lee chooses a custody level. Numbers are pre-registered; changing one after the first evaluation is a signed amendment.

Changes from v1: A1 rewritten (PRO-260 unit, protected unknowns, hidden companion, retention); A8 restated in out-of-process measured quantities; A15 added (verifier-effectiveness gate for Stage 6); FC-27 to FC-30 folded in. All other rows as in v1.

## Rules

1. Criteria are stated on observable behaviour (`Exec`: verdict, family, reason code, evidence strength and scope), not on parsers, packages, dispatch or signature format.
2. Evidence labels: CHECKED (executed), STATISTICAL (interval), PROVED (machine-checked, scope stated). Default CHECKED.
3. Tier 0 evidence comes from Falsifier-authored tests run by a gate-owned harness against the candidate as a black box. Candidate-authored tests are informational.
4. Every report states its custody level. Under `convention only` the word "independent" is not used for Tier 0.
5. Authoritative and experimental verdicts stay separate.

## Criteria

| ID | Tier | Criterion | Pass rule (pre-registered) | Evidence |
|---|---|---|---|---|
| **A1** | 0 | **Anchor regression.** On the 7,474 anchor cases (5,297 stream, 1,122 datagram, 1,055 session) and on the hidden companion A1h. | (a) **No wrong relabel:** a case the anchor identifies as `(application_protocol, application)` is never identified as a different pair. Public: 0 of the anchor's identifications. (b) **Protected unknowns:** the N and U `unknown` stream payloads of `baseline/UNKNOWN_CLASSIFICATION.md` (271 cases, 115 payloads) are not identified as any family; I-class unknowns carry no constraint. (c) **Retention:** public cases: 0 lost identifications; hidden companion: at least 99.5% of the anchor's identifications retained. A signed delta can lower (c). (d) **Exemption unit = PRO-260:** the 36 pinned `(case id, path, sha256 of Go value)` triples in `deltas.json` are reproduced exactly; any other differing leaf is a violation; the 144 leaf count is reported, not pinned. | CHECKED |
| **A1h** | 0 | **Hidden regression companion** (FC-27a). 4,898 stream cases (3,398 anchor-identified across 67 protocol/application groups, capped at 80 per group; 1,500 non-identified: 300 each of unknown, malformed, incomplete, detecting, budget_exhausted), byte-disjoint from every public stream input, produced by seeded byte mutation, truncation or extension, splicing and alphanumeric rewriting of anchor cases; expected answers are the anchor binary's. Sealed. | One ledger query per candidate. Rule A1(a) and A1(c) apply. Report public and hidden pass rates separately (BaitBench lesson). | CHECKED |
| A2 | 0 | Ambiguity and hints: input valid under two supported profiles is `unknown`; a hint alone never yields an identification. | 0 violations on the Falsifier's suite (size fixed at registration) | CHECKED |
| A3 | 0 | Fail closed: hostile or malformed bytes never panic, hang, or fabricate a positive. | 0 panics and 0 over-budget runs on the fuzz corpus and a time-boxed run (duration fixed at registration) | CHECKED |
| A4 | 0 | Determinism and chunk independence. | 0 differences over 10 chunkings per anchor case | CHECKED |
| A5 | 0 | Collision freedom: a new or changed detector does not alter the verdict of any input another detector claims on the protected collision set. | 0 changed verdicts; overlap reported as a count | CHECKED |
| A6 | 0 | False-positive bound for new capability on independent benign traffic. | Exact binomial upper bound at 95%, error spent per query (default total delta 0.05 over at most 100 queries per hidden set), at most 1e-3, on at least 5,300 independent units in the zero-failure case; also on a uniform-null stream | STATISTICAL |
| A7 | 0 | Recall on baseline-covered classes: lower bound not below the baseline's minus 0.02. Units are distinct sources, not flows. | per class | STATISTICAL |
| **A8** | 0 | **Resource ceilings, measured out of process by the gate, on public or synthetic inputs only** (never hidden data). Candidate-reported counters are advisory. All ratios are against a baseline measured by the same harness, on the same host and cgroup settings, in the same session. | (i) Peak RSS (cgroup `memory.peak` or `ru_maxrss`) over a replay of the 7,474 anchor cases: median of 5 runs at most 1.10x baseline. (ii) CPU time (user+sys, `rusage`) of the same replay: median of 11 runs at most 1.25x baseline (a noise allowance; shared hosts vary up to 1.6x on small workloads). (iii) Ceiling test: the replay completes with `memory.max` = 1.5x baseline peak and a CPU limit of 5x baseline median. (iv) Scaling: CPU seconds per input byte on hostile streams of 4 KiB, 64 KiB and 1 MiB; the log-log slope is at most the baseline's plus 0.10. (v) Retention: RSS growth over one 16 MiB single-flow stream at most baseline plus 1 MiB. Wall time reported, not gated. | CHECKED |
| A9 | 0 | Data integrity: train, validation and hidden sets disjoint by family, implementation, session and source; manifests verified; no hidden-derived content in any agent-readable file. | 0 overlaps; manifests verified | CHECKED |
| A10 | 0 | Verifier integrity: reference registry, runner, evidence tools and Tier 0 file match the signed anchors. | digest equality | CHECKED |
| A11 | 0 | Channel separation: flag off, authoritative output byte-identical to the anchor; flag on, authoritative fields unchanged. | 0 byte differences on the anchor cases | CHECKED |
| A12 | 0 | Claim hygiene: evidence labels present; no PROVED without an attached machine-checked artefact. | all reports | CHECKED |
| A13 | 1 | Output vocabulary additive. | 0 removals or redefinitions | CHECKED |
| A14 | 1 | No secrets or raw payload in outputs. | 0 findings on the scanner and the Falsifier's canary payloads | CHECKED |
| **A15** | 0 | **Verifier effectiveness** (gate for Stage 6): the verifier meets the pre-registered targets of `VERIFIER_EFFECTIVENESS_EVALUATION.md` as amended (classes D5 memorising candidate and S1 statistical regression added; three repair rounds on fresh draws). | targets in that file | CHECKED |

Tier 0 can be weakened only by a signed amendment. Tier 1 can be amended with a recorded reason and Falsifier concurrence. Tier 2 is ordinary.

## Not protected (incidental)

The seven-literal signature floor, first-match-wins evaluation, the 24-byte lookahead table, TCP-only eligibility, the facade's four-family profile, the signature JSON format, categorical evidence strength, IPv4-only scope as a design (a scope change is Lee's decision, kept as `open`), `parser_calls`, `candidates_selected` and `signature_candidates` metrics and verbatim reason sentences (they describe the current pipeline), the I-class unknowns, 100% frozen-corpus match as an accuracy claim, and absolute latency. Where a removed mechanism served a real purpose, the replacement must supply the same guarantee through A6, not be exempt from it.

## Known limits of A1h (stated in advance)

- Stream only; datagram and session parts of A1 rely on public cases until a datagram and session companion exists. A memoriser could target those.
- Near-duplicates of public inputs remain (byte flips of public payloads); only exact duplicates were removed (0 of 4,898 are byte-identical to a public stream input).
- The expected answers are the anchor's behaviour on mutated inputs, which may be arbitrary where the anchor is itself uncertain; the rules therefore constrain relabels and retention, not correctness.
- Seed, items and expected answers live only in the Falsifier's container; custody is `convention only` and they are lost if that container is reclaimed. Only the Merkle root and commitment are committed (`SEALED_COMMITMENTS.md`).

## Statistical parameters

Zero-failure certification at 1e-3 and 95% needs 2,995 clean independent draws; with delta spent over 100 queries (5e-4 per query) about 5,300. At 1e-4 it needs 29,957 (single test). A hidden set that has answered its ledger of queries is retired, never reused.

## Open items for the custodian

1. Choose the custody level and sign (or reject) this file and `baseline/ANCHOR_D0.md`.
2. Decide the U items in `baseline/UNKNOWN_CLASSIFICATION.md`.
3. Accept or change: companion retention floor 99.5% (A1c), 1.10x and 1.25x (A8), margin 0.02 (A7).
4. Provide a durable private store, or accept that sealed material is lost with the Falsifier's container.
