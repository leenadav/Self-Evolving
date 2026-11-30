# PREREG_E_CUM rev 6.1 (DRAFT TEXT V2, not frozen, not for merge before Lee's answer and the CF's clearance): a structural tier for taskgen/2 and a descriptive H-CUM-2 on the rev 6 tier

Status: theorist draft v2, 30 Nov 2026, after the CF's early read of v1 (sha 3ccc622d; defects A to E). Rev 6 (`PREREG_E_CUM_REV6.md`, pre-fill d1afff21, #311) stays as it is; this text only adds. Nothing is frozen; every threshold is a proposal for the CF and Lee. The diff against rev 6 is the tier text and its V-tests only.

## 1. Why (pilot numbers, not blind, and uninformative)
M3 pilot chain A (IE, `SELECTION_chainA_E1.json`, sha256 1bdc25c6…1113; numbers not recomputed by the CF): N = 64 late tasks, development families. SELF − FRESH = −4.88 bits, matching the pilot's ORACLE arm (−4.85; an upper-bound arm, never in H-CUM). SELF − SHUFFLED (D2) = −0.253, se 0.225, sd 1.80, 1.1 se from 0; the pick used D2 as its criterion, so it is not evidence. With σ = 1.8 and N = 64 the minimum detectable D2 is 0.56 bit (independent) or 0.79 (DE 2); a 0.25-bit effect needs about 313 to 626 tasks (`theory/POWER_H_CUM_2_PILOT_M3.md`). **The pilot D2 is reported as uninformative.** Rev 6's chain shares primitives, which are mostly marginal information, so it cannot test joint structure.

## 2. Change, and what is a criterion change (defect C)
- **What rev 6 / rev 5 said.** H-CUM-2 (SELF cheaper than SHUFFLED) is read on every chain, gated on H-CUM supported, as a one-sided 95% verdict (UB < 0).
- **What 6.1 says.** (6.1-a) On the **rev 6 tier R** (the sharing chain), H-CUM-2 is **descriptive**: the report gives the D2 estimate and its 95% interval and reads "underpowered, not no effect" if the interval contains 0; it is not a verdict. **This is a criterion change** to rev 5's H-CUM-2 reading on tier R. (6.1-b) Tier S adds a second chain with its own **secondary** H-CUM-2 (below).
- **Why.** The pilot's σ and effect make tier R's H-CUM-2 power about 0.2 to 0.3 for 0.25 bit (§1), so a verdict would be mostly noise either way.
- **When decided.** Before any T draw, any rev 6 sealed T pool being generated, or any tier S seed; recorded by the commit time of this amendment and the key holder's attestation of that order.
- **Which reading is primary.** E-CUM's primary stays **H-CUM on tier R, unchanged**. H-CUM-2 on tier R is descriptive. **Tier S has no primary verdict**; its H-CUM-2 is secondary, final (an Inconclusive reading is final, no rerun), and **never pooled with tier R**.

## 3. Tier S: the generator (defect A, corrected)
**Why v1 was wrong.** For a binary Y, Δ_struct = I(Y; X_joint) − max_i I(Y; X_i) ≤ H(Y) ≤ 1 bit, so "median ≥ 1 bit" is unreachable except exactly, and a conjunction fails ε: for k = 2 AND of fair bits, P(Y = 1) = 1/4, H(Y) = 0.811, I(Y; X_i) = 0.311 and Δ = 0.5 (computed), far above ε = 0.05. **Fix.**
- **Y's alphabet is stated:** binary, **balanced** (P(Y = 1) within 0.45 to 0.55, so H(Y) ≥ 0.993 bit).
- **Targets are parity (XOR) of k features**, k ∈ {2, 3}, with the k features independent, uniform and flat (S-a). Then I(Y; X_i) = 0 exactly for every single feature (and for every proper subset when k = 3), and I(Y; X_joint) = H(Y). **Δ_struct = H(Y) − 0 ≈ 1 bit.** The design target is **Δ_struct ≥ 0.9 · H(Y) for every task, and max_i I(Y; X_i) ≤ 0.05 bit for every task, both computed exactly.**
- **Exact computation:** Δ_struct and max_i I(Y; X_i) are computed **exactly from the spec** (enumeration over the joint feature space, no plug-in estimate) by a **committed, hashed script**, with an **independent exact-enumeration recompute test** (a second implementation that must agree to 1e-9). The test fails if the median Δ_struct < 0.9 · H(Y) or any k = 2 task has max_i I(Y; X_i) > 0.05 bit. No sealed draw is read. A plug-in estimate on 200 fresh public tasks is a **sanity check only**, not a gate.
- **(S-a) flat or per-task-redrawn marginals; (S-c) atom names are not carried across tasks**: the rule is identifiable only through the joint, so a store can carry the rule's form but not an atom label.
- **Placebo family P0:** same flat marginals, **no interaction**: the target depends on one feature (Δ_struct = 0, exactly).
- **Non-degeneracy:** rev 5's 25% rule stays (§5).

