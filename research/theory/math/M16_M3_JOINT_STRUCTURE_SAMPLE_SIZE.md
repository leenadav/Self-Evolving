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

No novelty claim: this is the bias–variance trade-off of factorised versus joint categorical estimation (e.g.
Krichevsky–Trofimov / add-one redundancy ≈ (cells − 1)/2 · log n per sequence).
