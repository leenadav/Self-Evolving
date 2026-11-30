# M16. Why a joint store adds about nothing over kentries on M3: first-order vs joint structure at chain sample sizes

Math lane, 30 Nov 2026. **Exploratory.** Computed from the public M3 development tables only
(`engineering/m3_generator/generate.condition_tables`). No task was drawn, and no sealed table, pool or key was read.
Code: `rnd/taskgen2/m3_structure.py` (`--self-test`, the default table, `--finite`).

## Question
The gate controls (`baselines/agent_authored/gate_controls/RESULTS_GATE_CONTROLS.md`) measure SELF(kentries/1) −
FREQ-FLAT = 0.71 bits. They read that as key-conditioning, with no joint interaction separated: kjoint and plib differ
from kentries by −0.04 and +0.05. How much joint structure do the tables contain, and why does a joint store not show it?

## Decomposition (log-loss bits, exact on the development tables)
K is the key and R = (A, V) = (kind, vrule) ~ P_K. Then:
- first-order key conditioning = I(A;K) + I(V;K);
- joint beyond first order = I(A;V|K) = H(A|K) + H(V|K) − H(R|K), which is what a joint store can add over a per-slot one.

| cond | H(R\|K) | first-order key gain | joint beyond first order |
|---|---|---|---|
| E1 | 2.100 | 1.846 | 0.560 |
| E2 | 2.048 | 1.756 | 0.535 |
| E3 | 1.953 | 2.059 | 0.286 |
| E4 | 1.503 | 1.335 | 0.368 |
| E5 | 2.048 | 1.794 | 0.708 |

So the tables do hold joint structure, 0.29 to 0.71 bits per task, beyond the key-conditioned slot marginals. Without
a sample-size argument, "no joint structure on M3" would be wrong.

## At chain sample sizes the joint store is predicted to lose
The gate's chain stores hold the true fixes of earlier stages: 10, 20 or 30 fixes over 8 keys, which is 1 to 8 per
key. `--finite` simulates add-one stores built from n draws of the same condition's table, 200 reps, seed 20261130.
It reports the expected log-loss gain of each step:

| cond | n=10 joint−first | n=30 | n=100 | n=300 | n=1000 |
|---|---|---|---|---|---|
| E1 | −0.08 | −0.07 | +0.14 | +0.38 | +0.51 |
| E2 | −0.09 | −0.09 | +0.11 | +0.34 | +0.48 |
| E3 | −0.29 | −0.35 | −0.16 | +0.09 | +0.23 |
| E4 | −0.22 | −0.24 | −0.08 | +0.09 | +0.17 |
| E5 | −0.03 | +0.08 | +0.38 | +0.59 | +0.68 |

First-order over flat at n = 10 to 30 is 0.12 to 0.72 (E1 to E3, E5). E4 is negative at n ≤ 30 (−0.46 to −0.13),
because its rows put 0.6 on the cold-favoured recipe, which a flat store already captures.

**Reading.** On E1 to E4, the conditions the gate and the decomposition use, a joint store at n ≤ 30 costs 0.07 to 0.35 bits against a first-order one. E5 is about even: −0.03 at n = 10, +0.01 at 20 and +0.08 at 30. Its 18 to 24 cells per key
cannot be estimated from a few fixes per key, and the estimation cost exceeds the structure. The break-even is near
n ≈ 100 for E1, E2 and E5, and 200 to 300 for E3 and E4. So the gate's near-zero kjoint/plib increments over kentries
(−0.04 and +0.05) are consistent in order of magnitude with this prediction, and with a near-zero increment. The
measure differs (rank bits vs log-loss), and the predicted −0.07 to −0.35 is larger than observed. They are not
evidence that joint structure is absent.

