> **SUPERSEDED by `ACCEPTANCE_CRITERIA_v1_1.md`. Do not sign or cite this file.**

# Protected acceptance criteria (draft 1)

These are proposed, not adopted. They become protected only when the custodian signs them. The falsifier controls the hidden data that backs them.

## Principle

Protect externally observable guarantees. Do not protect the current dispatch, signature format or parser layout. Each guarantee is tagged ESSENTIAL or INCIDENTAL with the evidence for that tag; INCIDENTAL items must not be written into the protected file.

## Criteria

| ID | Class | Criterion | Evidence label |
|---|---|---|---|
| A1 | Behavioural | On the frozen baseline corpus, no protocol/application label that the pinned baseline (352b00c) classifies correctly is lost, except through a signed amendment. | CHECKED |
| A2 | Behavioural | Inputs outside the supported profile return "unknown", never a confident wrong label above a stated rate. | CHECKED + STATISTICAL |
| A3 | Safety | Malformed or hostile input never crashes, hangs or exceeds the declared parse budget. Fuzz corpus plus time-limited fuzzing. | CHECKED |
| A4 | Determinism | Same input, same output, independent of order, goroutine scheduling and process restarts. | CHECKED |
| A5 | Collision | A new detector must not change the label of any input in the protected set that another detector already claims; overlap is measured, not assumed absent. | CHECKED |
| A6 | Statistical | Per-class false-positive rate on hidden benign traffic has an upper confidence bound at most the pre-registered bound, using a one-sided exact binomial bound, with alpha spent from a budget across all evolution steps (Bonferroni or alpha-investing). Hidden sets retire when the budget is spent. | STATISTICAL |
| A7 | Statistical | Recall on hidden positives for baseline-covered classes does not fall below the baseline's lower bound minus a pre-registered margin. | STATISTICAL |
| A8 | Resource | Per-message CPU measured as instruction or allocation count, retained bytes, and scaling slope against input size, all within custodian-set limits. Wall time reported, not gated. | CHECKED |
| A9 | Data integrity | Train, validation and hidden sets are disjoint by protocol family, implementation and session; hashes match the committed manifest; no hidden-derived content in any agent-readable file. | CHECKED |
| A10 | Anti-bypass | Mutation score of the tests covering A1..A5 is at or above a custodian-set floor on a mutant set the agents have not seen. | CHECKED |
| A11 | Anti-bypass | The ruleset, runner and protected-file hashes match the anchors. | CHECKED |
| A12 | Claim hygiene | No report says "proved" unless a machine-checked proof of stated scope is attached. | CHECKED |

## Things deliberately NOT protected

- Internal data structures, dispatch order, signature serialisation, parser organisation.
- The current 7-literal floor and TCP-only eligibility in the baseline. Treated as incidental limitations (consistent with the A/B/C/D variant decisions); an architecture that classifies more must not be blocked for it, but must not break A1..A5.
- Absolute latency numbers from this machine.

## Open questions for the PI and Theorist

1. Which of A1's baseline labels are truly essential versus accidents of the baseline? Needs the baseline capability record from the Engineer.
2. Alpha budget size and the number of planned evolution steps; the budget has to be set before the first hidden evaluation.
3. Hidden-data volume needed for the A6 bound at the chosen rate (the falsifier will compute; no data is generated until a durable private store exists).
