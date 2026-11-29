# PREREG_E_CUM: multi-cycle cumulative evolution with self-acquired knowledge (draft)

DRAFT, revision 1. Theorist, 2026-11-29, for the PI. **Not decisive.** It becomes decisive only after the review of the PI, the protocol falsifier (key holder), the contract falsifier and the math lane's power referee, the E-CUM pilot on M3, the freeze of section 10, and Lee's approval on a card. Lee approved E-CUM as the next decisive experiment at 20:38 UTC, **LLM-off**. Zero LLM spend, no hidden data, no key, no sealed seed seen. Labels: **[T]** computed, **[G]** judgement, **[D]** a dependency owned by someone else. Basis: the one-page sketch (`/mnt/project-files/theory_sketches/CUMULATIVE_EVOLUTION_SKETCH.md`), the plan v2 section on the contract falsifier's must-fixes MF1 to MF12, `PREREG_M1_SYNTH.md` (the pattern for sealing, NOT TESTED and exclusions) and `EVOLUTION_MECHANISM_FOUNDATIONS_1.md` (Thm 10, 11). The freeze of option C stays first; nothing here changes C.

## 0. Answer first

1. **The question.** Does knowledge that the system acquired itself in earlier cycles make later cycles cheaper, on tasks it has not seen, by more than irrelevant or shuffled knowledge does, without harm? Four cycles of 32 tasks form one chain; later cycles may use only what the system's own earlier accepted fixes produced, proven by a harness-written, HMAC-keyed, hash-chained log that a clean-jail re-run reproduces byte for byte.
2. **The primary hypothesis H-CUM** (section 1): in the late cycles (3 and 4), SELF costs at most 0.7 of FRESH, at most 0.8 of SHUFFLED, and the negative-transfer ratio is at most 1.1. It is sized for a true ratio of about 0.5 (section 6): 64 paired late tasks, twice the math lane's 30-task bound.
3. **Where it counts.** Decisive only on the independent task source **T**; the M3 runs are the **pilot** and are never decisive. T's author, the key holder and the freeze are dependencies (section 8). Independence from our own regularities is never claimed (MF7).
4. **What it cannot claim** (section 9): no claim about LLM-based systems or the B and C architecture comparison (deferred openly by Lee), D0, or real protocols; a result on T says the mechanism works on T's tasks.

## 1. Hypotheses (separate readings, no multiplicity claim)

**Unit and cost.** The unit is the task; the cost of a task for an arm is **queries to the first accepted fix, censored at the cap Q** (a task not accepted within Q counts Q), **plus the charges of section 4** (MF5). Costs are positive, so ratios are taken on log scale: per paired task d_t = ln(cost_SELF,t / cost_FRESH,t). Every bound below is a **one-sided 95 % percentile bound of a family-level bootstrap** (10,000 resamples of engine families, seed committed by hash with the scoring script). The exact task-level bound is reported beside it and **a claim is made only if both meet the line**. The convention is one-sided and is never swapped with the two-sided convention of other tools.

- **H-CUM (primary), read on the late cycles 3 and 4 pooled**, all valid tasks of those cycles. **Supported** only if all three hold:
  1. **Gain:** the upper bound of the geometric-mean cost ratio SELF / FRESH is **≤ 0.7**.
  2. **Not generic:** the upper bound of SELF / SHUFFLED is **≤ 0.8**.
  3. **No harm:** the upper bound of IRRELEVANT / FRESH is **≤ 1.1** (negative transfer).
  **Falsified** if the **lower bound** of SELF / FRESH **exceeds 0.7** (the bar itself is excluded from above); otherwise inconclusive. No point-estimate rule. A chain whose harm stop fired (section 5) is read as it ran: its later cycles run FRESH and H-CUM is not supported.
