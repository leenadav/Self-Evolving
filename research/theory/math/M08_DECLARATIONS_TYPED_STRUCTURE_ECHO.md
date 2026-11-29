# M08. Declarations as a reference, crediting typed structure separately from constants, and the false-positive statement for an echo rule

Mathematical research lane (Opus), 2026-11-29, round 5. This round answers three questions from the thread "Validate Hermes assessment on knowledge extraction", which Lee routed to the math lane.

Status: proposal. It changes no gate, criterion or permission.

Conventions: labels as in `README.md`. The note builds on:
- M02 (identifiability by reference);
- M03 §4 (bits per source);
- M06 (knowledge as a relation; c_* and g_*);
- the theorist's echo ruling D-039 (`VARIANT_F_ECHO_RULING.md`), which governs wherever this note and it differ;
- D-037 (`STRUCTURAL_COLLISION_BOUNDS.md`).

It uses no knockout specifics. The site counts in the question were not recounted here.

## 0. Answer first

1. **Typed refusals and catalog flags give a usable reference, R-intent. It works by assumption, not by information.**
   - The declarations are part of the engine's source, so they carry no information about the target beyond the engine: I(τ ; T, D) = I(τ ; T).
   - R-intent is R-none with a *different* admissible set. That set drops U2 on a declared region E₀, frozen at a registered version, and assumes the target abstains there (assumption U-D).
   - The assumption moves E₀ from the identifiable gap g_* to the identifiable correct region c_*. In effect the engine certifies its own intended limits, which is M06's exception of "admissible targets that pin outputs". This is a change of assumption, not a refinement of R-none, so M02's "combining references only grows g_*" does not apply: g_* shrinks.
   - What it buys is **the profile boundary**: declared abstentions read as intended limits (feature requests), undeclared ones as defects. R-none with U2 cannot draw that line.
   - Malformed, Budget and Ambiguous refusals are not exemptions. They stay gaps, and their type is at most a hint about where the fix lies [G].
   - Misclassification gaps stay unidentifiable. (Proposition 1) [P]
2. **Over-declaration is hidden; under-declaration is visible.**
   - A stale Unsupported declaration (the profile has moved on, the declaration has not) hides a real gap inside c_*. No statistic of the engine and its declarations can separate the stale part of E₀ from the rest. Internal contradictions catch only the part that conflicts with another declaration.
   - Under-declaration produces false gaps. Those are visible and can be audited.
   - An error-free audit of n declared inputs, drawn at random in proportion to their traffic mass, that finds 0 stale cases bounds the stale mass fraction by 1 − α^{1/n}: 9.5 % at n = 30.
   - Declarations attach to code sites, so the declared region must be frozen as a set of inputs at a version (E₀). Inputs that later reach a declared site are then undeclared by construction. For version pairs, read R-intent at the older version. (Proposition 2) [P]
3. **Code structure can be credited separately from constants**, by the chain rule over two sources: the typed skeleton S and the slot-indexed constants Θ.
   - Conditions: the typed language and the lifter must be registered, the lifter must be generic, and every arm must use the same Θ.
   - Order dependence is the co-information. It is bounded by min(I(δ*;S), I(δ*;Θ)) when the sources are redundant, and by min(I(δ*;S|Θ), I(δ*;Θ|S)) when they are synergistic. (Proposition 3) [P, K]
4. **A shared primitive vocabulary gives a testable transfer curve.** In a coupon-collector model:
   - The expected fraction of a held-out family's primitives that are missing from the vocabulary learned on n families is M(n) = η + (1 − η)·(1 − (1 − η)/v)^{nk}, up to a term that vanishes as the universe grows.
   - Half of its fall happens at about v·ln 2/(k(1 − η)) families.
   - Before any held-out test, Good–Turing predicts M(n) from the training families, with a small upward bias.
   - That transfer should appear in the structure term and not in the constants term is a judgement [G]. It is not derived. (Proposition 4) [P under the model, N, K]
5. **For an echo rule, the false-positive probability over real non-target flows is not 2⁻⁶⁴.** Per lineage, P(pass) = π + (1 − ρ)·c, where:
   - ρ is the probability that the protocol copies the request field into the response field at this placement;
   - π is the probability of a copy that also passes the screens;
   - c is the probability of a chance equality that passes the screens.

   The point estimate 2⁻⁶⁴ fails because non-target lineages at the placement copy, mirror or carry equal constants (D-039: 6 of 115 files at the NTP placement), and because W > 1 candidate pairings. The target field's own entropy is not the reason (D-039). The figure to report is the measured zero-pass bound on the whole P(pass). It is cluster-weighted, Bonferroni-corrected when the placement was selected on data that included the null, and kept under D-039's label "capability under assumption A". This agrees with D-039, and where the bounds differ, D-039's more conservative prior governs. (Proposition 5) [P]

