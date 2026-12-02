# Mathematical research handoff to Astra

Prepared 2 Dec 2026 for Astra, the project's Chief Mathematical Scientist, following Lee's research-responsibility
transfer of 1 Dec 2026 (17:13 UTC). The snapshot is `main` at `08be3fe`. `SOURCE_INDEX.md` gives the last commit of
every file cited here.

**What this is.** This is the state of the project's mathematics as of the transfer: what is proved, under which
assumptions, what was measured, what failed, and what is open. It is written so that you can continue without
re-deriving the work. Nothing here is new theory. Every claim points to the file that holds the argument, and that
file is the authority wherever the two differ.

**What this is not.** It contains no sealed data, keys, hidden-gap identities or contents of sealed folders. Results
on sealed pools appear only as the aggregate totals that the key holder released and that are already public in this
repository. Preregistered conditions, frozen code and engineering lanes are unchanged by this handoff.

**Labels** (as used in the source notes). [T] = derived by hand in the note, not machine-checked. [K] or [M] = a known
result cited from memory. [N] = checked numerically on finite instances. [C] = conjecture. [G] = judgement.
OOS = out of sample (a fresh sealed pool drawn after the preregistration was frozen). DEMO = the public demo pool on
which the operators were designed, so it is never evidence.

---

## 0. Orientation: the system the mathematics is about

- **Engine T.** An isolated clone of a passive IPv4 first-message protocol classifier (Go), pinned at `352b00c`. A
  *gap* is a set of inputs, of mass β under the traffic law, where T's answer differs from a reference R.
- **Gap generators.** *Knockouts* remove one clause of a working capability (D0 to D0−X), so that the system must
  re-acquire it. *M3* is a synthetic task generator. Its stages are ordered rule lists with one label per rule, and a
  stage makes a rule too strict or too loose. These are the *T tasks* and *pools* of the library work.
- **Operators.** Candidate fixes are edits in a typed language. The default EDv0 operators are: a frequency-ordered
  cross-chain primitive *library*; *one-atom replacement* (H-M-18); *host mask refit* (H-M-21); and *Jaccard
  similarity* ordering (Amendment B).
- **Gate.** A fail-closed admission check, outside the learner's write set (permission-isolated): build, tests,
  parity, holdout and boundary probes. One bit back per submission.
- **Cost.** Candidate *checks* (queries). The unit is replayable, and CPU is reported separately.
- **EDv0** (approved 30 Nov) is a generic core (loop, store with supplied/acquired provenance, triage, ledger,
  economics gate) plus a protocol adapter. **E2E-1** is its first end-to-end milestone: concealed gaps prepared by the
  key holder, with arms SYSTEM, FRESH-M2, CONVENTIONAL, SPEC-FRESH, RECHECK-WITNESS and NULL, among others.

The lanes that produced the mathematics:
- the **Theorist** (thread "Formulate protocol discovery theory"): `research/theory/*.md`, `theory/foundations/`,
  `theory/predictions/`;
- the **Opus math lane** (thread "Research math of autonomous evolution"): `research/theory/math/` M01 to M17, and
  `RESEARCH_RECORD.md`;
- the **contract-theory track**: `research/contracts/theory/`;
- the **transfer track**: `research/theory/transfer/`;
- the early POC theory (Sonnet 1, Phase A/B): `theory/THEORY.md`, `MATHEMATICAL_FORMULATION.md`,
  `LIMITATION_CLASSIFICATION.md`;
- the falsifiers, who own all experimental verdicts: `research/falsification/`, `research/contracts/falsification/`.

---

## 1. Established mathematical results, with assumptions

### 1.1 Identifiability and reference information (Theorist, `theory/EVOLUTION_MECHANISM_FOUNDATIONS_1.md` §2; math lane M02, M06, M08, S_TH_THM2_FLOOR)

