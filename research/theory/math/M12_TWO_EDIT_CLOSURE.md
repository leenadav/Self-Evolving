# M12. Closing the hypothesis space by graded composition: two edits at additive cost

Mathematical research lane (Opus), 2026-11-30, on my own initiative. Experiment: `research/rnd/two_edit/` (prereg `d3d35bd`, results `RESULTS_TWO_EDIT.md`). Public T demo pool only. Labels as in `README.md`.

## 0. Finding
1. **On T's public demo pool, a greedy second edit takes single-template coverage from 61 to 92 of 160 tasks, at 1.35 × the single-edit checks.** All 31 new fixes pass the holdout probes. All five preregistered predictions held. [N]
2. **Every two-edit fix repeats one edit kind at two sites.** The demo gaps are one change applied consistently, which points to a *lifted* edit primitive. [N, observation]

## 1. Why the cost is additive [T]
Let S₀ be the set of training disagreements, and let a fix be a pair (e₁, e₂).
- **Clean partial.** e₁ is a clean partial when it removes a non-empty part of S₀ and breaks no probe that T already gets right.
- **Separable gap.** The gap is separable when the fix splits as S₀ = A₁ ⊔ A₂, with each eᵢ repairing exactly Aᵢ and touching nothing else.
- **Proposition (greedy cost).**
  - On a separable gap, each eᵢ is a clean partial of the original engine. After applying e₁, e₂ is a full fix of the edited engine.
  - So a greedy step that applies some clean partial and then searches once more finds a full fix in ≤ N₁ + N₂ checks, against N₁·N₂ exhaustively, **provided the partial it picks first is one of the eᵢ**.
  - With B partials tried in rank order, the cost is ≤ N₁ + B·N₂.
- **Measured.** The top-ranked partial was the right first edit on all 31 closed tasks, so B = 1 sufficed.
- **Limit.** A gap is not separable when the edits interact, that is, when neither edit alone is clean. An example is two overlapping rules, where fixing one alone mislabels probes the other now catches. The 52 tasks with no clean partial are candidates for that case. Greedy composition cannot reach them, and a joint or lifted step is needed.

This is forward stepwise selection under a monotone, graded score (cf. greedy set cover and stepwise regression; prior art "mem"). The contribution is the separability condition and the measurement here, not the method.

