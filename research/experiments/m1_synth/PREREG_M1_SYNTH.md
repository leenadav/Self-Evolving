# PREREG_M1_SYNTH: the synthetic twin of G-KO for M1 (option C)


DRAFT, revision 3 (2026-11-29, after the contract falsifier's review of revision 1 at 6dc4eb7 and the math lane's power referee of revision 2; the changes are listed in section 12). Theorist, for the PI. **Not decisive.** It becomes decisive only after the PI's review, the protocol falsifier's review, the contract falsifier's re-read and Lee's approval on a card, and after the freeze of section 10. Zero LLM spend, no hidden data, no key, no sealed seed, salt or table seen. Computed numbers [T] come from `theory/foundations/m1_synth_power.py` (self-test passes; section 6). Labels: **[T]** computed, **[G]** judgement, **[D]** a dependency owned by someone else.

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
  - **Curve.** The **pooled normalised gain** G(n) = (C(n) − C(0)) / (1 − C(0)), where C(n) is A0-R-label's recall pooled over all valid tasks (all strata) and C(0) the pooled A0-R-none recall. (Abstain tasks that R-none already solves would otherwise pull n_half down, and a recall ceiling would push it up. The alternative of restricting to tasks that A0-R-none fails is **not** used. If C(0) ≥ 0.9, S-th is NOT TESTED.)
  - **n_half** is the smallest n_L at which G ≥ 0.5, interpolated linearly in log₂ n_L between grid points. It is **censored at both ends of the grid**: "≤ 8" if G(8) ≥ 0.5 and "> 128" if G(128) < 0.5. A censored n_half enters the interval as a one-sided bound and the reading follows only what that bound decides.
  - **n\*.** n\*_task = max( log₂M / h(β′), ln(1/δ) / β′ ), δ = 1/2, where M is the number of candidate sites of that engine and **β′ is the mass of the largest hypothesis** (the candidate with the largest mass among the M, from the key), **not the realised gap mass**. The exact form is the math lane's statement of Thm 2 and is fixed by hash before the freeze; where it differs from this line, theirs governs. n\*_pooled is the geometric mean of n\*_task over valid tasks. **S-th is NOT TESTED when n\*_pooled < 4 or > 64** (the grid cannot resolve the window: at n\* < 2 the window [0.5, 2]·n\* lies below the grid and would "falsify" mechanically; at n\* > 64 it lies above it).
  - **Statistic and readings.** ρ = n_half / n\*_pooled with a family-bootstrap interval (n_half and n\*_pooled recomputed per resample). **"A0 near the budget law"** (a [G] tightness window, not a theorem): the interval lies inside [0.5, 2]. **"A0 label-inefficient":** the lower bound of ρ exceeds 4; **this is reported as such, never as a falsification of anything.** Otherwise "order of magnitude only".
  - **The line that would contradict the theorem.** The theorem's lower bound says no estimator can have ρ below ρ_min(M) (list-Fano at the operating point: about 0.17 at M = 256 and 0.23 at M = 1024, vacuous below M ≈ 40; the exact table is the math lane's, hashed before the freeze). The reading: pooled ρ over tasks with M ≥ 40, with ρ_min taken at the smallest M among them (conservative), whose family-bootstrap **upper** bound is below ρ_min. That would mean either a leak in the generator or an error in the theorem, and it is investigated, not reported as a result. [G] for the window, [T from the math lane] for ρ_min.

## 2. The tasks (discovery variant, M3-D)

Generator defaults are those of the M3 spec; only these change, and **all are fixed in this section before any seed is issued**.

