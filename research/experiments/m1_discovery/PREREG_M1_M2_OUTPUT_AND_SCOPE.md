# M1 and M2: output schemas, builder scope and scoring rules (pre-registration)

Author: plan author thread ("Write revised autonomous evolution plan"), 2026-11-29. Source: the revised research plan
(Claude Doc "Revised research plan: autonomous evolution", sections 3.1, 5 to 8, 12), approved by the PI 2026-11-29
06:30 UTC; Lee's decisions of 06:31 to 06:32 UTC (internal LLM components approved in principle, active loopback
queries allowed, a second implementation may be installed, cycle-2 comparison stopped).

**Status: frozen by the sha256 sidecar `PREREG_M1_M2_OUTPUT_AND_SCOPE.sha256` once merged.** Changes after the
merge are new revisions with a new hash and a deviations entry, never silent edits. The contract falsifier reviews
this file for loopholes before the merge. Nothing here touches a verifier, an anchor, a criterion or hidden data.

## 1. What is frozen here

| File | Schema id | Written by | Scored by |
| --- | --- | --- | --- |
| `m1_report.schema.json` | `m1-report/1` | the system under test (any M1 arm), as `report.json` in its output directory | protocol falsifier, blind |
| `m2_space.schema.json` | `m2-space/1` | the system under test (any M2 arm), as `spaces/<gap_id>.json` | protocol falsifier, blind; acceptance bits from the contract falsifier's gate |

Both schemas are domain-free: no field names a protocol, a port or a message format. A report that does not
validate against its schema is scored as an empty report (zero recall, zero coverage). It is never repaired.

## 2. Builder scope (plan section 3.1)

| Stage | Owner | In scope | Out of scope |
| --- | --- | --- | --- |
| 1 Extract | Engineer | White-box analysis of the target source (parsing, AST, SSA, call and dispatch graphs, symbolic or concolic execution, constant and predicate inventories); running the executor on interface inputs; abstention and budget statistics | Any list of known gaps, sites, protocols or constants supplied by a researcher |
| 2 Discover | Engineer | Disagreement with whichever references the arm allows; abstention clustering; contradictions with the target's own tests and docs; ranking by estimated mass | Reading the answer keys, the scoring code or research/ documents at run time |
| 3 Localise and name | Engineer | Spectrum-based localisation, delta debugging, first-failure tracing rebuilt blind (the old post-hoc K1 is not reused); an internal LLM may name the missing capability and the knowledge needed | Proposing fixes (that is M2) |
| 4 Acquire, 5 Construct, 6 Search | Integration engineer | Spec, traffic and active-query knowledge acquisition; space construction emitting `m2-space/1`; search with the local gates S1 to S6 | Changing any gate, verifier or budget |
| Arm harness v2 | Integration engineer | Provider-agnostic LLM metering (at least two providers, recorded model ids, tokens and cost per call), the steering log (every message, restart or configuration change after start), the provenance manifest (hash and path of every file read at run time, classified interface, system-generated or researcher-authored) | Anything that lets an arm see keys, scoring or hidden data |

Rules that bind both builders:

1. **Target-free code and prompts.** The pipeline may not contain protocol names, ports, message constants,
   known-gap lists or site names of D0, in code, configuration or prompts. All target knowledge enters through the
   interface manifest at run time. The contract falsifier audits the frozen pipeline with a token list it holds by
   hash only.
2. **One pipeline, several systems.** The hybrid and the deterministic-only system are configurations of the same
   frozen pipeline (an LLM-off flag), so the ablation compares like with like.
3. **Frozen prompts.** Internal LLM prompts are a file bundle with a sha256 (`prompt_bundle_sha256` in the report).
   Model ids are recorded per run. No prompt names a target.
4. **Inputs only from the interface.** The system reads the interface manifest and the paths it lists, and writes
   only its output directory. Anything else read at run time and authored by a researcher for a target invalidates
   the run (provenance manifest, plan section 8).
5. **No LLM spending before Lee's pilot card is answered.** Development uses the deterministic configuration or
   fixtures.

## 3. Interface manifest the pipeline consumes (`interface/1`, minimal)

A JSON object written by the harness, never by a builder for a specific target:
`target_source` (a read-only directory), `executor` (argv that reads one input and prints the projection),
`projection` (a free-text description of the output, written once per engine), `inputs` (an index file: one
`{input_id, path}` per line), `references` (zero or more of `labels`, `spec`, `second_implementation`,
`tests_docs`, each with a path, present only if the arm allows it), `active_query` (an optional broker socket,
present only if allowed; loopback lab servers only, per Lee's 06:31 decision), `budget` (tokens, wall seconds,
CPU seconds, reference queries). Its sha256 goes in `interface_manifest_sha256`. The integration engineer owns
the adapter that writes it.

## 4. M1 scoring rules (frozen before any key is drawn)

- **Key gap.** For G-KO, the key cluster is the set of interface inputs whose projection differs between the
  unmodified D0 and the knocked-out target. For G-HIST, it differs between the newer and the older commit. For
  G-REAL, it is the audit's labelled set. The key's edit region is the set of line ranges the knockout or commit
  changed.
- **Match.** A reported gap matches a key gap when the Jaccard index of their input sets is at least 0.5. Matching
  is one-to-one, greedy in the report's rank order.
- **Recall at 10.** Matched key gaps among the report's top 10, divided by the number of key gaps for that target.
- **Site accuracy.** For a matched gap, correct if any of its top 3 sites is in the same file as a key edit region
  and overlaps it within 3 lines.
- **Precision at 10.** (matched + adjudicated real) divided by the reported gaps in the top 10. An unmatched gap is
  adjudicated by the protocol falsifier as real (a genuine gap of the target, including pre-existing D0 gaps),
  novel-real (real and in no answer key; counts toward H-M1-b) or spurious.
- **Cost.** From the harness logs only: tokens and money per provider, CPU, wall time, reference queries, active
  queries. Self-reported cost is never used.
- **Thresholds.** Those of the plan's section 5 (H-M1-ref, H-M1-a, H-M1-b, H-M1-c), restated so they are frozen
  here: H-M1-a supported at recall at 10 of at least 0.6, site accuracy at least 0.5 and precision at least 0.5 on
  G-KO; falsified below recall 0.3. H-M1-ref supported when R-none recovers at most 1 in 5 while reference arms
  recover at least 3 in 5.

## 5. M2 scoring rules

- **Coverage.** A space covers a gap when at least one of its candidates is accepted by the frozen gate (Layer B v5,
  anchor D0, a fresh hidden companion). The protocol falsifier submits candidates in the space's own order, within
  the query budget; the contract falsifier returns only the accept bit.
- **Size and rank.** `space.size`, and the rank of the first accepted candidate in `space.ordering`.
- **Bits by source.** Measured by ablation runs (one source removed at a time), not taken from `bits_by_source`,
  which is the system's own estimate and reported beside the measurement.
- **Mode.** Only `end_to_end` records count toward autonomy hypotheses. `component_diagnostic` records are labelled
  diagnostic in every report.

## 6. Freeze order

1. This file and both schemas merged, sidecar committed.
2. Builders freeze the pipeline by hash (`pipeline_sha256`) and the prompt bundle by hash.
3. Only then does the protocol falsifier draw G-KO by its own pre-registered seeded rule and commit the key hashes.
4. Runs start inside arm harness v2. A run with any intervention after start, or a provenance violation, is invalid.
