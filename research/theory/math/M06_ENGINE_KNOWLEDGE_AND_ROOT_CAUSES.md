# M06. What knowledge an engine contains, how to credit it in bits, and when root causes are well defined (Q-FL-34, Q-FL-36 rest)

Mathematical research lane (Opus), 2026-11-29, round 3. Status: proposal for the theorist, the M1 builder, the protocol falsifier and the PI. It changes no gate, criterion or permission. Labels as in `README.md`. It builds on M02 (identifiability) and M03 §4 (bits per source).

## 0. Answer first

1. **Knowledge is a relation between an engine and a target, not a property of the engine.** Any quantity computed from T alone takes the same value whether T is right everywhere (target T) or wrong everywhere (target β⁻¹∘T for a fixed-point-free relabelling β). The only exception is when the admissible targets exclude one of the two, which is exactly what a reference or a universal assumption (U1, U2) does. Any "knowledge in the engine" statement therefore names a target τ, or a reference class that stands in for it. [P]
2. **The canonical object, given a reference class, is the identifiable correct region.** c_*^R(τ) is the set of inputs where T agrees with every target the reference cannot distinguish from τ. It is the dual of M02's identifiable gap, and it is what can be certified as knowledge. **Under R-none it is empty**, unless the admissible targets themselves fix τ(x) at some inputs. U1 and U2 enlarge the identifiable *gap*, not the certified-correct region. This is "from the engine alone, only retention" in set form. [P]
3. **The bit measure needs a prior, and then it is the ordinary one.** With a prior w on targets, the engine's knowledge about τ is I(τ ; T) on average, or log₂ w(τ | T)/w(τ) pointwise. Sources are credited by chain-rule increments or Shapley values over the lattice (M03 §4). The prior-free alternative, algorithmic mutual information, is uncomputable. There is no canonical prior-free and computable measure. [P for the first; K for the uncomputability]
4. **Three levels, three different quantities.**
   - *Behavioural* knowledge is about τ (what T gets right).
   - *Structural* knowledge is about the fix (which code sites and edits matter). Code access is credited as H(δ* | black-box behaviour) − H(δ* | source), measurable by the code-ablation arm.
   - *Specification-level* knowledge is the part of the spec's decisive set that T satisfies.
   None is determined by the others. [P for the non-determination by counterexample]
5. **The supplied-bits audit has a manifest-only bound, in two forms.** On average over a declared model, a researcher file supplies at most its expected compressed length in bits. Prior-free, its algorithmic information about the target is at most its compressed length plus a constant. Either way, zero bytes supply zero bits, and that part is exact. Ablation gives the actual contribution, in a different unit (code-length saving), so the two are not directly comparable. Pretrained-model knowledge has no manifest bound; only contamination probes bear on it. [P for the bounds]
6. **Root causes are unique iff the closing family is intersection-closed.** For a fixed edit language, the site sets that can close a gap conservatively form an upward-closed family. If that family is non-empty, its minimal elements, the root causes, are unique iff the family is closed under intersection. When each input has alternative fixes, **finding a minimum root cause is NP-hard** (it contains minimum hitting set). With a unique minimal fix per input, the root cause is the union and the independent causes are the connected components of an overlap graph. [P]
7. **Counting.** Under unique per-input fixes, the number of distinct per-input root-cause site sets is a species count. No finite-sample upper confidence bound exists for it without a minimum-mass or tail assumption, though the mass of gap inputs whose cause was never seen is estimable (Good–Turing). [P for the reduction; K for the estimation facts]

## 1. Knowledge is relational [P]

**Proposition 1.** Let Φ be any functional of the engine T (its behaviour, its source, D), not depending on the target. Fix T and a fixed-point-free bijection β of Y; one exists whenever |Y| ≥ 2. Then T is correct everywhere for the target τ₁ = T and wrong everywhere for τ₂ = β⁻¹ ∘ T, while Φ(T) is the same number in both cases.

*Proof.* Immediate: Φ does not see τ. ∎

The statement is trivial, and that is its point. It has teeth only when both τ₁ and τ₂ are admissible. If β moves ⊥ or the crash and budget outcomes, τ₂ may violate U1 or U2, and then the universal assumptions distinguish the two. That is exactly how R-none identifies abstention gaps (M02 Corollary 1), and why U1 and U2 are references in disguise. **A statement of how much an engine "knows" must say about what, and a behaviour-only "knowledge score" that seems to need no reference has a prior about τ built into it.**

