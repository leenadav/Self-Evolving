# Mathematical research record (persistent)

Mathematical research lane (Opus). Started 2026-11-29, following Lee's strategic directive, section 3. This lane is a continuous, independent research lane: it sets its own questions, may challenge the M1/M2 architecture, and states prior art before any claim. Zero spend; literature is only what is freely reachable.

**How this file is kept.**
- Every round appends to the log (section 9) and updates the tables in place. Nothing is deleted: a rejected idea moves to section 6 with its reason.
- Labels are those of `README.md`: [T] theorem or derivation, [N] numerical, [G] judgement, [C] conjecture, [P] prediction.
- **Literature status.** "mem" means cited from memory and not yet re-checked against a freely available copy. "chk" means checked, with the date. A "mem" item is never the basis of a novelty claim.
- **Novelty.** Unless a row says otherwise, novelty is **not claimed**. The contribution is the application to this engine and the falsifiable prediction.

## 1. The agenda: ten directions, ranked by expected impact on the actual engine

Each entry gives:
- **P**, the precise problem;
- **Prior**, the closest prior art;
- **A**, the assumptions;
- **Pred**, a falsifiable prediction;
- **Exp**, the cheapest experiment;
- **Eng**, what it would change in the engine.

### R1. Active acquisition: query design instead of passive labels

- **P.** The gap G is one of M site hypotheses. A passive reference (labels sampled from traffic) is compared with an active one (the engine crafts an input and asks the oracle or a reference implementation). How do the expected numbers of reference calls needed for recall ½ compare?
- **Prior.**
  - Generalized binary search (Dasgupta 2005; Nowak 2011, mem).
  - Adaptive submodularity and EC² (Golovin and Krause 2010/11, mem).
  - Angluin's query learning, L\* (1987/88, mem).
  - Optimal experimental design and expected information gain (Lindley 1956, mem).
  - Novelty not claimed.
- **A.**
  - The engine can construct an input that exercises a chosen set of candidate sites; M1's localiser already builds such inputs by delta debugging.
  - The oracle answers one input per call.
  - Under P2′ of S_TH_THM2_FLOOR, a passive draw carries at most β·log₂M bits about G.
- **Pred [T, then P].**
  - Passive acquisition needs about ln 2/β calls: 35 at β = 0.02, 693 at β = 10⁻³.
  - Active acquisition needs at most ⌈log₂M⌉ calls if a query can split the hypothesis set, and about M/2 if it tests one site at a time.
  - At this generator's median M = 50, that is 6 and 25 calls. Active wins whenever β < about 1.4/M even with single-site queries.
  - Prediction: on D families, an active M1 reaches recall ½ with at most 10 oracle calls at every β in [10⁻³, 5·10⁻²]; the passive arm needs about 1/β.
- **Exp.**
  - On the public D families with `discover.py`, a development-only oracle gets a query budget k.
  - Compare recall at k ∈ {4, 8, 16, 32} against R-label at n_L = k.
  - No sealed data. About one day of engineering.
- **Eng.**
  - M1 gets a query planner: choose the input that maximises expected information gain over the current site posterior.
  - The interface's `active_query` field, present but unused, becomes the main reference channel.
  - This is a separate, non-decisive study; #206 explicitly has no query interface and should stay so.
  - Expected impact: the largest of any direction here, because it changes the scaling from 1/β to log M.

### R2. Levels of learning as layers of a two-part code (the evaluation backbone for directive section 5)

- **P.** Give an operational definition of Lee's five levels:
  - L0 new values;
  - L1 new instances of known relations;
  - L2 new compositions of known primitives;
  - L3 new relation types or representations;
  - L4 new methods of acquiring knowledge.
  The definition must let each level be measured separately and must not let a lower level masquerade as a higher one.
- **Prior.**
  - Two-part and hierarchical MDL (Rissanen 1978; Grünwald 2007, mem).
  - Library learning: DreamCoder (Ellis et al. 2021, mem); Stitch (Bowers et al. 2023, mem).
  - Adaptor grammars (Johnson, Griffiths and Goldwater 2007, mem).
  - Novelty not claimed for the codes. The level-by-layer accounting as an evaluation protocol for this project is our proposal.
- **A.** The knowledge state is a stack of codes:
  - a typed grammar 𝒢 (types and productions);
  - a library ℒ of named compositions in 𝒢;
  - relation instances ℐ (ℒ-terms with free constants);
  - constants 𝒱;
  - an acquisition policy π.
  The description length of a task's solution is L(𝒱 | ℐ) + L(ℐ | ℒ) + L(ℒ | 𝒢) + L(𝒢) + L(π).
- **Definition [T].**
  - An improvement is at level k when it lowers the total code on **held-out** tasks and its change is confined to layer k.
  - L0 changes only 𝒱; L1 adds to ℐ; L2 adds to ℒ; L3 adds a type or production to 𝒢; L4 changes π.
  - A lower layer cannot show a gain at a higher one, because the higher layers' code is unchanged by construction.