## 1. Declarations as a reference (R-intent)

**Setup.**
- An input is x = (bytes, context). The context includes whether a hint is given.
- On input x, the engine returns a family label or a *typed refusal* ⊥_r with r ∈ {Unsupported, Malformed, Budget, Ambiguous}. The refusal types are treated as distinct outputs, and ⊥ denotes any of them.
- T denotes the **source artefact**, which determines the behaviour, as in M06 §3. The declarations D are part of it: the refusal type each site returns, and the catalog's requires_hint flags with their reasons.
- Following M02:
  - U1 is totality and budget: τ never crashes and never exceeds its budget.
  - U2 is recognition of legitimate traffic: τ(x) ≠ ⊥ on supp D.
- Fix a registered version T₀. The **declared region** is E₀ = {x : T₀(x) = ⊥_Unsupported}. This includes the no-hint queries that a requires_hint family's path answers with its Unsupported refusal. E₀ contains no Budget, Malformed, Ambiguous or crash outcome.
- **R-intent** is the admissible set 𝒯_intent = U1 ∩ U2_{E₀} ∩ U-D, where:
  - U2_{E₀}: τ(x) ≠ ⊥ for every x ∈ supp D \ E₀;
  - U-D (truthful declarations): τ(x) = ⊥ for every x ∈ E₀.

U2 itself cannot be kept, because U2 and U-D contradict each other on E₀ ∩ supp D. So 𝒯_intent is a different admissible set, not a subset of R-none with U2. It also depends on the engine under test through E₀. That is exactly M06's exception: an admissible set that pins outputs.

**Proposition 1 (what R-intent identifies) [P].** Under 𝒯_intent, for the engine T₀:
- **(a) Abstention gaps.** g_* ∩ {T₀ = ⊥} = {x ∈ supp D \ E₀ : T₀(x) = ⊥} ∪ {x : T₀(x) = ⊥_Budget or T₀ crashes}. The second set comes from U1 and holds on or off supp D.
- **(b) Certified-correct abstentions.** E₀ ⊆ c_*. Every admissible target is ⊥ on E₀, and T₀ is ⊥_Unsupported there. Under R-none, by contrast, c_* is empty unless the admissible targets themselves fix τ(x) (M06 §2). For a later version T, the inputs of E₀ that T still refuses stay in c_*. The inputs of E₀ that T now labels are in g_*: relative to the frozen profile they are disagreements, which may be profile extensions.
- **(c) Malformed.** A Malformed refusal on supp D \ E₀ is a gap by (a), whatever U-D says about grammar. Now add a validity link V: τ(x) = f implies that x is a valid message of f. Add also a grammar reading of the refusals: a Malformed refusal by family f's parser means x is not valid for f. If that reading held for *every* family that could own x, then V forces τ(x) = ⊥, and U2_{E₀} forbids it. The admissible set would be empty at x. Such an x is therefore a **test of the assumptions**: either the input is not legitimate traffic, or some parser's Malformed is wrong. That the refusal type locates the fix (for example, a grammar relaxation at the refusing parser) is a judgement [G].
- **(d) Ambiguous, and misclassification.** M02's τ is single-valued, so under U2_{E₀} an Ambiguous refusal on supp D \ E₀ is a gap by (a). A programme that wants intended ambiguity treated as correct must add Ambiguous to E₀ by registration, and the same assumption then charges for it. Misclassification gaps are not identifiable, because declarations speak only about refusals: the target equal to T₀ on labelled outputs stays admissible (M02 §2.1).
- **(e) No information beyond the engine.** D is a function of the source T, so I(τ ; T, D) = I(τ ; T) for any prior. In the M06 bit accounting, R-intent is an *assumption*, charged like U2, not a data source. Its bytes are engine bytes, not researcher bytes, so the M06 manifest audit charges them as zero supplied bits.
- **(f) Without U-D.** R-intent still identifies internal contradictions, where two statements cannot both hold for any target. Examples:
  - a family declared supported whose messages are refused as Unsupported;
  - a requires_hint family identified without a hint;
  - one byte string refused as Malformed on one path and accepted as the same family on another.

  These are R-none internal inconsistencies (M02 §2.1). Declarations enlarge the set of statements that can contradict each other.

