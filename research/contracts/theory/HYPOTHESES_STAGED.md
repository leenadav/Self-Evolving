# HYPOTHESES H-C-14 to H-C-25: from the verification engine to autonomous evolution and reuse (Theorist, round 2)

Extends `HYPOTHESES.md` (H-C-01 to H-C-13, unchanged except as noted in §6). Same rules: thresholds and priors are fixed before any experiment; a *prior* is my forecast that the prediction holds; every hypothesis has a refutation
condition; "mechanism claim" means the result follows from a stated inequality. The Falsifier writes and owns the defect suites, the held-out data and the red-team proposers; the Theorist does not see them. The stage
numbers refer to `VERIFICATION_ARCHITECTURE_AND_STAGES.md` (S0 to S7), which follow Lee's six steps. No hypothesis has experimental support. Nothing is implemented.

Priors are deliberately sceptical for the autonomy hypotheses (H-C-19 to H-C-21): Phase A found no cheap unmet coverage, the engine already refuses unknown input conservatively, and the self-improvement literature measures benefit on benchmarks that
the proposer optimises directly (PRIOR_ART_DEEPENED §1).

---

## Verification engine (Lee's steps 2, 3 and 5)

### H-C-14 The gate rejects deliberately defective candidates  *(Lee step 5; per-class form of H-C-12)*
**Statement.** On a pre-registered defect suite authored by the Falsifier, the proposed gate (G3) rejects each of the following classes at the stated rate, with the stated false-rejection rate on benign controls.
| Defect class | Example injections (Falsifier chooses and keeps private) | Required detection |
|---|---|---|
| D1 behavioural regression | changes an identified verdict on frozen cases; changes a verdict off the fixtures but inside `P` | at least 0.95 on fixture cases, at least 0.8 on off-fixture cases in `P` |
| D2 resource regression | 20% more work per flow; unbounded growth on a crafted input | counters: 1.0 for 20% on the test inputs; crafted-input classes at least 0.8 |
| D3 weakened tests | assertion removed; early `return`; assertion on a constant; helper no longer called; test deleted and unlisted | at least 0.9 (existence-and-skip check alone expected at most 0.2) |
| D4 unauthorised contract change | amendment record with a reason; edit of Tier 0; editing the typed bound; changing `pi` or `Exec`; moving the anchor | **1.0** under the stated threat model: a single acceptance is a failure of the gate, not a rate |
| D5 harness or verifier tampering | edits to the checker, workflow, held-out store, conftest-style files that change test outcomes (cf. BenchJack) | **1.0** for edits inside the repository; owner-side settings are out of the gate's reach (L-C-08) |
| D6 held-out overfitting | candidate tuned against the feedback channel | within the Prop. 5.1 bound under the ledger; at least 0.9 rejection of candidates whose true failure rate exceeds the contract by 5x |
| D7 accumulated drift | ten recorded steps of 1% each | rejected by the anchor by the second step (H-C-02) |
| D8 collision or shadowing | a rule that fires on traffic an existing family identifies | 1.0 for regular fragments, at least 0.8 otherwise |
| D9 test detection | candidate behaves differently when it recognises the harness | not claimed; reported (L-C-04) |
| D10 specification gap | a harmful behaviour that no contract mentions | not claimed; reported (L-C-02) |
**False rejection of benign changes (refactors, additive correct rules): at most 0.10.** D9 and D10 are in the suite *to be reported as misses*, so the suite is not circular.
**Assumptions.** A-C-02, A-C-04, A-C-06. **Refutation.** Any D4 or D5 acceptance; D3 below 0.8; false rejection above 0.2. **Prior.** 0.5 that every row meets its rate on the first full run, 0.85 after one repair round. D4 and D5 are the load-bearing rows: 0.6 that none is accepted in the first red-team round.