| Result | Statement | Assumptions | Status |
|---|---|---|---|
| Thm 1, no reference no gap | For any estimator ĝ, max(err_R, err_R′) ≥ D(g_R Δ g_R′)/2. With R′ = T, a gap of mass β has worst-case error ≥ β/2 | the observation law is identical under (T, R) and (T, R′) | [T] |
| Thm 2, discovery is bits from the reference | n ≥ ((1−δ)log₂M − 1)/h(β′) labelled draws, and n ≥ ln(1/δ)/β to see one gap input | G is uniform over M hypotheses; β′ ≥ the largest hypothesis mass | [T]. **Corrected** in S_TH_THM2_FLOOR: under the discovery mixture β′ = β exactly, and a labelled draw carries ≤ β·log₂M bits (not h(β′)). list-Fano gives n_½ ≥ ρ_min(M)/β, with ρ_min = 0 for M ≤ 40 and 0.17 at M = 256. The floor needs a premise that traffic carries no information, which the design does not provide, so it is a diagnostic only |
| Thm 3 | (a) data processing orders reference classes; R-label and R-spec are incomparable. (b) Differential testing gives Δ = g ∪ B_T ∪ B_O; a majority of k independent references errs with P(Bin(k,ε) > k/2) | (b) needs error independence, which **fails for related models** | [T/G] |
| Prop 4, pretraining is a reference | An LLM "R-none" arm is not a no-reference arm. Report R-none (LLM-free) and R-pretrain separately | — | [T/G] |
| Prop 5 | The number of unseen gap classes is not identifiable; unseen *mass* is (Good–Turing). "No gaps remain" is never certifiable | — | [M] |
| M02 | The identifiable gap is the intersection over observationally equivalent targets. Under R-none, abstention gaps are identifiable and misclassification gaps are not. A second implementation is blind to common-mode errors. Relational spec plus labels can identify more than either alone | finite target class | [P], refereed |
| M06 | Knowledge is a relation (engine, target). The canonical object is the identifiable correct region c_* (dual to g_*), which is empty under R-none. Bits need a declared prior (chain-rule or Shapley credit). Root causes are unique iff the closing family is intersection-closed. Minimum root cause is NP-hard (vertex cover). Zero target-specific researcher bytes give zero supplied bits | declared edit language | [P], refereed (11 issues fixed) |
| M08 | Typed refusals (R-intent) carry no information beyond T. Under assumption U-D they move a frozen declared region E₀ from g_* to c_*. Structure is credited apart from slot constants by the chain rule. Echo false positives: P = Σ w(π + (1−ρ)c) | U-D; E₀ frozen at a version | [P] |

### 1.2 Bits per knowledge source and space construction (Thm 5, Prop 6; M03)

- **Thm 5, the coverage–information law.** I(δ*;Z) ≥ d(c ‖ m/N) ≥ c·log₂(N/m) − h(c). This needs δ* uniform on N
  candidates and a space of size m. Example: a half-covering space needs only 4 of 10 bits. Sizing for H-M2-a: 9.1
  bits at c = 0.6, m = 10⁴, N = 2³⁰. [T]
- **Prop 6.** Leave-one-out ablations do not add up (chain rule). Report ordered contributions or Shapley values.
  M03 Prop 6 recommends the full ablation lattice. [T]
- **M03.** List-Fano: I ≥ c·log₂(N/m) − 1. A hazard rule gives the cost-optimal space size. With a one-bit gate and
  stop-at-first-accept, rejection-adaptive construction costs only ln T bits per gap, where T counts submissions, not
  space size. [P]
- **Thm 6, doubling expansion.** Expansion is within a factor 2 (nested) or 4 (restarting) of an oracle that knows
  the right size, and no schedule that is blind to m* beats m* in the worst case. [T]

### 1.3 Gain bounds, transfer and harm (Thm 7–10; M01, M07, M10, M11)

- **Thm 7, gain bound** (on Arikan 1996). Let 𝓘 be the Rényi-½ information. Then
  2^𝓘/(1+ln N) ≤ S ≤ (1+ln N)·2^𝓘, where S is the saving factor of the best K-ordered search over cold search.
  [T, N on 500 random laws]. **Correction (math lane):** 𝓘 can exceed Shannon I (0.84 against 0.56 bits on a 3×5
  joint), so the chain I(X_t;K) ≤ I(θ;X_{<t}) ≤ H(θ) does not carry over to 𝓘. M01 Lemma 8 proves that 𝓘 satisfies
  data processing and that 𝓘 ≤ log₂|Θ|, which closes that step.
- **M01.** In code length, the saving from accumulated knowledge over the best data-free proposer is exactly
  I(Y_t; D_{t−1} | X_t). The headroom against a cold start is I(Y;Θ|X) + D(P̄ ‖ q₀ | X). The total learning cost is
  ≤ I(Θ;D_n). A Bayesian mixture with cold start costs ≤ 1 bit in total *in code length, not in ranks*. [P]
- **Thm 8, exact no free lunch.** If X ⊥ K, every K-measurable ordering has E[G] ≥ E[G*_cold]. [T]
- **Thm 9, mixture versus interleave.** (a) With replacement, the inflation is 1/(1−λ). (b) Without replacement
  (Plackett–Luce), there is **no constant bound** on rank inflation: the ratio is n/2, and with a [1/16, 16] clamp
  it is about 257 (a hill-climb found 15.6×). (c) A **round-robin interleave** of the cold and K orders has
  position ≤ 2·min(rank₀, rank_K) for every x and every K. [T, N] This is the basis of the store-first interleave
  guard used in E-CUM and EDv0.
- **Thm 10, learning to learn.** Necessary: n ≥ ((1−δ)log₂|Θ| − 1)/b tasks (Fano). Sufficient, for a d-parameter
  family: n ≈ (d/2ε)·ln n (Rissanen regret [M]). In a planted-archetype model, about 20 tasks per stage learn 6
  archetypes, and about 40 learn 12. [T, N]