*Proof.* (a) and (b): substitute 𝒯_intent into M02's g_* and M06's c_* = {x : T(x) = τ′(x) for every admissible τ′}. (c): combine V, the grammar reading and U2_{E₀} at x. (d): the same substitution. (e): data processing, with D = d(T). (f): no target satisfies both statements of a listed pair. ∎

**What R-intent identifies that R-none cannot.** It identifies the profile boundary: which abstentions are intended limits, and which are defects. Under R-none with U2, every abstention on legitimate traffic is a gap, because U2 cannot tell "not supported by design" from "should have been recognised". It buys this only by assuming U-D, and it moves E₀ ∩ supp D from g_* to c_*. That makes it useful for *ranking* M1 reports (feature requests against defects), not for *finding* gaps.

**Proposition 2 (wrong or stale declarations) [P].** There are two kinds of declaration error:
- **Over-declaration**, the set S: x ∈ E₀ while the intended target has τ(x) ≠ ⊥.
- **Under-declaration**, the set S′: the intended target is ⊥ (the profile excludes x), but x ∉ E₀. For example, nothing declares x, or the exclusion returns Malformed.

"Computed" below means computed as if τ were admissible under 𝒯_intent.
- **(a)** Compared with the gaps that correct declarations would yield, the computed gaps miss exactly S ∩ supp D ∩ {T₀ = ⊥}. The computed c_* wrongly contains all of S.
- **(b)** Under-declaration on S′ ∩ supp D adds *false gaps*: the engine looks less complete than it is.
- **(c)** The two errors differ in **visibility**. False gaps appear in the report and can be reviewed. A hidden gap sits in c_* and appears nowhere.
- **(d)** In general, no statistic of (T, D) separates S from E₀ \ S. The target τ and the target τ′ that equals τ off S and ⊥ on S induce the same law of (T, D) and of the unlabelled traffic. Internal contradictions (Proposition 1(f)) detect only the part of S that conflicts with another declaration.
- **(e) Audit.** Draw n inputs i.i.d. from D conditioned on E₀ (mass-weighted, not distinct inputs or sites). Check each with an error-free independent reference (R-spec or R-label), and suppose 0 are stale. Then D(S)/D(E₀) ≤ 1 − α^{1/n} at level α: 9.5 % at n = 30 and 4.9 % at n = 60, for α = 0.05. If the auditor can err, the bound is on the rate at which the auditor calls a declaration stale.
- **(f) Site-level inheritance.** A declaration is attached to a code site. The region it declares is the set of inputs that *reach* that site, and that set is a function of the control flow. A code change can enlarge it with no declaration written: deleting a branch, narrowing a predicate, or a regression that falls through to an existing Unsupported path. Freezing E₀ as a set of inputs at T₀ keeps those new inputs out of E₀, so they are undeclared by construction.

*Proof.* (a) and (b): substitute into Proposition 1(a) and (b). (c): S ⊆ c_* is not reported as a gap, while S′ is. (d): the two-point argument. τ′ is admissible under U1, and violates U2_{E₀} and U-D nowhere that the observations can show. (e): the exact binomial bound with zero successes. (f): E₀ is fixed at T₀ by definition. ∎

**Recommendations (proposals).**
1. Register E₀ as a set of inputs, or input fingerprints, at T₀. This is a coherence requirement of R-intent, not just good practice: 𝒯_intent is defined only relative to a frozen E₀.
2. Report declared and undeclared abstentions as separate strata.
3. Before R-intent is used to rank or score, audit at least 30 mass-weighted draws from E₀ with an independent reference.
4. For G-HIST version pairs, read R-intent at the **older** version. Read at the newer one, it can mask exactly the regressions the pair is meant to expose.

## 2. Typed structure against constants, and transfer through a shared vocabulary

**Setup.**
- A **lifter** maps a validator's code to a program p = (s, θ) in a typed language Λ.
- s is the **skeleton**: which typed predicates appear, composed by conjunction and sequence. The predicate types are field at offset, constant, range, length relation, checksum and cross-message echo.
- θ is the **slot-indexed vector of constants**: offsets, values, bounds, polynomials and placements, each tied to the slot it fills.
- δ* is the fix or validator sought. w is the declared prior over it (M06 §3, Definition).

