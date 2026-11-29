# Amendment 3 to PREREG_M1_SYNTH: V12 after the first amended run (draft, before any new data)

Draft by the Theorist, rewritten to the contract falsifier's ruling (adopted by the PI, 22:00 UTC). It goes on the stage-2 freeze card's change list with Amendments 1 and 2. It replaces A1's sensitivity check and its qualifying window. **The pass thresholds (0.03 and 0.05), both variants (type-agnostic and with type bytes), the 200-task size and the 150-of-200 bar are unchanged.** It is written before any data of the new run exists, and nothing in it was tuned on the runs below.

## C0. What the first run of Amendment 1 showed (PR #245, seeds 4101 to 4103, as reported)

- main (4101): 132 of 200 evaluated (68 excluded, no qualifying control). Both variants pass the thresholds, but 132 < 150, so V12 is not accepted.
- old-sampler run (4102): d = 0.002 [-0.013, 0.016] type-agnostic, 139 evaluated: the old sampler is not flagged.
- planted-leak run (4103, marker 0xA7): d = 0.216 [0.195, 0.236] type-agnostic and 0.049 [0.044, 0.054] with type bytes; it fails V12 as it must.

## C1. The sensitivity check: the leak control binds, the old-sampler run is a diagnostic

- **Binding.** The sensitivity check of the amended V12 is **the planted-leak positive control**: real-gap inputs carrying a planted surface marker must **fail** V12 (type-agnostic lower bound above 0.03). It did on 4103 (0.216), and it is rerun on fresh seeds. **The leak run must itself evaluate at least 150 of 200 tasks; a leak run that fails on too few tasks does not count as a pass of the control.** **Reported, not binding:** a **graded leak**, the marker on **25 % of the gap inputs**, reporting d in the same seed block (4203), so that the point where V12's sensitivity ends near the 0.03 line is visible.
- **Non-binding.** The old constructive `_gap_input` sampler run (real gap from the old sampler, placebo from the conditioned sampler) is **kept as a reported diagnostic and does not decide acceptance.** **Reason, written now:** V12 differences the gap against a placebo; a sampler difference that the gap and its placebo share cancels in the difference by design, so a differenced test cannot be required to flag it. A1's requirement that the old sampler fail V12 is withdrawn.
- **Confirmed (Engineer, from the code of PR #245: `v12_placebo.py` line 109 draws the real gap from the old sampler only, line 116 draws the placebos from the conditioned sampler).** A1's stated reason, a **sampler artefact**, was **wrong**: the earlier effect (the 0.636 type-agnostic accuracy of the original V12, measured against ordinary traffic with no placebo) was a **conditioning effect against ordinary inputs** (inputs selected for reaching a gap against traffic that was not). The wording of A1 and of the §8.1 note is corrected at the freeze.

**What a pass means (carried into every result statement).** "V12 passing means the gap's inputs carry no more surface information than a placebo gap of the same shape does; it does NOT mean gap-reaching inputs are indistinguishable from ordinary traffic, which no generator can offer and which V12's first run showed is false for any gap."

## C2. The qualifying window

The control-kind mass match widens from **a factor of 2 to a factor of 4**: a control is a site of the **same construct key** on a **different kind** whose traffic mass is within **a factor of 4** of the gap's (was 2). **Both numbers are stated here, and the rationale is the shortfall of 132, 139 and 142 of 200 evaluated against the bar of 150.** The bar stays at 150 of 200 and **is judged on the window-4 count; the window-2 count is reported alongside and not used**; a task with no control is excluded and listed, never padded; no further widening is allowed after the result. The number of controls per task and the evaluated count are reported for the old window (2) and the new (4) on the same tasks.

## C3. One redesign, one run

This is the one redesign. It is run once, on fresh seeds. **If V12 fails again (fewer than 150 evaluated, a threshold missed in either variant, or the leak control not failing), stage 2 is closed as NOT VALIDATED.** There is no third version.

## C4. Incident note and the seed registry

- **Seeds 4101 to 4103 are burned.** They are not reused.
- The seeds file was overwritten by overlapping runs and 4102 and 4103 were restored by hand. **The restored registry lines were checked against the V12 run logs and match, but **only by construction: both came from the same launch commands, so the check is not an independent record** and is not read as one.**
- **The registry becomes append-only (now `results/v12_seeds_used.jsonl`, PR #245) and is committed before the run.**
- **Seeds 4201 (main), 4202 (old-sampler diagnostic) and 4203 (leak control) are committed by hash first**, before any of the three runs. One run at a time, one registry line per run, all three reports hashed with the V-test report.

## C5. S-c, decoys and scope

S-c stays **NOT TESTED**: the generator marks no declared-limit decoys. Unmarked sibling limit sites are **descriptive only**, and designating decoys is a **separate generator freeze**, not part of this amendment. Nothing else in PREREG_M1_SYNTH changes. The hash goes in the `amendment_3` slot of FREEZE_M1_SYNTH.md at merge.