- **Pred [P].**
  - Today's template M2 shows gains at L0 and L1 only: its ℒ and 𝒢 are fixed by the templates.
  - The relation learner (`relation_learner`) shows L1 within a fixed 9-family 𝒢, with no L3.
  - Any claim of L2 or higher by the current system would be a measurement error.
- **Exp.** Re-score existing M2 and relation-learner outputs with the layered code. This is paper and pencil plus a script, with no new runs.
- **Eng.**
  - Every result reports its gain per layer.
  - Acceptance of an L2 or L3 change needs a held-out code gain beyond the cost of the new entry. That is MDL's built-in Occam penalty, so a library entry that does not pay for itself is rejected.

### R3. The formal foundation of a persistent knowledge store (directive section 4)

- **P.** What must a store hold, and how is it used, so that knowledge transfers to unseen tasks? It must not be a patch log, and it must bound harm.
- **Prior.**
  - Learning a prior across tasks (Baxter 2000 "A model of inductive bias learning", mem).
  - PAC-Bayes lifelong learning (Pentina and Lampert 2014, mem).
  - Hierarchical Bayes.
  - Rehearsal and EWC in continual learning (Kirkpatrick et al. 2017, mem).
  - The mixture cap on negative transfer: this lane's M07 Prop 4.
- **A.**
  - The store is the stack of R2 plus, for each entry e:
    - an applicability posterior P(e applies | task features φ);
    - evidence counts, provenance, and the verification record;
    - a list of failed uses (counterexamples).
  - Retrieval is the posterior predictive over entries given φ.
  - Use is always a **mixture** with the base prior: q_K = (1 − w)·q_store + w·q₀.
- **Results [T, from M05/M07 plus the standard bounds].**
  - (a) Per-task harm is at most log₂(1/w) bits of code (rank) whatever the store holds (M07).
  - (b) [C: the form of the Baxter/PAC-Bayes bounds; the exact statement is to be derived in M09] The expected held-out code gain is at least the average task's mutual information with the shared structure, minus a complexity term of about √(KL(store ‖ base) / number of tasks) (Baxter/PAC-Bayes form).
  - (c) Forgetting is safe only through a held-out replay set: delete an entry iff the total code on the replay set does not rise.
- **Pred [P].**
  - With a store carried across D families, held-out search cost falls with the number of prior families n roughly as c₀ − I·(1 − e^{−n/n₀}).
  - A placebo store (entries shuffled across features) gives no gain.
  - The worst per-task loss stays below log₂(1/w).
- **Exp.**
  - Run the existing M1/M2 on a sequence of D families with the store on, off, and as a placebo.
  - Measure E log₂(rank of the first accepted candidate) on held-out families.
  - No sealed data.
- **Eng.** This is a design for the store, with one representation committed only after the comparison of R2's layers against two alternatives (section 3).

### R4. Detecting that the hypothesis space is wrong, and expanding it

- **P.** The current M2 space can miss the identifiable correct region c_\* entirely. The task is to detect that and grow the space at a controlled cost.
- **Prior.**
  - Bayesian model criticism and posterior predictive checks (Gelman, Meng and Stern 1996, mem).
  - Open-world or "none of the above" priors with a universal fallback.
  - Bayesian nonparametrics: Dirichlet and Pitman–Yor processes, adaptor grammars (mem).
  - Levin search and OOPS (Levin 1973; Schmidhuber 2004, mem).
- **A.** Add one hypothesis, "outside", with prior ε and a universal-code likelihood. Expand the grammar by one production when P(outside | evidence) > τ.
- **Pred [T, sketch].**
  - With a fixed space, recall is capped at P(c_\* ∩ space ≠ ∅), whatever the search does.
  - With the fallback, the rate of false "solved" verdicts is at most ε·(1 − coverage) + the test error.
  - Expansion by Levin search costs about 2^{L(new production)} candidate evaluations.
- **Exp.** On a concealed gap built deliberately outside the templates (the decisive experiment Lee asked for), measure detection of "outside" and the cost of expansion.
- **Eng.** M2 stage 5 gets a misspecification test and an expansion loop. "No space" becomes a typed outcome rather than silence.

### R5. Synthesis beyond templates: abstraction from accepted fixes

- **P.** Learn new candidate forms (L2) from accepted fixes on development tasks, then use them on new engines.
- **Prior.**
  - Anti-unification and least general generalisation (Plotkin 1970, mem).
  - E-graphs and equality saturation (Willsey et al. 2021, egg, mem).
  - Library learning: DreamCoder and Stitch (mem).
  - Program repair by learned templates (Long and Rinard 2016, Prophet, mem).
- **A.** Accepted fixes are typed edit trees. An abstraction is the least general generalisation of k fixes with holes.
- **Pred [P].** An abstraction learned from k ≥ 3 families cuts the search on a fourth family by a factor of about |template space| / |abstraction instances|, and gives no gain on placebo-shuffled fixes.
- **Exp.** Collect accepted fixes from D-family runs, anti-unify them, and re-run search with the abstraction as a new template. This measures L2.
- **Eng.** This replaces researcher-written templates with templates learned under R2's MDL acceptance. The written templates remain the baseline arm.

