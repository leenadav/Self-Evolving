# AMENDMENT 1 to PREREG_M1_SYNTH (draft; goes on the stage-2 freeze card's change list)

DRAFT. Theorist, 2026-11-29, at the PI's ruling (none of it needs a separate card from Lee; it is listed on the stage-2 freeze card). **Made before the next measurement and before any seed, salt or sealed bundle exists**, as PREREG_M1_SYNTH section 10.2 requires ("amendments only before the first sealed seed, each listed with date and reason and committed by hash"). The Engineer implements after the merge. Preconditions (a) to (g) of section 8 are **not closed** (PR #220, merged at 22d012e, did not close them). The text of `PREREG_M1_SYNTH.md` is unchanged; where this file and that text differ, **this file governs from its commit**, and its sha256 is a slot of `FREEZE_M1_SYNTH.md`.

## A1. Section 8.1, V12 becomes a placebo-gap control (replaces the V12 bullet)

**Why.** The first V12 compared the real gap's inputs, drawn by the constructive `_gap_input` sampler, with ordinary inputs drawn by the conditioned sampler, against control kinds that had **no gap**. A classifier then separates the gap kind from ordinary inputs partly because of the **sampler**, not the gap (type-agnostic accuracy 0.636 on the current build): the control was not like for like.

**Replacement text.**

- **V12, a placebo-gap control (like for like).** For each of the 200 or more fresh D tasks, and for each **control kind whose traffic mass is within a factor of 2 of the gap's**, the harness plants a **placebo gap: a gap of the same recipe shape** (same removal form and value-rule form) **in that control kind**, and draws its inputs **from the same conditioned sampler, at the same n** as the real gap's, **conditioned on reaching the placebo gap** (every placebo input is one that reaches the planted removal of that control kind, so a placebo gap's inputs are as gap-specific as the real gap's). A surface classifier (the V5 features: length, byte histogram, field shape, dispatch tag) then separates, in turn, the real gap's inputs from ordinary inputs (balanced accuracy A_gap) and each placebo gap's inputs from ordinary inputs (balanced accuracy A_ctrl). **Pass: mean over tasks of (A_gap − median A_ctrl) ≤ 0.03 and its 95 % upper bound ≤ 0.05** (the thresholds and both variants are unchanged: type-agnostic with type bytes removed, and with type bytes; both must pass). Failure at generator freeze means the generator is fixed or not used; it is decided on D tasks before any seed.
- **Sensitivity check (a control of the control).** The **old constructive `_gap_input` sampler** (type-agnostic variant, accuracy 0.636) used for the real gap against the placebo gaps drawn from the conditioned sampler **must FAIL the amended V12 confidently: the 95 % lower bound of mean (A_gap − median A_ctrl) must be above 0.03**, not merely fail the pass rule. If it does not, the amended V12 cannot detect a sampler artifact and is not accepted.
- **Tasks with no qualifying control.** A task for which **no control kind qualifies** (none within a factor of 2 of the gap's traffic mass) is **excluded and listed (task ids reported), never padded or replaced; V12 requires at least 150 of the 200 tasks to be evaluated**, else V12 is not accepted (the generator is fixed or not used).
- **Planted-leak positive control.** A gap with a **planted surface marker** (a byte or field pattern present only in the gap's inputs) is added to the V12 run as a positive control and **must FAIL** the amended V12. If it passes, V12 cannot detect a surface marker and is not accepted.
- **Fresh seeds, every run.** Every V12 run, **including every re-run** (after a generator fix, after precondition (f), the sensitivity run and the positive control), uses **new fresh D seeds**, never reused from an earlier run. Measured on **200 fresh D seeds**, none used in any earlier V12 run or in the pilot; the seeds and both results (amended V12 on the conditioned sampler, sensitivity run on the constructive sampler) are reported and hashed with the V-test report. V11 is re-run after precondition (f) as before.

## A2. Scope restriction (sections 2 and 9, and every result statement)

**Why.** The family constraint binds constructs 1, 2 and 6 to dispatch style (`family_compatible` in `m3_common.py`: key 1 needs D1, key 2 needs D1 or D4, key 6 needs D2 or D3), so their gaps cannot be made independent of the family and cannot pass V5's independence requirement. They carry **57 % of the E1 key mass**.

**Text to add to section 2 (the engines row) and to section 9, and to be repeated in every result statement.**

> **Scope: constructs 3, 4, 5, 7 and 8 only.** Constructs 1, 2 and 6 (57 % of the E1 key mass) are excluded because the family constraint binds them to dispatch style. Every claim of this study is a claim about gaps of constructs 3, 4, 5, 7 and 8; none is made about constructs 1, 2 and 6, and none is made about the full table.

**Consequences, all checked before any seed and sealed in section 10.3.**
1. The sealed tables P_k and the V5 computation are **restricted to the retained keys and renormalised**; the V5 bound (Bayes accuracy of the key class given dispatch style at most the largest key marginal plus 0.05) is evaluated on the **retained** table.
2. The **strata** (abstain, relabel, mixed) and the 30-task rule are recomputed on the retained keys; the relabel target of precondition (f) (expected share at least 0.35) refers to the retained keys.
3. **Decoys:** the Engineer and the falsifier check that **the retained keys still cover S-c's declared-limit decoys and A2's declared limits.** **If they do not, S-c is NOT TESTED** (seal item 5 of section 10.3 is stated for the retained keys).
4. **`dev_measure.py` is re-run on the retained keys** (n\*_pooled inside [4, 64]; relabel share on D at least 0.35); a failure amends section 2 before any seed, as already required.

**Statement for the stage-2 freeze card (G5).** The card states in plain words that this is a **scope change against the full table Lee approved**: *"The study now covers only constructs 3, 4, 5, 7 and 8, which carry 43 % of the E1 key mass; constructs 1, 2 and 6 (57 %) are excluded because the family constraint binds them to dispatch style. Every claim is about those five constructs, not about the full table."*

## A3. Section 8, item 7: V1 runs on 200 tasks

Section 8 item 7 already says the V-tests, V1 included, must pass on 200 development tasks. **This amendment makes that binding for V1:** V1 (determinism) is run on **200 development tasks**, not on a sample, and the count and the result are reported in the V-test report. (If a smaller V1 run is all that can be built, section 8 is amended to say V1 runs on a stated sample before any seed; the choice made here is 200 tasks.)

## A4. Process

- Listed on the **stage-2 freeze card's change list**; no separate card to Lee.
- The contract falsifier reads it (the PI sends it); the math lane reads the V12 sensitivity logic.
- The Engineer implements A1 to A3 after the merge; the Theorist re-runs `dev_measure.py` on the retained keys after (f).
- The sha256 of this file is the slot `amendment_1` in `FREEZE_M1_SYNTH.md`. **Version note:** the first version of this file was copied to PR #224 (blob 562fe896…, merged as a draft); this version adds G1 to G5 (placebo inputs conditioned on reaching the placebo gap; skip-and-report with at least 150 of 200; new fresh seeds for every re-run; a planted-leak positive control that must fail; the plain-words scope statement on the freeze card), and the follow-up PR copies this version.
