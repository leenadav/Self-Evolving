# PREREG_M1_SYNTH: the synthetic twin of G-KO for M1 (option C)

DRAFT, revision 1. Theorist, 2026-11-29, for the PI. **Not decisive.** It becomes decisive only after the PI's review, the protocol falsifier's review and Lee's approval on a card, and after the freeze of section 10. Zero LLM spend, no hidden data, no key, no sealed seed or table seen. ESTIMATED where marked [G]; computed numbers [T] come from `theory/foundations/gko_supply_power.py` and `theory/foundations/m1_synth_power.py` (self-test passes; the tables of section 6). Labels: **[T]** computed, **[G]** judgement, **[D]** a dependency owned by someone else.

Context: `theory/GKO_FALLBACK_OPTIONS.md` (option C, merged in #204) and `GKO_V3_DECISION_TABLE.md` (#205, committed before the G-KO v3 count). The math lane's `GKO_V3_SUPPLY_RISK.md` had not landed when this was written; when it does, its supply figures replace the ones quoted from my memo and this study's design does not change, because it does not depend on D0's supply.

## 0. Answer first

1. **What this study is.** A new, separately registered study on synthetic engines from the M3 generator (`theory/M3_TASK_GENERATOR_SPEC.md`, Engineer's build in `engineering/m3_generator/`), in a *discovery* variant: the system receives an engine with one planted missing capability, ordinary traffic that contains the gap's kind at its natural mass β, and optionally a reference (labels L, spec text S). It must say where the gap is. The key is the planted site. Scoring is recall at 10 by cluster overlap, site accuracy and precision, as for G-KO.
2. **Why it exists.** G-KO on D0 is short of supply and cannot power a system-versus-system comparison even at N = 30 (paired power 0.43 to 0.71). A synthetic source reaches 90 gaps per reference arm, where the paired power is 0.97 at a recall difference of 0.2 and 0.80 at 0.15 [T].
3. **What it cannot claim.** Nothing about D0, real engines or real protocols, and no pooling with G-KO, ever (section 9). It tests the instrument and the theory (Foundations Thm 1 to 3) where the oracle is perfect and the assumptions hold.
4. **What it needs from others.** The Engineer's discovery variant of the generator (section 8), the falsifier's sealed tables, secret and seeds, and the frozen arms run LLM-off through an adapter.

## 1. Hypotheses (new identifiers; the G-KO hypotheses are not re-read from this study)

All are read on the LLM-off configuration only. Recall is recall at 10 by cluster overlap, as in `PREREG_M1_M2_OUTPUT_AND_SCOPE.md` section 5; with one gap per task it is a 0/1 outcome per task, so intervals are exact (Clopper–Pearson, one-sided 95 % for the decision lines, two-sided 95 % for reporting) over tasks, and a paired exact sign test for comparisons. The task is the unit; engines from one family count once per family for the family-cluster check of section 6.4.

- **S-ref** (twin of H-M1-ref), per effect stratum (abstain, relabel), as the registered G-KO form. *Relabel stratum:* supported when R-none's recall has a 95 % upper bound ≤ 0.2 **and** R-all's recall has a 95 % lower bound ≥ 0.6; falsified when R-none's lower bound exceeds 0.2. *Abstain stratum:* predicted that R-none's recall has a lower bound ≥ 0.6, with the abstention-count baseline reported beside it. R-label and R-spec are reported descriptively, with no ordering predicted (Foundations Thm 3: they are incomparable). The comparison arm R-all is named now; no other is substituted after results are seen.
- **S-a** (twin of H-M1-a): supported at recall ≥ 0.6, site accuracy ≥ 0.5 and precision ≥ 0.5 on the pooled set with the best reference arm of A0; falsified below recall 0.3. Per stratum and pooled; the pooled result is decisive only if each stratum reaches its minimum (section 5).
- **S-c** (twin of H-M1-c, the system comparison, the hypothesis G-KO cannot power): **A2 versus A0 at equal reference arm (R-all), paired over tasks.** Supported when A2's recall exceeds A0's by at least 0.15 with a one-sided paired exact p ≤ 0.05; falsified when the observed difference is below 0.05 with N ≥ 90; otherwise inconclusive. The semantic placebos run beside it: A2-P and A2-L must each be at most half of A2's gain over A0, or S-c is read as "the gain does not come from the host knowledge" (this mirrors H-A2-1 and H-A2-2). A hybrid or coding-agent arm is **not** part of S-c (LLM-off; see section 4).
- **S-th** (the theory's prediction, Foundations Thm 2): on R-label tasks the recall of the best LLM-free arm, as a function of the number of labelled draws n_L ∈ {0, 8, 16, 32, 64, 128}, crosses 0.5 at n_half. With n\* = log₂M / h(β) computed per task from the key (M = the number of candidate sites of that engine, β = the realised gap mass), the prediction is that the median over tasks of n_half / n\* lies in [0.5, 2]; falsified if it lies outside [0.25, 4] with its bootstrap interval; otherwise reported as "order of magnitude only". [G] thresholds, written before any seed. The sweep is a descriptive curve for every arm; only this one summary is read as a hypothesis.

## 2. The tasks (discovery variant, M3-D)

Generator defaults are those of the M3 spec; only these change, and **all are fixed in this section before any seed is issued**.

| parameter | value | reason |
|---|---|---|
| engines | the M3 families; the **96-family source part is not used**; the **64 held-out** families give the decisive set and the 32 development families the pilot | no overlap between pilot and decisive families |
| gap | one planted removal per engine, kind and shape from the sealed tables P_k | as M3 |
| β range | log-uniform in [1e-3, 5e-2] of the traffic, as M3 | gap mass in ordinary traffic |
| traffic size | **T = 20,000 messages** per task | at β = 1e-3 the gap kind appears about 20 times, enough for a cluster to be identified; at 5e-2, about 1,000 |
| symptom | **withdrawn**: no failing-input ids are given | this is discovery, not repair |
| reference parts | R-none: traffic only. R-label: + n_L oracle labels on a sample of the traffic (n_L = 64 for the decisive reading; the sweep of S-th is separate). R-spec: + `SPEC.md`, the specification text. R-all: both | as G-KO's reference classes |
| spec text | describes the oracle engine's behaviour for **all** branches, without naming the missing one | a spec naming the gap would make R-spec trivial |
| strata | abstain: the removal makes T answer neutral where the oracle answers a label; relabel: T answers a wrong label; mixed: both. Computed by the harness from the key | same typing as G-KO |
| decoys | traffic also contains the **declared-limit** branches of the engine (the M3 generator's intentional-limit construct, M3-c, if built by then; otherwise none and A2 vs A0 is read without it) | S-c needs something for the host knowledge to separate |

Whether the generator can produce both strata and the declared-limit decoys is a dependency (section 8). If a stratum is empty by construction, it is reported as untested and nothing is substituted, as in the G-KO rule.

## 3. Arms

The same frozen systems as the G-KO studies, run **LLM-off**, through a target-free adapter: A0 (frozen M1 pipeline plus frozen M2), A1 (A0 plus repair-template spaces), A2 (typed host graph and intent ledger), A2-P and A2-L (the two placebos), the abstention-count baseline, a random-site baseline, and the oracle-key ceiling I\* (the generator's analyser given the key, an upper bound only). Rules:

- Pipelines are those frozen by hash for G-KO. An adapter to the synthetic engines (they are Python single files, D0 is Go) is part of the arm's pipeline hash and is target-free; it is written and hashed **before any decisive seed is issued**, tested on the development families only. An arm that cannot be adapted without changing its frozen core is **not run** and reported as not run; it is never modified to fit.
- All arms see the same tasks, interface, reference parts, budget (the same submission cap of 20 per gap as G-KO) and blind scoring. Provenance manifests and the target-free audit apply as in G-KO.
- The 16-configuration ablation lattice of A2 is run and reported in full, descriptively. No single ablation is a hypothesis.

## 4. What is explicitly not in this study

LLM-on arms (hybrid, coding agent, R-pretrain): they carry a pretraining reference and cost money, so they are non-decisive and need Lee's card; the coding-agent comparison stays on the roadmap. No fine-tuning. No claim about M2 construction (M3-b) or about transfer (the M3 curriculum study, separate). No second-implementation (O) reference part (deferred in the generator build).

## 5. Sizes and supply (the "60 or more gaps" requirement)

- **Decisive set:** 90 tasks per reference arm per stratum minimum 30, i.e. at least **90 tasks in total per arm for the pooled reading and at least 30 per stratum for the stratum readings**; the target set is **120 tasks** (so a stratum of 40 is reachable under any plausible stratum split). If a stratum has fewer than 30 the stratum test is INCONCLUSIVE (supply) and not padded (same rule as G-KO, new numbers).
- The generator is unlimited, so supply is an engineering cost, not a risk to the design; the 64 held-out families with 12 site shapes give far more than 120 distinct (family, shape) pairs, and **at most 2 tasks per family** are drawn so that no family supplies more than 2 gaps (a family-cap analogue; G-KO's was 6).
- The N rule of the generator pilot (spec section 9, "N_eval = max(2·n_S, the section 6.3 formula with the measured σ_d)") applies **to N only**; it may move 120 upward, never downward below 90, and never changes a table, a threshold or an analysis.

## 6. Power [T]

### 6.1 Single-arm decision lines (exact one-sided 95 % bounds over N tasks)

| N | lower bound ≥ 0.6 reached with k ≥ | power if true recall 0.8 | upper bound ≤ 0.2 reached with k ≤ | power if true recall 0.05 / 0.10 |
|---|---|---|---|---|
| 60 | 43 | 0.96 | 6 | 0.97 / 0.61 |
| 90 | 63 | 0.99 | 11 | 1.00 / 0.81 |
| 120 | 82 | 1.00 | 16 | 1.00 / 0.91 |
| 200 | 132 | 1.00 | 30 | 1.00 / 0.99 |

### 6.2 Paired comparison (S-c), exact sign test, one-sided α = 0.05, 4,000 simulations, tetrachoric-style correlation 0.4 between the arms' per-task success

| N | difference 0.15 (0.65 vs 0.50) | 0.20 (0.70 vs 0.50) | 0.30 (0.80 vs 0.50) |
|---|---|---|---|
| 60 | 0.63 | 0.87 | 1.00 |
| 90 | 0.80 | 0.97 | 1.00 |
| 120 | 0.90 | 0.99 | 1.00 |

So **N = 90 gives 0.80 for the smallest effect S-c asks for (0.15) and 0.97 for 0.20; N = 120 gives 0.90 and 0.99**. The correlation of 0.4 is an assumption [G]; with correlation 0.2 the powers are lower (not computed here: **the pilot measures the between-arm correlation and N is raised by the N rule if the measured value makes the 0.15 power fall below 0.80**).

### 6.3 What the 120-task target cannot do

It cannot detect differences below about 0.12 and it does not power the placebo comparisons to the same level (A2-P and A2-L against A2 are read at the half-gain line of S-c, i.e. a difference of at least 0.075 in absolute recall, which at N = 120 has power about 0.5 at a true 0.075; they are therefore read as "consistent with" or "inconsistent with" a placebo effect, not as significant). Stated now to avoid over-reading.

### 6.4 Family clustering

Tasks from one family are correlated, which lowers the effective N and makes every figure above optimistic. The decisive analysis therefore (i) draws at most 2 tasks per family and (ii) reports a family-level bootstrap interval beside the task-level exact one; **a claim is made only if both meet the line**.

## 7. Scoring, stopping, validity

- Scoring by the sealed scoring script of the falsifier: cluster overlap (recall at 10), site accuracy, precision, blind to the arm. Intervals: exact and family-bootstrap (10,000 resamples, seed committed by hash with the script).
- Every started run is reported; a harness resume from its own checkpoint is not an intervention and is logged (as G-KO's CF-7).
- A run is invalid only for a steering-log intervention, a provenance violation, or a harness failure that cannot be repaired from the checkpoint, never for an unfavourable outcome.
- A negative or null result is a result: it stays on the record and no later change relabels it. At most one amendment round before the first sealed seed, none after.

## 8. Dependencies on the Engineer's discovery variant [D]

The generator in `engineering/m3_generator/` today builds repair tasks (a symptom cluster given, a gate with `check` and `submit`). This study needs a **discovery variant (M3-D)**:

1. **Symptom withdrawn:** no `symptom.jsonl` or failing-input ids in the bundle; the key still holds the gap site and cluster.
2. **Traffic part:** `traffic.jsonl` with T = 20,000 messages drawn from D (the generator's input distribution) in which the gap kind appears at its realised mass β, recorded in the hidden key as `beta_est` (the M3 build already records it on the labels sample; here the realised mass **on the traffic**).
3. **Optional L:** `labels.json` of n_L oracle labels on a seeded sample of the traffic (the generator already has `--with-labels`; the sample must come from the traffic, not a separate draw, so labels and traffic can be joined).
4. **Optional S:** `SPEC.md` that describes every branch of the oracle engine **except that it does not mark the missing one** (the existing `--with-spec` writes the spec table; its leak properties differ for discovery and V4 must be re-run on it).
5. **Strata and decoys:** the key records the stratum (abstain, relabel, mixed) and, if M3-c exists, the declared-limit decoys; if not, the study states which strata it can fill.
6. **Scoring interface:** a function that takes a ranked list of sites and returns cluster overlap, site accuracy and precision against the key, sealed with the key.
7. **V-tests for the variant**, all must pass on 200 development tasks before any seed: V1 determinism, V4 no-leak of the key through traffic, labels, spec and tests (a trace scan), V5 a surface classifier cannot predict the gap site from dispatch alone above chance + 5 pp, V7a/V7b distribution checks, and a new **V11: no-reference floor**: an LLM-free arm with traffic only and no analysis of the engine's source reaches at most chance recall on the relabel stratum (this is the generator-side check that Thm 1 applies; if the generator leaks the gap through traffic alone, S-ref is void).

None of this is built; the dates are the Engineer's. This preregistration is not issued seeds until items 1 to 7 are done and verified on development data.

## 9. What this study cannot claim [G]

- **No claim about D0 or any real engine.** Engines here are 150 to 450 lines of synthetic code with a perfect oracle, a single planted removal, generated clean traffic and the designers' regularities. A system that does well here has shown the mechanism works when its assumptions hold, not that it works on a real protocol detector.
- **No pooling, ever, with G-KO or with any real-engine study.** Pooled recall would mix a perfect-oracle estimand with a real one. Results are reported side by side, never summed, averaged or used to fill a G-KO stratum.
- **No claim about transfer or space construction** (M3 and M2/M3-b are other studies).
- **No claim about LLM-based systems**, hybrids or coding agents.
- A positive S-c says the host-typed knowledge improves discovery **on synthetic engines whose declarations are generated by the same author as the engines**; the generator must not let the ledger be a perfect marker of the gap (V4/V5) or S-c is void.
- A pass of S-th says the budget law fits where its assumptions hold (independent draws, a known hypothesis count M); it is not evidence for the law in the wild.
- The result never becomes admission or product approval (v2 acceptance is not admission).

## 10. Freeze and custody

- **Before any seed:** the PI and the protocol falsifier review this document; Lee approves it on a card. The falsifier then seals: the tables P_k (hash in `FREEZE`), the HMAC secret (hash only), the list of task-bundle hashes per condition and arm (sha256 of the list), and the scoring script with its bootstrap seed. The Engineer sees none of it and never sees arm results on sealed tasks. The hashes of this document, the adapter, every arm pipeline, the generator build and the V-test report are committed in the freeze file before the first sealed bundle is opened.
- **Hash-freeze list:** this file; the generator commit; the adapter; the pipeline hashes of A0, A1, A2, A2-P, A2-L; the scoring script; the pilot report (σ_d, correlation, the realised N); the family-split file.
- **Pilot (spec section 9, first part):** 60 development tasks per reference arm, **development families and public seeds only**, to measure the between-arm correlation, the realised β on traffic, the stratum split, the generation time per task and the cost per arm. It may change **N and runtime parameters** by the rule in section 5, **not** a table, a threshold, a V criterion or a hypothesis. No decisive arm runs before it.
- **Amendments:** only before the first sealed seed, each listed with its date and reason and committed by hash. After that, a change is a new study.

## 11. Open items for the reviewers

1. **Falsifier:** does the task-level plus family-level bootstrap requirement (6.4) match the scoring script's capacity; the abstention-count baseline definition; the sealed list format.
2. **PI:** whether S-th belongs in this study or in a separate theory check (I include it because the same tasks give it for free, and it is the only place Thm 2's n\* is tested directly).
3. **Engineer:** items 1 to 7 of section 8, and a date; whether the declared-limit decoys can exist in M3-D (otherwise S-c's separation is weaker and I would say so in the amendment, before the first seed).
4. **Math lane:** whether the PL-style harm conditions or the learned-K bound change anything for LLM-off arms (I think not; this study has no K).
5. **Lee:** the card (approval to register); the LLM-on arms are not part of it.
