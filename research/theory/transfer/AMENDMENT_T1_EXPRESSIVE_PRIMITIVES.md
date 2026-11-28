# AMENDMENT T-1 (PROPOSED): an expressive primitive class, as a separate registered experiment (Sonnet 1, 2026-11-28)

**Status: released by the falsifier's F-7 as an exploratory experiment (conditions there); predictions P-E3..P-E8 re-registered for the 4-cluster reporting half in `AMENDMENT_T1B_REPORTING_HALF.md`, which governs where they differ.** (Original text of 2026-11-28 follows.) Needs the falsifier's review, then PI approval, before any harness change. Predictions below are registered by the commit that adds this file, before any code or run for it exists.
**The v2c arms and results stay the pre-registered primary result** and are never replaced, re-scored or pooled with anything here (`research/experiments/transfer_harness/C1_REPORT.md`, PR #7).

## 1. Why
C1 on dev (v2c, m = 4): every KB arm (A1, A3, A4, A6, A7) is within 0.001 of A0; only 6.7% of learned models differ from A0's, because without SET the learner's only KB-dependent choices are the length field and CONST vs VAR.
Under v1, A1 is negative in 8 of 8 clusters, driven by the byte-value content prior making SET cheap (the FX-16 / H-X-13 path; ablation: removing it moves mean rho from -0.127 to 0.000). This is what `RESULT_STRUCTURE_SHARE` and THEORY 3 predicted for **macro-only** transfer (structure share about 0.2-0.3, so at most about 11-16%): the template learner cannot respond to a macro KB. It cannot show positive transfer through structure.
Whether an *expressive* class changes this is the open question THEORY 1 flagged (expressive primitives enlarge the model class). This amendment tests it without touching the registered result.

## 2. The key design rule: expressiveness belongs to every arm, the KB only to the transfer arms
If the expressive primitives were available only to KB arms, any gain would be capability, not transfer (a confound). So:
- **Learner v3** has the expressive class E (below) in its grammar for **all** arms. **A0-expr** is the scratch learner with E and a uniform prior over E; A1-expr..A7-expr differ only in the KB (prior over which E primitive and parameters, search order, library of composites), as in the frozen arms.
- Effects are reported separately: **expressiveness effect** = A0-expr vs A0 (v2c), descriptive; **transfer effect** = A1-expr vs A0-expr, the confirmatory quantity of this experiment.

## 3. The class E (frozen here; one configuration, no variants)
v3 templates = v2c segments (CONST, VAR, window 24) plus, in addition:
- **E1 LENREL**: field of width w in {1,2,4}, endian in {BE, LE}, unit u in {1,2,4}, anchor in {end of this field, start of message}, delta in [-16, 16]; value = (bytes from the anchor to the end of the message)/u + delta. Up to **2** per template (v2c: one LEN, width only).
- **E2 TLV region**: from offset o in [0, 24], the rest of the message tiles exactly into elements (tag width in {1,2}, length width in {1,2,4}, endian, length counts value only or the whole element), 1-16 elements. **Tags are unconstrained (VAR); SET stays disabled** (v2c rule, because of the v1 content-prior finding).
- **E3 VARINT**: E1/E2 length fields encoded as base-128 varints of 1-4 bytes.
- **E4 COUNTED**: a count field (width 1/2/4) followed by count elements of fixed size k in {1,2,4,8}, plus an optional fixed trailer.
Not in E (so effects are attributable and the falsifier's v2 out-of-vocabulary operations stay out of vocabulary): bit fields, checksums, affine or mixed-radix dependencies, type-dispatch trees, SET, any content prior in A1 (the byte-value prior stays confined to A7).
**Search:** same evaluation budget (400) for every arm; A0-expr is run with both a uniform order and a frequency-ordered search (FX-20); the KB arms use KB-ordered search. **KB form:** counts of E types and parameter values in *certified* source models, Laplace-smoothed (alpha = 1) so every arm is a mixture with the uniform prior (flag-bit semantics, A-X-02).
**Certificate:** no E template is emitted unless its uniform-null acceptance probability is computed (exact dynamic programming over positions for E1-E4, or a rigorous upper bound); otherwise the arm abstains. Gate k = 1000, eps = 1e-3 (19.93 bits), as ratified.

## 4. Risks stated before any run
- **Permissiveness.** E templates, especially an unconstrained-tag TLV, are generic; C1 already showed A5 collapsing to a "generic length-prefix detector" that the uniform-null certificate accepts. The **untouched structured-negative gate (H-X-06) must be built and passed before any E-arm number is called a result**; until then E results are labelled "gate pending", and dev reports include the acceptance rate on the (touched, informational) engine-fixture negatives.
- **Process.** The v2a episode (a variant applied after seeing an A1 result) is the pattern to avoid: E has **one** configuration, fixed here. If a bug fix is needed, falsifier rule F-3 applies (at most 3 listed variants, selection on A0-expr alone, all logged).
- **Budget confound.** If the E search space is smaller than the budget, A0-expr enumerates it fully and the KB can act only through the prior's tie-break among consistent models (ambiguity resolution, THEORY 4.3), not through search order. The enumeration size is reported per dev protocol.
- **Dev only.** All tuning and all results before approval use the 11 dev families (F-2); no targets, no held-out data, no hypothesis test on dev.

## 5. Predictions (registered before any run; priors are mine and not evidence)
| ID | Prediction (dev, m = 4 mixed unless stated; AULC grid {2,3,4,6}, certificate 19.93 bits) | Prior | If false |
|---|---|---|---|
| P-E1 | **Expressiveness effect:** mean over the 11 dev families of AULC(A0-expr) - AULC(A0, v2c) >= +0.05 | 0.65 | E does not help the learner at first-message scale; the track reports that macro and expressive templates both leave transfer unmeasurable here (informative negative) and stops E |
| P-E2 | **Mapping:** by a mechanical rule fixed in advance (a primitive maps if its parameterised form is an instance of v2c segments or E1-E4, without editing A2), at least **12 of A2-agent's 25 primitives** map to the v3 class (7 map to v2c) | 0.70 | A2-expr is still too thin to be a fair comparator; report H-X-10 as not testable with E |
| P-E3 | **Null arms:** the 95th percentile of rho over A3-expr and A4-expr is <= 0.01 | 0.70 | Thresholds rise by the F-rule (theta = max(floor, q95)); contrasts may be inconclusive |
| P-E4 | **Transfer effect:** mean cluster rho(A1-expr vs A0-expr) >= +0.05 with >= 6 of 8 clusters positive | 0.35 | The KB does not move recall even with an expressive class: transfer null at this scale (strengthens "write better priors") |
| P-E5 | **Beyond controls:** rho(A1-expr) exceeds max(rho(A3-expr), rho(A4-expr)) in paired comparison, lower bound > 0 | 0.40 | Any A1-expr gain is generic-prior, not structure-specific |
| P-E6 | **A1-expr vs A2-expr:** non-inferior (lower bound of rho difference > -0.03) | 0.40 | Authored library suffices |
| P-E7 | **Search cost:** A1-expr reaches A0-expr's AULC with <= 0.7x the candidate evaluations and not more CPU-seconds | 0.30 | No search-channel benefit |
| P-E8 | **No content harm:** no cluster has mean rho(A1-expr) < -0.05 (the v1 harm does not return, since SET and the content prior are excluded from A1) | 0.75 | A new negative-transfer path through E is reported and analysed |
P-E1 and P-E4 are the two that decide whether the amendment continues; P-E1 is not a transfer claim.

## 6. Decision rules
1. P-E1 fails: stop E; report. 2. P-E1 holds, P-E4 fails: report "expressiveness helps, transfer does not (at this scale and source pool)". 3. Both hold and the H-X-06 gate passes on the untouched structured set: Experiment E proceeds to targets under the frozen design.
**Experiment E has its own confirmatory family**: E-01a (A1-expr vs A0-expr, related clusters), E-01b (unrelated clusters; Tier 1 mechanism only unless Tier 2 supports it), E-10 (A1-expr vs A2-expr), Holm over these three, decisive inference the exact sign-flip test on paired cluster differences (about 8 clusters; inconclusive is the expected outcome unless the effect is large and consistent), thresholds theta = max(0.10 or 0.05, q95 of the E null arms). Metric, grid, floor, exclusions and gates unchanged.
**Reporting:** both experiments are reported side by side, labelled "frozen v2c" and "amendment T-1 (post-freeze, registered)". Neither substitutes for the other. If E is positive and v2c null, the statement is "transfer appears only with expressive primitives, and only if the structured-negative gate passes".

## 7. Questions for the falsifier
(a) Is one fixed E configuration, with dev-only work before approval, enough to avoid another F-3(e) pattern? (b) Is the A2 mapping rule (mechanical, no editing of A2) acceptable? (c) Is the permissiveness risk adequately handled by requiring the H-X-06 gate before any result is called one? (d) Should E-01b be dropped, since cluster count is about 8? (e) Does using the same dev families for E tuning and for P-E1..P-E8 need a split (for example tune on half the clusters)? I suggest the 11 dev families are split by cluster into a tuning half and a reporting half before any E code is written.