## 2. The canonical object given a reference [P]

Using M02's setting (admissible targets 𝒯, reference channel R, classes [τ]_R), define the **identifiable correct region**

c_*^R(τ) = {x : T(x) = τ′(x) for every τ′ ∈ [τ]_R}.

- It is the dual of the identifiable gap g_*^R(τ) = {x : T(x) ≠ τ′(x) ∀ τ′ ∈ [τ]_R}. The two are disjoint, and they need not cover X. The remainder is where the reference cannot say whether T is right: the **undetermined region** u^R.
- Theorem 1 of M02 applies verbatim: nothing outside c_*^R can be certified correct with error below ½ under a two-point prior.
- Combining references can only grow c_* and g_*, and shrink u. This needs only the inclusion of M02 Theorem 1(ii), not its independence condition.
- **Extracting knowledge** from an engine, relative to a reference, means estimating c_*^R and naming the code sites that implement it. Under R-none, [τ] = 𝒯, so c_* = {x : every admissible target takes one common value at x, and T(x) is that value}. With |Y| ≥ 2 and no admissible-set restriction that pins outputs, **c_* is empty**. U1 and U2 do not pin outputs; they only exclude ⊥ and crashes, which enlarges g_*. What remains from the engine alone is X \ g_* = c_* ∪ u, the inputs not shown wrong. Preserving T's behaviour there is a retention contract, not certified capability (theorist L1; DOMAIN_INDEPENDENCE_ASSESSMENT §3).

The **mass triple** (D(c_*), D(g_*), D(u)) is the reference-relative summary of what an engine knows. It is estimable at rate O(1/√n) from unlabelled samples whenever membership in each set can be decided per input, as for abstentions under U2 or decisive spec clauses.

## 3. Bits need a prior

**Definition.** Fix a joint law of (τ, T, Z₁, …, Z_k): a prior w on targets τ ∈ 𝒯 and a model of how the engine and the sources depend on τ. Treat the engine as an observation T = t. The engine's knowledge about τ is the pointwise information ι(τ ; t) = log₂ w(τ | t) − log₂ w(τ), with average I(τ ; T). A source Z (a file, a reference stream, a library) is credited, along a fixed order of sources, with the chain-rule increment I(τ ; Z | earlier sources). Without a natural order, use the Shapley value over the subset lattice. [Definition; P for the properties below]

Properties:
- The increments sum to the total, whatever the order. Leave-one-out drops do not (M03 Prop 6).
- The credit is invariant under injective recoding of Z. A lossy recoding can only lower it.
- A source whose content is a function of earlier sources gets zero chain-rule increment *in that order*. Its Shapley value need not be zero: duplicates split their joint credit.

**Proposition 2 (the prior-free candidate is uncomputable) [K].** The natural prior-free candidate is algorithmic mutual information, I_K(t : τ) = K(τ) − K(τ | t*), with K the prefix Kolmogorov complexity. It is defined only up to additive constants that depend on the universal machine, and it is not computable (Kolmogorov; Li and Vitányi). That one candidate fails does not prove that no canonical computable prior-free measure exists. My methodological conclusion [G]: any practical bit measure fixes a prior, or a model class with a prior, and inherits its arbitrariness. Fixing it before the run, by hash, is what makes the measure auditable.

**Proposition 3 (manifest-only bounds on supplied bits) [P, K].** Let F be any file E reads, and |F|_c its length in bits under a fixed uniquely decodable compressor chosen before the run.
- (a) *Average, under the declared model:* I(τ ; F | W) ≤ H(F) ≤ E|F|_c, for any other variables W.
- (b) *Pointwise, under the declared model:* ι(τ ; f) ≤ log₂ 1/P(F = f), where P is the model's marginal of F. This is **not** bounded by |f|_c unless the model's law of F is dominated by the compressor's induced prior 2^{−|f|_c}.
- (c) *Prior-free:* I_K(τ : f) ≤ K(f) + O(1) ≤ |f|_c + K(decompressor) + O(1).

*Proof.* (a) Mutual information is at most the entropy of either argument, and the expected length of a uniquely decodable code is at least the entropy. (b) w(τ | f) = w(τ)·P(f | τ)/P(f) ≤ w(τ)/P(f). (c) Standard properties of K [K]. ∎