**Proposition 3 (two-source credit) [P; chain rule and co-information K].** With S the skeleton and Θ the constants, both as above:

  I(δ* ; S, Θ) = I(δ* ; S) + I(δ* ; Θ | S) = I(δ* ; Θ) + I(δ* ; S | Θ).

- The structure credit is I(δ* ; S) when structure is taken first, and I(δ* ; S | Θ) when it is taken second. Shapley's credit is their mean. The constants credit is the complement in each case.
- The difference between the two orders is the co-information Δ = I(δ* ; S) − I(δ* ; S | Θ). It satisfies:
  - if Δ > 0 (redundancy): Δ ≤ min(I(δ* ; S), I(δ* ; Θ));
  - if Δ < 0 (synergy): −Δ ≤ min(I(δ* ; S | Θ), I(δ* ; Θ | S)).

  The XOR example reaches the synergy bound: I(δ* ; S) = 0 while I(δ* ; S | Θ) = 1 bit.
- In code length, the matching two-part split is L(p) = L(s) + L(θ | s).
- **Measurement.** The M03 §4 ablation lattice over the same two sources, with four arms:
  - skeleton only, constants masked;
  - Θ only, the slot-indexed constants without the composition;
  - both;
  - neither.
- An "unordered bag of constants" arm measures a lossy recoding, I(δ* ; bag Θ) ≤ I(δ* ; Θ). It does not sum with the others by the chain rule. If it is wanted, report the alignment term I(δ* ; Θ | S, bag Θ) separately.

Conditions for the split to mean anything:
- **(i) Λ is registered before the measurement.** Any count or split depends on the registered language, as M06 Proposition 7 shows for root-cause counts. For example: is "length relation" one primitive, or a field plus arithmetic?
- **(ii) The lifter is deterministic and generic.** A lifter written for a specific target is target-specific researcher bytes, and the M06 manifest audit charges it as supplied bits.
- **(iii) Both orders, or Shapley, are reported**, with Δ.

*Proof.* The chain rule in both orders. Then Δ = I(δ* ; S) − I(δ* ; S | Θ) = I(δ* ; Θ) − I(δ* ; Θ | S), by symmetry of the interaction information. Each bound follows because every term is non-negative. ∎

**Proposition 4 (shared vocabulary: a coverage prediction) [P under the model; N; K].**

*Model.*
- Each family's skeleton uses k primitive occurrences.
- Each occurrence is drawn independently. With probability 1 − η it is drawn uniformly from a shared vocabulary V* of size v. Otherwise it is drawn **uniformly** from a universe U disjoint from V*, with |U| ≫ v.
- The learner's vocabulary V̂_n is the set of primitives seen in the n training families.

*Claim.* The expected fraction of a held-out family's occurrences that are missing from V̂_n is

  M(n) = η·(1 − O(nk/|U|)) + (1 − η)·(1 − (1 − η)/v)^{nk}.

M(n) falls from about 1 to η, and half of the fall happens at n_½ ≈ v·ln 2/(k(1 − η)).

*Good–Turing.* Let N₁ be the number of primitives seen exactly once in the N = nk training draws. The estimator M̂ = N₁/N estimates M(n) from the training families alone. Its mean equals the expected missing mass after N − 1 draws, so it is biased upward by an amount that shrinks with N (Good 1953).

*Cost and saving.* Per occurrence, the structure cost is about (1 − M(n))·log₂|V̂_n| + M(n)·(log₂|U| + e), with e the escape cost on a missing occurrence. The transfer saving against coding every occurrence in U is (1 − M(n))·log₂(|U|/|V̂_n|) − M(n)·e.

*Proof.*
- A given primitive of V* is unseen after nk draws with probability (1 − (1 − η)/v)^{nk}. A held-out occurrence comes from V* with probability 1 − η.
- A given primitive of U is seen with probability at most nk/|U| under uniform draws.
- The Good–Turing statement is the standard missing-mass identity [K].
- The saving is direct subtraction. ∎