### R6. Information limits and the minimum external information (consolidation)

- **P.** For each level of R2, what is the least external information a system needs to make a verified improvement?
- **Prior.**
  - Fano and Le Cam (standard).
  - Gold 1967: no identification in the limit from positive data only (mem).
  - Rice's theorem.
  - The self-trust obstacles of tiling agents (Yudkowsky and Herreshoff 2013, mem).
  - This lane's M02, M05 and M08, the theorist's Thm 1–3, and S_TH_THM2_FLOOR.
- **Results already established.**
  - With no reference, the gap error is at least β/2.
  - A label budget is required (S_TH_THM2_FLOOR).
  - Typed refusals carry no information beyond T (M08).
  - About 30 tasks are needed to detect a 0.36σ self-improvement (M05).
- **To add [C].**
  - Traffic-only relation learning is Gold-limited: it can rank but never certify a grammar. That is a formal reason why references are not optional.
  - A system cannot certify an improvement of its own acceptance criterion from within (a Löb- or Rice-type obstruction). This is a mathematical reason for Lee's "no self-modification of acceptance".
- **Exp.** None new. A counterexample search on the conjectures comes first.
- **Eng.** Each acquisition source in directive section 6 gets a stated information value per call. The planner of R1 spends calls where that value is highest.

### R7. Interventional (causal) localisation of gaps

- **P.** Running the engine on crafted inputs is an intervention. Can it localise the gap site with fewer inputs than observational traffic?
- **Prior.**
  - Pearl's do-calculus; the PC algorithm (Spirtes et al., mem).
  - Spectrum-based fault localisation, e.g. Ochiai (mem).
  - "Causal testing" (Johnson, Brun and Meliou 2020, mem).
  - Delta debugging (Zeller 2002, mem).
- **A.** Each site is a node; an input's execution path is observable by instrumentation, or by differential projection where there is none.
- **Pred [P].** Interventional localisation reaches site accuracy ≥ 0.5 with about log₂(number of sites) crafted inputs, where spectrum-based observation needs about 1/β.
- **Exp.** D families with and without instrumentation, comparing M1's localiser against an interventional planner.
- **Eng.** M1 stage 3 becomes an experiment planner, which shares machinery with R1.

### R8. When can the engine improve its own learning strategy (L4)?

- **P.** Under what conditions does a change to π (search order, acquisition policy) give a held-out improvement that can be detected and that does not touch acceptance?
- **Prior.**
  - The Gödel machine (Schmidhuber 2003/2009, mem).
  - Meta-learning bounds (Baxter 2000; Amit and Meir 2018, mem).
  - No free lunch (Wolpert and Macready 1997, mem).
  - This lane's M05.
- **A.** The task stream is i.i.d. from a family distribution. π is evaluated only on held-out tasks under frozen acceptance.
- **Result [T, sketch].**
  - A change to π can be detected only after n ≳ 2σ²·d(β ‖ 1 − α)/μ² tasks, about 30 at μ/σ = 0.36 (M05).
  - Any gain is bounded by I(π-relevant features; task).
  - Without shared structure across tasks, the expected gain is zero (no free lunch).
- **Pred [P].** A meta-learned search order trained on 30 development families lowers held-out E log₂ rank by ≥ 0.5 bits, and by 0 under a placebo order.
- **Exp.** Sequential D families, with the search order learned from earlier families.
- **Eng.** π becomes a stored, versioned object (R3) with its own held-out ledger. Acceptance stays frozen.

### R9. Transfer between structurally different engines, with a negative-transfer gate

- **P.** Predict when knowledge from engine A helps engine B, from structure alone and before use.
- **Prior.**
  - Negative transfer (Rosenstein et al. 2005; Wang et al. 2019, mem).
  - Graph kernels and structural similarity (mem).
  - This lane's M07: harm lives on the key overlap, plus the T-NT test.
- **A.** Each engine has a typed signature (message kinds, field types, dispatch shape). Transfer acts through R3's store with the mixture weight.
- **Pred [P].** Held-out gain correlates with the overlap of typed signatures (Spearman ≥ 0.5 over pairs of D families). Below a threshold of overlap, the gate (w → 1) avoids all measurable harm.
- **Exp.** Pairs of D families with different signatures, using M07's T-NT table.
- **Eng.** The store's applicability posterior uses the signature overlap as its first feature.

### R10. Grammar induction and symbolic regression for relations (L1 to L3)

- **P.** Can field relations (length, checksum, counters) and message grammars be induced from traffic plus a few queries, beyond the 9 fixed families of the relation learner?
- **Prior.**
  - Angluin's L\* (mem); Gold 1967 (mem).
  - Symbolic regression: Schmidt and Lipson 2009; AI Feynman (Udrescu and Tegmark 2020); PySR (mem).
  - Protocol reverse engineering: Discoverer (Cui et al. 2007); Netzob (mem).