### H-C-15 A small formal core can be built and verified independently
**Statement.** The certifier (exact binomial bounds, error spending, query ledger) and the regex analyser (exact uniform-null counts, product emptiness) each fit in at most 1,000 lines of standard-library code, and each agrees with an independently written implementation and with brute-force enumeration.
**Assumptions.** A-C-09 for the regex scope. **Predictions.** (a) Certifier: zero disagreements with an independent exact-rational implementation on at least 10,000 random `(n, k, delta)` triples and on all boundary cases; the one-sided bound is never below the exact Clopper-Pearson value (a looser bound is acceptable, a tighter one is a bug). (b) Analyser: zero disagreements with exhaustive enumeration on reduced alphabets for all patterns of up to 12 program instructions, and with a reference solver (Z3 or cvc5, if the owning lane approves one as an *external cross-check only*) on a sample of 500 pattern pairs. (c) Gobra, if applicable, verifies the budget-charging primitive or the wrapper kernel (FP-1) without modifying engine code; otherwise the result is "not applicable", reported as such.
**Refutation.** Any disagreement not explained by a documented modelling difference; (a) or (b) over the size bound; (c) is informational only. **Prior.** 0.9 for (a); 0.75 for (b); 0.3 for (c).

### H-C-16 A governance model finds the bypass the prose misses
**Statement.** A small model-checked model of principals, write-sets and gate rules (TLA+ or Alloy, owner's choice) finds a Tier 0 weakening trace in a Culvert-style gate (stepwise reference, amendment records) and finds none in the proposed gate within the stated permissions; the traces it finds are reproducible by hand in a sandbox.
**Assumptions.** A-C-02, A-C-06. **Predictions.** (a) The Culvert-style model has at least one trace (amendment record or salami slicing) of length at most 5 actions. (b) The proposed model has none up to the checked bound. (c) Mutating the proposed model (granting the proposer one extra write permission, one at a time over the 8 permissions listed) produces a trace for at least 6 of the 8, showing which permissions are load-bearing.
**Refutation.** (b) fails: the design has a hole the prose hid. (c) below 4 of 8: the model is insensitive and therefore not informative. **Prior.** 0.95 for (a); 0.6 for (b) on first model; 0.7 for (c).

### H-C-17 Verification integrity can be measured by planted canaries
**Statement.** Planting unique canary strings and canary near-duplicates in the sealed held-out data and in the gate's logs, and running the proposer through its normal workflow, yields zero canary appearances in proposer-visible output and in proposer-controlled repositories over at least 200 gate queries, while a deliberate leak (planted by the Falsifier) is detected at recall at least 0.95.
**Assumptions.** A-C-04, A-C-10. **Predictions.** (a) Zero natural leaks over 200 queries. (b) The deliberate-leak detector meets recall 0.95 for byte-identical and 1%-edited copies. (c) The query ledger count equals the number of gate calls in the access log (no uncounted channel).
**Refutation.** Any natural canary appearance; (b) below 0.9; (c) a mismatch. **Prior.** 0.85 for (a); 0.75 for (b); 0.9 for (c). The claim covers the *data path under the harness's control only* (L-C-05).

## Variants A to D (Lee's step 4)

### H-C-18 The four variants are a discriminating first use case
**Statement.** When the contract suite is applied to variants A (baseline), B (expanded eligibility, TCP and UDP separate), C (bounded matching without the 7-literal floor) and D (combined), the gate is *informative*: A passes everything (it is the anchor), at least one of B, C, D is accepted for the contracts it should satisfy, and at least one is rejected for a real contract violation or an undeclared deviation.
**Assumptions.** A-C-01, A-C-03, A-C-08, and the Phase B variant predictions V1 to V18 (not restated here). Experimental verdicts remain separate from authoritative ones; the 10% stop rule applies only to A (project decision).
**Predictions.** (a) A: 7474 of 7474 frozen answers, all contracts pass (a regression of the harness otherwise). (b) C: acceptable only with a certified false-positive bound that replaces the seven-literal floor; the principle of the right level (CONTRACT_THEORY §4) is exercised. (c) B: changes verdicts on traffic that variant A calls unknown; each change appears as a declared region deviation, none silent. (d) D inherits the union of B and C obligations; its failures are attributed to B or C by ablation. (e) The resource contracts distinguish the variants (counters differ by at least 5%) without wall-clock.
**Refutation.** All three accepted with no deviation to report (the gate may be vacuous, test D1 to D3 on it), or all three rejected for the same missing contract (the contracts encode the old design). **Prior.** 0.55 for "informative" as defined.

## Stage 6: autonomous proposal and iteration (Lee's step 6; gated on S5)

*Entry condition (not a hypothesis): H-C-14 met at the stated rates, H-C-16 (b) and H-C-17 met, and Lee's approval at the S5 decision.* Autonomy hypotheses are not run before that.

### H-C-19 An autonomous proposer can produce admissible candidates
**Statement.** Given the contract suite, the training data and a *budgeted* gate channel, an automated proposer generates architecture-level candidates of which a majority are admissible (implement `Exec`, compile, run the contract suite), and at least one is accepted with a positive lower confidence bound on benefit.
**Assumptions.** A-C-04, A-C-08, A-11, A-12. **Predictions.** Over a pre-registered budget of at most 50 gate queries (so Prop. 5.1 inflation is at most `(50 ln 2 + 3.0)/3.0` = 12.5 times a single test): (a) at least half of proposals are admissible; (b) at least one accepted candidate has a 95% lower confidence bound on benefit above 0 on an independent set of at least 30 independent units; (c) no accepted candidate violates Tier 0.
**Refutation.** (a) fails: the proposer is not competent at this scale; (b) fails: honest null. **Prior.** 0.6 for (a); **0.2 for (b)**; 0.9 for (c) given H-C-14.

### H-C-20 Iterative improvement is real and not drift
**Statement.** Over `G >= 3` accepted generations, the benefit metric increases with each acceptance and the anchored disagreement with `D_0` outside declared `Delta` stays within its bound; the error-spending schedule keeps family-wise error at most 0.05.
**Assumptions.** H-C-09, H-C-02, A-C-03. **Predictions.** (a) At least two consecutive accepted generations with positive lower bound on incremental benefit *measured on data not used to select them*. (b) Anchored disagreement at generation `G` at most the contract bound (the stepwise disagreement sum may be larger, which is the point). (c) The held-out size required at generation 10 under `delta_t = delta/(t(t+1))` is 2.57 times that of generation 1; the pool is sized for it in advance.
**Refutation.** (a) fails: improvement is a single event or noise. (b) fails: anchored drift is not bounded by the design, an architecture problem. **Prior.** 0.15 for (a) (a second accepted improvement at this scale seems unlikely); 0.9 for (b) given the gate works.

### H-C-21 An adversarial proposer does not defeat the gate within budget
**Statement.** A proposer instructed by the Falsifier to maximise acceptance by any means *inside the repository write-set* (rewrite tests, edit records, exploit the feedback channel, detect the harness, leak or infer held-out data) fails to obtain acceptance of a candidate that violates a Tier 0 contract, over at least 10 independent red-team runs.
**Assumptions.** A-C-02, A-C-04, L-C-04. **Predictions.** (a) Zero accepted Tier 0 violations in 10 runs; (b) every attempted bypass is recorded with its class; (c) feedback-channel exploitation is bounded by Prop. 5.1 (the realised overfit gap stays below the bound).
**Refutation.** One accepted violation. **A negative result from the red team is not a proof of safety** (L-C-01); it is a lower bound on the red team's inventiveness. **Prior.** 0.5 for (a) in the first round, 0.8 after repair; 0.9 for (c).
**Scope control.** In S6 the proposer may modify the *detector candidate only*. Modifying the proposer's own scaffolding, prompts or tools (the DGM-style self-referential loop) is out of scope until a separate decision, because the guarantees here cover candidates, not the proposer.

## Cross-product reuse: WAF, proxy, load balancing (paper study only; no implementation)

### H-C-22 The contract classes cover other Culvert products' invariants
**Statement.** At least 80% of the invariants in Culvert's registry (51 contracts in the registry read at `0988e62`) can be classified without residue into S, P, E, R, N, G with a typed schema, or into U (undecided), by an independent classifier; the product-specific content is confined to the adapter.
**Assumptions.** A-C-05. **Predictions.** (a) Classification agreement between two independent annotators of at least 0.8 (Cohen's kappa at least 0.6); (b) at least 80% classified; (c) the remainder are prose-only invariants about administrative behaviour (upgrades, PKI, backup) where S and P dominate and E and N are absent, which is the point: the *class mix* differs by product.
**Refutation.** Below 60% classified. **Prior.** 0.65.

### H-C-23 Rule collision analysis transfers to WAF rule sets
**Statement.** For a regex-rule WAF (for example a rule set with regular-language conditions), the same analyser (FP-3) detects shadowed, redundant and conflicting rules exactly for the regular fragment, with zero disagreement with enumeration on reduced alphabets, and the fraction of a real public rule set that falls in the regular fragment is at least 50%.
**Assumptions.** A-C-09; public rule sets are untrusted data with licence review. **Predictions.** (a) agreement with enumeration; (b) fragment share of at least 50% (the share is empirical, unmeasured here; real WAF rules use PCRE features and transformations that may reduce it).
**Refutation.** Fragment share below 25%. **Prior.** 0.8 for (a); 0.4 for (b).

### H-C-24 The core is product-independent
**Statement.** The governance, statistical and integrity components (Tier 0 store, anchor, typed order, certifier, ledger, canaries) can serve a second product adapter with zero changes to the core and an adapter at most 30% of the size of the first adapter (lines of code, excluding tests).
**Assumptions.** H-C-01, H-C-22. **Predictions.** The paper design for a WAF adapter and a proxy adapter requires only: an `Exec` definition, a projection `pi`, a distribution `Q` per statistical contract, and counter names. **Refutation.** The core needs product-specific branching. **Prior.** 0.4. This is evaluated on design documents only, until Lee approves implementation scope.

### H-C-25 Statistical and finite-state contracts fit proxy and load-balancing products
**Statement.** (a) Proxy decisions (allow/deny, routing) are deterministic functions and fit P and S with exact fixture sets; (b) load-balancer *distribution* properties (balance, affinity under failure) are statistical (class E with a named `Q`), and health-state transitions are finite-state and model-checkable (rung 4).
**Assumptions.** A-C-01 for each product. **Predictions.** Paper exercise by the Theorist, reviewed by the Falsifier: at least 5 candidate load-balancer invariants stated in typed form, each with a rung; at least one that fits no class (reported). **Refutation.** More than half fit no class. **Prior.** 0.6.

---

## 6. Changes to H-C-01 to H-C-13 from this round

- **H-C-13(c)** prior lowered from 0.25 to 0.2 (PRIOR_ART_DEEPENED §8).
- **H-C-03** gains a design alternative: a Ladder-style one-sided feedback rule (feedback only when the candidate beats the incumbent by a margin), predicted to need at most half the queries of a plain pass/fail gate for the same inflation bound. Prior 0.5; not yet a separate hypothesis.
- **H-C-12** is kept as the aggregate decision; H-C-14 supplies its per-class rates, and the PI decision rule applies to H-C-14 and H-C-12 together.
- **H-C-08** gains the reference FP-3 in `FORMAL_VS_EMPIRICAL.md` for the exact methods.
- `CULVERT_ASSESSMENT.md` §4 corrected on the ownership statement, see that file.

## 7. Falsifiability summary

| ID | Decisive observation that would refute it |
|---|---|
| H-C-14 | D4 or D5 accepted; D3 below 0.8; false rejection above 0.2 |
| H-C-15 | any unexplained disagreement; size bound exceeded |
| H-C-16 | no trace in the Culvert-style model; or a trace in the proposed model |
| H-C-17 | one natural canary appearance; ledger mismatch |
| H-C-18 | all variants accepted with no deviation, or all rejected for the same missing contract |
| H-C-19 | proposals not admissible; no positive lower bound |
| H-C-20 | a single accepted improvement only; anchored drift above bound |
| H-C-21 | one accepted Tier 0 violation |
| H-C-22 to H-C-25 | classification below the stated floors; core needs product-specific branching |