**Consequence for the audit (Q-FL-40).** Sum the compressed lengths of all researcher-authored, target-specific files in the provenance manifest. That sum bounds the supplied information in the algorithmic sense of (c), up to a constant, and on average under any declared model by (a). **It is exactly zero when no such file exists**, which is the plan's invalidation rule stated as an inequality. Otherwise it is usually very loose: a 2 KB file gives a bound of about 16,000 bits, while it may matter for only a few bits of the fix. Ablation (M03 §4) measures the actual contribution as a code-length saving, a different quantity. Report both, but do not treat "ablation exceeds the bound" as a proved impossibility: the two are in different units. Pretrained knowledge in an internal model has no manifest bound; contamination probes are the only instrument, and they test recall, not information [G].

## 4. Three levels [P]

Fix the target τ, a reference R, and an edit language Δ with the true fix δ*.

| Level | Object | Quantity | Credited to code access as |
|---|---|---|---|
| Behavioural | T as a function on supp D | c_*^R, ι(τ ; T) | — (black-box queries give the same behaviour) |
| Structural | the program text of T: sites, dispatch, predicates | the information about δ* | H(δ* \| black-box access) − H(δ* \| source access) |
| Specification | Spec ∩ the decisive set (M02 §2.3) | D(c_*^S) | — |

**Proposition 4 (the levels are not determined by each other).**
- (a) Two programs with the same behaviour can need different fixes. Wrap the same wrong predicate in one site, or duplicate it at two sites. The behaviour is equal, but the minimal fix touches one site or two. Under a declared prior over programs and edits, this also changes H(δ* | black-box access) − H(δ* | source). The source fixes δ* in both programs, while black-box access leaves the site count and positions unknown.
- (b) Two programs with the same structure (the same dispatch graph, differing only in constants) can have different behavioural knowledge. One constant is right, the other wrong.
- (c) Spec-level knowledge can be high while behavioural knowledge on D is low: T satisfies every decisive clause, but D lives mostly in the under-specified region. ∎

**The structural term is what code access buys.** It is the information about *where and how* to edit, not about *what is right*. In M2 terms it is measured by the ablation "source vs executor-only" at fixed references. In M01 terms it lowers H(Y | X), and hence also the transfer ceiling (M01 Cor 4). Strong code reading leaves less room for accumulated knowledge.

## 5. Root causes (Q-FL-36)

Fix T, a gap g, and an edit language Δ in which each edit modifies a set of code sites. Let 𝒞(g) be the family of site sets S such that some edit confined to S closes g conservatively: it fixes every input of g and leaves π(T(x)) unchanged outside g. Assume edits may leave a site unchanged, so 𝒞 is **upward closed**. A **root cause** is a minimal element of 𝒞(g).

**Proposition 5 (uniqueness) [P].** Let 𝒞(g) be finite and non-empty. Then g has a unique root cause iff 𝒞(g) has a least element, and that holds iff 𝒞(g) is closed under pairwise intersection.

*Proof.* In a finite non-empty family, minimal elements exist, and a least element is the unique minimal one. Conversely, a unique minimal element L lies below every member: every member contains a minimal element, which must be L. So a unique root cause is least. If 𝒞 is intersection-closed, the intersection of all its members is in 𝒞 and is least. If 𝒞 has a least element L, then for S₁, S₂ ∈ 𝒞, S₁ ∩ S₂ ⊇ L. By upward closure (any edit confined to L is also confined to S₁ ∩ S₂), S₁ ∩ S₂ ∈ 𝒞. ∎ An unclosable gap (𝒞 empty) has no root cause in Δ at all.

*Typical failure:* the gap can be closed either in the parser or in the dispatcher. Then there are two minimal site sets and no least one. **Root cause is then defined only up to this choice.** Localisation scoring should accept any minimal element, or the key must list all of them. That is a design point for the protocol falsifier's G-KO keys: a knockout's "key region" should be the set of its minimal closers, not the deleted site alone.

**Proposition 6 (hardness) [P].** Suppose each gap input x has a set H_x of single sites, any one of which fixes x. Suppose also that edits at different sites compose and stay conservative, so that 𝒞(g) = {S : S ∩ H_x ≠ ∅ for every x ∈ g}. Suppose finally that every hypergraph {H_x} can arise, with 𝒞 given explicitly. Then finding a minimum-size root cause is NP-hard.