- **A.** Relations are short programs in a typed DSL. Selection is by R2's MDL with a held-out split.
- **Pred [P].** With ≤ 20 membership queries per field, a DSL search recovers relation types outside the 9 families (for example an affine-mod-n or a nested length) at precision ≥ 0.9. From traffic alone it cannot, by Gold.
- **Exp.** Plant three relation types outside the current families on D traffic, and run the relation learner with an extended DSL, with and without queries.
- **Eng.** The relation learner becomes the L3 testbed: new types enter 𝒢 only by R2's held-out acceptance.

## 2. Where the current M1/M2 design is mathematically wrong or limited [T/G]

1. **A closed hypothesis space with no misspecification test** (R4).
   - Recall at 10 cannot tell "found the gap" from "best of a wrong space".
   - With templates, recall is capped by template coverage, and the cap is invisible in the outputs.
2. **Passive acquisition only** (R1, R6).
   - The reference budget scales as 1/β, where an active design scales as log M.
   - The interface already reserves `active_query`, unused. This is the largest avoidable loss in the design.
3. **No persistent prior** (R3).
   - Every run starts from the same prior, so cumulative learning is zero by construction.
   - A2's typed host knowledge is re-extracted on each run and never compounded.
4. **Levels are not separated** (R2).
   - Current results mix L0 and L1 gains. Nothing in the design can produce L2 or higher, so claims about "new capabilities" have no measurement.
5. **Positive-data-only relation learning** (R10, R6).
   - Learning from traffic alone hits Gold's limit: it can rank relation hypotheses but cannot certify them.
6. **The template author's knowledge enters as a prior that is not costed.**
   - The templates encode what kinds of fix exist. Under R2 they are a fixed 𝒢 and ℒ whose description length is charged to nobody.
   - So the template arm's gains overstate the engine's own knowledge.
   - R5 makes that prior learnable and charges for it.

None of this argues against keeping the frozen arms: they are the baselines that R1 to R5 must beat.

## 3. Representations to compare before committing a store (directive section 4)

| Representation | Composes? | Transfer mechanism | Known weakness |
|---|---|---|---|
| (a) Layered code (R2): typed grammar + library + instances | yes, by construction | shared prior over programs | the search over libraries is expensive (DreamCoder-scale compute) |
| (b) Probabilistic relational model (typed facts with weights) | partly (rules) | parameter sharing over types | weak at new program forms (L2 and L3) |
| (c) Case base of accepted fixes with applicability classifiers | no | nearest case | this is the "database of patches" that the directive warns against; it serves as the baseline |

