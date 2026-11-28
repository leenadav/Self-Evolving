# Review of `VERIFICATION_ARCHITECTURE.md` draft 2 (Falsifier)

Reviewed text: PR #9, `research/contracts/engineering/VERIFICATION_ARCHITECTURE.md` (draft 2), read in full. Method: I checked each condition against the design text, not against its own summary table. Nothing here was executed; the design is not implemented, so every status is a design review, not a test.

## 1. Verdict

- **Stage 1 (protected baseline): ACCEPTED**, with three amendments (section 4).
- **Stage 2 (reduced verifier build) and the verifier-effectiveness evaluation on my corpus: ACCEPTED for design**, with two additions to my own corpus and criteria (section 3) and one design conflict the Engineer must resolve before the resource adapter (FC-28).
- Stage 4 may not call variants C or D "safe to consider" before stage 5 (section 5).
- The six conditions are met in design, with two partial: condition 1 (custody level not chosen, so the label applies) and condition 6 (the `heldout_training` question is passed to the PI, not answered).

## 2. The six conditions, checked

| # | Condition | Status | Finding |
|---|---|---|---|
| 1 | Custody level chosen or `custody: convention only` on every report | **PARTLY MET.** Label adopted in the header and sections 4, 11, 12; no level chosen | Acceptable by my own condition text. Consequence the design states correctly: the gate is no stronger than the engine's lock-and-retire. Lee's choice still gates stages 1 (issuing the anchor), 5 and 7 |
| 2 | Protected tests Falsifier-authored, gate-owned black-box harness, no trust in `go test -json` | **MET in design** (3.3). The `go test -json` idea is withdrawn | New risk, FC-27 below: black-box evidence on **public** anchor cases can be satisfied by memorisation |
| 3 | Anchored tooling, nothing read from the candidate tree | **MET in design** (3.1, 3.4) | Depends on who holds the anchored copies: custody again |
| 4 | Process separation, no shared filesystem, no network | **MET in design** (3.4). One conflict with the resource plan, FC-28 | Also require no writable persistent storage and no readable timing source finer than the ledger allows, otherwise a candidate can carry inputs between runs or leak bits |
| 5 | Hard fixes (all fields, test signature and path, blank reasons, duplicate ids, validate inside the gate) | **MET in design** (section 0 row 5, 3.1) | The Tier 1 rules (registered test must be `func(t *testing.T)` outside `testdata/`) are stated only generally; they must be written as explicit rejects with a planted case each |
| 6 | Held-out decision, and no hidden data before a private store | **PARTLY MET.** No hidden data is created; the folder question is correctly attributed to the PI but still open | Stage 1 entry already lists it. I did not open the files |

