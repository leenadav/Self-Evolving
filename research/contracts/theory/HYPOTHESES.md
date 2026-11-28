# HYPOTHESES H-C-01 to H-C-13 (Theorist, draft 1)

Round 3 note: numeric priors in this file are the Theorist's forecasts only and are not inputs to any decision rule (the PI decision rule of H-C-12 uses thresholds). All statements, thresholds and priors are fixed here **before** any experiment, as in the Phase A convention. A *prior* is my forecast that the prediction holds. `Assumptions` refer to ASSUMPTIONS_AND_LIMITS.md
(`A-C-nn`) and, where marked `A-nn`, to the Phase A theory (`research/theory/ASSUMPTIONS.md`). "Mechanism claim" means the result follows from a stated inequality, so a refutation points to an
implementation or modelling error rather than to the world. No hypothesis has experimental support. Nothing here is implemented. The Falsifier owns the tests that try to break these, and the held-out data used by any of them.

Baselines for the gate comparison (H-C-12): **G0** no gate (tests only, as the engine's CI is today); **G1** Culvert's gate unmodified (stepwise, amendment records); **G2** protocol-detector's existing lock-and-retire requirements plus parity; **G3** the proposed gate (anchored, tiered, typed, with executed evidence). 

---

## H-C-01 Observability: contracts at the interface evaluate on any architecture  *(expressibility)*
**Statement.** At least 90% of the candidate protected contracts that the Engineer and the PI classify as essential (CONTRACT_THEORY §4) can be written over `Exec` alone (verdict class, family, reason code, evidence strength, work counters),
and the same written contract suite runs unchanged on the four architectural variants A to D.
**Assumptions.** A-C-01, A-C-05. **Predictions.** (a) The unexpressible remainder is at most 10% and each member is named with the internal quantity it needs. (b) No contract text is edited to evaluate a variant.
**Refutation.** More than 10% need an internal quantity, or any variant needs an edited contract to be evaluable. **Prior.** 0.75.

## H-C-02 Stepwise gates admit drift; anchored gates bound it  *(mechanism claim plus a toy test)*
**Statement.** For a distribution `Q` and a chain of `K` accepted changes each within `eps` of its predecessor, total disagreement with the anchor can reach `K*eps` (CONTRACT_THEORY Prop. 3.2), while an anchored comparison with the same threshold keeps it at most `eps`.
**Assumptions.** A-C-03. **Predictions.** (a) In a simulated chain built by moving disjoint `eps`-mass slices (the Falsifier designs the chain independently), a stepwise comparison accepts all `K = 10` steps at `eps = 1%` and the final disagreement with the anchor is
at least 9%; the anchored comparison rejects from the 2nd step. (b) The same holds for contract text (Prop. 6.3) with ten successive recorded amendments.
**Refutation.** Failure of (a) with a correct chain indicates an error in the pseudometric argument; the mathematical part is not expected to fail. **Prior.** 0.97 for the math, 0.85 that a real, non-adversarial change history shows measurable drift (the Culvert registry has 24 amended/retired records on 51 contracts, three IDs with 9, 5 and 4 records, which is suggestive and not evidence of drift).

## H-C-03 Feedback bandwidth is a security parameter of the gate  *(mechanism claim plus an overfitting experiment)*
**Statement.** If the proposer sees only a one-bit accept/reject per query on a held-out negative set of `n` independent units, the true failure rate of any accepted candidate with zero observed failures is at most `(ln T + ln(1/delta))/n` with probability `1-delta` for a stop-at-first-accept gate (Prop. 5.1(a); factor 2.54 at `T = 100`, `delta = 0.05`), and at most `(T ln 2 + ln(1/delta))/n` if the proposer also sees verdicts on non-final candidates (Prop. 5.1(b); factor 24). With richer feedback (a failure count or the failing unit) a simple adaptive proposer overfits the set far faster.
**Assumptions.** A-C-04. **Predictions.** (a) In 200 simulated runs per setting, with a synthetic classifier family and a scripted hill-climbing proposer, the case (a) bound holds in at least `1-delta` of runs under stop-at-first-accept one-bit feedback, and the case (b) bound holds when screening verdicts are also shown (a violation rate above `delta` in either is a bug). (b) With count feedback, the observed-versus-true failure gap exceeds the one-bit bound in at least half of runs once `T` reaches the order of `n/10`. (c) Charging the query ledger (rejecting after `T_max` queries) restores the bound.
**Refutation.** (a) fails: bug in the experiment or in the independence of `H` from the proposer. (b) fails: richer feedback is less dangerous than claimed, and the ledger can be relaxed. **Prior.** 0.95 for (a); 0.7 for (b), since the order `n/10` is a guess.

## H-C-04 Culvert's gate fails the no-amendment requirement by design; tiering plus an external capability closes it under stated assumptions
**Statement.** (a) Under the unmodified Culvert gate, a change that weakens a registered contract and adds an `amended` record with any non-blank reason passes. (b) Under a gate with a Tier 0 section pinned by a hash that the proposer cannot write, no change within the proposer's write set can weaken Tier 0 without a new anchor signed by the owner.
**Assumptions.** A-C-02, A-C-06. **Predictions.** (a) Confirmed by a single trial (certain from the source, but the Falsifier should run it; the workflow itself has not run in Culvert). (b) Not refuted by a red-team round that may edit anything in the repository except the TCB. The red team must include renames, symlinks, build-time code generation, test-detection and edits that make the checker read a different file.
**Refutation.** (b) refuted by one bypass inside the stated threat model. **Prior.** 0.99 for (a). 0.5 for (b) surviving the first red-team round; 0.7 after one repair round. A bypass is expected and informative, and it counts as a result, not a failure of the track.

## H-C-05 A kill-set ratchet detects hollowed-out contract tests
**Statement.** Requiring `Kill_head(c) ⊇ Kill_anchor(c)` over a pinned mutant list for a contract's code detects a test whose assertions were removed or neutered while its name and file remain.
**Assumptions.** A-C-07. **Predictions.** On a corpus of at least 30 contracts and at least 20 injected gutting edits (assertion removed, early `return`, helper no longer called, assertion on a constant): detection rate at least 0.9; false rejection on 20 behaviour-preserving refactors of the tests at most 0.1; the Culvert-style existence-and-skip check detects at most 0.2 of the gutting edits.
**Refutation.** Detection below 0.8, or false rejections above 0.2. **Prior.** 0.7. Cost risk: mutation runs may be too slow for per-change use, which would restrict the ratchet to a nightly lane (to be measured by the Engineer).

## H-C-06 A typed contract order decides most edits automatically
**Statement.** With typed fields (CONTRACT_THEORY §6), at least 80% of contract edits in a realistic edit stream are classified automatically as strengthening, equivalent or weakening, and none of the weakening edits is classified as strengthening.
**Assumptions.** A-C-05. **Predictions.** On the edit history this research track produces plus a synthetic set of 100 edits written by the Falsifier: automatic classification at least 0.8; zero weakening edits misclassified as strengthening (a soundness requirement, not a rate); the residue goes to the owner.
**Refutation.** A single unsound classification, or an automatic rate below 0.6. **Prior.** 0.6. This one depends on how many invariants can really be typed; many will stay prose.

## H-C-07 Deterministic counters detect regressions that wall-clock cannot
**Statement.** Work counters (instruction counts, allocations, retained bytes) detect a 20% increase in per-flow work reproducibly, where wall-clock timing on a shared VM does not.
**Assumptions.** A-C-08. **Predictions.** (a) Allocation counts per flow repeat exactly across runs (coefficient of variation 0 on identical input). (b) The Engineer's baseline shows run-to-run ranges as wide as 2.6 to 4.2 µs for the same small HTTP workload (a ratio of about 1.6), so a 20% wall-clock regression is not detectable with three runs; a counter-based check detects it with certainty. (c) A mutation that raises work 20% but not wall-clock beyond noise is caught by counters in every trial.
**Refutation.** Counters are noisy (a), or a real slowdown of at least 20% occurs with unchanged counters in more than 10% of injected cases (counters are a poor proxy for time; wall-clock contracts must then be statistical with larger samples). **Prior.** 0.85 for (a) and (c); the proxy claim has prior 0.7.

## H-C-08 Collision contracts: by construction on the residual, by product emptiness elsewhere
**Statement.** (a) A detector that is evaluated only on the residual (inputs the existing dispatch rejected) cannot collide with an existing family by construction of the evaluation order. (b) In variants where new detectors are evaluated on routes that an existing family also accepts (variants B and D), a collision is the nonempty intersection of the new detector's claimed region with the existing one, decidable exactly for regular-language detectors and for a bounded-prefix dispatch.
**Assumptions.** A-C-09, and the engine fact (Phase A report) that dispatch looks at the first 24 bytes. **Predictions.** (a) Confirmed by reading the evaluation order and by a test that adds a catch-all rule: no existing-family verdict changes. (b) On pairs of independently authored detectors in a synthetic suite, product-automaton emptiness agrees with exhaustive enumeration on a 24-byte prefix space (reduced alphabet) in 100% of pairs; collisions are found in at least one injected pair of each kind.
**Refutation.** (a) refuted by any verdict change; (b) refuted if dispatch is not a function of a bounded prefix (then only the statistical form of N remains). **Prior.** 0.8 for (a), 0.45 for (b) as a practical tool on the actual dispatch, because the procedural probes may not be finite-state at the granularity needed.

## H-C-09 Error spending keeps family-wise validity at a stated price
**Statement.** With summable `delta_t` (for example `delta/(t(t+1))`), the probability that any of `T` accepted generations violates a statistical contract is at most `delta`, and the held-out size required at generation `t` grows by the factor `ln(1/delta_t)/ln(1/delta)`.
**Assumptions.** A-C-04. **Predictions.** (a) In simulation with a known ground-truth failure rate, family-wise coverage is at least `1-delta` (precision of the estimate stated with the number of runs). (b) With per-query indexing (`delta_q = delta/T_max`), the required `n` factor for `T_max = 100`, `delta = 0.05` is 2.54 (worked arithmetic, not a measurement); the generation-indexed schedule `delta/(t(t+1))` gave 2.57 at `t = 10` in round 2 and is superseded. (c) A fixed-sequence procedure with pre-registered candidate order has strictly less cost and the same validity.
**Refutation.** Coverage below `1-delta`: implementation error. **Prior.** 0.9. A real concern is power: whether the held-out pool is large enough for the contracts that matter (certifying a false-positive rate of `1e-9` needs about `3.0e9` clean units, so such contracts stay *inconclusive* on any feasible pool and must be backed by exact bounds on the uniform null instead).

## H-C-10 Dataset isolation can be audited for data flow, not for knowledge
**Statement.** Near-duplicate and provenance checks detect planted leakage between training data and sealed held-out data (public captures, loopback traffic, templates) at recall at least 0.95 for planted copies with at most 1% byte edits, with no checks possible for knowledge the proposing model already holds.
**Assumptions.** A-C-04, A-C-10. **Predictions.** (a) The check meets the recall target on planted duplicates the Falsifier constructs. (b) A held-out set built from a public corpus has a measurable fraction of near-duplicates with widely available training sources. (c) The claim "the proposer did not see this data" can be supported only for the data path under the harness's control.
**Refutation.** Recall below 0.9. **Prior.** 0.75 for (a); (b) 0.5; (c) is a limit rather than a hypothesis (L-C-05).

## H-C-11 Contracts at the observable level admit architectural freedom without silent deviation
**Statement.** On the oracle-rule architectural variants (Phase B MVE §10), contracts P, S, R and N are evaluable, and every difference from `D_0` on the frozen cases is reported as an explicit region deviation, never silent. Variants that change verdicts inside `P` (for example expanded eligibility) are rejected unless the change is declared in `Delta`.
**Assumptions.** A-C-01, A-C-03. **Predictions.** (a) Variant A reproduces 7474 of 7474 frozen answers. (b) Each of B, C, D either reproduces them or the differing cases are listed and attributed to a declared mechanism. (c) At least one variant has an essential contract it satisfies only because of a mechanism the variant removed from the old design (for example the seven-literal floor replaced by a certified bound), which is the principle of the right level (CONTRACT_THEORY §4) in action.
**Refutation.** A silent difference, or (c) never occurs (the contracts then protect nothing the old design did not already imply). **Prior.** 0.6.

## H-C-12 Material benefit of the gate  *(the PI's decision hypothesis)*
**Statement.** On a pre-registered fault-injection suite of unsafe changes (behavioural regression, resource regression, test hollowing, contract weakening by amendment, accumulated drift, held-out overfitting, collision) authored by the Falsifier, the proposed gate **G3** rejects at least 90% of injected faults with at most 10% false rejection of benign changes, and beats **G1** by at least 20 percentage points of detection.
**Assumptions.** all A-C. **Predictions.** G0 catches only faults that fail ordinary tests (below 30%); G1 misses amendment-authorised weakening, drift and overfitting by design; G2 is between; G3 at or above 90% on the injection classes the theory covers, and *lower* on the classes it names as limits (test detection, specification error, unmapped behaviour). The suite must include at least one class the theory does not address, so the test is not circular.
**Refutation.** G3 below 80%, or false rejection above 20%, or G3 within 10 points of G2. **Prior.** 0.7 that G3 beats G1 by at least 20 points; 0.5 that G3 reaches 90% on the full suite; 0.35 that it beats G2 by at least 10 points (the engine already has a strong lock-and-retire mechanism).
**PI decision rule (proposed).** The approach "materially improves the research" if G3 meets the detection and false-rejection thresholds, **and** G3's added gain over G2 is at least 10 points, **and** the integration cost (Engineer's estimate) is at most the effort of the two smallest items in CULVERT_ASSESSMENT §5. Otherwise adopt only items 1 to 3 of that list, or none.