## 4. SHUFFLED_S, per representation (defect D)
SHUFFLED_S preserves every marginal SELF's store holds and destroys the joint pairing; the audit asserts in code that each marginal it claims to preserve equals SELF's. Definition per representation (the IE confirms each against the K-builder):
- **kentries** (a list of entries, each a feature set and a rule): permute which features co-occur in an entry across entries, keeping each feature's count and each entry's size.
- **kjoint** (a joint table over feature tuples): replace the table by a random table with the **same row and column sums** (a seeded swap chain), which preserves all marginals and destroys the interaction.
- **plib** (a primitive library with counts): permute each primitive's applicability across primitives, keeping the primitive counts (as rev 5 does for representations 2 and 3).
- **Seed:** one seed per cycle, committed by hash by the key holder; the audit reproduces it with `--shuffle-seed` in the clean jail.
- **Builder step:** a named step of the K-builder, hash-frozen before the pilot.
- **Degeneracy rule:** a SHUFFLED_S build is **degenerate** if it equals SELF's store (a permutation fixed point). If more than **25%** of cycles are degenerate, the representation is ineligible for tier S (rev 5's rule, applied here).

## 5. Placebo, floors and one equivalence rule (defect B)
**One equivalence rule**, width reachable at the N and σ fixed now: σ = 1.8 bits, independence assumed (DE 1) for the public checks, **equivalence margin δ_eq = 0.60 bit** (the tier's powered floor, §6), a two one-sided 5% test: the 90% interval of the mean difference must lie inside ±0.60. **N = 128 paired tasks** for each check below. Arithmetic: se = 0.159, half-width 0.262, so the check passes when |mean| < 0.338; **P(pass | true difference 0) = 0.97**, P(pass | true 0.4) = 0.35, P(pass | true 0.6) = 0.05. At DE 2 it passes 0.69 / 0.22 / 0.05, which the draft states rather than hides. **The rule cannot exclude differences under about 0.4 bit; it detects ones of about 0.6 bit, the size the tier claims to see.** (v1's ±0.25 would need se ≈ 0.13 and a point estimate within 0.04, and is dropped.)
Applied to:
1. **P0:** D2 (SELF − SHUFFLED_S) on the placebo family must meet the equivalence rule. Fail ⇒ **tier S is void, not tuned**.
2. **Marginal floor:** a marginals-only reader (a fixed frequency table of single features, named and hashed) minus A0 (the no-store arm) on interaction-only tasks must meet the equivalence rule. Fail ⇒ tier S void. (The M3 generator **failed V11**, #297/#298; the floor is shown on taskgen/2, not assumed.)
3. **Rule-recovery reader:** a store-free reader given only a later task's shown engine and probes_train recovers the joint rule's identity no better than chance, with its **code hash recorded in the spec** and **chance level = the mean over tasks of 1 / (number of rules in V_S) or the best constant guess if higher**; fail rule as rev 6 (c)(i) (Wilson lower 95% bound above chance, n ≥ 200).
Public pre-draw checks: **at most 3 rounds**; **every public seed logged in `v12_seeds_used.jsonl`**; **no sealed seed and none of 2026120101 to 2026120104**; V_S's hash is recorded **after the last public round**; a failure means a **documented generator fix, never tuning of a threshold**. The dev run uses public seeds only. Tier S seeds are new and disjoint from rev 6's sealed pools.

## 6. H-CUM-2 on tier S (secondary, final)
Statistic as rev 5: D2_t = log2 cost_SELF − log2 cost_SHUFFLED_S on the same late tasks (cycles 3 and 4 of a K = 4, 32-per-cycle chain: N = 64), gated on H-CUM supported for this chain, one-sided 95%. **Inconclusive rule, fixed from N and σ:** at N = 64, σ = 1.8 the minimum detectable effect is 0.56 bit (DE 1) or 0.79 (DE 2); a result whose upper bound is not below 0 reads **Inconclusive, final**, with that MDE stated beside it, and **never "no joint structure"**. **Labelled a prior, not a result:** my expected true D2 on tier S is 0.5 to 0.8 bit (design Δ_struct ≈ 1 bit times SELF's share of what is available), so power is about 0.5 to 0.95; the tier is powered only for effects of at least about 0.6 bit.

## 7. What a tier S result would and would not mean
It shows whether the arm exploits joint structure when the generator guarantees it; it does not show that natural domains have exploitable joint structure. The two tiers are reported side by side, never pooled. Cost: a second chain of 128 tasks, a P0 chain and a marginal-floor set of 128 paired tasks each; P0 at K = 6 for N = 128 late tasks, or two P0 chains.

## 8. CF checklist (PI relay, 16:09Z)
(1) exact Δ_struct from a hashed script with an independent recompute test, no sealed draw read: §3. (2) marginals-only reader about A0 and P0 about 0, tolerance fixed before the draw, failure voids the tier: §5. (3) atom names not carried, rule identifiable only through the joint, SHUFFLED_S destroys it, 25% rule stays: §3, §4. (4) new seeds, none in `v12_seeds_used.jsonl` or 2026120101 to 2026120104, no overlap with rev 6 pools: §5. (5) diff vs rev 6 is the tier text and its V-tests only; N fixed from a stated σ and effect before the draw; the kentries pick is not evidence: §1, §6. (6) pilot D2 reported as uninformative: §1.
CF v1 defects: A §3; B §5; C §2; D §4; E §6 and §5.

## 9. Open points
(a) The per-representation SHUFFLED_S definitions in §4 are mine; the IE must confirm each against the real stores. (b) The P0 and floor N of 128 doubles the public check cost; the CF may lower N and widen δ_eq in the same ratio. (c) Parity targets make each task a hard XOR; the cost model must resolve it, so a public tier S dev run must precede the freeze, with a stated maximum of 3 rounds. (d) Lee's card: a new tier changes what the experiment can claim.