## 2. Consequences
- **For the M2 space (Lee's "spaces, not templates").** Composition by graded steps is the cheapest extension of the space found so far. It is additive in cost, uses only the training gate, and showed no holdout overfitting here. It should be a space operator in M2, with the partial ranking as the proposer.
- **For E-CUM on T.** E-CUM's frozen rev-1 space covers about 38 % of demo tasks. A composition operator would raise in-space coverage to about 58 %. That changes E-CUM's supply arithmetic (K from the pilot's accept rate), and it is a decision for the PI and theorist, not a silent change.
- **Next primitive, prediction [P].** A lifted edit applies one (kind, value rule, offset) to every site of the same form, as a single candidate. It is predicted to recover the 31 two-edit fixes at single-edit cost. It is also predicted to reach a few of the 52 tasks without a clean partial, where the two sites must change together. This needs its own prereg.

## 2b. The first edit predicts the second (post hoc, descriptive) [N]
On the 31 closed tasks, the second edit's rank in step 2 was recomputed with one change to the order: candidates that share the first edit's (kind, value rule, offset) go first, then those that share its kind, then the rest in space order.
- The median rank falls from 282 to 5, out of a median 330 candidates. The mean gain is 5.6 bits per task, and no task got worse.
- The rule was chosen after seeing the same-kind pattern, so this is not evidence. It is a **within-task, self-acquired prior**: an accepted partial edit is knowledge about the rest of the gap.
- An out-of-sample test must use fresh pools. Under the contract falsifier's contamination rule, sealed 1 and 2 count as seen for operators built from this result.

## 3. Limits
- The coverage is in-sample: grammar rev 1 was tuned on this pool. Sealed-pool coverage is for the key holder.
- Holdout probes are a finite check. 31 of 31 passing bounds the holdout failure rate at about 9 % at 95 % (rule of three), not at zero.

## 4. Beyond rev 1: what closes the remaining gaps (30 Nov, demo pool, all preregistered) [N]

There were 68 tasks open after greedy closure. Operators within rev 1 fail:
- lifted pairs close 0 (H-M-13 falsified);
- net-greedy, which allows intermediate harm, closes 1.

Operators that bring in code from other engines:

| Donors | Covered | From the own chain | Holdout |
|---|---|---|---|
| any engine, chain-mates first (any stage) | 24 | 22 | 0.83 |
| earlier stages of the own chain, then other chains | 13 | 0 | 0.93 |
| own repaired engines of earlier stages only | 0 | 0 | — |
| other chains only (library), plain order | 13 | — | 0.93 |
| other chains only (library), frequency order | 13 | — | 0.93 |

**Proposition (informal, [T]).** Let the stage-k oracle extend the stage-(k−1) oracle by a new rule R_k, and let the
stage-k engine omit or corrupt R_k. Then no material from stages below k contains R_k, raw or repaired. Only stages
above k do, because they extend the stage-k oracle. Any gain from the same chain is therefore a leak from the
future, unless R_k is built from primitives that occur elsewhere. The demo data match this exactly: 0 past-chain
covers, and 11 covers that only later stages give.

**Why the frequency prior works.** A primitive shared by many unrelated tasks (a checksum, an XOR fold) is, under
any generator that composes tasks from a primitive vocabulary, more likely to be the missing piece of a new task
than a primitive seen once. Ordering by cross-task count is then a Bayes order under a Dirichlet-multinomial prior
over the vocabulary, the same argument as M11's K-prior, applied one layer down. Measured: 3.36 bits median, better
on 13 of 13, no coverage lost.

**Consequence for the store.** The cumulative layer that transfers on this pool is a **primitive vocabulary with
cross-task counts**, not a history of one's own repairs. The E-CUM harness must keep stage k+1 material out of
stage k's view. The IE's store rule covers this. The chain assembly and the start listing must check it too.
Out of sample: `rnd/two_edit/PREREG_LIBRARY_SEALED.md` (fresh pools 5 and 6, blind).

## 4b. The coverage ladder and the shape of what transfers (30 Nov, demo pool, all preregistered) [N]

Each step runs on the tasks the steps before it left open. Covered means train and holdout.

| Operator (cumulative) | Covered of 160 | New covers | Holdout of new |
|---|---|---|---|
| single rev-1 edit | 61 | 61 | — |
| greedy two rev-1 edits | 92 | 31 | — |
| cross-chain library atom or rule | 105 | 13 | 13/14 |
| library edit, then a rev-1 edit | 109 | 4 | 4/4 |
| two library edits | 127 | 18 | 18/18 |

**The lifted edit is real, at the primitive level.** H-M-13 (one rev-1 edit copied to sibling sites) closed 0 of 68.
Two library edits close 18 of 51, and every one of the 18 is the same borrowed trailer-check atom (a byte sum, 12, or
an XOR fold, 6) appended to two sibling rules. Read as a statement about the generator: the missing stage rule is
often a message-wide integrity constraint, which every rule of the stage must carry. Its natural representation is
one primitive quantified over the rules, `∀r ∈ siblings: r ∧ trailer(k)`, not two independent edits. A hypothesis
space with a "for all sibling rules" lift over a library primitive would find these 18 at the cost of one edit (about
log2 of the number of primitives times the number of sibling classes), not at the cost of two. This is the first
measured case where the right abstraction is a **quantifier over sites**, not a larger edit budget.

**How much library is needed.** On nested random libraries of k other-chain tasks the coverage is 2, 7, 10, 13 and 13
for k = 5, 10, 20, 40 and 80 (RESULTS_LIBRARY_CURVE.md). It saturates at about 40 tasks, the same order as the lane's
≥ 30-task bound for detecting self-improvement. The median rank of the fix *falls* from 619 to 108 between k = 20
and 40 while the candidate set doubles: the frequency counts become informative only once a primitive has been seen
in several chains. Under the Dirichlet-multinomial reading this is the point where the posterior over the vocabulary
stops being dominated by the prior.

**Concentration caveat.** 18 of the 18 two-library-edit covers fall in two primitive families. The out-of-sample rev
2.1 prereg (PREREG_LIBRARY_SEALED.md §7.3) reports the same family split on pools 5 and 6, so that a replication
by one family alone is visible as such.

**Against chance, not just against the plain order** (RESULTS_LIB_NULL.md). On each of the 14 library-covered tasks
exactly one of about 5,000 borrowed edits passes training. The frequency order beats the exact uniform expectation
on 14 of 14, by a median 5.0 bits (key AUC 0.985). The one fix it ranks worse than chance uses a primitive held by a
single other chain, and it is the only one that fails the holdout.

## 4c. Primitive discovery from probes: an identifiability bound (30 Nov) [T + N]

Of the 33 demo tasks the whole ladder leaves open, 8 need a whole rule that only a later stage of the own chain holds.
Three preregistered induction operators build the rule from the task's own training probes instead:
- constant bytes: 0 of 33 covered;
- plus bit masks, ranges and relations: 21 fit training, 0 holdout;
- plus borrowed relational primitives: 22 fit training, 0 holdout.
The last one selects real atoms of the hidden rules. These are **borrowed** relations: the length field
`_u8(m, 1) & 127 == len(m) - 5` is a library atom from another chain, not one induction discovered. It still never generalises. The reason is identifiability, not search.

**Setting.** The target rule is a conjunction of k atoms. The generator plants near-miss negatives: each one
violates exactly one atom, and atom i is violated with probability q_i. A learner sees n training near-misses for
the label.

**Proposition (informal).** Atom i is identifiable from the training negatives only if some training near-miss
violates it. This happens with probability 1 − (1 − q_i)^n.
- A minimal-consistent learner keeps exactly the identified atoms. Its holdout false-positive probability is
  1 − Π_i [1 − 1{i unseen} · (1 − (1 − q_i)^{n_h})] over n_h holdout near-misses.
- With uniform q_i = 1/k, identifying all k atoms with probability 1 − δ needs n ≈ k ln(k/δ) near-misses. This is
  the coupon collector. For k = 8 and δ = 0.1 that is about 35.
- Skewed q_i make it worse: the requirement is set by min q_i.
- A maximal (specific) learner avoids false positives. It pays false negatives for every incidental constant whose
  values the positives do not vary. That needs about log2(256) / H(field) positives per free field.

**Measured** (RESULTS_RULE_INDUCE3.md, the leaked rules used for scoring only): jasper, eskar and vale have 14, 26 and
24 training near-misses for 8, 7 and 8 atoms. The counts are skewed: 2 or 3 atoms per task have none, and the holdout
has a near-miss on one of those atoms in every case. This matches the proposition.

**Consequence.** From probes alone, at these sample sizes, discovering a new rule is not identifiable. The
missing information is an inductive bias over atom **types**. Examples: "a length field relates a header field to
len(m)" and "flags live in bit fields". Such a bias must come from the host, which is directive item 1 (host
knowledge), or from other tasks as a type prior. It must not come from more search. This is the formal reason the
library helps and raw induction does not. It also sets the target for M1: extract a prior over atom types, not
atoms.

## 4d. The gap was a too-strict atom: replacement closes 8 more (30 Nov, exploratory) [N]

The §4c bound concerns building a rule from probes. The 8 "whole-rule" tasks turn out not to need one.
- **The host already holds the rule.** 58 of the hidden rules' 66 atoms are verbatim in the host. Exactly one atom
  per rule differs, and it differs by being too strict. For example, a length byte gains a flag bit:
  `_u8(m, 1) == len(m) - 5` becomes `_u8(m, 1) & 127 == len(m) - 5`.
- **Replacing one atom by a library atom covers 8 of 33, with holdout 0.80** (RESULTS_LIB_REPLACE.md, exploratory).
  Demo coverage rises from 127 to 135 of 160.
- **The stage generator seems to evolve a protocol** by generalising a field, not by adding rules. That is the move
  that append-only operators cannot make.
- **For M2:** the space constructor needs a replace operator over borrowed atoms, ordered by the frequency prior.
- **For the identifiability argument:** the host supplies k − 1 of the k atoms, so the probes must identify only one
  atom, not k. This is why replacement generalises where induction did not.

**Templated replacement** (RESULTS_LIB_REPLACE_T.md, exploratory). Borrowing a relational *form* and re-instantiating
its offsets from the host's own atom covers 7 of the remaining 25, with holdout 7/8. All 7 use one form, a nibble
relation between two header fields. Demo coverage is now **142 of 160**. The unit of transfer is the atom's type
(form with free offsets), and the host chooses the constants. That is the constructive side of the §4c bound.

## 4e. Census of the demo gaps and an operator schedule (30 Nov, descriptive) [N + known T]

**Census of the 160 demo tasks**, by the first operator that covers each task, in the order the ladder ran:

| Operator | Tasks | By stage 1/2/3/4 |
|---|---|---|
| single rev-1 edit | 61 | 14/16/15/16 |
| greedy two rev-1 edits | 31 | 7/5/9/10 |
| library append | 13 | 3/5/3/2 |
| library then rev-1 | 4 | 1/2/0/1 |
| two library appends | 18 | 5/3/6/4 |
| library replace | 8 | 1/2/3/2 |
| templated replace | 7 | 2/1/2/2 |
| still open | 18 | **7**/6/2/3 |

**Cost and yield per operator** (each on the tasks still open when it ran; cost = mean checks per task, success or
not):

| Operator | Input | p (covered / input) | Mean cost | p / cost (×10⁴) |
|---|---|---|---|---|
| greedy two | 99 | 0.31 | 180 | 17.4 |
| single | 160 | 0.38 | 316 | 12.1 |
| two library appends | 51 | 0.35 | 551 | 6.4 |
| library then rev-1 | 55 | 0.07 | 306 | 2.4 |
| templated replace (relational forms) | 25 | 0.28 | 1,718 | 1.6 |
| library append (both orders) | 68 | 0.19 | 4,567 | 0.42 |
| library replace (all atoms, verbatim) | 33 | 0.24 | 28,052 | 0.09 |

**Schedule.** For independent alternatives with success probability p_i and cost c_i, the expected cost to the
first success is minimised by trying them in decreasing p_i / c_i. This is the classical sequential-search ordering
result of Simon and Kadane (1975). It was checked against free summaries:
[Geiger and Dechter](https://dang.cs.technion.ac.il/conf_papers/GeigerB91.pdf) and
[IJCAI 1983](https://ijcai.org/proceedings/1983/191). Mitten (1960) is listed as earlier work and was not checked.
Geiger and Dechter also show that when one attempt changes the others, a static order is no longer optimal and
dynamic strategies are needed. The
alternatives here are not independent, and each p is conditional on the earlier steps. The table is therefore a
heuristic for M2's operator scheduler, not a theorem about it.

Two readings:
1. **Restricting to relational forms makes replacement about 16 times cheaper at the same yield.** Templated replace
   uses only relational forms; verbatim replace uses every atom. An M2 replace operator should draw from the
   relational part of the library first.
2. **The open tasks concentrate in stage 1** (7 of 18). A stage-1 task has no earlier stage of its own chain, but
   neither does any operator here use one. The likelier reason is the stage-1 generator's vocabulary. This is
   post hoc, and n = 18.

**Similarity order (RESULTS_LIB_REPLACE_SIM.md, exploratory).** For replacement, ranking (site, borrowed atom) pairs by
the borrowed atom's likeness to the host atom it replaces saves a median 4.0 bits over the frequency order. It also
covers one more task (9 of 33, holdout 0.90). The site order alone saves nothing (RESULTS_LIB_REPLACE_S.md). The prior
that pays is host knowledge applied to the library dimension: **the atom that went wrong tells you which borrowed atom
should replace it.**

## 4f. Label decomposition and contrastive tightening (30 Nov, exploratory) [N + known T]

A training-only anatomy of the 18 tasks still open (`rnd/two_edit/open_anatomy.py`, `open_block.py`) splits them
cleanly: 9 have only false negatives, 9 only false positives, and none confuses one label for another.

**False negatives: the search factors by label.** In 5 tasks the missed probes of two labels are each blocked by
exactly one atom, the same length relation, in each label's own rule. A one-site replacement cannot fix both, and a
joint two-site search costs the product of two library sweeps (about 10^7 checks here). If each per-label fix is
*clean* (it removes that label's errors and adds none), fixes for different labels compose, so the cost is the sum.
Label-decomposed replacement covered all 5, at 75 to 13,712 checks (`RESULTS_LIB_REPLACE_D.md`). Four of the five
use a masked length field, the family Amendment A already names. Factorising a search over independent components is
classical; the finding is only that the demo's two-rule gaps have that shape (H-M-19).

**False positives: training identifies a stricter atom, but the atom's type matters.** No library operator fixes a
rule that says its label too often. Over simple byte atoms (equality, a set of at most 3 values, the tightest range)
the number consistent with a label's correct probes and its false positives is 0 or 1 for every label, not the large
version space §4c would suggest for 2 to 7 near-misses: the grammar is narrow and the positives are many. Appending
the unique atom, and abstaining otherwise, covered 2 of 4 attempted. Both equality atoms pass the holdout; both
ranges `0 <= _u8(m, o) <= 4` fail. The tightest range estimates a field's support from its sample extremes, which is
biased inward: for n uniform draws the expected uncovered share of the support is 2/(n+1), and a field whose values
are counts is often far from uniform. This is the classical support-estimation ("German tank") problem; the unbiased
estimate of a discrete uniform maximum is m + m/n − 1 (Goodman 1952) [known T, not checked against a free copy].
Identifiability by count is therefore necessary but not sufficient: each atom type carries a different amount of
evidence per probe (H-M-20, for a fresh pool).

**What the 5 abstaining false-positive tasks lack (descriptive, training probes only).** For each of their labels, no
byte, nibble, 16-bit field or last-bytes position takes at most 8 values on the correct probes while excluding every
false positive, and the false positives have lengths inside the positives' range. Among simple relations (byte
equality, byte differences, length minus a byte, prefix and suffix xor or sum checks), exactly one task has a
consistent atom: tece2bc2f6c1f, whose correct `alder` probes all have xor of the whole message equal to 179 (a
seeded xor checksum) and whose 7 false positives do not. The other 4 need a stricter atom outside every grammar
tried here, probably structure-level (variable positions). This is the measured frontier of **primitive discovery**
on the demo: what remains is not a borrowed atom, a constant or a tightening, but a new relation.