*Proof.* A minimum element of 𝒞 is a minimum hitting set of {H_x}. With |H_x| = 2 this is already minimum vertex cover, which is NP-hard (Karp 1972; Garey and Johnson, problem SP8 for the general hitting set). ∎

**Proposition 7 (well-defined case) [P].** Suppose g is finite, each gap input x has a *unique* minimal fixing site set s(x) (its fixing family is upward closed with least element s(x)), and edits combine for **every sub-family**: fixing any subset of inputs at their s(x) closes that subset conservatively. Then the root cause of g is ∪_{x∈g} s(x), and it is unique. Call two inputs linked when their site sets intersect. The **independent root causes** are the site unions over the connected components of that graph. They are unique and pairwise disjoint, and each closes its own sub-gap.

*Proof.* Every closer must fix each x, so it contains s(x). The union is therefore least, and it closes g by the combination hypothesis. The components are a canonical partition, their site unions are disjoint by construction, and each closes its sub-gap by the sub-family hypothesis. ∎

**Granularity.** Under a coarser edit language (whole functions as sites) whose fixes are images of the fine ones, components can merge. A coarse language can also admit new fixes, and then the change is not monotone. Under a finer language, components can split. The count of root causes is therefore a function of (g, Δ), never of g alone, as M02 §5 states. The plan should register the edit language with the count.

**Proposition 8 (counting) [P, K].** Under Proposition 7's assumptions, suppose gap inputs are sampled from D restricted to g and each sample is localised to its per-input site set s(x). Use s(x), not the component, as the species: components can merge later through unseen linking inputs, so component labels are not stable under sampling. The number of distinct s(x) values is then a species count. It is identifiable from the law in the limit, but no finite-sample upper confidence bound exists without a minimum-mass or tail assumption (two-world argument; theorist Prop 5). The mass of gap inputs in components never seen is estimable by Good–Turing: singletons over n, with deviation O(√(ln(1/δ)/n)) (McAllester and Schapire). The system can bound the gap mass it has not yet explained by a cause, but it cannot certify that no further root cause exists.

**Rankings (completing M02 §5).** With the mass triple of section 2 and the components of Proposition 7:
- Ranking components by identifiable mass D(g_* ∩ component) is estimable label-free on the U2 part.
- Ranking by cost to close needs M03's quantities per component.
- Ranking by closure probability needs a model of the constructor.
Only the first is reference-free. [P for the first; G for the others]

## 6. Measurable consequences and refutations

| Claim | Measurement | Refuted by |
|---|---|---|
| Relational knowledge (Prop 1) | A behaviour-only "knowledge score" used in the plan, checked against a relabelled engine | The score separates the two without a reference. That would mean a reference is hidden in the score. |
| Manifest bound (Prop 3) | Compressed sizes of researcher-authored target-specific files; zero means no supplied bits | A run with a zero sum whose ablations show a researcher-sourced contribution. That indicates an unlisted file or channel. |
| Structural level (Prop 4) | M2 ablation, source vs executor-only, at fixed references | No difference in coverage or code length. Then code access supplies no structural bits for this engine, which is itself a finding. |
| Root-cause uniqueness (Prop 5) | For each G-KO knockout, the falsifier enumerates the minimal closers within the edit language | — (a design check). Knockouts with several minimal closers need multi-region keys. |
| Counting (Prop 8) | Singleton components among localised gap samples | — (estimation only) |

## 7. Open questions

- **Q-M-13.** A computable surrogate for the structural term: H(δ* | source) under a declared generative model of edits, estimable from the constructor's own space artifacts.
- **Q-M-14.** Approximation of minimum root cause under Proposition 6, for example greedy hitting set within H(d) ≤ ln d + 1 of optimal, with d the largest number of gap inputs one site fixes. Also: whether real engines are closer to Proposition 7.

## References (recalled, not re-read in this session)

Li, M. and Vitányi, P. An Introduction to Kolmogorov Complexity and Its Applications. · Karp, R. (1972). Reducibility among combinatorial problems. · Garey, M. and Johnson, D. (1979). Computers and Intractability. · McAllester, D. and Schapire, R. (2000). On the convergence rate of Good–Turing estimators. COLT. · Shapley, L. (1953). A value for n-person games. · Theorist, EVOLUTION_MECHANISM_FOUNDATIONS_1.md, Prop 5 and L1.
