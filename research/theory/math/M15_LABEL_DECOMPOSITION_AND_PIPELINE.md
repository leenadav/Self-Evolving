# M15. Why label decomposition works, and one ordered repair pipeline (math lane, 30 Nov 2026)

Status: [T] elementary search and union-bound arguments; [N] demo measurements; prior art: factorised search over
independent components and the Simon–Kadane ordering of a sequential search (1975) are classical. The contribution
is only the conditions under which the demo's repair problems factor, and the routing they imply.

## 1. Setting

The engine is an ordered list of rules, one label per rule; a message gets the label of the first rule it satisfies.
A stage leaves training errors E. Write E_L for the errors whose blamed label is L (the true label for a false
negative, the returned label for a false positive). A *one-atom fix of L* replaces one atom of L's rule. Let M_L be
the number of candidates for L (library atoms × sites of L's rule) and r_L the rank of L's first clean fix.

## 2. When the repair problem factors

**Separability condition (S).** For labels L ≠ L', every candidate for L leaves the classification of every probe in
E_{L'} unchanged. This holds when (a) no probe of E_{L'} reaches L's rule before its own, or (b) the edit to L's rule
keeps rejecting those probes. Clean acceptance checks it exactly: a candidate is accepted for L only if its training
error set is a subset of E \ E_L, so it may not touch anything outside E_L.

**Proposition 1 (sum versus product).** Under (S), the per-label search finds a full training fix in
Σ_L r_L checks. A joint search that credits only a full training pass, enumerating label 1's candidates in the outer
loop, needs (r_1 − 1)·M_2 + r_2 checks for two labels, and in general on the order of Π r_L. *Proof sketch:* under (S)
a pair passes all of training iff each component is a clean fix of its label, so the first passing pair in
lexicographic order is (r_1-th of label 1, r_2-th of label 2). The per-label search accepts each component on its own
evidence, so the ranks add. ∎

**Identifiability is unchanged; computability is not.** By the union bound of M14, a spurious per-label fix is
accepted with probability at most M_L · p₁^{|E_L|} per label. A spurious joint fix is accepted with probability at most
Π M_L · p₁^{Σ|E_L|}. The bits needed and the bits supplied both add, so neither side is more identifiable. What
decomposition buys is the **partial credit**: a clean fix of one label is visible on its own. Without it the joint
search is blind until both are right, and the cost becomes a product. On demo, M_L ≈ 6,000 to 8,000 and the cap is
60,000 per label, so any joint search with r_1 > 9 or so is capped.

**When it fails.** (S) fails when two labels' errors are coupled. One example is a probe that must leave L's rule to
reach L''s. Another is a single atom shared by both rules where the true fix must change both identically: the
parallel-replacement case, which the demo did not need, because the two rules were edited separately with the same
atom. Then no clean per-label fix exists, and the per-label search abstains or stops.

## 3. Demo test (prereg PREREG_JOINT.md)

The per-label ranks of the 5 two-label length tasks, measured with lib_replace_d's candidate order:

| Task | r_1, M_2, r_2 | Sum Σr | Joint (r_1 − 1)·M_2 + r_2 |
|---|---|---|---|
| te253fe94fe1b | 35, 7,000, 40 | 75 | 238,040 |
| t3ec6f18d1272 | 191, 7,944, 191 | 382 | 1,509,551 |
| t68f9f1e7cf22 | 3,915, 6,937, 3,426 | 7,341 | ~27.1 million |
| td73e9e529efc | 5,473, 5,988, 5,474 | 10,947 | ~32.8 million |
| t614b4cf4bb72 | 6,399, 7,928, 7,313 | 13,712 | ~50.7 million |

Proposition 1 predicts that a joint search capped at 120,000 checks (twice the per-label cap) covers **none** of
them, while the per-label search covered all 5.

## 4. One ordered pipeline (design for an end-to-end amendment)

Measured on demo, per operator on its own input: p = covered / input, c = mean checks per input task.

| Operator | p | c | p/c (×10⁻⁴) | Holdout |
|---|---|---|---|---|
| host refit with mask, guarded (no library) | 6/18 = 0.33 of the open set (6/9 of false-negative tasks) | ≲ 100 | **≥ 33** | 6/6 |
| two-edit greedy (step 2) | 31/99 = 0.31 | 180 | 17 | 1.0 |
| single edit | 61/160 = 0.38 | 316 | 12 | 1.0 |
| contrastive tightening, equality only | 2/18 = 0.11 (2/9 of false-positive tasks) | ≲ 100 | ≥ 11 | 2/2 |
| lib_lib | 18/51 = 0.35 | 550 | 6.4 | 1.0 |
| lib_compose | 4/55 = 0.07 | 306 | 2.4 | 1.0 |
| templated replacement (tautology-free) | 8/25 = 0.32 | 1,707 | 1.9 | 1.0 |
| library append | 13/68 = 0.19 | 4,567 | 0.42 | 0.93 |
| label-decomposed replacement | 5/18 = 0.28 | 6,617 | 0.42 | 0.71 |
| one-atom replacement (similarity order) | 9/33 = 0.27 | 25,465 | 0.11 | 0.90 |

**Routing beats a fixed order.** The operators target different failure shapes, so the training anatomy (false
negatives only, false positives only, number of labels) is a near-free router, and the Simon–Kadane p/c order applies
*within* each branch:
1. single edit, then two-edit greedy (general and cheap);
2. anatomy of what is left;
3. false negatives: guarded host refit → label-decomposed replacement (several labels) or one-atom replacement in
   similarity order (one label) → templated replacement;
4. false positives: contrastive tightening (equality) → lib_lib → lib_compose → library append.

**Order also changes quality, not only cost.** An earlier operator can claim a task with a wrong fix that a later one
would get right. On demo, one-atom replacement's first training fix fails the holdout on t2e855136c1cc and
t1db603b0b542, while templated replacement (tautology-free) gets t2e855136c1cc right. So the reliable, cheap operators
(the guarded host refit, at holdout 1.0) go first, and holdout reliability is a second ordering key after p/c.

**Expected coverage.** On demo, the union of all steps is 151 of 160 (single 61, two-edit 31, library 13, compose 4,
lib_lib 18, replacement 8, templated 7, then exploratory +9). The ordered pipeline cannot cover more than the union.
Out of sample, the only fresh rates so far are A3's: one-atom replacement 0.28 and templated 0.13 of their inputs. A
pipeline amendment should predict per-branch rates from those and from B to E's results, not from demo.