**Not answered here.** The pilot's D2 = SELF − SHUFFLED permutes the key across entries and keeps (kind, vrule, off)
together. It therefore measures the site-to-edit pairing, which is first-order key conditioning (1.3 to 2.1 bits in the
table above), not I(A;V|K). Why the pilot's D2 (cost bits, n = 64, se 0.22) is much smaller than the gate's
SELF − SHUFFLED (0.88 rank bits, 360 tasks) stays open, and M16 says nothing about it (CF review of #355).

## Limits
- Log-loss of add-one stores on the generator's own distribution is not the gate's rank-based log2(COLD rank / cost).
  The reference here is uniform over plantable recipes, not COLD, and the production interleave and guard are not
  modelled. The numbers predict sign and order of magnitude only.
- Within-condition stores only. E-CUM transfer across conditions (changed tables) would cost a joint store more, not
  less.
- Development tables only. The sealed tables have the same form (spec 4.3) but other values.

## Consequences (proposals, nothing changed)
1. A decisive test of joint learning on M3 needs stores of about 100 to 300 fixes per chain, or a store whose cell
   count grows with the data (back-off from joint to first order, e.g. a Dirichlet hierarchy). The second is a design
   choice for the IE and Theorist, not a result.
2. For taskgen/2 tier S, keep the cells per key small and the per-slot marginals flat (Δ_struct ≥ 1 bit, #349/#350).
   The joint effect can then show at the chain sizes we actually run.
3. Testable prediction on public dev data: a kjoint arm with n ≥ 300 fixes from the same condition beats kentries on
   E1, E2 and E5. A preregistration is needed before any such run counts.

## Addendum (PI's question): what n does a back-off store need to beat kentries?
Back-off store: q(r|k) ∝ c(k,r) + α · first(r|k). This is a Dirichlet prior centred on the normalised first-order
store, with α from {1, 3, 10, 30} (`--finite … --backoff 1,3,10,30`, the same 200 reps and seed).

Part of a back-off's gain over add-one first-order is sharpening, not joint information. To separate the two, the
control replaces c(k,a,v) by its first-order expectation c(k,a)·c(k,v)/c(k), keeping α the same. That control has the
same sharpening and first-order information and no joint information. **Joint-specific gain = control − back-off**, in
log-loss bits:

| cond | α | n=10 | n=20 | n=30 | n=100 | n=300 |
|---|---|---|---|---|---|---|
| E1 | 1 | +0.13 | +0.23 | +0.30 | +0.37 | +0.33 |
| E1 | 3 | +0.11 | +0.22 | +0.29 | +0.40 | +0.40 |
| E2 | 3 | +0.11 | +0.22 | +0.29 | +0.38 | +0.37 |
| E3 | 3 | +0.02 | +0.04 | +0.07 | +0.13 | +0.13 |
| E4 | 3 | +0.02 | +0.05 | +0.07 | +0.13 | +0.14 |
| E5 | 3 | +0.23 | +0.40 | +0.50 | +0.57 | +0.55 |

At the four tested α (1, 3, 10, 30) the joint-specific gain is non-negative at every n here. A larger α gives less at
small n and about the same at large n; at α = 30 and n = 10 it is small (E1 0.039, E5 0.081). α = 3 in the table was
picked from the grid after seeing it, not fixed in advance.

**What these numbers are.** Expected log-loss against the known development tables. Both arms are plug-in estimates of
the same table from simulated draws. This is not a measurement on tasks, and the ranking and interleave are not modelled.

**Reading.**
- **Size needed:** within this model and these tables, a back-off store needs no extra data. Its joint-specific gain is
  already positive at the chain sizes, n = 10 to 30. On E1, E2 and E5 it is +0.11 to +0.50 bits at α = 3, and +0.077
  to +0.52 for α = 1 to 10. On E3 and E4 it is small, +0.02 to +0.07 at α = 3, rising to about +0.13 at n ≥ 100.
- **Contrast with the raw joint store:** on E1 to E4 that store loses 0.07 to 0.35 bits until n ≈ 100 to 300. On E5 it
  runs −0.027 to +0.084 at n ≤ 30, so it does not lose there. Within this model and these tables, the difference is in
  how the joint cells are estimated, not in the information available; that is not shown for tasks or sealed tables.
- **Against kentries itself:** the add-one first-order store, the back-off with α = 3 gains +0.23 to +0.66 at n ≤ 30.
  Most of that is sharpening, which kentries' own smoothing may already have or lack, so this number is not a claim
  about the production scorer.

**Prediction for a preregistration (not run).** On public M3 dev chains (E1, E2, E5, stores of 10 to 30 fixes),
compare a back-off arm with the same arm on independence-expected counts. α must be fixed fresh in that prereg (α = 3
here was chosen after seeing the grid). The back-off arm should win by roughly 0.1 to 0.5 log-loss bits per task; on
the rank scale the effect is expected to be smaller. **Unchecked:** the rank-scale effect of 0.1 to 0.3 and the power
figure that follows from it are guesses, not computed. With σ ≈ 1.5 to 1.8 rank bits per task they would give N ≈ 150
to 2000 tasks paired (M13 / the earlier power note). The run is cheap and no-LLM, but it counts only once preregistered.

No novelty claim: this is the bias–variance trade-off of factorised versus joint categorical estimation (e.g.
Krichevsky–Trofimov / add-one redundancy ≈ (cells − 1)/2 · log n per sequence).