| parameter | value | reason |
|---|---|---|
| engines | **held-out (H) families only**, 64 of the 192, defined by the **salted split of section 10.1**; the development (D) families, public, are used for the pilot, the adapter and the audits; the source (S) part is not used | no overlap between pilot and decisive families; custody of H |
| gap | one planted removal per engine, kind and shape from the sealed tables P_k | as M3 |
| β range | log-uniform in [1e-3, 5e-2] of the traffic, as M3 | gap mass in ordinary traffic |
| traffic size | **T = 20,000 messages** per task | at β = 1e-3 the gap kind appears about 20 times, enough for a cluster to be identified; at 5e-2, about 1,000 |
| symptom | **withdrawn**: no failing-input ids are given | discovery, not repair |
| interface | **no query interface**: the arm reads the bundle and writes its ranked report | G-KO's gate and its 20 submissions do not exist here |
| reference parts | R-none: traffic only. R-label: + n_L oracle labels from the traffic (n_L = 64 for the decisive reading of S-ref, S-a and S-c; the sweep is S-th's). R-spec: + `SPEC.md`. R-all: both | as G-KO's reference classes |
| spec text | describes the oracle engine's behaviour for **all** branches, without naming the missing one | a spec naming the gap would make R-spec trivial |
| strata | abstain: the removal makes T answer neutral where the oracle answers a label; relabel: T answers a wrong label; mixed: both. Computed by the harness from the key. **Natural, not drawn to quota:** the stratum split is whatever the sealed tables produce | same typing as G-KO |
| decoys (M3-c) | traffic and engine also contain **declared-limit** branches (intentional, documented limits that are not gaps), if the frozen generator build has them. **S-c needs them**; if absent, S-c is NOT TESTED | the host knowledge needs something to separate |

If a stratum is empty by construction, it is reported as untested and nothing is substituted.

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

**S-c is sized for a true Δ of about 0.30.** Reading of the table: supported on the material line reliably only if A2's true advantage is about 0.30; 70 % of the time at 0.25 and rarely at 0.20; falsified reliably if the true advantage is 0 and with power 0.68 if it is 0.05. A true advantage between 0.05 and 0.25 will most often be **inconclusive** for the material line, and the study says so. The secondary reading "A2 better than A0" (lower bound > 0) is much easier to reach: **power 0.80 at Δ = 0.15 with N = 90** (math lane's referee).

