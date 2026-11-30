# Preregistration: back-off store vs its independence control on public M3 dev chains

Math lane, 30 Nov 2026. **DRAFT for CF review. Nothing has been run on seeds 61 to 66.** This tests the M16 addendum
(#356) on tasks, not on tables. Public M3 development tasks only: no sealed data, no LLM, no capture.

## Hypothesis (H-M-24)
On M3 dev chains with stores of 10 to 30 fixes, a store that uses the joint (shape, kind, vrule) counts, backed off to
the first-order store, ranks the true fix better than the same store given only first-order information.

M16 predicts +0.1 to +0.5 bits in log-loss on the tables (E1, E2, E5, α = 3). The rank-scale effect is expected to be
smaller, and its size is **unchecked**.

## Fixed choices (made now, before any run)
- **α = 3.** This is a fresh choice for this test. It equals the value M16 picked from its table grid after seeing it;
  that grid was computed on tables, not tasks.
- **Seeds 61, 62, 63, 64, 65, 66.** They are absent from `m3_generator/results/v12_seeds_used.jsonl` (which lists 3,
  5, 11, 31), from `PREFREEZE_SEEDS.md` (41 to 43, alternative 51 to 53), from the V11 plan (10001 to 10200) and from
  the earlier decompositions (5, 11, 17).
- **Conditions E1, E2, E5.** E3 and E4 are left out because M16 predicts a small gain there (+0.02 to +0.07). Including
  them would only dilute the test.
- **Chains.** Stages 1 to 4, indices 0 to 9; test cycles 2, 3 and 4. The cycle-j store holds the true fixes of stages
  < j of the same chain, as in `gate_controls.py` and `decomp.py`. That is 6 × 3 × 3 × 10 = 540 test tasks, with
  stores of 10, 20 and 30 fixes.
- **Key.** The candidate's visible `shape`, the key the production stores use. Features are kind and vrule; the offset
  is constant on M3 and unused.

## Arms (`backoff_test.py`, sha restated at the freeze)
first(sh,a,v) = (c(sh,a)+1)(c(sh,v)+1) / ((c(sh)+8)(c(sh)+6)), over 8 kinds and 6 value rules.

| Arm | Score |
|---|---|
| BACKOFF | c(sh,a,v) + α · first(sh,a,v) |
| BO_IND (control) | c(sh,a)·c(sh,v)/c(sh) + α · first(sh,a,v); the first term is 0 when c(sh) = 0 |
| FIRST (descriptive) | first(sh,a,v) |

The arms are ordered by score, with ties in COLD order, then through the production interleave (guard). The gain is
log2(COLD rank / arm rank), as in `gate_controls.gain_from_order`.

BO_IND has the same marginals, smoothing and sharpening as BACKOFF but no joint information. The self-test shows that
two stores with the same marginals and a different pairing give the same BO_IND and a different BACKOFF.

## Primary outcome and decision rule
D = gain(BACKOFF) − gain(BO_IND) per task, averaged over all 540 tasks. The interval is a 90% cluster bootstrap over
the 18 (seed, condition) chains (10,000 resamples, seed 20261130), i.e. one-sided 5%.
- **Supports H-M-24:** mean D > 0 and the 90% lower bound > 0.
- **Does not support:** mean D ≤ 0, including D = 0.
- **Inconclusive:** otherwise.

Per-condition means and FIRST are reported as descriptive only, with no per-condition claim. There is no second look
and no other α.

## Power (unchecked)
σ of D is unknown. The two arms differ only in the order within a shape, so σ_D is expected to be well below the 1.5
to 1.8 bits of SELF − SHUFFLED.
- At N = 540, ignoring clustering, the minimum detectable effect (one-sided 5%, power 0.8) is 2.486·σ_D/√540: 0.032
  bits at σ_D = 0.3, 0.107 at σ_D = 1.0, and 0.16 at σ_D = 1.5.
- Clustering by chain (18 clusters) inflates this by the design effect, which is unknown here.

So the test is powered for a rank effect of about 0.1 bits only if σ_D ≤ 1 and the within-chain correlation is low.
An Inconclusive result at these sizes would be uninformative, not negative.

## Plumbing check done before this draft
`--smoke` ran 3 tasks on the burned seed 5 (E5, stages 1 and 2) to check the imports and interleave. The values were
not printed or looked at. `--self-test` passes on toy stores. Nothing else was run.

## Run mode
`env -i PATH=/usr/bin:/bin python3 -B backoff_test.py --out results/backoff_61_66.json`, run once after this prereg is
merged. The output and its sha256 are committed together with a RESULTS file, which reports the verdict by the rule
above.

## Limits
- Public dev tasks: the sealed tables have the same form but other values.
- Within-condition stores only (no transfer).
- A Supports result says the joint counts help ranking at these sizes on dev chains. It says nothing about E-CUM's
  decisive test.