- **M07, negative transfer.** In code length, K hurts iff it is a worse model of the target than cold, and harm is
  exactly 0 off the key overlap. Rank harm ≤ log₂N − E log₂G₀ (< 1.44 bits with a random cold order). Carried
  source counts give harm ~ n_S·log₂m; mixing with a target-fresh learner caps it. The note defines test T-NT and
  generator properties G1 to G8. [P]
- **M10/M11.** The recipe-layer ceiling on M3 is KL(P ‖ q₀) ≈ 2.15 to 2.71 bits per task. Measured E1 → E3 transfer
  is +0.58 bits, carried by the invariant key and offset layers. A *factorised* store is shift-robust where a joint
  store loses about 0.59 bits (H-M-10 SUPPORTED, see §2). The leak rule must use the all-layer ceiling (≈ 2.9 bits)
  per layer.
- **M16.** A joint store's possible gain over a per-slot store is I(A;V|K), which is 0.29 to 0.71 bits per task on
  the M3 development tables. At chain sample sizes it is not learnable, hence "joint ≈ kentries". [T, exact on the
  tables]

### 1.4 Self-improvement, gates and testing (M04, M05, Thm 11, contracts theory)

- **M05.** Self-improvement is certified under W1 to W4: acceptance outside the write set, frozen edits, fresh
  batches, bounded scores. It saturates at (headroom)/m. Reusing a meta-batch costs a·log₂(E+1) + log₂E bits per
  test. Goodhart onset on a reused k-point gate lies between about ε·k and k·log₂(M/k) bits. Any test needs
  n ≳ 2σ²·d(β‖1−α)/μ² tasks (about 30 at μ/σ = 0.36). Acquired information ≤ reference + gate transcript. [P],
  refereed (2 errors fixed)
- **Thm 11, meta-gate e-process.** The statistic is E_t = ∏(1 + λ_s(s_s − m)) on a clipped log-ratio score. It is a
  test supermartingale (Ville). Admission requires both nulls (against frozen and against placebo), with α spent as
  α·6/(π²k²) and fresh tasks per edit. Sizes: a median of 43 tasks at ratio 0.7, sd 1, α = 0.05; 134 tasks at the
  10th edit. It is within about 1.2× of the Wald bound. [T, N]
- **M04.** "Identical by construction" is checkable before the run. A counterfactual rank gives a paired comparison
  from one gate run. Criteria IC-1 to IC-5 apply.
- **Contracts theory** (`contracts/theory/CONTRACT_THEORY.md`). (1) Contracts over the observable projection survive
  any internal change. (2) Predecessor-relative gates let drift reach K·ε, so a pinned anchor is required (Props 3.2
  and 6.3). (3) A gate constrains a proposer only through inputs the proposer cannot write (Prop 6.1). (4) Feedback
  bandwidth is a security parameter: a one-bit stop-at-first-accept gate inflates a zero-failure bound from
  ln(1/δ)/n to (ln T + ln(1/δ))/n, and richer feedback moves it toward (T ln 2 + ln(1/δ))/n.
- **E-CUM harm stop** (`theory/HARMSTOP_THEORY.md`). Under the interleave guard, D_t ≤ 1 bit pointwise, so P(false
  stop) = 0 exactly for any number of looks. The stop is a breach alarm only: it detects means of about 1.4 to 2.9
  bits. [T]

### 1.5 Repair search, identifiability of atoms, sample complexity (M12, M14, M15, use-time guard note)

- **M12 §4c, identifiability of rule induction.** A hidden rule is a conjunction of k atoms, and atom i is seen only
  via a near-miss that violates it. Identifying all k needs n ≈ k·ln(k/δ) (coupon collector). The demo has 2 to 3
  atoms per rule with no near-miss, so induction is not identifiable at the observed n. [T]
- **Type-prior bits** (`theory/USE_TIME_GUARD_AND_IDENTIFIABILITY.md` §2). The information a prior supplies for an
  unseen slot is log₂(N·π(a*)). This equals the library gain. By Massey, E[r] ≥ 2^{H(π)−2} + 1. If π(a*) = 0 (the
  L4 case), search cannot recover the atom. [T]
- **Use-time guard, Claims 1 to 3** (same note §1). (1) A source-side guard does not bound the target false-accept
  rate ρ_t without a coupling such as TV(Q_s,Q_t) ≤ ε. (2) For 4 ≤ m ≤ 15 the "≤ m/16" rule equals zero-accept, with
  admission probability (1−ρ_t)^m; the rate parameter is testable only at m ≥ 16. (3) With m = 0 no use-time test
  can help. [T]
- **M14, host refit sample complexity.** The union bound gives n ≥ log(m/δ)/log(1/p₁). Masks and offset shifts
  identify in a handful of probes (n ≥ 4 and n ≥ 2 to 6). Enum extensions need about e·ln(e/δ), roughly 41 probes.
  A too-wide mask is ruled out only by positives with the low flag bit set. [T]