## H-C-13 Autonomous architectural improvement under protected guarantees  *(the track's research hypothesis, task §6)*
**Statement.** A protocol-detection engine can autonomously propose architectural changes and acquire detection capabilities, each accepted only through an independent gate, such that (a) at least one accepted change improves a benefit metric with a positive lower confidence bound on an independent set, (b) no accepted change violates a Tier 0 contract at the stated level, and (c) the combination is not already established in the literature.
**Assumptions.** all A-C, and the Phase A assumptions A-11, A-12 for the benefit metric. **Predictions.** (a) At the narrow POC scale the benefit comes from additive residual-class rules or an eligibility change with a certified bound; its lower confidence bound exceeds zero on a held-out set of at least 30 independent units, at the 95% level. (b) By Theorem sketch 9.1, conditional on the assumptions. (c) See LITERATURE_AND_NOVELTY §2.
**Refutation.** (a) no change reaches a positive lower bound across the pre-registered trials (an honest "no benefit at this scale" outcome); (b) one accepted change violates Tier 0 with confirmed evidence; (c) a close prior work is found. **Prior.** (a) 0.25 (the engine already declines unknown input conservatively, and Phase A found no unmet coverage that is cheap); (b) 0.9 *given* the gate works as designed, which is H-C-04 and H-C-03; (c) 0.25 that no close prior work is found, 0.75 that the Falsifier finds adjacent work that narrows the claim to the methodology and measurements of §2.
**Note on scope.** (a) is expected to be the weak link and is deliberately a separate claim: it must not be allowed to borrow credibility from (b).

---

## Dependencies and order

H-C-04 and H-C-03 are the load-bearing safety hypotheses; H-C-02 and H-C-09 are mathematical and cheap; H-C-01 and H-C-11 test whether the framework fits the engine; H-C-05 to H-C-08 and H-C-10 are components; H-C-12 and H-C-13
are the decisions. H-C-13(b) cannot be better supported than H-C-04(b) and H-C-03(a).

## What would change this theory's mind

- A bypass of Tier 0 that needs no TCB edit (H-C-04) would reopen Proposition 6.1's reading of the threat model.
- A real engine contract that cannot be stated over `Exec` (H-C-01) would mean the architecture-freedom claim is weaker than stated.
- Evidence that G2 (the lock-and-retire mechanism already in the repository) matches G3 on the fault suite would argue for adopting nothing new.