[N: 2,000 repetitions, with |U| = 2¹², k = 5 and η = 0.1.
- At v = 20, for n = 1, 2, 4, 8, 16, 32 and 64:
  - simulated held-out missing fraction: 0.825, 0.679, 0.457, 0.249, 0.127, 0.104, 0.099;
  - model: 0.815, 0.668, 0.458, 0.243, 0.123, 0.101, 0.100;
  - Good–Turing: 0.840, 0.695, 0.480, 0.251, 0.126, 0.101, 0.100. Its upward bias is visible at small n.
- n_½ ≈ 3.1 at v = 20 (exact 3.0) and 15.4 at v = 100 (exact 15.3).
- The referee's independent run (4,000 repetitions) agreed with the model to within 0.008.]

**Testable prediction for Baxter's setting in the plan.**
1. Plot the leave-one-family-out curve of held-out structure cost against the number of training families n.
2. Predict it *before* the held-out test, from the training families' Good–Turing estimate, corrected for its bias.
3. Judgement [G], not derived, since the model contains no constants: constants are mostly family-specific (offsets, magic values, bounds). Transfer should therefore show in the structure term, and the constants term should show little, except for constants shared by convention. A constants-term gain is then something to explain: a shared convention, or a leak.

Baxter (2000) gives the general principle: the cost of learning a shared bias is amortised over n tasks, and the per-task sample cost falls with n [K, recalled]. Proposition 4 is a specific, checkable instance of it.

**Limits.**
- Families of one engine are not independent draws: one team wrote them, with shared helpers. The prediction holds only for this engine's families, and only under exchangeability across them.
- With a few dozen families, the curve has at most that many points. At v = 100 and k = 5, half of the fall needs about 15 families.

## 3. The false-positive probability of an echo rule

**Setup.**
- Rule E accepts a paired (request, response) if:
  - the k-bit response field A at placement a equals the request field B at placement b; and
  - the value passes D-039's screens: A_d7 (non-degenerate, not frequent, not zero or all-ones), and optionally A_d6 (freshness).
- The null is a population of genuinely paired **non-target** flows: a mixture over lineages ℓ with weights w_ℓ. A and B are that lineage's fields at the placement. The target protocol's own field entropy does not enter (D-039, second correction).
- Within lineage ℓ:
  - ρ_ℓ = P(copy | ℓ): the protocol copies B into A at this placement;
  - π_ℓ = P(copy and screen pass | ℓ);
  - c_ℓ = P(A = B and screen pass | no copy, ℓ).
- W is the number of candidate requests a response can be paired with in the pairing window.

**Proposition 5 [P].**
- **(a) Decomposition.** P_null(pass) = Σ_ℓ w_ℓ·[π_ℓ + (1 − ρ_ℓ)·c_ℓ].
- **(b) Chance term under independence.** Suppose that, given no copy, A and B are independent within a pair. Then c_ℓ ≤ Σ_v p_ℓ^A(v)·p_ℓ^B(v) ≤ min(max_v p_ℓ^A(v), max_v p_ℓ^B(v)). With W candidate requests, the union bound multiplies this by W.

  This bound is valid but **less conservative than D-039's ruling**. D-039 uses the *larger* top share (the smaller min-entropy), because independence within a pair is itself an assumption that header mirroring breaks. **D-039's form governs.**
- **(c) Pooling.** max_v p̄(v) ≤ Σ_ℓ w_ℓ·max_v p_ℓ(v) for the pooled marginal p̄ = Σ_ℓ w_ℓ p_ℓ, with equality iff all lineages share a most frequent value. A top-share bound computed from the pooled marginal can therefore understate the lineage-averaged chance term. The per-lineage form is the one to use (D-039 makes the same point for Rényi-2).
- **(d) Multiplicity.**
  - The probability of at least one false fire among M null pairs is at most M·P_null(pass).
  - If the placement (a, b) was chosen among K candidates using data that included null flows, selection does not change the chosen rule's true rate. It does invalidate an unadjusted confidence statement. The zero-pass bound becomes 1 − (α/K)^{1/n} (Bonferroni): 8.45 % at n = 60, K = 10 and α = 0.05.
  - A placement fixed before any null data is seen needs no adjustment.
- **(e) Adversaries.** For a sender that chooses its bytes, P(pass) = 1. An unkeyed equality certifies nothing against an adversary (D-037: soundness only for keyed constructions).

*Proof.* (a): total probability over lineage, then over the copy event. (b): Σ_v p^A(v)p^B(v) ≤ max_v p^B(v)·Σ_v p^A(v), symmetrically, and then a union over the W pairings. (c): max_v Σ_ℓ w_ℓ p_ℓ(v) ≤ Σ_ℓ w_ℓ max_v p_ℓ(v), with equality iff a common v attains each maximum. (d): the union bound, and Bonferroni over K rules. (e): immediate. ∎

**Reading for the write-up.**
- **Why 2⁻⁶⁴ fails.** It needs π_ℓ = 0 and c_ℓ ≈ 2⁻⁶⁴ for every non-target lineage at the placement, and W = 1. Real traffic breaks this, because non-target lineages at the placement match: D-039 found 6 of 115 non-target files matching at the NTP placement, through constants, header mirroring and test patterns. Pairing windows also give W > 1. Separately, D-039 caps the NTP credit at the 32 fraction bits, whatever the bound.
- **What to report.**
  - The figure is D-039's zero-pass bound from the within-pair true-placement ladder: no passes in n eligible units, at least 60 per relation. It bounds the whole P_null(pass), copy and chance together, by 1 − α^{1/n}, which is 4.9 % at n = 60 and α = 0.05. Apply the Bonferroni form of (d) if the placement was selected on data that included the null.
  - The bound refers to the sampled population, with D-039's units: lineage clusters, each counted once, with weights capped. Lineages never sampled are not covered (D-037).
  - The rule keeps D-039's label, **capability under assumption A**, never "passed". A single pass after the screens voids the placement (K-D4).
- **What the screens do.** A_d7 and A_d6 shrink c_ℓ. They also remove *copied* values that are frequent, degenerate or recently seen. They cannot remove copies of fresh, high-entropy values, and a protocol that copies such values passes at rate about ρ_ℓ. That is why structural echoes of other protocols must be enumerated (D-039, A_d2) rather than screened. A_d6 bounds the passes of fresh values not by copy at about 3/M, for a memory of M values (D-039).
- **What the decomposition adds.** (a) is a single formula that puts D-039's separate rulings in one place, and (d) adds the selection correction. Nothing here overrides D-039.

## 4. Review

Before the PR, a fresh Opus referee with no access to the drafting context refereed this note adversarially, and checked the numbers with its own script. It found 17 issues, and all were applied. Among them:
- **E's definition.** The requires_hint clause did not require a refusal, and Budget outcomes could fall into E. E₀ is now defined on frozen Unsupported outcomes, with typed refusals as distinct outputs.
- **U2_E.** Its non-monotone, engine-dependent nature was not stated. It now is, as M06's pinning exception.
- **Unused assumptions.** The Malformed and Ambiguous clauses of U-D were never used. Proposition 1(c) and (d) are now stated with a validity link, and the grammar reading is a judgement [G].
- **Over-declaration.** It was overclaimed as the only direction of error. The real asymmetry is in visibility.
- **The bag-of-constants arm** in Proposition 3 did not measure the chain-rule term.
- **Proposition 3's order dependence** omitted the synergy bound.
- **An arithmetic error** in Proposition 4's saving (− M·e, not − e).
- **Proposition 5:** an inconsistent conditional definition of π_ℓ; the wrong comparator for pooling; selection handled by K-multiplication instead of Bonferroni.
- **Two conflicts with D-039:** use of the target field's entropy, and a less conservative chance bound that was presented as a restatement.

The referee confirmed:
- the binomial bounds;
- the M(n) formula, with an independent simulation;
- n_½;
- the Good–Turing means;
- the chain rule and the Shapley mean;
- data processing for Proposition 1(e);
- Proposition 1(b) against M06 once corrected;
- site inheritance;
- Proposition 5(b), (e) and the union bound;
- every D-039 attribution.

## 5. Open questions

- **Q-M-18.** A label-free bound on newly inherited declarations: can the reach-set growth of Proposition 2(f) be bounded from the diff of two versions alone?
- **Q-M-19.** A sample-size statement for the structure-versus-constants split of Proposition 3, under the paired log-rank statistic of M04.
- **Q-M-20.** A non-asymptotic confidence band for the Good–Turing prediction of M(n) at tens of families, to decide in advance whether a leave-one-family-out curve can refute the model.

## References (recalled, not re-read)

- Baxter, J. (2000). A model of inductive bias learning. JAIR 12.
- Cover, T. and Thomas, J. (2006). Elements of Information Theory, 2nd ed. Wiley (chain rule, data processing).
- Good, I. J. (1953). The population frequencies of species and the estimation of population parameters. Biometrika 40.
- McAllester, D. and Schapire, R. (2000). On the convergence rate of Good–Turing estimators. COLT.
- McGill, W. J. (1954). Multivariate information transmission. Psychometrika 19 (interaction information).
- Theorist, D-039, `research/theory/VARIANT_F_ECHO_RULING.md`; D-037, `research/theory/STRUCTURAL_COLLISION_BOUNDS.md`.