- **Secondary readings, each separate, none enters the verdict:** (a) **discovery**: M1 recall at 10 of the gap by SELF versus FRESH; (b) **coverage**: share of tasks accepted within the cap; (c) **transfer ladder**: the cost ratio SELF / FRESH by cycle (1 to 4) and by relatedness (shared primitive versus not), with the slope across cycles; (d) **retention**: cost on re-probes of cycle-1 task types placed in cycle 4, SELF versus FRESH; (e) **ORACLE headroom**: ORACLE / FRESH, the upper reference; (f) **A0**: the frozen A0 pipeline's cost as the scale reference; (g) **intervention**: the steering-log count per arm; (h) **store growth**: bytes and entries per cycle, K-builder compute per cycle.
- **Gate G-room (before any decisive run; pilot):** ORACLE / FRESH must be at most 0.5 on the pilot. If the oracle cannot reach 0.5 there is no room for K to help and the generator or the knowledge representation is reconfigured by the pilot rule (section 10), **never the bar lowered**; if oracle relations or oracle knowledge show no effect, E-CUM stops there (plan v2, REL-2 rule).

## 2. Chains, cycles and tasks

- **A chain is K = 4 cycles of n = 32 tasks** (128 tasks). The single decisive chain is on T; the pilot uses one or two M3 chains on development families.
- **Shared primitives are declared, not discovered.** The key holder labels each task's primitive set mechanically (MF9, not the author) and assembles the chain by a hashed rule: every task of cycle j > 1 shares at least one declared primitive with some task of an earlier cycle; **nothing else is shared**. The assembly (task-to-cycle assignment and the declared shared primitives) is committed by hash before any arm runs.
- **Cross-cycle disjointness (MF4), checked by hash.** Across cycles of a chain, the sets of engine hashes, gap identifiers, site identifiers and hidden-set identifiers are **pairwise disjoint**, except through the declared shared primitives, which are listed. The key holder runs the check and its report is hashed before any arm runs; a failure invalidates the chain assembly, which is rebuilt before any arm runs, never after.
- **Out-of-space tasks** (for E-L3) are marked by a static rule on A0's template grammar by the key holder before any arm runs (MF6); they are outside H-CUM and read in the E-L3 track.

## 3. Arms (6, LLM-off)

