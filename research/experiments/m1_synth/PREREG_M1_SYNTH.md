# PREREG_M1_SYNTH: the synthetic twin of G-KO for M1 (option C)


DRAFT, revision 4 (2026-11-29, after the contract falsifier's reviews and the math lane's power referee; the changes are listed in section 12). Theorist, for the PI. **Not decisive.** It becomes decisive only after the PI's review, the protocol falsifier's review, the contract falsifier's re-read and Lee's approval on a card, and after the freeze of section 10. Zero LLM spend, no hidden data, no key, no sealed seed, salt or table seen. Computed numbers [T] come from `theory/foundations/m1_synth_power.py` (self-test passes; section 6). Labels: **[T]** computed, **[G]** judgement, **[D]** a dependency owned by someone else.

Context: `theory/GKO_FALLBACK_OPTIONS.md` (option C, #204) and `GKO_V3_DECISION_TABLE.md` (#205, committed before the G-KO v3 count). **This study runs as that table says (option C runs whatever the walk's count is) and never fills, replaces, pads or relabels any G-KO stratum or result.** The math lane's `GKO_V3_SUPPLY_RISK.md` had not landed when this was written; the design here does not depend on D0's supply.

## 0. Answer first

1. **What this study is.** A new, separately registered study on synthetic engines from the M3 generator (`theory/M3_TASK_GENERATOR_SPEC.md`, Engineer's build in `engineering/m3_generator/`), in a *discovery* variant: the system receives an engine with one planted missing capability, ordinary traffic that contains the gap's kind at its natural mass β, and optionally a reference (labels L, spec text S). It must say where the gap is. The key is the planted site. Scoring is recall at 10 by cluster overlap, site accuracy and precision, as for G-KO. **There is no query interface**: no gate, no `check`, no `submit`, no submission cap; an arm writes its ranked report and is scored on it.
2. **Why it exists.** G-KO on D0 is short of supply and cannot power a system-versus-system comparison even at N = 30. A synthetic source can reach up to N_max = 128 tasks (section 5), where the S-c bounds of section 1 have the power in section 6.
3. **What it cannot claim.** Nothing about D0, real engines or real protocols, no pooling with G-KO, ever, and no evidence for H-A2-1/2 or for M1 on real engines (section 9).
4. **What it needs from others.** The Engineer's discovery variant with a salted held-out split (sections 8 and 10.1), the protocol falsifier's custody of the salt, tables, seeds and bundles, the contract falsifier's audits of the adapter, and the frozen arms run LLM-off.

## 1. Hypotheses (separate readings; new identifiers; the G-KO hypotheses are not re-read from this study)

**No multiplicity claim.** Each hypothesis below is a separate reading with its own named system, reference arm, statistic and decision line, written before any seed. None is a family-wise test; no hypothesis is adjusted for the others and none is "supported overall". All are read on the LLM-off configuration only.

**Statistics.** Recall is recall at 10 by cluster overlap (`PREREG_M1_M2_OUTPUT_AND_SCOPE.md` section 5); with one gap per task it is a 0/1 outcome per task. Every bound named below is a **one-sided 95 % bound from a family-level bootstrap**: 10,000 resamples of families (each family carries its 1 or 2 valid tasks), seed committed by hash with the scoring script, percentile method. The exact task-level Clopper–Pearson or paired bound is reported beside it, and **a claim is made only if both meet the line**.

- **S-ref** (twin of H-M1-ref), **read on system A0** (frozen M1 pipeline plus frozen M2, LLM off), comparing its R-none and R-all reference arms, per effect stratum. *Relabel stratum:* supported when A0-R-none's recall has an upper bound ≤ 0.2 **and** A0-R-all's recall has a lower bound ≥ 0.6; falsified when A0-R-none's lower bound exceeds 0.2. *Abstain stratum:* predicted that A0-R-none's recall has a lower bound ≥ 0.6, with the abstention-count baseline reported beside it. A0-R-label and A0-R-spec are reported descriptively, with no ordering predicted (Foundations Thm 3). *Mixed* tasks are reported separately and are in neither stratum test. The comparison arm R-all is named now; no other is substituted.
- **S-a** (twin of H-M1-a), **read on system A0 with reference arm R-all**: supported at recall ≥ 0.6, site accuracy ≥ 0.5 and precision ≥ 0.5, each by its lower bound; falsified when the recall upper bound is below 0.3. Pooled (all valid tasks, mixed included) and per stratum; per-stratum readings need the stratum minimum of section 5. Other systems and reference arms are reported descriptively.
- **S-c** (twin of H-M1-c; the comparison G-KO cannot power), **A2 versus A0, both with reference arm R-all, paired over tasks.** Statistic: the paired difference Δ = recall(A2) − recall(A0) over all valid tasks, with the family-bootstrap one-sided 95 % bounds. **One interval, three nested readings, no separate multiplicity claim:**
  1. **Material advantage (the registered S-c claim and the S-c verdict): lower bound of Δ ≥ 0.15.** S-c is *supported* only on this line.
  2. **"A2 better than A0" (a pre-declared secondary reading of the same interval): lower bound of Δ > 0.** It is not the S-c verdict; with a lower bound above 0 but below 0.15 the registered claim is inconclusive and the secondary reading is reported as such.
  3. **Falsified: upper bound of Δ < 0.15.** Otherwise inconclusive.

  No point-estimate rule. **S-c is read only if declared-limit decoys exist in the frozen generator build (M3-c, section 2); if they do not, S-c is NOT TESTED and is reported so, never as falsified.** **S-c is sized for a true Δ of about 0.30** (section 6.2): a true Δ between about 0.05 and 0.25 will most often be inconclusive for the material line. The placebos A2-P and A2-L run beside it and are descriptive only (section 6.3). A hybrid or coding-agent arm is not part of S-c (section 4).
- **S-th** (a tightness check of the budget law, **not** a test of Theorem 2), **read on system A0 with reference arm R-label (LLM off)**. Labels come as nested seeded subsets (prefixes of a fixed seeded order) of each task's label sample with n_L ∈ {8, 16, 32, 64, 128}; n_L = 0 is A0-R-none, reported as C(0).
  - **Curve.** The **pooled normalised gain** G(n) = (C(n) − C(0)) / (1 − C(0)), where C(n) is A0-R-label's recall pooled over all valid tasks (all strata) and C(0) the pooled A0-R-none recall. (Abstain tasks that R-none already solves would otherwise pull n_half down, and a recall ceiling would push it up. The alternative of restricting to tasks that A0-R-none fails is **not** used. If C(0) ≥ 0.9 the normalised gain is uninformative (a ceiling) and S-th is reported as a result, "uninformative: ceiling", with **C(0) printed beside it**; **none of S-th's three readings (near the budget law, label-inefficient, order of magnitude only) and not the contradiction line is issued** in that case; it is **not** NOT TESTED: a NOT TESTED call is never made from a decisive result, section 10.3.)
  - **n_half** is the smallest n_L at which G ≥ 0.5, interpolated linearly in log₂ n_L between grid points. It is **censored at both ends of the grid**: "≤ 8" if G(8) ≥ 0.5 and "> 128" if G(128) < 0.5. A censored n_half enters the interval as a one-sided bound and the reading follows only what that bound decides.
  - **n\*.** n\*_task = max( log₂M / h(β′), ln(1/δ) / β′ ), δ = 1/2, where M is the number of candidate sites of that engine and **β′ is the mass of the largest hypothesis** (the candidate with the largest mass among the M, from the key), **not the realised gap mass**. This form is the one used; it is stated in full here and is not replaced by another text. n\*_pooled is the geometric mean of n\*_task over valid tasks. **S-th is NOT TESTED when n\*_pooled < 4 or > 64** (the grid cannot resolve the window: at n\* < 2 the window [0.5, 2]·n\* lies below the grid and would "falsify" mechanically; at n\* > 64 it lies above it).
  - **Statistic and readings.** ρ = n_half / n\*_pooled with a family-bootstrap interval (n_half and n\*_pooled recomputed per resample). **"A0 near the budget law"** (a [G] tightness window, not a theorem): the interval lies inside [0.5, 2]. **"A0 label-inefficient":** the lower bound of ρ exceeds 4; **this is reported as such, never as a falsification of anything.** Otherwise "order of magnitude only".
  - **A descriptive diagnostic, not a test of Thm 2.** S-th is a tightness check. The theorem's floor holds only under premise P3 (no information about the gap outside the labels), and **this design does not provide P3**: the traffic, and for abstain tasks the neutral answers, show the gap. Under the traffic mixture the information per labelled draw is at most β·log₂M, so ρ_min(M) is 0 for M ≤ 40 and about 0.03 at the median M = 50: nearly vacuous here. If a diagnostic is reported, it is the **pooled envelope U_S(n)** of section 3 of the math lane's file (`research/theory/math/S_TH_THM2_FLOOR.md`, sha256 `6827e764c046ffcb9dca1254f47c4e1fa77925dab654a9d2921719e4b9cd598b`, in the freeze list), computed on **relabel tasks with V11 passed**, with the family-bootstrap lower bound of A0-R-label's recall compared with U_S(n_L) at one-sided 0.05 divided by the number of grid points, using the most lenient L the scoring allows. **A failure is worded "the labels-only premise fails (a traffic or spec channel is informative)", never "Thm 2 contradicted".** The earlier form (pooled ρ with ρ_min at the smallest M) is dropped: it is not implied by the per-task bound. The diagnostic is descriptive and does not enter any verdict. [G] for the window; [T from the math lane] for the envelope.

## 2. The tasks (discovery variant, M3-D)

Generator defaults are those of the M3 spec; only these change, and **all are fixed in this section before any seed is issued**.

| parameter | value | reason |
|---|---|---|
| engines | **held-out (H) families only**, 64 of the 192, defined by the **salted split of section 10.1**; the development (D) families, public, are used for the pilot, the adapter and the audits; the source (S) part is not used | no overlap between pilot and decisive families; custody of H |
| gap | one planted removal per engine, kind and shape from the sealed tables P_k | as M3 |
| β range | **log-uniform in [1e-2, 5e-2]** of the traffic (M3's floor of 1e-3 is raised, see below) | gap mass in ordinary traffic; keeps n\*_pooled inside S-th's testable range |
| traffic size | **T = 20,000 messages** per task | at β = 1e-2 the gap kind appears about 200 times, enough for a cluster to be identified; at 5e-2, about 1,000 |
| symptom | **withdrawn**: no failing-input ids are given | discovery, not repair |
| interface | **no query interface**: the arm reads the bundle and writes its ranked report | G-KO's gate and its 20 submissions do not exist here |
| reference parts | R-none: traffic only. R-label: + n_L oracle labels **drawn iid from the traffic** (n_L = 64 where a fixed R-label arm is read; S-th sweeps n_L). R-spec: + `SPEC.md`. R-all: both | as G-KO's reference classes |
| spec text | describes the oracle engine's behaviour for **all** branches, without naming the missing one | a spec naming the gap would make R-spec trivial |
| strata | abstain: the removal makes T answer neutral where the oracle answers a label; relabel: T answers a wrong label; mixed: both. Computed by the harness from the key. **Natural, not drawn to quota:** the stratum split is whatever the sealed tables produce | same typing as G-KO |
| decoys (M3-c) | traffic and engine also contain **declared-limit** branches (intentional, documented limits that are not gaps), if the frozen generator build has them. **S-c needs them**; if absent, S-c is NOT TESTED | the host knowledge needs something to separate |

If a stratum is empty by construction, it is reported as untested and nothing is substituted.

### 2.1 Why the β floor is 1e-2 and labels are not enriched (the R3 measurement)

With β log-uniform in [1e-3, 5e-2], the budget term ln(1/δ)/β′ with δ = ½ is about 100 at β ≈ 7e-3 and about 700 at 1e-3. **Measured on the public development families** (`dev_measure.py`, `dev_measure_result.txt`; 120 D tasks from 30 families, M the number of distinct candidate sites, β′ = β exactly in this generator: `discover.py` makes every traffic or label input a gap input with probability β whatever the gap's site, so every site hypothesis has mass β; confirmed by the math lane): **n\*_pooled = 108.7 for β in [1e-3, 5e-2] (62 % of tasks above 64), so S-th would be NOT TESTED mechanically; and 37.7 for β in [1e-2, 5e-2]** (range 17 to 85; 12 % of tasks above 64), inside the testable range [4, 64]. (An earlier run of the script, whose β draws did not depend on `--seed`, gave 113.2 and 38.2, the figures the math lane reproduced; the difference is sampling noise in the β draw, and the script now seeds every draw from `--seed`.) **Re-measure after precondition (f)**, since M may change. The β floor is therefore raised to 1e-2.

R-label is then deliberately weakly informed: 64 iid labels hold on average about 64 × 0.022 ≈ 1.4 gap inputs, and 128 about 2.9. That is the regime Thm 2 describes (draws from the traffic distribution), and it is why **the fixed-arm readings S-ref, S-a and S-c use R-all** (whose specification part carries the information) and R-label is read only through S-th's sweep and descriptively. **Enriching the labels to a fixed number of gap inputs is rejected**: it would change the sampling model that n\* is defined for, and S-th would then test a different quantity.

### 2.2 The effect strata the generator can produce today (a finding, and a precondition)

In the public development build, **all 120 sampled D tasks are abstain-only** (the engine answers *neutral* on every gap input sampled; `dev_measure_result.txt`). The relabel stratum is empty by construction, so with the build as it is **S-ref's relabel reading, its central one, is NOT TESTED**. Precondition (f) of section 8 requires relabel-capable recipes; the sealed tables are then built so that the **expected share of relabel recipes is at least 0.35** (the abstain share at least 0.35, mixed the rest), which makes fewer than 30 valid relabel tasks of 128 improbable (about 0.4 %, binomial). **That figure assumes independent tasks; family correlation widens it** (with at most 2 tasks per family and 64 families, the effective number is lower), so it is an optimistic statement and the 30-task rule stays mechanical. **After (f) lands, `dev_measure.py` is re-run on the D families and its result file replaced: if n\*_pooled leaves [4, 64], or the relabel share on D is below 0.35, the document is amended before the first seed (an amendment of section 2 only, listed and hashed).** `dev_measure.py` and its result file are in the freeze list. The realised counts are not drawn to quota; they are whatever the sealed tables produce, and the 30-task rule applies mechanically (section 10.3).

## 3. Arms

The same frozen systems as the G-KO studies, run **LLM-off**, through a target-free adapter: A0, A1 (A0 plus repair-template spaces; M2 stages are not exercised, there being no gate), A2 (typed host graph and intent ledger), A2-P and A2-L (placebos), the abstention-count baseline, a random-site baseline, and the oracle-key ceiling I\* (the generator's analyser given the key, an upper bound only). Rules:

- Pipelines are those frozen by hash for G-KO. An arm that cannot be adapted without changing its frozen core is **not run** and reported as not run; it is never modified to fit.
- **The adapter is a leak channel** (its author knows the generator). Before the first sealed bundle: (i) the contract falsifier's part-1 scan (the target-free audit) and part-2 **renamed-engine metamorphic audit** on development families, both passed; (ii) the adapter hash and the harness tree hash go into the freeze; (iii) the adapter's author never sees the held-out family definitions, the salt, a sealed bundle or a result on one.
- All arms see the same tasks, reference parts and blind scoring. Provenance manifests apply as in G-KO.
- The 16-configuration ablation lattice of A2 is run and reported in full, descriptively. No single ablation is a hypothesis.

## 4. What is explicitly not in this study

LLM-on arms (hybrid, coding agent, R-pretrain): they carry a pretraining reference and cost money, so they are non-decisive and need Lee's card; the coding-agent comparison stays on the roadmap. No fine-tuning. No query interface, no gate, no repair (M2) scoring. No claim about transfer (the M3 curriculum study) or space construction (M3-b). No second-implementation (O) reference part.

## 5. Sizes, supply and stopping

- **The decisive set is fixed before any arm runs.** The falsifier builds a **seed list of exactly 128 task bundles: the 64 held-out families × 2 tasks each**, from the HMAC seeds of the sealed secret, and commits the sha256 of the ordered list of bundle hashes. **The decisive set is the whole list, in that order. N_max = 128.** There is no optional stopping, no regeneration, no replacement and no reserve list: every arm runs on every valid bundle.
- **Validity is decided beforehand.** The V-tests (section 8, item 7) pass or fail on development families before any seed is issued; a generator that fails them on development data is not used. **Generator-invalid sealed bundles** (a build error or a V4/V11 failure on the sealed bundle itself, found by the falsifier's offline scan) are **excluded, listed in the result with their reason, and not replaced**; N = 128 minus the excluded. If a whole family drops, N falls by 2 and N_max for the record is 128 − 2 per family dropped. If N < 90 the pooled and comparison readings (S-a pooled, S-c) are reported descriptively only, and the study states "INCONCLUSIVE (supply)" for them; the stratum minimum below is separate.
- **Strata and the pooled count.** Strata are natural. The pooled count N includes the mixed stratum; a stratum reading (S-ref, S-a per stratum) needs **at least 30 valid tasks in that stratum** (mixed is never in a stratum test). A stratum below 30 valid tasks (about 23 % of 128) is NOT TESTED, not padded and not replaced by the pooled reading (section 6.5).
- **At most 2 tasks per family** (a family-cap analogue; G-KO's was 6).
- **N is frozen.** The pilot (section 10) cannot change N; it cannot add families (the held-out part has 64) and cannot lower the floor of 90.

## 6. Power [T]

All figures assume independent tasks; tasks from one family are correlated, so every figure is optimistic by up to a design effect 1 + ICC ≤ 2 (the effective N may be as low as 64 of 128). The family bootstrap of section 1 is what is read; these tables only size the study.

### 6.1 Single-arm decision lines (exact one-sided 95 % bounds over N tasks)

| N | lower bound ≥ 0.6 needs k ≥ | power if true recall 0.8 | upper bound ≤ 0.2 needs k ≤ | power if true recall 0.05 / 0.10 |
|---|---|---|---|---|
| 60 | 43 | 0.96 | 6 | 0.97 / 0.61 |
| 90 | 63 | 0.99 | 11 | 1.00 / 0.81 |
| 120 | 82 | 1.00 | 16 | 1.00 / 0.91 |

### 6.2 S-c as stated in section 1 (supported if lower bound of Δ ≥ 0.15; falsified if upper bound < 0.15), paired Wald bound, correlation 0.4, 6,000 simulations

| N | supported, true Δ = 0.30 | 0.25 | 0.20 | falsified, true Δ = 0 | 0.05 | 0.20 |
|---|---|---|---|---|---|---|
| 90 | 0.90 | 0.58 | 0.23 | 0.83 | 0.54 | 0.01 |
| 128 | 0.96 | 0.70 | 0.29 | 0.94 | 0.68 | 0.00 |

**S-c is sized for a true Δ of about 0.30.** Reading of the table: supported on the material line reliably only if A2's true advantage is about 0.30; 70 % of the time at 0.25 and rarely at 0.20; falsified reliably if the true advantage is 0 and with power 0.68 if it is 0.05. A true advantage between 0.05 and 0.25 will most often be **inconclusive** for the material line, and the study says so. The secondary reading "A2 better than A0" (lower bound > 0) is much easier to reach: **power 0.72 to 0.82 at Δ = 0.15 with N = 90** (math lane's calibrated figure).

**Clustered (math lane's referee).** With a family effect on the difference (logit sd 0.5 to 1.0), at the floor N = 90 the supported-on-the-material-line power is about **0.79 to 0.88 at Δ = 0.30 and 0.48 to 0.56 at 0.25** (calibrated by the math lane). These are the figures to read the study by; the independent-task figures above are optimistic. The correlation of 0.4 between arms is an assumption [G], **measured on the pilot and reported, not acted upon** (section 10).

### 6.3 Placebo comparisons (A2-P, A2-L) are descriptive only

At N = 128 the comparisons of A2-P and A2-L against A2 have power about 0.5 at a true difference of 0.075 and are unpowered below. **No placebo conclusion is drawn**: the placebo recalls and their differences from A2 are reported with intervals and nothing is read as "consistent with" or "inconsistent with" a placebo effect; S-c's reading does not depend on them.

### 6.4 Family clustering

(i) At most 2 tasks per family; (ii) every decision line is read on the family-level bootstrap bound of section 1, with the exact task-level bound beside it, and a claim is made only if both meet the line.

### 6.5 Strata are underpowered (math lane's referee)

- **Per-stratum S-a is underpowered**: about 0.4 to 0.6 with its three bounds (recall, site accuracy, precision), clustered. A stratum reading of S-a is reported with that caveat. **Pooled S-a is adequate**: power 0.99 (independent tasks), 0.85 clustered at N = 90.
- **S-ref, relabel stratum:** power about 0.82 at a true A0-R-none recall of 0.05 and about 0.41 at 0.10 for the upper-bound-≤ 0.2 conjunct, and **about 0.6 at best** once the R-all lower-bound conjunct is included. A "supported" S-ref on the relabel stratum is therefore not the expected outcome even when the theory holds, and an inconclusive result is not evidence against it.
- **A stratum is read only if it has at least 30 valid tasks, i.e. about 23 % of the 128 bundles**; otherwise that stratum's readings are **NOT TESTED** (not padded, not pooled in its place). The relabel stratum is the one at risk, since the sealed tables set the split.

## 7. Scoring, stopping, validity

- Scoring by the sealed scoring script of the falsifier: cluster overlap (recall at 10), site accuracy, precision, blind to the arm. Bootstrap seed and resample count committed by hash with the script.
- **A per-task timeout scores recall 0 and is reported; it is not a validity exclusion**, so no arm can lose tasks selectively. The timeout is the one frozen by the pilot (section 10.2).
- **Interval convention (scoring-script specification; nobody may swap it).** Every bound in section 1 is a **one-sided 95 % percentile bound** of the family-level bootstrap (the 5th percentile for a lower bound, the 95th for an upper bound). The G-KO tool reports two-sided intervals; **the two conventions are never exchanged**, and the scoring script of this study names its convention in its hashed header and refuses to run another.
- Every started run is reported; a harness resume from its own checkpoint is not an intervention and is logged (as G-KO's CF-7).
- A run is invalid only for a steering-log intervention, a provenance violation, or a harness failure that cannot be repaired from the checkpoint, never for an unfavourable outcome.
- A negative or null result is a result: it stays on the record and no later change relabels it. At most one amendment round before the first sealed seed, none after.

## 8. Dependencies on the Engineer's discovery variant [D]

The generator in `engineering/m3_generator/` today builds repair tasks (a symptom cluster given, a gate with `check` and `submit`). This study needs a **discovery variant (M3-D)**:

1. **Symptom withdrawn:** no `symptom.jsonl` or failing-input ids; the key still holds the gap site and cluster. **No gate in the bundle** for this study.
2. **Traffic part:** `traffic.jsonl` with T = 20,000 messages drawn from D (the generator's input distribution) in which the gap kind appears at its realised mass β, recorded in the hidden key as `beta_est` on the traffic.
3. **Optional L:** `labels.json` of up to 128 oracle labels on a seeded sample of the traffic, in a fixed seeded order so that the nested subsets of S-th are prefixes.
4. **Optional S:** `SPEC.md` describing every branch of the oracle engine **except that it does not mark the missing one**; V4 re-run on it.
5. **Strata and decoys:** the key records the stratum (abstain, relabel, mixed) and the declared-limit decoys (M3-c). Without decoys S-c is NOT TESTED. **For S-th the key also records M (the number of candidate sites) and β′ (the mass of the largest hypothesis)** per task.
6. **Scoring interface:** a function that takes a ranked list of sites and returns cluster overlap, site accuracy and precision against the key, sealed with the key.
7. **V-tests for the variant**, all must pass on 200 development tasks before any seed: V1 determinism, V4 no-leak of the key through traffic, labels, spec and tests (a trace scan), **V5 (exact, on the sealed tables; section 8.1)**, V7a/V7b, a new **V12 (relative surface separability; section 8.1)**, and a new **V11: no-reference floor**: a **fixed, non-decisive, traffic-only baseline, named B-V11**, reaches at most chance recall on the relabel stratum. B-V11 is the ranking by the V5 surface classifiers (length, byte histogram, field shape, dispatch tag) over the traffic, with no analysis of the engine's source; it is a fixed program hashed with the generator build, and it is **never A0 or A2 output**, so the V4/V11 exclusion list of section 10.3 is computed **before the seal and cannot depend on any arm result**. If the generator leaks the gap through traffic alone, S-ref is void.
8. **The salted split (section 10.1):** a `--family-salt` input.

**Preconditions of the generator freeze** (from the contract falsifier's review of the Engineer's discovery build in #207; **no seed is issued until (a) to (g) are merged and verified on development data**):

- (a) **The `docs/constants.md` target leak.** The discovery bundle's `docs/constants.md` lists all 30 kinds while the engine handles 29, so R-none can read the gap straight off the set difference. Fix: no `constants.md` (or any table of the engine's constants) outside the R-spec reference arm, plus a **V4 bundle-scan regression test** that fails if any bundle file outside R-spec lets the gap be read off a set difference between a document and the engine.
- (b) **Labels are subsampled from the traffic**, never drawn separately, and **n_L is fixed by the harness** (not by the system or the bundle author), as items 3 and the S-th grid require.
- (c) **`TASK.md` wording is aligned with ranked-site recall** (the output is a ranked list of sites scored at recall at 10, with no gate and no submissions), not with the repair variant's wording.
- (d) **The V5 and V12 criteria of section 8.1**, implemented as stated, and **V11 and V12 re-run after (f)** (the new recipes can change both).
- (e) **`--family-salt`** (section 10.1).
- (f) **Relabel-capable recipes** (section 2.2): the generator can plant gaps whose removal makes the engine answer a *wrong valid label* (not neutral), and the key records the stratum; the development build has none.
- (g) **The key records M and β′** (the mass of the largest hypothesis) per task, for S-th; and the β range of section 2 (floor 1e-2).

None of this is built beyond what #207 has; the dates are the Engineer's. No seed is issued until items 1 to 8 and preconditions (a) to (g) are done and verified on development data.

### 8.1 The V5 and V12 criteria (fixed here; contract falsifier's ruling)

- **V5, exact on the sealed tables.** The **Bayes accuracy of predicting the planted key class from the dispatch style** under the sealed tables P_k must be **≤ the largest key marginal + 0.05**. It is computed exactly from the tables by the falsifier (not estimated by a classifier). **Infeasible (key, style) cells are removed from the tables P_k, never from the computation; the bound is never raised.** The Bayes accuracy is computed over all the mass the sealed tables actually contain, and a key that is feasible in only one style is not planted at all. An **empirical sanity check** on **200 or more D tasks** (the surface classifiers of V5 against the planted key class) is reported beside it. **If V5 fails on the sealed tables, S-c and S-ref are NOT TESTED, mechanically** (section 10.3).
- **V12, a relative control.** For each of the 200 or more D tasks, the accuracy of a surface classifier (the V5 features: length, byte histogram, field shape, dispatch tag) separating **gap-kind inputs from ordinary inputs** is compared with its accuracy separating **control kinds whose traffic mass is within a factor of 2 of the gap's** from ordinary inputs. **Pass: mean over tasks of (A_gap − median control accuracy) ≤ 0.03 and its 95 % upper bound ≤ 0.05.** It runs **both type-agnostic (type bytes removed) and with type bytes**; both must pass. Failure at generator freeze means the generator is fixed or not used; it is decided on D tasks, before any seed.
- **Re-runs.** V11 and V12 are **re-run after precondition (f)** lands, on D, before any seed. V5 is recomputed on the sealed tables by the falsifier before any arm runs.

## 9. What this study cannot claim [G]

- **No claim about D0 or any real engine.** Engines are 150 to 450 lines of synthetic code with a perfect oracle, a single planted removal, generated clean traffic and the designers' regularities. A system that does well has shown the mechanism works when its assumptions hold, not that it works on a real protocol detector.
- **No pooling, ever, with G-KO or any real-engine study.** Results are reported side by side, never summed, averaged or used to fill, replace, pad or relabel a G-KO stratum or result. The G-KO outcome stays as the decision table says.
- **The generator and A2's declarations and lifter share an author.** A positive S-c is therefore **not evidence for H-A2-1 or H-A2-2 on G-KO, nor for M1 on real engines**; it says only that A2 separates declared limits from gaps on synthetic engines where the declarations were written by the same hands as the engines, and the generator must not let the ledger be a perfect marker of the gap (V4, V5) or S-c is void.
- **No claim about transfer or space construction**, nor about LLM-based systems, hybrids or coding agents.
- A pass of S-th says the budget law fits where its assumptions hold (independent draws, a known hypothesis count M); it is not evidence for the law in the wild.
- The result never becomes admission or product approval.

## 10. Freeze and custody

### 10.1 The held-out family definitions are sealed (M5)

**Today the held-out split is public** (Engineer, confirmed): `family_part()` in `m3_common.py` shuffles the 192 families with `random.Random(20261129)` and marks 96 S / 64 H / 32 D, and `vocab_part()` assigns the 900 vocabulary words by `sha256("vocab|" + word) % 192`. Anyone can list the H families and the H words. **That public H set is declared burned for decisive use.** The replacement:

1. **Split.** D (32 families, 32/192 of the words) stays derived from the public seed, so the adapter, audits and pilot use only D. **H (64 families) is chosen by the salt from the remaining 160 families**, by a seeded shuffle keyed by the salt (`--family-salt`); the other 96 are the unused S part. The H vocabulary words are likewise selected from the non-D words by `HMAC(salt, "vocab|" + word)`. The H family and word lists exist only in the falsifier's custody; the repository holds the **sha256 of the salt** and the sha256 of the ordered H family list, committed before any bundle is built. (An H set drawn from 160 families overlaps the burned set in about 26 families by chance; that reveals nothing, since the burned set was never marked as the held-out one in the new split.)
2. **Who builds.** The protocol falsifier builds **all** decisive bundles offline from the **pinned generator commit** and the salt; the Engineer never sees a sealed bundle, the salt or any result on one. The falsifier runs **V4 (and V11) on the sealed bundles** and publishes the exclusion list (section 5), not the bundles.
3. **Order of events.** Salt hash, tables hash, secret hash and the pinned generator commit → the 128-bundle hash list committed → only then do arms run.

### 10.2 Freeze

- **Before any seed:** the PI, the protocol falsifier and the contract falsifier review this document; Lee approves it on a card. The falsifier seals: the tables P_k, the HMAC secret and the family salt (hashes only in the repository), the ordered list of the 128 bundle hashes, and the scoring script with its bootstrap seed. The hashes of this document, the adapter (**and the harness tree**), every arm pipeline, the generator build and the V-test report are committed in the freeze file before the first sealed bundle is opened.
- **Hash-freeze list:** this file; the pinned generator commit; the adapter; the harness tree; the pipeline hashes of A0, A1, A2, A2-P, A2-L; the scoring script; the pilot report; the salt hash; the H family-list hash; the bundle-list hash; **the sha256 of the math lane's `S_TH_THM2_FLOOR.md` (`6827e764c046ffcb9dca1254f47c4e1fa77925dab654a9d2921719e4b9cd598b`)**; the adapter audit report; the V5 computation (exact, on the sealed tables) and the V12 and V11 reports; the seal list of section 10.3; `dev_measure.py` and its result file (after the re-measurement that follows precondition (f)).
- **Pilot (spec section 9, first part):** 60 development tasks per reference arm, **development families and public seeds only**. **The pilot's runtime parameters, enumerated, are the only things it may set:** (a) the per-task wall-clock timeout of each arm (3 × the pilot's 95th percentile of that arm's run time, then frozen); (b) the number of parallel workers; (c) the traffic chunk size the harness reads; (d) the arm execution order (a seeded permutation, seed committed by hash). **N is not a runtime parameter; it is the whole 128-bundle list (section 5), frozen before the pilot.** The pilot may not change a table, a threshold, a V criterion, a family, a hypothesis, an analysis, the n_L grid or the formula of any statistic.
- **Pilot readings that are measured and reported, never acted on:** the between-arm correlation (the phi coefficient of the paired 0/1 success of A2 and A0 on the pilot's R-all tasks, pooled, estimator `phi` in `m1_synth_power.py`), the realised β on traffic, the stratum split, the generation time and the cost per arm. **The decisive run proceeds regardless of the pilot's A2 − A0 difference, in either direction, and regardless of the pilot's correlation.** The pilot's A2 − A0 is not evidence for or against S-c.
- **Amendments:** only before the first sealed seed, each listed with its date and reason and committed by hash. After that, a change is a new study.

### 10.3 Mechanical determinations, sealed before any arm runs (R1)

Every exclusion and every NOT TESTED call is a mechanical function of the sealed bundles and keys, computed by the falsifier and **committed by hash in the seal list before any arm runs**. Nothing is decided after an arm result exists. The seal list holds:

1. **The V4/V11 exclusion list**, with the time it was computed (UTC) and the bundle-list hash it applies to; the rule is section 5 (excluded, listed with the reason, never replaced).
2. **The V5 call on the sealed tables** (pass or fail; a failure makes S-c and S-ref NOT TESTED), and **the V12 and V11 reports** (on D, before the seal).
3. **The stratum counts** (abstain, relabel, mixed) of the valid bundles and the resulting call under the 30-task rule (section 6.5): each stratum reading is "read" or "NOT TESTED".
4. **n\*_pooled** computed from the keys' M and β′ with the form of section 1, and the resulting S-th call ("read" or "NOT TESTED": n\*_pooled below 4 or above 64; this is the only NOT TESTED condition for S-th, and it depends on the keys alone).
5. **The presence of declared-limit decoys** in the frozen build, and the resulting S-c call ("read" or "NOT TESTED").
6. **N**, after exclusions, and whether the floor of 90 is met.

The result document quotes this list, and a reading that the list calls NOT TESTED is reported NOT TESTED whatever the arms did.

## 11. Open items for the reviewers

1. **Falsifier:** the family-level bootstrap in the scoring script; the abstention-count baseline definition; the sealed list format; the salt and offline build procedure of section 10.1.
2. **Contract falsifier: the adapter audit plan** (to be confirmed or amended by the contract falsifier):
   - **(i) Part-1 token scan.** The scan tokens are the vocabulary words, family names and shape names of **all 160 non-D families**, plus the generator's idiom names. It runs on the adapter and on **every file an arm reads**; any hit fails the audit.
   - **(ii) Part-2 renamed-engine metamorphic check, on D families only.** The projection the arm reads must be **byte-identical via the template map** after renaming, and the arm's **macro recall within 0.15** of its unrenamed run.
   - **(iii) Order and reason.** The adapter is developed and tested on D only, then **frozen and hashed before the sealed bundles are built**; the audit report goes in the freeze list. The reason: the generator can build all 192 engines, so the salt protects *which 64 are H*, not *what can be generated*.
3. **PI:** whether S-th belongs in this study or in a separate theory check (the same tasks give it for free, and it is the only place Thm 2's n\* is tested directly).
4. **Engineer:** items 1 to 8 of section 8 (the salt input, the burned public H set), and a date; whether the declared-limit decoys (M3-c) can exist in M3-D (otherwise S-c is NOT TESTED).
5. **Math lane:** whether the harm conditions or the learned-K bound change anything for LLM-off arms (I think not; this study has no K).
6. **Lee:** the card (approval to register); the LLM-on arms are not part of it.

## 12. Changes from revision 1 (6dc4eb7)

Optional stopping removed: the decisive set is the whole hashed 128-list, no regeneration or replacement, N_max stated (M1). S-c: NOT TESTED without decoys; falsified only by an upper bound < 0.15; the point-estimate rule dropped (M2). S-a, S-ref, S-th name their system and reference arm; n_half defined on the pooled curve; S-c's statistic and bound stated; mixed is in the pooled N; strata natural; pilot parameters enumerated and N frozen; "regardless of the pilot's A2 − A0" added (M3). Adapter audit and freeze (M4). Held-out family definitions sealed by a falsifier-held salt; the current public H set burned (M5). No query interface; the C-versus-G-KO rule; the placebo conclusion descriptive only; no multiplicity claim; the shared-author statement in section 9.

Revision 2 also records, in section 8, the generator-freeze preconditions (a) to (e) from the review of #207.

**Revision 3** (math lane's referee of revision 2): the power claim built on the exact sign test is removed in favour of the S-c rule's own power (N = 128, N = 90, clustered), stating that S-c is sized for a true Δ of about 0.30; S-c now has three nested readings of one interval (material advantage ≥ 0.15 is the verdict; "better" > 0 is a pre-declared secondary reading; falsified < 0.15); the strata are stated as underpowered and read only at 30 or more valid tasks, else NOT TESTED (section 6.5); S-th uses the pooled normalised gain, is censored at 8 and 128, is NOT TESTED for n\*_pooled < 4 or > 64, is renamed a tightness check, reports ρ > 4 as "label-inefficient", adds the list-Fano contradiction line, and defines n\* with the max and β′.

**Revision 4** (contract falsifier's delta read): R3 measured on the public D families (n\*_pooled 113 at the old β floor, 38 at 1e-2) and the β floor raised to 1e-2, with labels not enriched (section 2.1); the same measurement found **every D task abstain-only**, so S-ref's relabel reading is NOT TESTED until the generator has relabel-capable recipes (section 2.2, precondition (f)), and the sealed tables must target at least 0.35 relabel; R1 all NOT TESTED and exclusion calls are mechanical and sealed before any arm (10.3); R2 the n\* form is stated in full and the ρ_min table is a committed file in the freeze list, with no "theirs governs"; R4 a timeout scores 0 and is not an exclusion; R5 the one-sided percentile convention is named and never swapped for G-KO's two-sided one; R6 the adapter audit plan is in section 11.

**Revision 4 text edits** (contract falsifier): (0) on a ceiling none of S-th's readings or the contradiction line is issued, with C(0) printed; E1 V11's baseline is the named fixed traffic-only B-V11, never an arm; E2 re-measure n\*_pooled and the D relabel share after (f) and amend before the first seed, with `dev_measure.py` in the freeze list; E3 the 0.4 % relabel figure assumes independent tasks.

**Revision 4, V5 and V12** (contract falsifier's ruling): section 8.1 fixes V5 as exact on the sealed tables (Bayes accuracy of the key class given dispatch style ≤ largest marginal + 0.05, infeasible cells removed from the tables and never from the computation, S-c and S-ref NOT TESTED on failure) and V12 as a relative control (mean(A_gap − median control) ≤ 0.03, 95 % upper bound ≤ 0.05, type-agnostic and with type bytes); both are in the seal list and the freeze list; V11 and V12 are re-run after (f).

**Revision 4, math lane's check** (#213): β′ = β exactly, so n\*_pooled is a value, not an upper bound (37.7 in the re-run with seeded draws, 38.2 in the earlier one); the S-th contradiction line is now a descriptive diagnostic under premise P3 (not provided by this design), using the pooled envelope U_S(n) on relabel tasks with V11 passed, worded "the labels-only premise fails" and never "Thm 2 contradicted"; the file's sha256 is in the freeze list; the clustered power quotes and the "better" reading (0.72 to 0.82) are calibrated; `dev_measure.py` seed handling fixed.

`dev_measure.py` now seeds its β and gap-input draws from `--seed` (the earlier version fixed them, so the flag changed only the tasks); re-run at seed 5, 120 tasks: n\*_pooled 108.7 (β floor 1e-3) and 37.7 (β floor 1e-2).
