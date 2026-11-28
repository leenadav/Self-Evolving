# Stage 0 pre-registration (written and pushed before the analysis is computed)

Date: 2026-11-28. Requested by the PI via the coordinator; checks defined in the Falsifier's `T2_REVIEW.md` section 4 (F-9). Dev families only (the 11 engine families); no capture, no new source, no held-out data. Diagnostic only: it changes no learner, arm, threshold or gate (any learner change would go through F-3).
Script: `run_stage0.py` (hash recorded in the commit message of this file; the results are not computed before that commit is pushed).

## Check 1: source-model length / E-field rate, all-messages rule vs >= 90 % rule
For each family, using all of its messages (the message is all chunks concatenated, as everywhere in this harness):
- **all-messages rule:** does the exhaustive v3 source model (`learner3.source_model3`, the exact builder used for KBs and PC1) contain an E1, E2, E3 or E4 segment? Same for the v2c source model (a LEN segment).
- **90 % rule:** over the v3 candidate space (offset < 24, widths, endianness, units, anchors, |delta| <= 16, E3 varint, E4, E2), take for each candidate the largest fraction of messages that satisfy it with a single delta (E2: the fraction that tile exactly; E4: single trailer). The family "has a length/E field under the 90 % rule" iff the best candidate reaches >= 0.90 of messages **and** the satisfying messages include at least 2 distinct lengths.
- Report per family: the best candidate and its fraction, both rule outcomes, and the count of families that have a field under each rule. This is a diagnosis of the builder, not a new builder; it is compared with the Falsifier's table (offset < 16 only, single relation) for consistency.

## Check 2: decomposition of A0 held-out misses
Learners: A0 under v2c (uniform) and A0-expr (uniform), plus A0-expr (freq) beside them; grid n in {2, 3, 4, 6}, the same 20 splits per n as every arm; certificate 19.93 bits; abstention as in the arms.
For each (family, resample): missed mass = 1 - recall. If the learner abstained, the whole missed mass goes to **abstention**. Otherwise each held-out message the model rejects is classified by which segments fail when the model is checked segment by segment:
- **len**: only length or E-field segments fail (v2c LEN counts as an E1 with u = 1, anchor end); trailer constants of E4 and the TLV tiling count as length/E-field;
- **const**: only CONST segments fail;
- **both**: a CONST and a length/E-field segment fail;
- **short**: the message ends before the model's fixed extent (cause is length of message, not a field value).
Per family the shares of total missed mass (including abstention) are reported per n and pooled over n.
**Headline length/E-field share (generous to structure):** (len + both) / total missed mass, including abstention in the denominator. Strict share (len only) and the share with abstention excluded are reported beside it.

## Decision rule (fixed now)
Let F_x be the number of families (of 11) whose headline length/E-field share is < 20 % under learner x. 
- **Stop condition (the PI's rule):** F_v2c >= 8 **and** F_v3uniform >= 8. Stopping closes the capture avenue, so I require both primary A0s to show it; if only one does, the result is "mixed" and I report it without stopping and without choosing.
- A0-expr frequency-ordered is reported as a robustness check and does not enter the decision.
- If the stop condition holds: report that T-2 capture is not worth running on the current learner and that the bottleneck is the constant-versus-variable decision; the re-scoping is the PI's. If it does not hold: structure causes are material and the Stage 0 part of F-9 is passed.
- Check 1 informs but does not decide. If most fixture families have a field under the 90 % rule but not under the all-messages rule, the E stop and PC1 are partly an artefact of the all-or-nothing builder, and PC1 must be rerun on a robust builder under F-3 (data-only, A0-only selection, at most 3 listed variants) before any capture. I will not build or run that builder in this step.

## Retraction recorded before computing
`E_REPORT.md` said the length-relation failure was likely because the fixtures are initial chunks, for most families. I checked that only for smb1 and smb2 (all-messages deltas). The Falsifier's table shows the relation holds for most messages in most families, so the "likely cause" paragraph is retracted as stated; the correct statement is the narrower one (all-messages builder finds no E field in five families). `E_REPORT.md` is amended with the Stage 0 outcome.
