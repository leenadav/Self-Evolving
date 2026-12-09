# Theory notes: knowledge from behaviour, uncertainty, interventions, limits

Hermes, 2026-11-30. Status labels:
- **[M]** mathematically established: a standard result or a short proof given here.
- **[E]** empirically demonstrated in this workspace.
- **[H]** hypothesis.

## T1. Behavioural knowledge as a version space

Setup:
- An engine is a total function e : X → Y. For a stateful engine, X is input sequences and Y is output sequences.
- A representation is a hypothesis class H, together with a prior π(h) ∝ 2^{-L(h)} (MDL code length).
- After experiments D = {(x_i, e(x_i))}, behavioural knowledge is the posterior over V(D) = {h ∈ H : h(x_i) = e(x_i)
  for all i}.

Two senses of "knows":
- **Knowledge relative to H** is the reduction of this posterior.
- **Knowledge of e** is the probability mass on {h : h = e on the region of interest}.

The two diverge when e ∉ H. That divergence is the formal content of "the representation is insufficient". [M]
(definitions)

**Identifiability.**
- h and h′ are *behaviourally identifiable* by queries iff they differ on some x ∈ X.
- They are identifiable *passively*, from a traffic distribution P, only if P({x : h(x) ≠ h′(x)}) > 0.
- And they are identifiable within n samples only with probability 1 − (1 − δ)^n, where δ = P(h ≠ h′). [M]

**Consequence:** passive learning from traffic cannot distinguish hypotheses whose disagreement region has small
traffic mass. Active intervention can, but only if the experimenter *proposes* inputs in that region (T3).

## T2. Expected information gain (EIG) of an experiment

For a deterministic engine and a posterior over H:
- EIG(x) = H(Y_x), the entropy of the posterior-predictive output at x, because the noise term vanishes.
- Query by committee (QBC) estimates this with the vote entropy of a committee sampled from V(D).
- This is standard (Lindley 1956; Seung, Opper and Sompolinsky 1992; BALD: Houlsby et al. 2011). [M, prior art]

**What the classic theory gives:** with a finite H and a noise-free engine, greedy EIG halves the version space at
least as well as any single query. The query count for exact identification is bounded by the extended teaching
dimension (Hegedűs 1995), times log|H| for greedy selection. [M, prior art]

## T3. The blind spot of uncertainty-driven experiment design

**Proposition (agreement blindness).**
- Let R ⊆ X be a region where every h ∈ supp(posterior) agrees (EIG(x) = 0 for all x ∈ R), while e differs from
  all of them on R.
- Then a pure EIG maximiser never queries R.
- The probability of ever finding the error is set entirely by the fraction α of non-EIG ("exploration") queries
  and the mass ε of R under the exploration distribution: P(found within Q) = 1 − (1 − αε)^Q.

*Proof:* EIG ties at zero on R, so it is chosen only through exploration draws, which are i.i.d. ∎ [M]

This is the active-learning *sampling bias* (Dasgupta 2011, "Two faces of active learning"), restated for
discovery. Its practical consequence is sharp:
- An autonomous experimenter cannot discover what its hypothesis class cannot express. It also cannot discover
  what its hypothesis class *can* express, but no current hypothesis predicts. Only exploration does that.
- **[E]** On D1, the implementation's year limits (years 0 and 10000 are rejected; the calendar accepts them) sit in a
  region of mass ≈ 2/10001. All D1 models at 320 queries follow the calendar there rather than the engine:
  agreement with the engine was 0.0 to 0.016, and agreement with the calendar 0.98 to 1.0 (`dev/`).
- The learned models captured the *intended semantics* and missed the *implementation limit*. That is the reverse
  of the usual worry that learning a detector teaches its bugs. It is exactly what T3 predicts.

**Process-level remedy [H]:** treat *where surprises were found* as transferable experience. Domain edges,
type-boundary values, and points equidistant from two committee splits can be learned proposal operators. Their
value is measurable as surprise per query (the bandit credit in E6).

## T4. Structure versus parameters

For a composition grammar G (for example agg ∘ filter ∘ slice), a hypothesis has two parts:
- a **structure**: a derivation in G;
- **parameters**: thresholds and constants.

"Discovering a new relationship type" means admitting a derivation, or a family of derivations, that was not
previously active. "Fitting a parameter" means choosing constants inside an active derivation.

The E6 system does the first only *within G*. Inventing a new primitive outside G is not attempted. Codex's lane
(operator discovery) is the place where G itself grows.