The proposal is to build (a) and (c) on the same D-family sequence and compare held-out code gain and harm (R3's experiment).

## 4. Hypothesis register (this lane)

| Id | Statement | Status | Source |
|---|---|---|---|
| H-M-01 | ~~Active acquisition needs ≤ 10 oracle calls for recall ½ on D families at every β in [10⁻³, 5·10⁻²]~~ **Revised (M09):** with single-candidate queries, P_active(k) = min(1, k/H_eff); active beats passive iff H_eff < 1/β | revised; surface-feature pool selection measured as no better than passive | R1, M09 |
| H-M-02 | Template M2 gains are confined to layers L0 and L1 | open [P] | R2 |
| H-M-03 | A carried store lowers held-out search cost; a placebo store does not; the worst loss is < log₂(1/w) | open [P] | R3, M07 |
| H-M-04 | A fallback hypothesis detects out-of-space gaps at false-"solved" rate ≤ ε(1 − coverage) + test error | open [T sketch] | R4 |
| H-M-05 | An abstraction from ≥ 3 families cuts search on a 4th; no gain on a placebo | open [P] | R5 |
| H-M-06 | A meta-learned search order gains ≥ 0.5 bits after 30 families; 0 under a placebo | open [P] | R8 |
| H-M-07 | Gain correlates with typed-signature overlap (Spearman ≥ 0.5) | open [P] | R9 |
| H-M-08 | ≤ 20 queries per field recover out-of-family relations at precision ≥ 0.9; traffic alone does not | open [P] | R10 |
| H-M-09 | On M3, a K-prior store clears "0.7 of fresh" on the recipe layer after about 10 accepted fixes (table learning); ~~an E1-learned store loses 1.76 bits on E3 (pure) and 0.32 bits (w = ½)~~ | first half supported (#229, +2.1 bits at 200 fixes); the shift half **falsified** (#229: +0.58 on E3), explained in M11 | M10, M11 |
| H-M-10 | A store's shift robustness is set by its factorisation: on M3, the factorised K-prior keeps +0.41 bits on E3 at infinite data, while a joint-table store loses 0.59; a K-typed store without applicability will be net harmful on E3 at ≥ 800 fixes | **supported** (prereg `research/rnd/knowledge_store/joint_vs_factorised`, 800 fixes: JOINT −0.45 on E3 against FACT +0.43, Δ UB −0.61; on E1 JOINT +0.45 better) | M11 |
| H-M-11 | ~~The Q-M-27 learned site prior gains mostly through the traffic-minus-ordinary difference; without mass, ord and ord0 its ratio is 0.71 to 0.79~~ | **missed** (refits at 0ccf76a: 0.682 without them; code-only 0.738 against predicted 0.85 to 0.9; near + depth 0.870 against predicted 0.7). Revised: the site rank is mostly a plant prior read through code shape; the traffic route acts on π (value choice, mass-first π̂ 0.87 against 0.58) | M11 |
| H-M-12 | Greedy composition guided by clean partials extends single-edit coverage at additive cost without holdout loss | **supported** on the T demo pool (61 → 92 of 160; 31/31 holdout) | M12 |
| H-M-13 | A lifted edit (one edit on every site of a form) recovers the two-edit fixes at single-edit cost and reaches some tasks with no clean partial | **falsified** on the demo pool (0 of 68 open; `rnd/two_edit/RESULTS_LIFTED.md`). Net-greedy also covers 1 of 68, so the open gaps lie outside grammar rev 1 | M12 |
| H-M-15 | Code harvested from other engines closes gaps outside rev 1 (new helpers, new rules) | demo: 24 of 68 with chain-mates of any stage, but **all chain covers came from later stages** (a leak from the future); own repaired past engines give 0 of 68; the surviving covers come from other chains. Revised to cross-chain primitive transfer (`PREREG_LIBRARY.md`) | M12 |
| H-M-16 | A frequency prior over cross-chain primitives (number of other chains holding it) orders library fixes better than chance | **supported** on demo: unique fix per task; beats the exact uniform expectation on 14 of 14, median 5.0 bits, AUC 0.985 (`rnd/two_edit/RESULTS_LIB_NULL.md`); the one single-chain primitive is the one holdout failure. Out of sample: sealed rev 2.1 | M12 §4b |
| H-M-17 | A borrowed atom lifted onto a set of rules (pairs, triples) closes tasks the partial-guided search missed | **not supported** on demo: 0 of 33 (21 exhaustive; `RESULTS_LIB_LIFT.md`). The sibling lift is real (all 18 lib_lib fixes), but partial-guided search already finds it | M12 §4b |
| H-M-18 | A rule that a stage made too strict is repaired by replacing one atom with a borrowed atom, not by adding atoms or inducing a rule from probes | **supported out of sample** (Amendment A3, pools 7/8: 21 of 75 = 0.28, holdout 0.72, top family 0.333; `rnd/two_edit/RESULTS_LIBRARY_SEALED_AMEND_A.md`); templated replacement 7 of 54 is a single-primitive effect. Demo: rule induction from probes 0 of 33 in 4 steps (identifiability, M12 §4c); one-atom replacement 8 of 33, holdout 0.80; also run on pools 11/12 (not preregistered for A; informational): 27 covered of 75, 6 families, top share 0.333 (`rnd/two_edit/RESULTS_LIB_REPLACE.md`); design informed by the leaked rules, so it needs a fresh pool | M12 §4c-4d |
| H-M-19 | When a stage's training errors factor by label, the repair search factors too: a clean complete fix per label composes, at the sum of the per-label costs instead of their product | **inconclusive out of sample** (Amendment C1 step 9, pools 9/10: 8 of 56 covered, all 8 multi-label, holdout 8/12 = 0.67 < 0.7; `keyholder_records/RELEASE_pools910_BC.txt`). Demo, exploratory: label-decomposed replacement covers all 5 tasks whose two labels share one blocking length atom, 75 to 13,712 checks each, holdout 5/7 overall (`rnd/two_edit/RESULTS_LIB_REPLACE_D.md`); factorised search is classical, the claim here is only that the demo gaps have this shape | M12 §4f |
| H-M-20 | Identifiability by count (exactly one consistent atom) is necessary but not sufficient: a tightest range read off n probes is biased inward (support estimation), an equality atom is not; widening ranges by the unbiased support estimate, or dropping them, keeps the equality covers and avoids the range failures | **inconclusive out of sample** (C1 step 10b, pools 9/10: 1 range-atom fix, 0 pass holdout; needs ≥ 3; step 10 contrastive tightening does not replicate, 2 of 5 pass). Motivated on demo: contrastive tightening 2 of 4, both equality atoms pass, both ranges 0..4 fail (`RESULTS_CONTRASTIVE_APPEND.md`); this holdout is seen, so it needs a fresh pool | M12 §4f |
| H-M-21 | Host knowledge alone repairs a stage that changes a field's width or a length constant: the host's blocking atom is the form, the labelled training probes give the constant and a low-bit mask | **replicates by the D.6 thresholds out of sample; control uninformative (placebo attempted 0)** (Amendment D1, pools 11/12: host mask 9 of |F| = 26, holdout 0.90, no library; borrowed 10 at 1.0; placebo attempted 0, so a weak control; 'host ≥ borrowed' failed 9 vs 10; `rnd/two_edit/RESULTS_LIBRARY_SEALED_AMEND_D.md`). Demo: 6 of 9, holdout 6/6 (`rnd/two_edit/RESULTS_HOST_REFIT_MASK.md`) | M12 §4f |
| H-M-14 | Within a task, the first accepted partial edit predicts the second (same template first): median step-2 rank falls from 282 to 5 on the demo pool | post hoc [N]; needs fresh pools (sealed 5/6) | M12 §2b |
| C-M-01 | No traffic-only learner certifies a relation grammar (Gold-type) | conjecture | R6 |
| C-M-02 | A system cannot certify an improvement of its own acceptance criterion from within | conjecture | R6 |

## 5. Proofs and derivations (index)

- M01 to M08 and S_TH_THM2_FLOOR, listed in `README.md`.
- From this round:
  - the passive versus active call counts (R1);
  - the layer-confinement argument (R2);
  - the mixture harm cap applied to a store (R3, from M07 Prop 4).
  - The full proofs go into notes M09 onwards.

## 6. Counterexamples and rejected approaches

- **Rejected: a store as a vector index of notes or patches** (directive section 4). It has no composition and no harm bound, so it is kept only as baseline (c).
- **Rejected: a completely unrestricted hypothesis space.** Levin's bound makes its cost 2^{L} per description length L. Expansion must be by MDL-paid steps (R4).
- **Rejected for #206: enriching labels to a fixed number of gap inputs.** It breaks i.i.d. sampling and creates a channel controlled by the harness author (S_TH_THM2_FLOOR, section 4).
- **Counterexample to "β′ ≥ β gives an upper bound on n\*":** in the discovery mixture β′ = β exactly, so it is not merely a bound (S_TH_THM2_FLOOR).
- **Counterexample to "each labelled draw carries at most h(β′) bits":** under the mixture, a gap input can carry log₂M bits (S_TH_THM2_FLOOR, section 2).

- **Counterexample to H-M-01 as first stated (M09, section 3).** log₂M needs group tests. This generator has one value per input, so the cost is (H_eff + 1)/2. Pool selection by surface features gave a median of 46 calls against passive 44 (12 D tasks), and rarest-first was much worse (260).
- **Plan v2's H-CUM bars (measured against power, 29 Nov).** Read as one-sided bounds at 64 paired late tasks with σ = 1 to 3 bits of log-cost:
  - "Cost at most 0.7 of fresh" needs a true ratio of 0.37 to 0.56 for 80 % power.
  - "Negative transfer at most 1.1" has power only 0.10 to 0.29 even when the true transfer is zero, and needs 327 to 2,900 tasks.

- **Naive no-label planner (29 Nov, 30 D tasks).** Candidates are (offset, value) pairs that are frequent in traffic and absent from T's source literals. A ≥ 50 %-pure candidate is ranked first on 1/30 tasks and within the top 10 on 10/30. This confirms M09: without features aligned with the gap, active gain is small (P(10) about 0.33 against passive 0.20).

- **Self-correction (M10, section 0b).** The E1 → E3 harm of −1.76 bits is code length. In rank cost it is only +0.1 to +0.3 bits, so it is not a usable selection test at pilot size.
- **First empirical check of M09 Prop 2 (integration engineer, 29 Nov; M3 part D, seed 5, 30 tasks per build).**
  - H_eff ≈ 37 against 1/β ≈ 42.
  - Relabel build, median calls to the first disagreement: A-pool 37, passive 32, A-rand 47.
  - Paired A-pool against passive: 10 wins, 16 losses.
  - **Prediction confirmed: with H_eff ≈ 1/β, active acquisition gives no gain.**
- **Guessing bound for Q-M-27.** E[log₂ rank_q] ≤ H(p) + D(p ‖ q), because rank_q(x) ≤ 1/q(x). A learned prior beats the uniform order only if its held-out cross-entropy is below log₂H_eff − 1.44 bits.

- **Counterexample to M10's shift prediction (#229, M11).** The E1 store gained +0.58 bits on E3, where M10 predicted a loss. M10 modelled the recipe layer only. The invariant key and offset layers give +0.48, and the shifted recipe layers −0.15.
- **Counterexample to "the sampled w = ½ mixture bounds harm" (#229).** Mixing with a uniform order lost 0.475 bits on E3. Only the deterministic interleave with COLD's order has the 1-bit bound (worst task −1.00 in all four conditions, M11).
- **Counterexample to "η > 1 means a leak" (M11).** In rank units the K-prior's E1 gain (2.105) exceeds the recipe-only ceiling (1.90) with no leak. The leak rule must use the all-table-layer ceiling (2.81 to 2.90) and fire per layer.

- **My refit predictions for Q-M-27 missed in both directions (M11 part B).** Code shape carries more and near carries less than I predicted. The planted-mixture share of the site rank was overstated; the artefact enters through the value order instead.

- **Failed prediction (30 Nov, ACQ-1 seed 11).** I predicted that seed 11's static planner H would have a median of about 37, as on the tuning set, so that the calls-based H_eff of 71.5 would be an estimator artefact. The key holder's label-free release gave a median of 61 (IQR 21 to 82.5, max 95). The structural formula still fits: E[calls] ≈ (H+1)/2 + H(1−π)/π gives about 122 at π̂ = 0.667, which censors to 71.5. The H value was wrong.
- **H is seed-clustered (30 Nov, Q-M-27's 84 tasks).** H falls in four clusters near 17, 34, 57 and 83. The same (condition, stage, index) cell varies across seeds, for example 60, 55 and 16. Per-seed medians are 34, 56 and 32, so the condition grid does not explain the difference; the seed's draw does. **A prereg sized on one tuning seed is under-sized.** For ACQ-2 the recommendation is a cap of 128 and a per-task budget k_t = H_t.

- **ACQ-2 power (30 Nov, simulation: H from Q-M-27's 84 tasks, n = 30).**
  - A sign test on calls censored at 128 has power 0.80 to 1.00 across the scenarios, and McNemar at k = 64 has 0.81 to 1.00.
  - McNemar at k = 8 reaches only 0.17 to 0.60. ACQ-1's INCONCLUSIVE was therefore the likely outcome by design.
  - A per-task k_t = H_t is not robust at low π (0.61 at π = 0.5), so it replaces my earlier advice.
  - "The prior helps" (A-pool against A-rand) needs the learned prior and n ≥ 90: power 0.70 at ρ = 0.525. With the hand prior, power is 0.07 at n = 30.
  - Script: `scripts/acq2/power.py` (seeds 1 and 2, standard library), re-runnable by the CF.

- **Leak caught by my own check (30 Nov).** Cross-engine donors covered 24 of 68 open demo tasks, and every prediction held. The two leak checks I froze afterwards showed that the chain-mate covers came from **later** stages of the same chain (22 of 24). Donors restricted to earlier stages, or to the learner's own repaired engines, give 0 same-chain covers. A positive result whose predictions all hold can still be a leak, so a donor or store operator needs a time-ordering check before it counts as cumulative knowledge.

## 7. Open questions

- Q-M-01 to Q-M-20 are in `README.md`.
- New in this round:
  - **Q-M-21.** What query class can the oracle answer without leaking the key? (R1; the falsifiers decide.)
  - **Q-M-22.** Is the layered code of R2 computable within the project's compute, or is a beam approximation needed?
  - **Q-M-23.** Which task features φ make the applicability posterior of R3 identifiable from about 30 families?
  - **Q-M-24.** A proof or counterexample for C-M-01 and C-M-02.

## 8. Engineering implications (for the PI to assign)

Ranked by expected impact.

| Rank | Implication | Owner suggested | Cost | Depends on |
|---|---|---|---|---|
| 1 | A development-only active-query oracle and an M1 query planner | Engineer, falsifier | small | Q-M-21 |
| 2 | Layered-code scoring of existing outputs | math lane (a script), theorist | small | — |
| 3 | Store prototype (a) against baseline (c) on a D-family sequence | integration engineer | medium | 2 |
| 4 | Misspecification fallback and expansion loop in M2 stage 5 | Engineer | medium | 2 |
| 5 | Anti-unification of accepted fixes | Engineer | medium | 3 |

## 9. Log

- **2026-11-30, round 15.** Fresh pair 9/10 (Amendments B1, C1; key-holder release, `keyholder_records/RELEASE_pools910_BC.txt`; the CF checked the record against the rule text, the 26 result files stay in custody and were not recomputed by the CF). Step 8 replicates: the similarity order (step 8) needs a median 3.63 bits fewer checks than the frequency order (g_sf, 17 pairs) and 6.83 fewer than the seeded random order (g_sr, 16 pairs), mostly the same fix found sooner (same-fix medians 3.67 and 7.66); the random order is costlier than the frequency order (median g_rf −3.37). g is the cost to the first training pass, and the censored pairs are left out of the medians. Step 9 (H-M-19) inconclusive: holdout 0.67. Step 10 does not replicate (2 of 5). Step 10b (H-M-20) inconclusive (1 range fix). All four readings are reported; no family-wise claim. Amendment H (host refit against the attempt-matched placebo) is on main (#348, 7f381a81, 16:30:11Z); it folds into G's pair only if G's draw is recorded after that. The Δ_struct calculator with an independent recompute merged (#349, #350).
- **2026-11-30, round 14.** Second fresh pair (11/12, Amendment D1): the host-only mask refit meets D.6's thresholds; it covers 9 of the 10 it attempted among 26 gap tasks; borrowing covers 10, including 3 the host misses. The placebo attempted 0, so the control is uninformative. One-atom replacement was also run on pools 11/12 (not preregistered for A; informational): 27 covered of 75, 6 families, top share 0.333. Also: carry-over and the use-time guard (H-M-23, Amendment F with addendum F-A1), the joint-search test of M15 (0 of 5 joint, all 5 per-label), and E.8 strata (E-A1).
- **2026-11-30, round 13.** First out-of-sample result of the lane: Amendment A3 on fresh pools 7/8. One-atom replacement REPLICATES (21 of 75 = 0.28, holdout 0.72, 6 families, top 0.333): H-M-18 supported out of sample. Templated replacement meets its thresholds (7 of 54, holdout 0.78), but one family covers all of it, so it reads as a single-primitive effect. M14 (sample complexity of host refits) and the near-miss guard; Amendments D1 and E1 merged.
- **2026-11-30, round 12.** Host-only repair: refitting the host's own blocking atom with a constant and a low-bit mask read off labelled training probes covers 6 of 9 false-negative demo tasks at holdout 6/6, with no library (borrowing: 5 at 5/7; placebo 0). Demo 151 of 160. The mask, the one operation only borrowing had supplied, was host knowledge (H-M-21). Amendments B1, C1 (pools 9/10, running) and D1 (next pair) are CF-cleared and merged.
- **2026-11-30, round 11.** Three exploratory demo runs, each prereg pushed before launch: demo coverage 142 → 150 of 160. A tautology filter for templated replacement (+1, holdout 1.0). A training-only diagnosis found 5 open tasks with one length atom blocking two labels; label-decomposed replacement covers all 5 (H-M-19). Contrastive tightening with abstention covers 2 of 4 attempted: equality atoms generalise, tightest ranges do not (H-M-20, support-estimation bias). Amendment B1, the confirmatory test of the similarity order with a seeded random control (CF fix), is in #309.
- **2026-11-30, round 10.** Primitive discovery from probes fails on identifiability: four induction operators, 0 holdout covers; the coupon-collector bound in M12 §4c (2-3 atoms per hidden rule have no training near-miss). The diagnosis then showed that the host already holds 58 of 66 hidden atoms: the gap is one too-strict atom. Replacing it with a borrowed atom covers 8 more (exploratory). Demo ladder 127 → 135 of 160 (H-M-18).
- **2026-11-30, round 9.** Demo ladder 61 → 92 → 105 → 109 → 127 of 160, every step preregistered. Library curve saturates at ~40 tasks. Two library edits: 18, all one trailer-check atom on two sibling rules. The exact null puts the frequency prior at 5 bits against chance (H-M-16). The direct lift closes 0 more (H-M-17). Of the 33 still open, 11 are fixable only from the own chain's future: a measured floor for **primitive discovery**, which becomes the lane's next question. The sealed rev 2.1 (#285) is with the key holder.
- **2026-11-30, round 8.** Five demo-pool runs on the 68 tasks greedy left open. Lifted: 0 (H-M-13 falsified). Net-greedy: 1. Cross-donor: 24, but these are leak-inflated. Self-acquired donors: 0. Past-only: covers from other chains only. Conclusion: the open gaps are outside rev 1, and what transfers is cross-chain primitives (helpers such as `_xor8` and `_csum16`). Running now: a cross-chain library with a frequency prior. The fresh-pool prereg (sealed 5 and 6) follows.

- **2026-11-30, round 7.** ACQ-1 seed 11: my H prediction failed (recorded in section 6); H is seed-clustered; ACQ-2 advice is cap 128 with k_t = H_t. M12: greedy two-edit closure on the T demo pool, 61 → 92 of 160, holdout 31/31, every prediction held. Next: a lifted-edit primitive.

- **2026-11-29, round 6.** H-M-10 preregistered and run: SUPPORTED (a joint store loses 0.88 bits against the factorised one on E3 and gains 0.45 on E1). H-M-11 missed and revised (site rank = plant prior; artefact via π).

- **2026-11-29, round 5.** M11, on the measured K-prior transfer (#229) and the learned site prior (#234). Factor ablation: E3's gain is the invariant layers. The robustness comes from the factorisation; a joint store would lose 0.59. Rulings: no harm under shift per layer, the leak rule per layer against the all-layer ceiling, and the interleave as the guard. #234: the features re-encode the mixture's traffic-minus-ordinary signature (a V11 item); for calls the binding term is π, not ρ. End-to-end prereg proposed, predicting no detectable gain from the site prior alone.

- **2026-11-29, round 4.**
  - Referee of E-CUM rev 4: interleave confirmed; charges must be excluded from the 1-bit bound; store-first order; the stand-down criterion is inverted and underpowered.
  - Referee of Amendment 1 V12: balanced accuracy and a confident sensitivity check.
  - M10 corrected (rank against code length).
  - The ACQ-1 empirical confirmation recorded.

- **2026-11-29, round 3 (own initiative).** M10: E-CUM's recipe-layer ceiling on M3 is KL(P ‖ q₀), 2.15 to 2.71 bits. K-prior reaches 0.94 bits at 10 fixes and 1.67 at 40. A table shift (E1 → E3) costs −1.76 bits pure and −0.32 with w = ½. Run the naive no-label planner experiment.

- **2026-11-29, round 2.** M09 (active acquisition, for an ACQ-1 prereg): Props 1 to 3, the surface-feature measurement, and the dependency on relabel recipes and V11. H-M-01 revised. Plan v2's H-CUM bars were checked against power (section 6).

- **2026-11-29.** The record was opened. Agenda R1 to R10, the six-point critique, the representation comparison, and H-M-01 to H-M-08 with C-M-01 and C-M-02. All literature is "mem" so far: checking it against free copies is the next step, before any of R1 to R10 is written up as a note.