All arms run the **same system code and the same K-builder (same schema, hashed before T's tasks exist, MF3)**; arms differ only in what the store holds at the start of each cycle.

| Arm | Store at the start of cycle j | Role |
|---|---|---|
| FRESH | empty | the cold reference |
| SELF | built by the K-builder from the chain's own dev-verified accept log of cycles < j (section 4) | the arm under test |
| SHUFFLED | SELF's store with its key-to-recipe associations permuted by a seed committed by hash | placebo for "any store helps" |
| IRRELEVANT | a store built on an unrelated chain (different declared primitives), same size | negative transfer |
| ORACLE | the key holder's true knowledge of the shared primitives, in the store's schema | upper reference (G-room) |
| A0 | the frozen A0 pipeline, no store | scale baseline; its pipeline hash unchanged |

The coding-agent and hybrid arms are **not** part of this study (Lee's Decision 2 (c)); the report states that the architecture comparison is not tested. The store representation is one of the three candidate representations compared **in the M3 pilot**, selected by the rule of section 10 and then frozen by hash, the same in every arm.

## 4. Self-acquired knowledge, the accept log and the charges

- **The log is written by the harness, never by an arm (MF1).** Each entry is HMAC-keyed with a key held outside the jail by the key holder, hash-chained to the previous entry, and records: the cycle, the task identifier, the dev-verified accepted candidate, the harness's accept record and the arm identifier. The arm sees the store **read-only** (a read-only mount, tested by an attempted write that must fail).
- **Only development-verified accepts enter the chain; hidden-gate accepts never cross cycles (MF2).** Knowledge from a hidden gate in cycle j is never available in cycle j + 1.
- **The K-builder is re-run from the chain in a clean jail and must reproduce the store byte for byte (MF3).** The audit recomputes the store from the log alone; one differing byte invalidates the chain. The K-builder and the gate are frozen by hash; the system cannot modify acceptance. Every outside file the arm reads is in its provenance manifest.
- **Charges (MF5).** (i) **K-builder compute:** CPU seconds of the K-builder per cycle, converted to query-equivalents by τ = the median CPU seconds per query of the frozen A0 in the pilot (τ frozen by hash before the decisive run); (ii) **store size:** the store is capped at S_max bytes (S_max = 256 KiB [G], fixed by hash; entries beyond it are evicted by a frozen rule), and the bytes are reported. Charged cost = queries + K-builder compute / τ, censored at Q. A tie between a cheaper uncharged and a dearer charged reading is decided by the charged one.
- **The companion sets (key-holder cost).** Six arms exceed the 5-submitter cap per hidden companion set, so each task has **2 disjoint hidden sets** (about 256 for 128 tasks); the arms are assigned to the two sets by a seeded balanced assignment committed by hash before any arm runs, so no arm is systematically on one set.

## 5. Stopping rule

- **Fixed horizon: K = 4 cycles of n = 32 tasks. No optional stopping, no stop for success.** The chain assembly is committed by hash before any arm runs; generator-invalid tasks are excluded, listed and not replaced.
- **One mechanical harm stop, run by the harness, not by the arm or by a person.** After each completed cycle j ≥ 2, the harness computes the **one-sided 95 % lower bound of SELF / FRESH** over that cycle's tasks. If it **exceeds 1.3**, learning stops for that chain: SELF's store is emptied and the remaining cycles run SELF as FRESH. The stop and its numbers are reported. The harm stop is a safety rule; it can only turn a chain from SELF to FRESH and never rescues a result.
- **Alpha.** The primary reading is fixed-horizon (one look at the pooled late cycles). If a sequential reading is added later, α is spent across cycles as in Thm 11 (α · 6 / (π² k²)); not part of this registration.

## 6. Size and power [T]

- **Late tasks:** 2 cycles × 32 = **64 paired tasks**, twice the math lane's bound of about 30 for detecting self-improvement. Cycles 1 and 2 are the acquisition phase and the learning curve (Thm 10: about 20 tasks per stage learn 6 archetypes, 40 learn 12); descriptive.
- **Power (normal approximation of the mean log ratio; `e_cum_power.py`, self-test passes).** σ is the standard deviation of the paired log cost ratio, DE the design effect of family clustering (1 = independent).

| N late tasks | σ | DE | supported at true ratio 0.4 / 0.5 / 0.6 | falsified at true ratio 1.0 / 0.8 |
|---|---|---|---|---|
| 64 | 0.6 | 1.0 | 1.00 / 1.00 / 0.66 | 1.00 / 0.55 |
| 64 | 1.0 | 1.0 | 1.00 / 0.85 / 0.34 | 0.89 / 0.28 |
| 64 | 1.0 | 2.0 | 0.94 / 0.60 / 0.22 | 0.65 / 0.19 |
| 64 | 1.4 | 1.5 | 0.83 / 0.47 / 0.18 | 0.51 / 0.15 |

**H-CUM is sized for a true cost ratio of about 0.5.** At 0.6 it is supported only a third of the time, at 0.7 (the bar) it is supported about as often as the size of the bound allows, and a true advantage between 0.6 and 0.7 will mostly be inconclusive; the study says so. σ is unknown until the pilot measures it (the pilot's σ is **reported and not acted on**, section 10). The clustered rows are the ones to read the study by.
- The N is fixed at 128 tasks (64 late); the pilot cannot raise it. If the pilot's σ shows the late reading is below 0.5 power at a true 0.5, the PI is told **before the freeze** and the options are an amendment to a larger chain on T (more supply from T) or accepting an inconclusive-prone study; nothing is changed after the freeze.

## 7. Scoring, validity and mechanical determinations

- Scoring by the key holder's sealed scoring script, blind to the arm. Every started run is reported; a harness resume from its own checkpoint is logged and is not an intervention. A run is invalid only for a steering-log intervention, a provenance violation, a failed chain audit (below) or a harness failure that cannot be repaired from the checkpoint, never for an unfavourable outcome.
- **A per-task timeout scores cost Q (the cap) and is not a validity exclusion**, so no arm can lose tasks selectively.
- **Chain audit, per chain, before the result is read:** (1) every log entry verifies under the HMAC key and the hash chain; (2) only dev-verified accepts are in the chain; (3) the K-builder clean-jail re-run reproduces every store byte for byte; (4) the arm tree hashes are unchanged; (5) the read-only store test passes; (6) cross-cycle disjointness passes by hash; (7) no hidden-gate accept crosses cycles. A failed audit invalidates that chain and is reported; it is **not repaired and re-run**.
- **Mechanical determinations, sealed by the key holder before any arm runs** (as in PREREG_M1_SYNTH section 10.3): the exclusion list with its time, the chain assembly hash, the disjointness report, the N after exclusions and whether it meets the floor of 64 late tasks, and the G-room status from the pilot. A reading the list calls NOT TESTED is reported NOT TESTED whatever the arms did. If N after exclusions is below 64 late tasks, H-CUM is NOT TESTED (INCONCLUSIVE, supply) and is not padded.
- **Null-store test (before any arm):** with an empty store SELF equals FRESH byte for byte on 30 tasks.

## 8. Dependencies [D]

1. **The task source T** by an isolated author (no memory, no repo; its output one-way; the brief hashed first): supply of at least 30 valid tasks per stage, 128 for the chain; **V4, V5 and V12 leak checks pass on T**; levels labelled mechanically by the key holder (MF9); a distinguishability check against M3 and D0 reported (MF7); the generator runs jailed with its imports and I/O audited first (MF8). Until T exists, nothing here is decisive. The K-builder schema is hashed **before T's tasks exist**.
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
- **Pilot (on M3, development families and public seeds only), the pilot rule.** One or two chains of 4 × 32 tasks with all six arms. It may set: **the choice of the store representation among the three candidates**, by the pre-declared criterion **"the lowest SELF / FRESH ratio in cycles 3 and 4 among the candidates whose K-builder reproduces byte for byte"** (ties: the smaller store); τ; S_max (within its stated order); runtime parameters (timeouts at 3 × the 95th percentile of an arm's run time, parallel workers, arm order by a committed seeded permutation). It may **not** change a threshold, the bars, the arms, the hypothesis, the analysis, the cap Q, the chain length or the verdict rule.
- **Pilot readings that are measured and reported, never acted on:** σ and the between-arm correlations, the G-room ratio (a gate, section 1), the stratum and primitive mix, the K-builder cost, the store growth. **The decisive run proceeds regardless of the pilot's SELF / FRESH ratio, in either direction**, once G-room and the audits pass; it is not evidence for or against H-CUM.
- **Custody:** the key holder holds the HMAC key, the hidden sets, the chain assembly and the scoring script; only hashes enter the repository. The Engineer never sees hidden sets or decisive results.
- **Amendments:** only before the first decisive arm, each listed with date and reason and committed by hash.

## 11. Open items for the reviewers

1. **Key holder:** the 2-set arm assignment (balanced, seeded), the chain-audit procedure and the harm stop run by the harness.
2. **Contract falsifier:** MF1 to MF12 coverage; whether the charged-cost definition (K-builder compute / τ, store cap) closes MF5; the null-store test and the read-only test.
3. **Math lane (power referee):** the log-ratio normal approximation, the family design effect, whether the falsification line (lower bound above the bar 0.7) is the right companion, and the 64 late tasks versus a longer chain; whether the three-way readings of other studies should be adopted here.
4. **Engineer:** the store candidates, the K-builder schema, the harness chain.
5. **T's author brief** (the PI): supply per stage and the chain assembly by the key holder.
6. **Lee:** the card; LLM-on arms are not part of it.