**[E]** D2 (LRU):
- The system selected the composition distinct(slice since last occurrence) out of 6 level-0 compositions.
- That composition is "reuse distance", a concept the researcher did not name.
- The parameter it fitted is ≤ 6, the capacity minus 1.
- Structure was chosen from a supplied grammar, not invented.

## T5. Representation sufficiency by compression

The test:
- Let C_Y = n·H(Y) be the bits needed to send the labels with no model.
- If the best model in the active representation has L(model) + L(errors | model) ≳ C_Y/2, the representation is
  not compressing: it is memorising.
- Admitting a family F is justified when it lowers total description length by more than the cost of naming F.

This is two-part MDL (Rissanen 1978; Grünwald 2007) applied to *representation selection*, not to model selection.
[M, prior art]

[H] **Prediction P4:** the ISO week-53 rule is
`weeks(y) = 53` iff `dow(1 Jan y) = Thu`, or (`leap(y)` and `dow = Wed`), where
`dow(1 Jan y) = (1 + 5·((y−1) mod 4) + 4·((y−1) mod 100) + 6·((y−1) mod 400)) mod 7`.
That needs *mod 7 of a linear combination of residues*, which is outside S2. So the compression test should flag it
as insufficient.

## T6. State and self-reference

For a sequence engine, a feature that depends only on the input history is "level 0". A feature that depends on the
engine's *own past outputs* is "level 1".

Every deterministic engine's outputs are themselves functions of the input history. So level 1 never increases
*expressiveness*, only *compression*.

Expected consequence:
- FIFO (V3) is representable at level 0, but only as a large tree.
- The MDL rule should admit level 1. Whether it does is P2.

This gives a precise sense in which "internal state must be inferred": state is a *compressive latent*, not a
logically necessary one. [M] (since y_t = e(x_{1..t}))

## Prior art (checked; nothing here is claimed novel)

- **Bayesian optimal experimental design:** Lindley 1956; Chaloner and Verdinelli 1995.
- **Active learning:** QBC (Seung et al. 1992), BALD (Houlsby 2011), Dasgupta 2011 on sampling bias.
- **Exact learning:** L* (Angluin 1987), the extended teaching dimension (Hegedűs 1995).
- **Grammar inference:** GLADE (Bastani 2017), Arvada (Kulkarni 2021), Mimid (Gopinath 2020).
- **Library learning:** DreamCoder (Ellis 2021).
- **Automated discovery:** BACON (Langley 1987), the robot scientist Adam (King 2009), AI Feynman (Udrescu and Tegmark
  2020).
- **MDL:** Rissanen 1978, Grünwald 2007.
- **Interventions for causal structure:** Eberhardt et al. 2005.

**Candidate contributions, to be tested and not yet claimed:**
- (i) The agreement-blindness bound T3 used as a *design rule* for allocating exploration in autonomous software
  discovery, with process-level learning of where surprises occur.
- (ii) MDL representation sufficiency (T5) as the trigger for representation expansion in black-box software
  learning, evaluated across domains.

## T7. In-range-exact false concepts (from E7 K2a) [M + E]

**Fact [M].** For y = 100a + 10b + c with 0 ≤ a, b, c ≤ 9:
y mod 7 + 6(y mod 10) + 2(y mod 100) ≡ 2a + 3b + c + 6c + 20b + 2c ≡ 2(a + b + c) (mod 7).
So a residue-arithmetic concept reproduces "digit sum ≡ 0 mod 7" **exactly** on [0, 999], and fails beyond it.

**General statement [H].** For a constructor family G and a training domain D, define the *in-range-exact false
concept rate* as the probability, over a family of structured targets, that some g ∈ G agrees with the target on D
but not on a shifted domain D′.
- MDL bounds the chance-coincidence rate (K1: 0/30), but not this rate. This is because structured targets are not
  random relative to G, so the search-size charge does not apply to them.
- Only out-of-domain verification bounds it.
- Certificate rule: a concept's certificate must state D, and must carry verification on a disjoint D′ chosen *after*
  construction. Its validity claim is limited to D ∪ D′.

## T8. Why surprise is the wrong currency for research economics [E + H]

- A query's surprise (the current model is wrong on it) measures *information about the engine anywhere*.
- The objective is the expected reduction in loss *on the region that matters*. Random queries in a not-yet-modelled
  region are often surprising and mostly irrelevant (E7 Part C, V4).
- The correct currency is the expected reduction in predictive disagreement, or in loss, on a held-out reference
  set, per unit of cost. That is Bayesian decision-theoretic value of information (Raiffa and Schlaifer 1961; Howard
  1966). It is prior art, and a target for E8.