**Clustered (math lane's referee).** With a family effect on the difference (logit sd 0.5 to 1.0), at the floor N = 90 the supported-on-the-material-line power is about **0.75 to 0.88 at Δ = 0.30 and 0.45 to 0.56 at 0.25**. These are the figures to read the study by; the independent-task figures above are optimistic. The correlation of 0.4 between arms is an assumption [G], **measured on the pilot and reported, not acted upon** (section 10).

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
7. **V-tests for the variant**, all must pass on 200 development tasks before any seed: V1 determinism, V4 no-leak of the key through traffic, labels, spec and tests (a trace scan), V5 (a surface classifier cannot predict the gap site from dispatch alone above chance + 5 pp), V7a/V7b, and a new **V11: no-reference floor**: an LLM-free arm with traffic only and no analysis of the engine's source reaches at most chance recall on the relabel stratum (if the generator leaks the gap through traffic alone, S-ref is void).
8. **The salted split (section 10.1):** a `--family-salt` input.

**Preconditions of the generator freeze** (from the contract falsifier's review of the Engineer's discovery build in #207; **no seed is issued until all five are merged and verified on development data**):

- (a) **The `docs/constants.md` target leak.** The discovery bundle's `docs/constants.md` lists all 30 kinds while the engine handles 29, so R-none can read the gap straight off the set difference. Fix: no `constants.md` (or any table of the engine's constants) outside the R-spec reference arm, plus a **V4 bundle-scan regression test** that fails if any bundle file outside R-spec lets the gap be read off a set difference between a document and the engine.
- (b) **Labels are subsampled from the traffic**, never drawn separately, and **n_L is fixed by the harness** (not by the system or the bundle author), as items 3 and the S-th grid require.
- (c) **`TASK.md` wording is aligned with ranked-site recall** (the output is a ranked list of sites scored at recall at 10, with no gate and no submissions), not with the repair variant's wording.
- (d) **A V5/V11 surface-separability test of gap inputs against ordinary ones**: no surface classifier (length, byte histogram, field shape, dispatch tag) separates the traffic messages of the gap kind from ordinary messages above chance + 5 pp on development tasks.
- (e) **`--family-salt`** (section 10.1).

None of this is built beyond what #207 has; the dates are the Engineer's. No seed is issued until items 1 to 8 and preconditions (a) to (e) are done and verified on development data.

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
- **Hash-freeze list:** this file; the pinned generator commit; the adapter; the harness tree; the pipeline hashes of A0, A1, A2, A2-P, A2-L; the scoring script; the pilot report; the salt hash; the H family-list hash; the bundle-list hash.
- **Pilot (spec section 9, first part):** 60 development tasks per reference arm, **development families and public seeds only**. **The pilot's runtime parameters, enumerated, are the only things it may set:** (a) the per-task wall-clock timeout of each arm (3 × the pilot's 95th percentile of that arm's run time, then frozen); (b) the number of parallel workers; (c) the traffic chunk size the harness reads; (d) the arm execution order (a seeded permutation, seed committed by hash). **N is not a runtime parameter; it is the whole 128-bundle list (section 5), frozen before the pilot.** The pilot may not change a table, a threshold, a V criterion, a family, a hypothesis, an analysis, the n_L grid or the formula of any statistic.
- **Pilot readings that are measured and reported, never acted on:** the between-arm correlation (the phi coefficient of the paired 0/1 success of A2 and A0 on the pilot's R-all tasks, pooled, estimator `phi` in `m1_synth_power.py`), the realised β on traffic, the stratum split, the generation time and the cost per arm. **The decisive run proceeds regardless of the pilot's A2 − A0 difference, in either direction, and regardless of the pilot's correlation.** The pilot's A2 − A0 is not evidence for or against S-c.
- **Amendments:** only before the first sealed seed, each listed with its date and reason and committed by hash. After that, a change is a new study.

## 11. Open items for the reviewers

1. **Falsifier:** the family-level bootstrap in the scoring script; the abstention-count baseline definition; the sealed list format; the salt and offline build procedure of section 10.1.
2. **Contract falsifier:** the adapter audit plan (part 1 scan, part 2 renamed-engine audit on development families) and whether it needs more than section 3 states.
3. **PI:** whether S-th belongs in this study or in a separate theory check (the same tasks give it for free, and it is the only place Thm 2's n\* is tested directly).
4. **Engineer:** items 1 to 8 of section 8 (the salt input, the burned public H set), and a date; whether the declared-limit decoys (M3-c) can exist in M3-D (otherwise S-c is NOT TESTED).
5. **Math lane:** whether the harm conditions or the learned-K bound change anything for LLM-off arms (I think not; this study has no K).
6. **Lee:** the card (approval to register); the LLM-on arms are not part of it.

## 12. Changes from revision 1 (6dc4eb7)

Optional stopping removed: the decisive set is the whole hashed 128-list, no regeneration or replacement, N_max stated (M1). S-c: NOT TESTED without decoys; falsified only by an upper bound < 0.15; the point-estimate rule dropped (M2). S-a, S-ref, S-th name their system and reference arm; n_half defined on the pooled curve; S-c's statistic and bound stated; mixed is in the pooled N; strata natural; pilot parameters enumerated and N frozen; "regardless of the pilot's A2 − A0" added (M3). Adapter audit and freeze (M4). Held-out family definitions sealed by a falsifier-held salt; the current public H set burned (M5). No query interface; the C-versus-G-KO rule; the placebo conclusion descriptive only; no multiplicity claim; the shared-author statement in section 9.

Revision 2 also records, in section 8, the generator-freeze preconditions (a) to (e) from the review of #207.

**Revision 3** (math lane's referee of revision 2): the power claim built on the exact sign test is removed in favour of the S-c rule's own power (N = 128, N = 90, clustered), stating that S-c is sized for a true Δ of about 0.30; S-c now has three nested readings of one interval (material advantage ≥ 0.15 is the verdict; "better" > 0 is a pre-declared secondary reading; falsified < 0.15); the strata are stated as underpowered and read only at 30 or more valid tasks, else NOT TESTED (section 6.5); S-th uses the pooled normalised gain, is censored at 8 and 128, is NOT TESTED for n\*_pooled < 4 or > 64, is renamed a tightness check, reports ρ > 4 as "label-inefficient", adds the list-Fano contradiction line, and defines n\* with the max and β′.