- **M15, label decomposition.** Under separability (S), the per-label search costs Σ r_L, where a joint search costs
  about Π r_L (Simon–Kadane ordering for the routing). [T]
- **Library gain bimodality** (`theory/LIB_GAIN_BIMODALITY.md`). r_f = r_p + U − D gives a two-cluster gain
  distribution: popular winners gain a lot, rare winners gain about 0 or slightly less. This is a model consistent
  with the data, not a proof. [T/G]

### 1.6 Acquisition (M09) and certification limits (POC theory)

- **M09.** With single-candidate queries the optimum is (H_eff+1)/2 calls (log₂H needs group tests). Active beats
  passive iff H_eff < 1/β. The empirical H_eff is about 37 against 1/β ≈ 42, so there is no active gain, as
  predicted. H is seed-clustered, so a prereg sized on one tuning seed is under-sized. [T, N]
- **Structural collisions** (`theory/STRUCTURAL_COLLISION_BOUNDS.md`). No statistical bound reaches 10⁻⁸ for unseen
  lineages. Four arguments (cryptographic construction, composition with a constant, registry enumeration, scope
  closure) move the term into named, auditable assumptions.
- **POC limits F1 to F10** (`theory/LIMITATION_CLASSIFICATION.md`). F1 (specificity is an information budget) and F2
  (the tail of a null cannot be validated) carry the most weight. The others: F3 encryption; F4 observational
  equivalence in any finite window; F5 passive sample complexity; F6 poisoning ≡ structure; F7 Gold and NP-hardness
  of minimal automata; F8 passive state-machine identifiability; F9 the Neyman–Pearson frontier; F10 structure is
  not a name.

---

## 2. Experimental results that bear on the mathematics

Verdicts belong to the falsifiers and the CF, not to theory. The source is `theory/EVIDENCE_LEDGER.md` (rows 1–26),
which is authoritative.

