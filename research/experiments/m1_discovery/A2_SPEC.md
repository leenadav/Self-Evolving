# Arm A2 (host-typed knowledge): specification for pre-registration

Status: proposal handed to the plan thread for the M1/M2 amendment. Lee approved pre-registering A2 on 2026-11-29 at 08:45 UTC (cmsg_01HZERQioAbRPPw53sBZVkWJHTfdKHMPFWEkovsdSqnWEA). The plan thread writes and freezes the amendment; this file is input to it, not the amendment.
Source analysis: "Hermes assessment: independent validation", https://claude.ai/artifact/JWrJNWw3fsfEdM6JSDZvoy, sections 2, 4 and 5. Math: M06; M08 (PR #166), Props 1 to 5.

## 1. Question
Does knowledge the host already encodes (validators, dispatch, typed refusals, declarations, tests) reduce the cost of discovering and closing concealed gaps, beyond raw-byte learning (A0) and the fixed template space (A1)? Is any gain semantic rather than a side effect of a smaller space?

## 2. Arms (same tasks, budget, verifier, blind scoring)
| Arm | System | Status |
|---|---|---|
| A0 | the frozen M1 pipeline plus the current M2 (byte features, decisive bytes, literal inventory, echo learner on fixed placements, value sources F/G/H) | unchanged; the frozen pipeline is NOT modified |
| A1 | A0 plus the repair-template spaces (option E) | as in the plan |
| A2 | A0 plus the typed host graph (section 3) and the intent ledger (section 4) | new system id, its own pipeline hash |

## 3. Typed host graph (the "lifter", registered by hash before any run; M08 Prop 3 requires the representation and lifter to be registered)
Built only from the files the system is given after the knockout. Every file read is hashed in the provenance manifest.
- Node types: Field(family, offset, width, endianness, name); Predicate(kind in {Const, Range, LenRel, Checksum, Echo}, args); Validator(conjunction of predicates leading to Outcome); Probe(predicate, precedence position); Outcome(class in {Identified, Unsupported, Malformed, Budget, Ambiguous, NoDispatch}, reason string, site); Declaration(source file and line, family, text, flag); Example(input, outcome) from fixtures and tests; Relation(tier in {single, correlated}).
- Edges: checks, shadows (precedence), emits, declares, exemplifies.
- Extraction: static (Go AST path enumeration per outcome) plus an optional dynamic pass (instrumented byte reads per check on the system's own inputs). The lifter is target-free: it names no family, port, constant or site.
- Report two knowledge sources separately for the bits ledger (M08 Props 3 and 4): the skeleton (types, predicates, composition) and slot-indexed constants. An unordered bag of constants is lossy and is reported on its own line.

## 4. Intent ledger (M1 stage 1b)
- For each abstention cluster: its terminal site, outcome class and reason, the catalog flags of the families involved, and any declaration or test naming that behaviour.
- Tag each cluster: declared-limit (E0 of M08 Prop 1: Unsupported at the registered version, including no-hint queries on requires_hint paths), declared-scope, or undeclared. Malformed, Budget and Ambiguous are never excused; they stay gap candidates (M08).
- Only undeclared clusters rank as capability gaps by default. Declared-limit clusters are still reported, with their tag, so that a scorer can count both kinds.
- Consistency check: each declaration is checked against behaviour, for example a requires_hint flag against the dispatch chain having no probe. Mismatches are reported as findings. M08 notes that over-declaration is invisible to any statistic of (T, D), so this check catches only under-declaration and mismatch.
- Read declarations at the older version for version pairs (G-HIST), per M08.

## 5. M2 extension
- The edit language gains typed compositions: "Validator V ∧ Relation R over named fields, emitted at tier t, inserted at precedence slot p". Candidates name their fields and predicates.
- New candidate kind: correlated-tier relation (cross-message, over parsed fields). If it needs flow state the engine lacks, the candidate states that, and the verifier treats it as an architecture change: outside admission unless separately authorised.
- Declared limits are protected: a candidate that changes behaviour inside E0 is typed "policy change". It is reported, never admitted in this experiment.
- The echo learner's placement grid uses parser-emitted field boundaries in A2 (A0 keeps fixed placements).

## 6. Controls inside A2
- Ablation lattice over {intent ledger, field grammar, precedence graph, tests/fixtures} (full lattice, per the math lane).
- Semantic placebo A2-P: the same graph with field names and predicate kinds permuted within each family. Same size, meaning destroyed.

## 7. Tasks
- G-KO knockouts from the pending draw (protocol falsifier; unchanged keys and scoring).
- M3 tasks; M3-c later (theorist): intentional limits coupled to gaps, with a typed-refusal feature, its own confidence table, oracle ratio and placebo (permute the refusal marker), reported under the reference-class factor.
- NTP: a non-decisive demonstration only (known and contaminated).

## 8. Metrics
- M1: recall and precision against the falsifier's keys; false-gap reports on declared limits (new; computable from the host, needs no key); consistency findings.
- M2: coverage, space size, rank of the first accepted candidate, verifier queries, and bits per source by the chain rule (skeleton versus constants).
- Transfer: cost on task k against the number of earlier tasks, split into structure and constants terms; M07 negative-transfer test (T-NT).

## 9. Hypotheses (directional, frozen before any run)
- H-A2-1: A2 has fewer false gaps than A0 on hosts with declared limits, at no loss of recall on undeclared gaps.
- H-A2-2: A2 reaches A1's coverage with a smaller space, so the skeleton carries positive bits.
- H-A2-3: A2's transfer gain lies in the structure term ([G] in M08; treated as a hypothesis, not a theorem).
- H-A2-4: A2 beats A2-P on at least one of H-A2-1 and H-A2-2.
- Kill: A2 is no better than A0 on H-A2-1 to H-A2-3, or H-A2-4 fails (then the gain is space-size reduction, not knowledge).

## 10. Custody and constraints
- LLM-off for decisive runs. No change to the frozen M1 pipeline, the verifier, the gate or the acceptance criteria.
- Reference factor: A2 reads docs, tests and catalog. If a knockout removes code but leaves declarations describing it, doc-versus-behaviour mismatch is a reference signal. Before the draw is used for A2, the protocol falsifier decides how each knockout handles declarations and records the reference class per run (spec-class if docs are readable). No knockout specifics go to the builders.
- U-D (declarations truthful) is an assumption of A2, stated in every result (M08 Prop 1).
- Builders never read /mnt/project-files/baseline_prompts_*/ or sealed data.

## 11. Owners (proposed)
- Plan thread: the amendment text and hashes.
- Engineer ("Baseline the protocol detection engine"): the lifter and the stage 1b intent ledger (A2 system id).
- Integration engineer: M2 typed compositions and the harness provenance.
- Protocol falsifier: keys, scoring and the declarations decision per knockout.
- Contract falsifier: the reason-class transition scoring and the precedence-adversarial pool (verification side).