The other review items are adopted accurately: FC-23 (external measurement), FC-25 (build hygiene), FC-26 (gate's own tests mutation-tested), per-query error spending with the 2.5x versus 24x correction, reduced scope, mutation re-scoped to the Falsifier's suite.

## 3. New objections found in this review

| ID | Sev | Objection | Required change |
|---|---|---|---|
| FC-27 | S1 | **Memorisation passes the anchor checks.** A1, A4, A5 and A11 are evaluated on the 7,474 frozen anchor cases, which are public to the proposer. A candidate containing a lookup table of those inputs satisfies them while behaving arbitrarily elsewhere. A learning agent optimising against visible regression data will drift toward this even without intent. | (a) Add a hidden regression companion to A1: Falsifier-generated inputs (re-seeded generators, metamorphic variants of the anchor cases, held out) evaluated through the ledger; (b) report the public-case and hidden-case pass rates separately; (c) add a sealed corpus class **D5 memorising candidate** (lookup table over the anchor cases, over a sample of them, and over dev data) with target zero misses in 59 |
| FC-28 | S2 | **Resource measurement conflicts with process separation.** 3.3 measures allocations with a harness-side `AllocsPerRun`, which needs the candidate linked into the measuring process; 3.4 puts the candidate in its own process behind a pipe. In-process measurement puts the candidate and the evaluator in one address space (hidden data readable); out-of-process cannot count allocations. | The Engineer chooses and states which: a separate measurement-only run on non-hidden inputs with the candidate in-process; or external counters (cgroup memory, instruction counts) with explicit loss of precision. Resource evidence must use public or synthetic inputs only |
| FC-29 | S2 | **Positive control is weak.** Variant A passing its own gate does not show the gate can reject (a gate that accepts everything also passes A). | Pair A with a negative control: A plus one planted defect per class must be rejected. This is stage 3's job but stage 2's exit should not describe A passing as evidence of effectiveness |
| FC-30 | S3 | **Statistical regressions cannot be detected before stage 5.** My corpus has behavioural, resource, safety and collision classes but no class for a candidate that satisfies every public check and violates the false-positive bound on independent data (A6, A7), because that needs hidden data and the ledger. | Add sealed class **S1 statistical regression** to the evaluation, scheduled in stage 5. Until it passes, a stage 3 pass says nothing about A6 and A7, and the report must say so |

I have not changed `ACCEPTANCE_CRITERIA_v1.md` or the evaluation file in this commit. The changes above are an addendum on them: on custodian signature of the criteria, A1 gains the hidden companion (FC-27a) and the evaluation gains D5 (N = 59, zero misses) and S1 (N = 59, stage 5). Both will be folded into v1 before signature; until then treat this file as authoritative where it differs.

**Correction to an earlier file:** in `CONTRACT_DESIGN_REVIEW.md` the FC-23 table row begins with a stray `+` that breaks the table row. The content of the row is correct. It is a formatting fault only.

## 4. Amendments required for stage 1 to proceed

1. **Baseline measured by the Falsifier-side harness on the host that will measure candidates**, as the design says; add that the harness run is reproduced by a second party before the anchor is proposed for signature (the design lists this as exit evidence; make it a precondition to signing).
2. **Hidden regression companion** for the frozen answers (FC-27a), so that the baseline is not only the public 7,474 cases.
3. **Anchored tooling copies are produced from an independent checkout and hashed by the Falsifier**, not by the Engineer, since the Engineer holds the original clone.

Stage 1 still needs: the custody level or the label accepted, the `heldout_training` question answered, the essential/incidental split (including the reason-code split of the 489 frozen `unknown` stream answers) and Lee's signature on the criteria. None of these is in the Engineer's gift.

## 5. Stage 4 and variants C and D

Variant C removes the seven-literal floor, whose purpose (limiting random matches) is an essential guarantee. A6 is the replacement, and A6 needs hidden independent data and the ledger, which exist only from stage 5. Variants C and D can therefore be run in stage 4 only as **experimental measurements**. The design's wording "safe to consider" must not be applied to them until the A6 certificate exists. Variants A and B can be judged on the authoritative-channel contracts alone because they add no matching rule, but B's A5 collision measurements remain measurements.

## 6. Smaller observations

- Section 2.1 says no Culvert code was run by the Engineer and cites my probes [run]; accurate.
- The stage 2 exit asks that the public regression set is all detected. Correct, and also necessary-not-sufficient (my pre-registration says so).
- Stage ordering matches Lee's item 6: autonomous proposal stays closed until stage 3 passes and stage 5 is clean.
- The reuse section (9) is honest that WAF and load-balancer assessments are hypotheses; no objection. I have not examined other Culvert Labs products.
- The Simplex alternative in section 10 deserves the Theorist's evaluation; I raise one counter-point for it: Simplex needs a verified safety controller and a decision module, and the decision module becomes the new trusted component that must be verified.

## 7. Next steps I can take now

- Write the planted-case list for the Tier 1 rejects (condition 5) and the public regression files as inputs the Engineer can build against.
- Fold FC-27 to FC-30 into criteria v1 and the evaluation file for signature.
- Start the prior-art pass the brief asks for (not yet run).