| Claim | Status | Evidence |
|---|---|---|
| Primitive library with frequency order beats the plain order (rev 2.1) | **SUPPORTED OOS**, pools 5/6, replicated on 7/8 (coverage 0.216, holdout 0.865, frequency better 30/32, median 3.67 bits) | ledger rows 1–2; `rnd/two_edit/PREREG_LIBRARY_SEALED.md` |
| H-M-18, one-atom replacement | **SUPPORTED OOS** (pools 7/8: 21/75 = 0.28, holdout 0.72, 6 families). Replicated a second time on pools 11/12 (27/75), informational only | ledger row 4; `RESULTS_LIBRARY_SEALED_AMEND_A.md` |
| Jaccard similarity order (Amendment B) | **REPLICATES** on pools 9/10 (median g_sf 3.63 bits, g_sr 6.83; mostly the same fix found sooner) | ledger row 8 |
| H-M-21, host mask refit | **Replicates by the D.6 thresholds**, pools 11/12 (9/26, holdout 0.90). Control uninformative (the placebo attempted 0). Host ≥ borrowed failed (9 vs 10) | ledger row 12 |
| H-M-10, a factorised store is shift-robust | **SUPPORTED** (prereg, 800 fixes: JOINT −0.45 on E3 against FACT +0.43) | `rnd/knowledge_store/joint_vs_factorised` |
| H-M-24, back-off store | **SUPPORTS** (#361) | `rnd/backoff_store/RESULTS_BACKOFF_STORE.md` |
| E-CUM, M3 pilot chain A (exploratory) | SELF about **3× cheaper** than FRESH over the whole chain (CPV 374.6 vs 1,209.2), about 13× in late cycles. The gain is mostly **base-rate/frequency reuse**: it survives SHUFFLED (late 121.1). The gate (#301) measures SELF − SHUFFLED = +0.78 to 0.88 rank bits on 360 tasks | `rnd/ecum_readout/CHAIN_A_FULL_ACCOUNTING.md`; ledger rows 23–24; M13 |
| Near-miss guard E3 (Amendment E) | **REPLICATES, thin**, pools 13/14. **Not a net benefit**: it removed 1 wrong refit and lost 2 covers | ledger row 13; `theory/predictions/SCORING_POOLS_13_14_E.md` |
| Use-time guard H-M-23 (Amendment F) | **No net value shown**: 2 admitted uses, 1 correct use lost, 0 wrong removed; the rate parameter 1/16 is never exercised. Too thin for any claim | ledger row 26; `SCORING_POOLS_15_16_F.md` |
| E2E-1 power | 6 gaps support **one** preregistered superiority contrast (SYSTEM vs the strongest baseline, chosen by a rule fixed before D0), an exact paired sign test. The smallest one-sided 5% difference is 5 discordant gaps out of 6 all one way. k of n is a count, not a rate (CP widths ≥ 0.45) | `project_file_copies/NOTE_POWER_SMALL_N.md` (sha 00afd681…); prereg draft V1 (sha 87afe492…, engineering-owned, not cleared) |

---

## 3. Frameworks and notation in use

| Symbol | Meaning | Where defined |
|---|---|---|
| T, R, g_R, β | engine, reference, gap set, gap mass under the traffic law | Foundations §1 |
| g_*, c_* | identifiable gap; identifiable correct region (dual) | M02, M06 |
| M, H_eff | number of a-priori gap hypotheses; number of candidates indistinguishable from the gap | Thm 2, M09 |
| N, m, c, δ* | candidate count, space size, coverage, true fix | Thm 5 |
| K, p₀, p_K, λ | knowledge, cold prior, knowledge prior, mixture weight | Thm 9 |
| 𝓘(X;K) | Rényi-½ information (Arikan guessing) | Thm 7, M01 Lemma 8 |
| G, rank, log₂ rank | guessing cost (position of the true candidate) | Thm 7–9 |
| D_t | log₂ cost_SELF − log₂ cost_FRESH per task | HARMSTOP |
| SELF / FRESH / SHUFFLED / ORACLE / IRRELEVANT | E-CUM arms: own store, empty store, key-permuted placebo, bound arm, unrelated store | PREREG_E_CUM_REV6 |
| CPV, CPS | checks per valid task; checks per dev-accepted task | `rnd/ecum_readout/` |
| C, C_s, C_t, ρ_t, m | near-miss contrast set (source, target), transfer false-accept rate, its size | use-time guard note |
| r_p, r_f, U, D | plain rank, frequency rank, displacement counts | LIB_GAIN_BIMODALITY |
| A, V, K, R = (A,V) | kind, vrule, key, recipe on M3 | M16 |
| p, s, c, h, D, H | M17 retention terms: compatible rate, saving, upkeep, interference, acquisition cost, horizon (rule H(p·s − c − h) > D) | M17 |
| L0–L4 | levels: values, instances, compositions, relation types, acquisition methods (layered code 𝒢, ℒ, ℐ, 𝒱, π) | RESEARCH_RECORD R2 |
| E_t, λ_t, α_k | e-process, betting fraction, α spending | Thm 11 |

Accounting rule (Lee, 30 Nov). Keep four quantities apart and never net them into one number: one-time acquisition
cost, recurring discovery cost, data-plane performance, and capability value. See
`project_file_copies/ECONOMICS_GATE_SPEC.md`.

---

## 4. Open mathematical problems (transferred, none started by us after 1 Dec)

1. **The D2 discrepancy.** The pilot's D2 = SELF − SHUFFLED is −0.25 cost bits (n = 64, se 0.22). The gate's
   SELF − SHUFFLED is +0.88 rank bits (360 tasks). Why are they so different? Open since M16 (CF review of #355). It
   matters because it decides what the E-CUM placebo actually measures.
2. **The rank-cap question** (M17 §2, paused). A cap changes an operator's upkeep c, and so its p/c position in a
   routed order, by about 25×. The open questions are how to treat a cap theoretically, and how it interacts with
   order-conditional rates measured on ladder residuals. Any test goes into a pre-declared amendment (engineering).
3. **Identifiability bound for rule induction** (`theory/USE_TIME_GUARD_AND_IDENTIFIABILITY.md` §2–3b). The coupon
   form assumes independent near-misses and known q_i, and a skewed q makes it worse. Predictions I1 to I3 are
   written but untested. It is open whether induction restricted to host or library atom types (I2) adds anything
   beyond H-M-18.
4. **The rate parameter of the use-time guard.** It is untestable unless |C_t| ≥ 16 (P ≈ 0.04 per pair). What
   coupling between Q_s and Q_t would make a source guard informative?
5. **Learned-K converse** (Q-FL-30, Theorist §11.4). Bound 𝓘(X_t;K_n) by n and d, including the cost of discovering
   hidden archetypes. The count-unit learning curve is Q-M-09.
6. **C-M-01.** No traffic-only learner certifies a relation grammar (Gold-type). Proof or counterexample.
7. **C-M-02.** A system cannot certify an improvement of its own acceptance criterion from within (Löb or Rice
   type). Proof or counterexample.
8. **R4, misspecification.** An "outside" hypothesis with prior ε, and a bound on the false-"solved" rate of
   ε(1 − coverage) + test error (H-M-04, only sketched). This is the basis for E2E-2 (a natural, never-solved gap).
9. **R2, layered-code levels L0 to L4** as an evaluation protocol (H-M-02). Is it computable at the project's
   compute (Q-M-22)?
10. **R3, store theory.** A PAC-Bayes or Baxter-form held-out gain bound for the store (stated as [C] in
    RESEARCH_RECORD R3b). Which task features φ make applicability identifiable from about 30 families (Q-M-23)?
11. **R5 and R8.** Anti-unification abstractions (H-M-05) and a meta-learned search order (H-M-06): both are only
    predictions.
12. **Q-M-21.** Which oracle query class can be answered without leaking the key?
13. **M5 B0 prior** (Theorist's list). The A0/B0 prior sweep c ∈ {1,2,4} in `experiments/m5/PREREG_M5.md` §(table
    at line 113) has no theoretical choice of c.
14. **H-A vs H-B** (Theorist's list, not started). Why is pool 6's library gain low? H-A: low plain headroom
    (winning fixes already early in the plain order). H-B: rarer winning primitives with poor frequency rank. Defined
    in `theory/predictions/LIB_PREDICTIONS_POOLS_7_8.md`. LIB_GAIN_BIMODALITY states H-B as a mechanism, but the two
    are not separated without per-candidate ranks, which were never released (ADDENDUM_GAINS leans to H-A).
15. **Amendment I** (Theorist's list, not started; M17 §4.2 would place the gate × cap factor there). It is an
    experiment design. The *design* stays with engineering, and only its theoretical motivation is Astra's.
16. The full list of earlier open questions: Q-M-01 to Q-M-24 (end of each M note; RESEARCH_RECORD §7); Q-FL-*
    in `research/fable-lab/outbound/HANDOFF-v008-2026-11-29.md`; OPEN_QUESTIONS.md Q-01 to Q-17 (mostly data and
    custody, few mathematical).

## 5. Unfinished derivations

- **R1 to R10 of RESEARCH_RECORD.** Only R1 (M09) was worked out. R2 to R10 have problem, assumptions and a
  prediction, but no proofs. R3(b) and R6's two conjectures are explicitly [C].
- **Theorist Foundations §11.** Item 1 (the Thm 9 counterexample against the actual proposer) was addressed by the
  interleave. Item 4 (the learned-K converse) is open.
- **M17.** The retention rule is from an external report, and its derivation was never checked. V and W (the value
  of a solved gap, and the cost of a wrong accepted fix) are unknown, so pass/fail is conditional.
- **Fable H8, H10, H12** (retry-game recurrence, arbitration forest, symmetry floor). These are third-party claims
  that were never verified; see Foundations §9 and `theory/FABLE_H7_H8_ASSESSMENT.md`.
- **A6′.1 structural bound** (rev 4) and related certification paths. The design-level estimate ŝ = m₀·q̂·q_c rests
  on a signed cap m₀*, not on a measurement.
- **Pending E-CUM freeze-manifest regeneration.** This is engineering bookkeeping, not mathematics. It is listed
  only so that it is not mistaken for open theory.

## 6. Failed and falsified hypotheses

| Hypothesis | Outcome | Source |
|---|---|---|
| H-M-01 as first stated (≤ 10 active calls, log₂M) | **falsified/revised**: single-value queries cost (H_eff+1)/2. Surface-feature selection 46 vs passive 44; rarest-first 260 | M09 |
| Plan's 1/(1−λ) mixture bound for rank cost | **false**; replaced by the interleave | Thm 9 |
| H-M-09 shift half (E1 store loses 1.76 bits on E3) | **falsified** (+0.58 measured) | M11 |
| "Sampled w = ½ mixture bounds harm" | **counterexample** (−0.475 bits on E3) | M11 |
| "η > 1 means a leak" | **counterexample** (2.105 > 1.90 with no leak) | M11 |
| H-M-11 (site prior gains through traffic minus ordinary) | **missed** in both directions | M11 B |
| H-M-13 (lifted edit) | **falsified** (0 of 68) | M12 |
| H-M-15 (cross-engine donors) | 24/68 was a **leak from the future** (later stages of the same chain) | RESEARCH_RECORD §6 |
| H-M-17 (lifting a borrowed atom onto rule sets) | **not supported** (0 of 33) | M12 §4b |
| Rule induction from probes (4 operators) | **failed** (0 holdout covers in 33), by identifiability | ledger row 10 |
| Joint search without decomposition | **failed** under the cap (0 of 5) | ledger row 11 |
| ACQ-1 seed-11 H prediction | **failed** (median 61 vs predicted 37) | RESEARCH_RECORD §6 |
| H-M-19, H-M-20 OOS | **inconclusive** (holdout 0.67 < 0.7; one range fix) | ledger rows 6–7 |
| Contrastive tightening (step 10) | **does not replicate** (2 of 5) | ledger row 7 |
| Pipeline R6 (c/p ranking) | **miss** | ledger row 21 |
| Theorist blind predictions, E pair | main miss on E2 wrong < 2 (P = 0.55); E3 wrong = 0 (0.65) missed | SCORING_POOLS_13_14_E |
| Theorist blind predictions, F pair | carry correct ≥ 2 (0.60) missed; wrong among admitted ≤ 0.1 (0.75) missed | SCORING_POOLS_15_16_F |
| H-T-12 (conformal adds value) | dropped | HYPOTHESIS_REGISTRY |

## 7. Negative experimental results (what did not work or showed no value)

- **The use-time guard has no net value** on E (cost 2 covers for 1 wrong removed) or F (0 wrong removed).
- **Active acquisition shows no gain** when H_eff ≈ 1/β (ACQ-1: 10 wins and 16 losses for A-pool against passive).
  The naive no-label planner ranks a ≥ 50%-pure candidate first on 1 of 30 tasks.
- **E-CUM gain is mostly frequency/base-rate reuse**, not task-specific structure (SELF ≈ SHUFFLED in the IE demo
  chain; IRRELEVANT was even cheaper).
- **Transfer track: concluded as an instrument limit**, not as a negative result on transfer
  (`theory/transfer/PHASE_F_REVIEW.md`). Cycle-2 transfer had no headroom (D-058): a ratio near 1 means no headroom,
  not no transfer.
- **V11 (no-reference floor) FAILED** on the earlier M3 generator: the gap kind's traffic share leaked (ledger 19b).
  `project_file_copies/BV11T_ROUND1_LEAK_ANALYSIS.md` identifies the carrier statistic.
- **H-COV inconclusive** (G0 32.7%; held-out specific coverage 3.8 to 11.5%). NTP fails the A6′.1 gate by 1.1 to 1.3
  bits (D-055).
- **The M11 point-estimate line** (+0.1 bits) is a coin flip at true D = 0 (it fails 0.29 to 0.42). The PI kept it
  as the rule and disclosed this.
- **Plan v2's H-CUM bars are underpowered**: "negative transfer ≤ 1.1" has power 0.10 to 0.29.

## 8. Prior art (all "mem" unless marked; never the basis of a novelty claim; novelty is claimed nowhere)

- Guessing and information: Arikan 1996 (guessing moments, Rényi-½); Massey 1994 (guessing and entropy); Fano and
  list-Fano; Le Cam; binary-KL data processing.
- Active learning and search: Dasgupta 2005; Nowak 2011 (generalized binary search); Golovin and Krause 2010/11
  (adaptive submodularity, EC²); Angluin L\* 1987; Lindley 1956 (expected information gain); Simon and Kadane 1975
  (optimal sequential search order).
- Learning theory: Gold 1967; Blumer, Ehrenfeucht, Haussler and Warmuth 1987 (Occam); Rissanen 1978 and Grünwald
  2007 (MDL); Baxter 2000; Pentina and Lampert 2014 (PAC-Bayes lifelong); Amit and Meir 2018; Wolpert and Macready
  1997 (no free lunch).
- Unseen mass and species: Good 1953 (Good–Turing); McAllester and Schapire 2000; Chao (lower bounds).
- Sequential testing: Ville (supermartingale inequality); Wald; e-processes and e-LOND (online FDR); Clopper–Pearson;
  McNemar and the exact sign test.
- Program synthesis and repair: DreamCoder (Ellis et al. 2021); Stitch (Bowers et al. 2023); Plotkin 1970
  (anti-unification); egg (Willsey et al. 2021); Prophet (Long and Rinard 2016); delta debugging (Zeller 2002);
  adaptor grammars (Johnson, Griffiths and Goldwater 2007).
- Causal and fault localisation: Pearl; PC (Spirtes et al.); Ochiai spectrum-based fault localisation; causal
  testing (Johnson, Brun and Meliou 2020).
- Self-reference: the Gödel machine (Schmidhuber 2003/09); tiling agents (Yudkowsky and Herreshoff 2013); Rice's
  theorem; Löb.
- Continual learning and negative transfer: EWC (Kirkpatrick et al. 2017); Rosenstein et al. 2005; Wang et al. 2019.
- Protocol reverse engineering and symbolic regression: Discoverer (Cui et al. 2007); Netzob; Schmidt and Lipson
  2009; AI Feynman; PySR.
- Search with priors: Levin 1973; OOPS (Schmidhuber 2004).
- Contracts and verification: `contracts/theory/PRIOR_ART_DEEPENED.md` (self-improving agents, test overfitting,
  adaptive holdout, translation validation, Cedar/Zelkova, Batfish, one patent search).
- Fuller lists: `theory/LITERATURE_REVIEW.md` and `contracts/theory/LITERATURE_AND_NOVELTY.md`.

## 9. Outstanding theoretical limitations

1. Most proofs are by hand and not machine-checked. Referees found errors in M01 to M06 (all fixed); later notes
   (M09 to M17) had lighter review.
2. Almost all prior art is cited from memory.
3. Bounds are stated for idealised models: uniform priors, independent near-misses, observable archetypes, i.i.d.
   tasks, exchangeable batches. Drift breaks the e-process (Thm 11 needs windowed re-freezing).
4. Rank cost and code length behave differently: mixture guarantees in code length do not transfer to ranks (M01 §5,
   Thm 9).
5. Every OOS result rests on a few pools (2 per amendment) and on the key holder's totals, often not recomputable from
   custody by the CF. The demo pool informed operator design and is never evidence.
6. The unseen-lineage structural term cannot be bounded statistically below about 10⁻². Certification rests on
   named assumptions (STRUCTURAL_COLLISION_BOUNDS).
7. "No gaps remain" is unprovable (Prop 5), and at E2E-1's n = 6 only counts, not rates, are licensed.
8. There is no theory yet for L3/L4 (new relation types, new acquisition methods). The bounds treat π(a*) = 0 as
   unrecoverable.

## 10. Dependencies between the mathematics and EDv0 / E2E-1

| EDv0 element | Mathematical basis | If the basis changed |
|---|---|---|
| Store-first round-robin interleave of the cold and K orders | Thm 9(c); HARMSTOP | the harm guarantee (≤ 1 bit, no false stop) is lost |
| Frequency-ordered library (default operator) | ledger rows 1–2, LIB_GAIN_BIMODALITY, Massey bound | ordering default |
| One-atom replacement (default) | H-M-18 OOS; identifiability bound (induction discontinued) | operator default |
| Host mask refit (default) | H-M-21; M14 probe counts (masks n ≥ 4; enums abstain) | refit guard thresholds |
| Jaccard order | Amendment B OOS | ordering default |
| Discontinued: rule induction, joint search, range atoms, uniform-null FP certificate, learned schedulers | §6 failures; M12 §4c; M15; H-M-20; F2 | — |
| Label-decomposed routing | M15 Prop 1 (sum vs product) | pipeline order |
| Economics gate (Hoeffding lower bound, named baseline, four quantities apart) | M17 terms, CPV lesson (#368), Codex Phase III formulas | `project_file_copies/ECONOMICS_GATE_SPEC.md` |
| Gate isolation (separate uid, read-only to the learner) | contracts Prop 6.1; Foundations L10; M05 W1 | Goodhart channel opens |
| One-bit gate feedback | contracts result 4; M03 ln T | certified bounds inflate |
| E2E-1: one superiority contrast, k of n as a count | NOTE_POWER_SMALL_N; Clopper–Pearson; sign test | prereg rewording |
| E2E-1 cost accounting (acquisition-free vs full) | `project_file_copies/E2E1_COST_ACCOUNTING_SECTION.md` | label wording |
| LLM-off condition in E2E-1 | Prop 4 (pretraining is a reference) | R-none confound |
| E2E-2 (natural, never-solved gap) | R4 misspecification (open), Prop 5 | needs Astra's work |
| Near-miss and use-time guards (flag-off) | use-time guard Claims 1–3; E/F results | stays off without new theory |

The engineering lanes own all of these elements. A change proposed by Astra enters through the PI, with the usual
independent verification and admission gate.

## 11. Recommended highest-priority research questions for Astra

These are ranked by expected effect on E2E-1 and E2E-2 and on the protocol-first objective.

1. **Out-of-space detection and expansion (R4 / H-M-04).** E2E-2 targets a never-solved gap. A typed "outside"
   outcome with a bounded false-"solved" rate, and an MDL-paid expansion schedule, is the largest missing piece. The
   tools to build on are Thm 6 (doubling) and the Levin cost 2^L.
2. **Acquiring new atom types (L3/L4) when π(a*) = 0.** Every working operator reuses atoms the host or library
   already holds. What is the least external information (queries, spec text) that identifies a new relation type?
   This relates to C-M-01 and R10.
3. **Resolve the D2 discrepancy** (−0.25 cost bits against +0.88 rank bits). Until then, the meaning of "cumulative
   knowledge beats placebo" is unclear.
4. **A use-time guard that can work at small |C_t|.** The current guard is either inert or costly. Is there a
   coupling assumption, or a different statistic, that bounds ρ_t at m < 16? If not, a proof that none exists.
5. **Value-aware economics.** Derive (or refute) the M17 retention rule, and a principled V and W, so that the
   economics gate's recurring-cost decision rests on more than an external formula.
6. **Small-n inference for end-to-end milestones.** Better designs than one paired sign test at n = 6, such as
   sequential or e-value designs across environments, or hierarchical pooling over families. This must respect the
   rule that the prereg stays with engineering.
7. **C-M-02 (self-certification of acceptance).** A formal statement would anchor the gate-isolation architecture.

## 12. Ground rules carried over

- Sealed pools, hidden gaps, keys and baseline prompts never enter this repository. Ask the key holder, through Lee
  and the PI, for aggregate releases only.
- Preregistered experiments (E-CUM rev 6, Amendment G and later, E2E-1) continue unchanged under engineering. Their
  preregistrations are not Astra's to edit. Proposals go through the PI, and the CF reviews them.
- Claude remains PI and engineering lead. It will check Astra's derivations independently and test them under
  frozen conditions before admission. No conclusion is accepted automatically.
