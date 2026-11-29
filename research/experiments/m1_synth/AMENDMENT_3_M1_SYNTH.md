# Amendment 3 to PREREG_M1_SYNTH: V12 redesign after the first amended run (draft, before any new data)

Draft by the Theorist for the contract falsifier's review; goes on the stage-2 freeze card's change list. It replaces A1's V12 sensitivity logic and its qualifying rule. It changes no threshold of the differenced test, no hypothesis, no arm. **It is written before any data of the new design exists. Nothing in it was tuned on the runs below.**

## C0. What the first run of Amendment 1 showed (PR #245, seeds 4101 to 4103, as reported)

- main (4101): 132 of 200 evaluated (68 with no qualifying control); the differenced thresholds pass, but 132 < 150, so V12 is not accepted.
- sensitivity (4102, old constructive sampler on the real gap): d = 0.002 [-0.013, 0.016] type-agnostic, 139 evaluated; the old sampler is not flagged, so the sensitivity check fails.
- leak (4103, planted marker): d = 0.216 [0.195, 0.236] type-agnostic; fails as it must (the positive control works).

## C1. Why the differenced test cannot see the old sampler (a reading, to be checked by C2, not assumed)

The differenced statistic d = A_gap − median A_ctrl measures each input set against **ordinary traffic**. Both the real gap's inputs and a placebo gap's inputs are **conditioned on reaching a gap**, so both are separable from ordinary traffic for the same reason (selection), and the old sampler's own extra signature is not visible through that lens when the placebo is as separable as it is. A planted marker is visible because it is added to the real side only and is large. So d is a sound **leak** detector (4103 shows it) but a poor **sampler-artefact** detector. This is a reading of the result: the old build's 0.636 was measured against ordinary traffic with no placebo, which is why it looked large.

## C2. The redesign: a direct pairwise test added, with its own sensitivity check

V12 now has two statistics, both of which must pass; the differenced test of A1 is **kept unchanged** (it catches leaks).

- **V12-d (unchanged).** Mean (A_gap − median A_ctrl) ≤ 0.03 and its 95 % upper bound ≤ 0.05, type-agnostic and with type bytes, as in A1.
- **V12-p (new, pairwise).** For each evaluated task, a surface classifier of the same V5 features separates **the real gap's inputs from the placebo gap's inputs directly** (balanced accuracy P; first half of each class trains, second half tests; the median over that task's control kinds). **Type-agnostic variant only** (type bytes removed, because the real gap and its placebo legitimately sit on different kinds, whose type bytes differ by construction). **Pass: mean P ≤ 0.55 and its 95 % upper bound ≤ 0.58.** The thresholds are **proposed here before any data and are the contract falsifier's to confirm or move before the run**; they are the d-test's 0.03 and 0.05 around the chance level 0.5 plus a margin for a classifier trained on half a sample, and are not changed after any seed.
- **Sensitivity check, re-targeted.** The old constructive `_gap_input` sampler used for the real gap, against the same placebo gaps, **must FAIL V12-p confidently: the 95 % lower bound of mean P must be above 0.58**. The old sampler's difference from the conditioned one is exactly what a direct comparison sees. **V12-d's sensitivity check is dropped, with the reason written here (C1): a differenced test against ordinary traffic cannot be required to detect a sampler difference it is not designed to measure.** V12-d keeps its **positive control** (the planted marker must fail it) and V12-p's positive control is the same planted marker, which must also fail V12-p.
- **If the old sampler's mean P has a 95 % lower bound at or below 0.58, V12-p is not accepted as a detector, and stage 2 is closed as NOT VALIDATED** (the PI's rule), not repaired by moving a threshold.

## C3. Qualifying rate (fixes the 132 of 200)

The window was "a site of the same construct key on a different kind with traffic mass within a factor 2 of the gap's". Control kinds are now chosen in **tiers, decided now**, taking the first tier that has a control for the task and recording which tier was used:

1. same key, a different kind, mass within a factor 2 (as before);
2. same key, a different kind, mass within a factor 4;
3. any key, a different kind, mass within a factor 4, **only where the placebo can be planted with the gap's recipe shape (same removal form and value-rule form)**; where the plant is infeasible the kind is not a control.

The tier counts are reported; results are also reported **per tier** (tier-3 results are read separately, since a different key may differ for reasons other than the sampler). **A task with no control in any tier is excluded and listed, never padded; at least 150 of 200 must be evaluated, else V12 is not accepted.** No further widening is allowed after seeing the result.

## C4. Seeds and the stop rule

Fresh D seeds **4201 (main), 4202 (sensitivity), 4203 (leak and positive control)**, 200 tasks each, none used before (the registry of used seeds is checked; a used seed is refused). The seeds file overwritten by overlapping runs in 4101 to 4103 is fixed first: **one run at a time, one registry entry per run, restored from the report hashes**. All three runs are hashed with the V-test report. **If V12 (V12-d and V12-p, evaluated at least 150, sensitivity and positive controls as above) fails again, stage 2 is closed as NOT VALIDATED.** There is no third redesign.

## C5. Scope and the freeze slot

Nothing else in PREREG_M1_SYNTH changes. The hash goes in the `amendment_3` slot of FREEZE_M1_SYNTH.md at merge. **Separately, from the same result:** the generator marks no declared-limit decoys (`declared_limit_decoys: null`), so by the preregistered rule **S-c is NOT TESTED** unless the contract falsifier rules that the unmarked sibling limit sites count; this amendment does not decide that.
