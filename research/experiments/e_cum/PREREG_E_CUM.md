# PREREG_E_CUM: multi-cycle cumulative evolution with self-acquired knowledge (draft)

DRAFT, revision 3 (after the math lane's referee of H-CUM, parts 1; the changes are in section 12). Theorist, 2026-11-29, for the PI. **Not decisive.** It becomes decisive only after the review of the PI, the protocol falsifier (key holder), the contract falsifier and the math lane's power referee, the E-CUM pilot on M3, the freeze of section 10, and Lee's approval on a card. Lee approved E-CUM as the next decisive experiment at 20:38 UTC, **LLM-off**. Zero LLM spend, no hidden data, no key, no sealed seed seen. Labels: **[T]** computed, **[G]** judgement, **[D]** a dependency owned by someone else. Basis: the one-page sketch (`/mnt/project-files/theory_sketches/CUMULATIVE_EVOLUTION_SKETCH.md`), the plan v2 section on the contract falsifier's must-fixes MF1 to MF12, `PREREG_M1_SYNTH.md` (the pattern for sealing, NOT TESTED and exclusions) and `EVOLUTION_MECHANISM_FOUNDATIONS_1.md` (Thm 10, 11). The freeze of option C stays first; nothing here changes C.

## 0. Answer first

1. **The question.** Does knowledge that the system acquired itself in earlier cycles make later cycles cheaper, on tasks it has not seen, by more than irrelevant or shuffled knowledge does, without harm? K cycles of 32 tasks (K from 4 to 6, set by the pilot) form one chain; later cycles may use only what the system's own earlier accepted fixes produced, proven by a harness-written, HMAC-keyed, hash-chained log that a clean-jail re-run reproduces byte for byte.
2. **The one primary, H-CUM** (section 1): in the late cycles, SELF costs less than FRESH, read on the mean difference of log₂ cost, one interval read four ways: supported (upper bound below 0), material (upper bound at most −0.515, i.e. 0.7 of fresh), real but immaterial, or falsified (no material gain). Self against shuffled and the negative-transfer ratio are separate readings. 64 paired late tasks, twice the math lane's 30-task bound; N is sized again from the pilot's σ (section 6).
3. **Where it counts.** Decisive only on the independent task source **T**; the M3 runs are the **pilot** and are never decisive. T's author, the key holder and the freeze are dependencies (section 8). Independence from our own regularities is never claimed (MF7).
4. **What it cannot claim** (section 9): no claim about LLM-based systems or the B and C architecture comparison (deferred openly by Lee), D0, or real protocols; a result on T says the mechanism works on T's tasks.

## 1. Hypotheses (one primary; the rest are separate readings, no multiplicity claim)

**Unit and cost.** The unit is the task. The cost of a task for an arm is **queries to the first accepted fix, censored at the cap Q** (a task not accepted within Q counts Q), **plus the charges of section 4** (MF5). Because cost is censored, **log₂ cost is bounded, |D_t| ≤ log₂ Q, and the bars are additive on log₂ cost** (the form of M07: harm and gain in bits per task). The paired difference is D_t = log₂ cost_SELF,t − log₂ cost_FRESH,t. Every bound is a **one-sided 95 % percentile bound of a family-level bootstrap** (10,000 resamples of engine families, seed committed by hash with the scoring script); the exact task-level bound is reported beside it and **a claim is made only if both meet the line**. The convention is one-sided and is never swapped with the two-sided convention of other tools.

- **H-CUM, the single primary, read on the late cycles (the last two) pooled: one interval, read four ways.** Let [LB, UB] be the one-sided 95 % bounds of the mean of D_t (lower and upper, from the family bootstrap) and m = log₂ 0.7 = −0.515 bits (SELF at most 0.7 of FRESH in geometric-mean cost).
  - **Supported (SELF cheaper than FRESH):** UB < 0.
  - **Material gain:** UB ≤ m. (Implies supported.)
  - **Real but immaterial:** UB < 0 and LB > m (cheaper, with confidence that the gain is below 0.7 of FRESH).
  - **Falsified (no material gain):** LB > m and UB ≥ 0 (confident the gain is smaller than the material line, and not shown to exist).
  - Otherwise inconclusive. Every case is reported with [LB, UB]; there is no TOST and no point-estimate rule. The material line is the one the claim "at most 0.7 of fresh" needs, and it is the primary's falsification line. **A chain whose harm stop fired (section 5) is read as it ran:** its later cycles run FRESH and H-CUM is not supported.
- **Pre-declared secondary readings, each separate, none enters the H-CUM verdict, no alpha is split among them** (each is read at its own one-sided 95 % bound and reported as such; no composite claim of "learning" is made from one of them):
  - **S1 is no longer a separate reading:** the material line is part of the H-CUM verdict above.
  - **S2, content-specific gain (the placebo reading):** the upper bound of the mean of log₂ cost_SELF − log₂ cost_SHUFFLED is below 0. Read as "the gain depends on what was learned, not on having any store". The placebo is attached to the report of H-CUM as a labelled reading; H-CUM's verdict stands without it.
  - **S3, negative transfer, descriptive:** the geometric-mean cost ratio IRRELEVANT / FRESH with its bounds, reported descriptively; the ratio 1.1 is a reference value, not a bar (its power at zero true harm is 0.10 to 0.29 at this size).
  - **S4, harm test:** harm is declared when the **lower bound of the mean of log₂(cost_IRRELEVANT / cost_FRESH) is above log₂ 1.3 = 0.379** over the late tasks. This is the same line as the harm stop of section 5, applied to IRRELEVANT.
  - **S5 to S9:** discovery (M1 recall at 10 of the gap, SELF versus FRESH); coverage (share of tasks accepted within the cap); the transfer ladder (the SELF / FRESH ratio by cycle and by relatedness, with the slope); retention (cost on re-probes of cycle-1 task types placed in the last cycle); ORACLE headroom (ORACLE / FRESH, the upper reference); the frozen A0's cost as the scale reference; the steering-log count per arm; store growth and K-builder compute per cycle.
- **The structural negative-transfer guard, w.** The system must use the store **only through a mixture with the cold (fresh) order at weight w ≥ 1/2, fixed by hash (w = ½)**; then, by the mixture and interleave bounds of M07 (Props 3 and 5) and Thm 9c, the per-task harm in log₂ cost is at most **log₂(1/w) = 1 bit**, pointwise. A mechanical audit (a test input on which the store is adversarial must raise the cost by at most log₂(1/w)) is in the pre-run checks. A store that can harm more than that is not admissible: the harm stop and S4 are then the only protection, and the report says so.
- **Gate G-room (pilot):** ORACLE / FRESH at most 0.5 on the pilot. If the oracle cannot reach 0.5 there is no room for K to help and the generator or the representation is reconfigured by the pilot rule (section 10), **never the bar lowered**; if oracle knowledge shows no effect, E-CUM stops there.

## 2. Chains, cycles and tasks

- **A chain is K cycles of n = 32 tasks. K is not fixed at 4: it is a function of the acceptance rate p measured in the pilot, by the rule of section 10 (K = 4 at least, 6 at most).** The late cycles are the last two. The single decisive chain is on T; the pilot uses M3 chains on development families.
- **Shared primitives are declared, not discovered.** The key holder labels each task's primitive set mechanically (MF9, not the author) and assembles the chain by a hashed rule: every task of cycle j > 1 shares at least one declared primitive with some task of an earlier cycle; **nothing else is shared**. The assembly (task-to-cycle assignment and the declared shared primitives) is committed by hash before any arm runs.
- **Cross-cycle disjointness (MF4), checked by hash.** Across cycles of a chain, the sets of engine hashes, gap identifiers, site identifiers and hidden-set identifiers are **pairwise disjoint**, except through the declared shared primitives, which are listed. The key holder runs the check and its report is hashed before any arm runs; a failure invalidates the chain assembly, which is rebuilt before any arm runs, never after.
- **Out-of-space tasks** (for E-L3) are marked by a static rule on A0's template grammar by the key holder before any arm runs (MF6); they are outside H-CUM and read in the E-L3 track.

## 3. Arms (6, LLM-off)

All arms run the **same system code and the same K-builder (same schema, hashed before T's tasks exist, MF3)**; arms differ only in what the store holds at the start of each cycle.

| Arm | Store at the start of cycle j | Role |
|---|---|---|
| FRESH | empty | the cold reference |
| SELF | built by the K-builder from the chain's own dev-verified accept log of cycles < j (section 4) | the arm under test |
| SHUFFLED | SELF's store with the **applicability features of its entries permuted across entries** (which keys, predicates and shapes each entry applies to), by a seed committed by hash. **Marginal counts are not shuffled**: they would be identical by construction and test nothing | placebo for "any store helps" (S2) |
| IRRELEVANT | a store built on an unrelated chain (different declared primitives), same size | negative transfer |
| ORACLE | the key holder's true knowledge of the shared primitives, in the store's schema | upper reference (G-room) |
| A0 | the frozen A0 pipeline, no store | scale baseline; its pipeline hash unchanged |

The coding-agent and hybrid arms are **not** part of this study (Lee's Decision 2 (c)); the report states that the architecture comparison is not tested. The store representation is one of the three candidate representations compared **in the M3 pilot**, selected by the rule of section 10 and then frozen by hash, the same in every arm.

## 4. Self-acquired knowledge, the accept log and the charges

- **The log is written by the harness, never by an arm (MF1).** Each entry is HMAC-keyed with a key held outside the jail by the key holder, hash-chained to the previous entry, and records: the cycle, the task identifier, the dev-verified accepted candidate, the harness's accept record and the arm identifier. The arm sees the store **read-only** (a read-only mount, tested by an attempted write that must fail).
- **Only development-verified accepts enter the chain; hidden-gate accepts never cross cycles (MF2).** Knowledge from a hidden gate in cycle j is never available in cycle j + 1.
- **The K-builder is re-run from the chain in a clean jail and must reproduce the store byte for byte (MF3).** The audit recomputes the store from the log alone; one differing byte invalidates the chain. The K-builder and the gate are frozen by hash; the system cannot modify acceptance. Every outside file the arm reads is in its provenance manifest.
- **Charges (MF5).** (i) **K-builder compute:** CPU seconds of the K-builder per cycle, converted to query-equivalents by τ = the median CPU seconds per query of the frozen A0 in the pilot (τ frozen by hash before the decisive run); (ii) **store size:** the store is capped at S_max bytes (S_max = 256 KiB [G], fixed by hash; entries beyond it are evicted by a frozen rule), and the bytes are reported. Charged cost = queries + K-builder compute / τ, censored at Q. A tie between a cheaper uncharged and a dearer charged reading is decided by the charged one.
- **The companion sets (key-holder cost).** Six arms exceed the 5-submitter cap per hidden companion set, so each task has **2 disjoint hidden sets** (about 256 for a chain of 4 cycles and up to 384 for 6; K is set by the pilot); the arms are assigned to the two sets by a seeded balanced assignment committed by hash before any arm runs, so no arm is systematically on one set.

## 5. Stopping rule

- **Fixed horizon: K cycles of n = 32 tasks, K fixed before the freeze from the pilot's measured p (section 10). No optional stopping, no stop for success.** The chain assembly is committed by hash before any arm runs; generator-invalid tasks are excluded, listed and not replaced.
- **One mechanical harm stop, run by the harness, not by the arm or by a person.** After each completed cycle j ≥ 2, the harness computes the **one-sided 95 % lower bound of the mean of D_t** (SELF − FRESH, in log₂ cost) over that cycle's tasks. If it **exceeds log₂ 1.3 = 0.379** (SELF costs at least 1.3 times FRESH, with confidence), learning stops for that chain: SELF's store is emptied and the remaining cycles run SELF as FRESH. The stop and its numbers are reported. It is a safety rule; it can only turn a chain from SELF to FRESH and never rescues a result.
- **Alpha.** H-CUM is a single fixed-horizon reading (one look at the pooled late cycles); the harm stop is a safety rule and does not spend H-CUM's alpha. If a sequential reading is added later, α is spent across cycles as in Thm 11 (α · 6 / (π² k²)); not part of this registration.

## 6. Size and power [T]

- **Late tasks:** the last two cycles, 2 × 32 = **64 paired tasks**, twice the math lane's bound of about 30 for detecting self-improvement. The earlier cycles are the acquisition phase and the learning curve (Thm 10: about 20 tasks per stage learn 6 archetypes, 40 learn 12); descriptive.
- **Power (normal approximation of the mean D in bits; `e_cum_power.py`, self-test passes).** σ is the standard deviation of the paired log₂ difference (σ = 1.44 bits corresponds to a log-ratio sd of 1.0 in natural log); DE is the design effect of family clustering (1 = independent). **The pilot's σ replaces these placeholders** and N is sized from it by the rule in section 10.

| σ (bits) | DE | primary supported at true ratio 0.8 / 0.7 / 0.5 (N = 64) | N for power 0.8 at true ratio 0.7 / 0.5 | material gain (UB ≤ −0.515) at true ratio 0.5 / 0.4 (N = 64) | falsified (LB > −0.515) at no true effect (N = 64) |
|---|---|---|---|---|
| 1.0 | 1 | 0.82 / 0.99 / 1.00 | 24 / 7 | 0.99 / 1.00 | 0.99 |
| 1.5 | 1 | 0.53 / 0.86 / 1.00 | 53 / 14 | 0.83 / 1.00 | 0.86 |
| 1.5 | 2 | 0.33 / 0.62 / 0.98 | 106 / 28 | 0.57 / 0.92 | 0.62 |
| 2.0 | 2 | 0.23 / 0.42 / 0.88 | 187 / 50 | 0.39 / 0.74 | 0.42 |

**Reading.** The primary (SELF cheaper than FRESH) is the strong, low-bar test: with 64 late tasks it detects a true ratio of 0.7 with power 0.62 to 0.99 and 0.5 almost surely, for σ up to 1.5 bits. The material line (at most 0.7 of FRESH) is sized for a true ratio of about 0.5 and is reached only about half the time at σ = 1.5 with clustering; the study says so. **The primary can be falsified at no true effect**, through the material line, with the power in the last column (0.62 at σ = 1.5 and DE = 2); without that, a zero effect would only ever be inconclusive. A ratio bar on the raw cost at 64 tasks cannot pass unless the true ratio is about 0.4 to 0.55; that is why the primary is the additive one.
- **N and K are set after the pilot, before the freeze.** The late reading needs at least 64 tasks and at least the N of the table for power 0.8 at a true ratio of 0.7 with the pilot's σ and DE = 2 (so N may exceed 64: the late cycles then run longer or more cycles are late; the rule is in section 10). If the supply of T cannot give that N, H-CUM is declared **underpowered** before the freeze, and the PI decides between a larger T supply and an inconclusive-prone study; **nothing changes after the freeze**.
- **Coverage and supply (math lane's referee).** Entries per cycle are about 32p (p = the per-task rate of dev-verified accepts), and the expected coverage of the v declared key values after n(K − 2) acquisition tasks is 1 − e^(−n(K−2)p/v). The pilot measures p and v; K follows by the rule of section 10.

## 7. Scoring, validity and mechanical determinations

- Scoring by the key holder's sealed scoring script, blind to the arm. Every started run is reported; a harness resume from its own checkpoint is logged and is not an intervention. A run is invalid only for a steering-log intervention, a provenance violation, a failed chain audit (below) or a harness failure that cannot be repaired from the checkpoint, never for an unfavourable outcome.
- **A per-task timeout scores cost Q (the cap) and is not a validity exclusion**, so no arm can lose tasks selectively.
- **Chain audit, per chain, before the result is read:** (1) every log entry verifies under the HMAC key and the hash chain; (2) only dev-verified accepts are in the chain; (3) the K-builder clean-jail re-run reproduces every store byte for byte; (4) the arm tree hashes are unchanged; (5) the read-only store test passes; (6) cross-cycle disjointness passes by hash; (7) no hidden-gate accept crosses cycles. A failed audit invalidates that chain and is reported; it is **not repaired and re-run**.
- **Mechanical determinations, sealed by the key holder before any arm runs** (as in PREREG_M1_SYNTH section 10.3): the exclusion list with its time, the chain assembly hash, the disjointness report, the N after exclusions and whether it meets the floor of 64 late tasks, and the G-room status from the pilot. A reading the list calls NOT TESTED is reported NOT TESTED whatever the arms did. If N after exclusions is below 64 late tasks, H-CUM is NOT TESTED (INCONCLUSIVE, supply) and is not padded.
- **Null-store test (before any arm):** with an empty store SELF equals FRESH byte for byte on 30 tasks.

## 8. Dependencies [D]

1. **The task source T** by an isolated author (no memory, no repo; its output one-way; the brief hashed first): supply of at least 30 valid tasks per stage, 32 K for the chain (128 to 192); **V4, V5 and V12 leak checks pass on T**; levels labelled mechanically by the key holder (MF9); a distinguishability check against M3 and D0 reported (MF7); the generator runs jailed with its imports and I/O audited first (MF8). Until T exists, nothing here is decisive. The K-builder schema is hashed **before T's tasks exist**.
2. **The harness-written chain and the K-builder (MF1 to MF3),** the clean-jail re-run, the read-only store, the mechanical harm stop, and the 2-companion-set assignment (the Engineer and the key holder).
3. **The store representation** chosen in the pilot from three candidates by the rule of section 10.
4. **The key holder's sealing** of the hidden sets, the HMAC key, the chain assembly and the scoring script; the R&D branch's CI denylist (MF10, MF11) and the cap on any active-query use (MF12) if ACQ-1 is used in a decisive run.

## 9. What this study cannot claim [G]

- **LLM-off only.** No claim about LLM-based systems, hybrids or coding agents, and the B and C architecture comparison is **not tested** (Lee's Decision 2 (c)); the report says so plainly.
- **No claim about D0 or real protocols.** A result on T supports the mechanism on T's tasks. **Independence from our regularities is never claimed**: the author shares a model family with us, a prior we cannot remove (MF7); the distinguishability check is reported, not a proof.
- **The M3 pilot is not evidence.** A positive pilot on our own generator shows that the system learned the regularities we planted; it can only gate and size the decisive run.
- **No pooling** of chains, of T with M3, or with G-KO or option C.
- **A positive H-CUM is not admission or product approval,** and says nothing about learning of the learning strategy (the last track, after T supplies about 30 fresh tasks per step).

## 10. Freeze, pilot and custody

- **Hash-freeze before any decisive arm:** this file; the K-builder and its schema (before T's tasks exist); the store representation; the gate; the six arms' code and tree hashes; τ and S_max; the scoring script with its bootstrap seed; the chain assembly; the disjointness report; the shuffled and irrelevant seeds; the arm-to-companion-set assignment; the exclusion list; the pilot report. A change after the freeze is a new study.
- **Pilot (on M3, development families and public seeds only), the pilot rule.** One or two chains of 4 × 32 tasks with all six arms. It may set: **the choice of the store representation among the three candidates**, by the pre-declared criterion **"the lowest mean D over the late cycles among the candidates whose K-builder reproduces byte for byte"** (ties: the smaller store), **made on pilot chain A and then confirmed on a fresh pilot chain B** (a different chain: different declared primitives and seeds). The confirmation passes if the chosen representation reproduces byte for byte on B **and its mean D on B's late cycles is negative**; if it fails, the next candidate by the same criterion is tried on a fresh chain C, at most three chains in all; if none is confirmed, E-CUM is not run decisively (a G-room-type gate). **The representation is never picked as the best of three on the decisive chain.** It also sets **K**, by a rule that cannot leak from the decisive chain: with p_M3 the M3 pilot's per-task rate of dev-verified accepts, **p = p_M3 / 2 as a margin**, and v the number of distinct declared key values, K is the smallest integer in {4, 5, 6} with 1 − exp(−32 (K − 2) p / v) ≥ 0.8; if no K ≤ 6 reaches 0.8, E-CUM is **NOT TESTED (supply)** and is not run. **Three conditions, so that K has no leak:** (i) p and v come **only from the M3 pilot**, or v comes from T as a **count released by the key holder before any arm runs** (never p from T); (ii) the K formula is **hashed before T exists**; (iii) K is **frozen before the T chain is assembled**; N for the late reading (section 6: at least 64 and at least the table's N for power 0.8 at a true ratio of 0.7 with the pilot's σ and DE = 2); τ; S_max (within its stated order); runtime parameters (timeouts at 3 × the 95th percentile of an arm's run time, parallel workers, arm order by a committed seeded permutation). It may **not** change a threshold, the bars, the arms, the hypothesis, the analysis, the cap Q, the chain length or the verdict rule.
- **Pilot readings that are measured and reported, never acted on beyond the rules above:** the between-arm correlations, the G-room ratio (a gate, section 1), the stratum and primitive mix, the K-builder cost, the store growth. **The decisive run proceeds regardless of the pilot's SELF / FRESH ratio, in either direction**, once G-room and the audits pass; it is not evidence for or against H-CUM.
- **Custody:** the key holder holds the HMAC key, the hidden sets, the chain assembly and the scoring script; only hashes enter the repository. The Engineer never sees hidden sets or decisive results.
- **Amendments:** only before the first decisive arm, each listed with date and reason and committed by hash.

## 11. Open items for the reviewers

1. **Key holder:** the 2-set arm assignment (balanced, seeded), the chain-audit procedure and the harm stop run by the harness.
2. **Contract falsifier:** MF1 to MF12 coverage; whether the charged-cost definition (K-builder compute / τ, store cap) closes MF5; the null-store test and the read-only test.
3. **Math lane (power referee):** confirm the additive log₂ primary and the falsification reading (lower bound of the mean at or above 0), the guard w, the K rule and its coverage formula, and the placebo shuffle across applicability features.
4. **Engineer:** the store candidates, the K-builder schema, the harness chain.
5. **T's author brief** (the PI): supply per stage and the chain assembly by the key holder.
6. **Lee:** the card; LLM-on arms are not part of it.

## 12. Changes from revision 1 (the math lane's referee)

(1) The primary is now additive on log₂ cost, capped, "SELF cheaper than FRESH" (upper bound of the mean below 0); the 0.7 bar is the material secondary S1; N is sized from the pilot's σ. (2) Exactly one primary; SELF against SHUFFLED is a pre-declared secondary (S2) with no composite claim and no alpha split, since it does not enter the verdict. (3) Negative transfer is a harm test (S4, lower bound above 1.3, the same line as the harm stop); NT ≤ 1.1 is descriptive (S3); the mixture weight w = ½ is the structural guard (per-task harm at most 1 bit). (4) The store representation is chosen on a pilot chain and confirmed on a fresh one, never on the decisive chain. (5) The shuffled placebo permutes applicability features, not marginal counts. (6) K is a function of the pilot's measured acceptance rate p by a pre-declared rule (supply: entries about 32p per cycle, coverage 1 − e^(−n(K−2)p/v)).

**Revision 3** (the math lane's referee, part 1): (A) the primary is one interval read four ways (supported, material, real but immaterial, falsified); the material line m = −0.515 bits is the primary's falsification line (S1 is folded in), with the power to falsify at no true effect reported (0.62 at σ = 1.5, DE = 2); harm (S4) stays at lower bound above 0.379; no TOST. (B) K has no leak: p and v from the M3 pilot only (or v from T as a count released before any arm), the formula hashed before T exists, K frozen before the T chain is assembled, and K sized for p_M3 / 2. **(C) is pending part 2:** M10 (PR #221) shows every M3 task is in-space and a K-prior learns the planted table, so the M3 pilot's representation selection and G-room are biased or trivial; section 10 will be rewritten after part 2 so that the representation is selected and confirmed on T-sourced chains, with M3 as a smoke test only.
