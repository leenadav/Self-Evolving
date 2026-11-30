# Primitive library: model and predictions for sealed pools 5 and 6 (theorist draft, recorded before the key holder draws)

**Record.** Written 2026-11-30T08:52Z (UTC). **Predicts against `PREREG_LIBRARY_SEALED.md` sha256 0dc9db83600fd4062dca19323b499d6c795dc782b39d90693eddc6d0b3303f81 (checked against `PREREG_LIBRARY_SEALED.sha256` at this time).** **No pool 5 or pool 6 draw existed when this was written,** and I have read no sealed task or per-task result.

Date: 30 Nov 2026, before any pool-5 or pool-6 draw is released. Inputs: `research/rnd/two_edit/RESULTS_LIBRARY.md`, `results/library.json` (demo only) and `PREREG_LIBRARY_SEALED.md` rev 1. I read no sealed task. Scripts: `lib_predict.py` (self-test ok). I make no change to the math lane's frozen prereg; this is a separate, dated record of what the theory predicts.

## Model
A task is **covered** iff its needed primitive is in the closure of the library built from the other chains of the same pool, and the fix found is a copy of a helper or a recomposition of helpers the target already had. On the demo, 13 of 68 open tasks were covered: seven by copying a helper the target never had (`_xor8` ×4, `_csum16` ×2, `_sl` ×1) and six by recomposition, and the winning primitive occurred in 2 to 5 other chains. So the coverage rate p is a **property of the task generator's mix of fix types, not of the library's size**, as long as the needed helper occurs in at least one other chain of the pool; with 2 to 5 other chains per winning primitive that condition is not binding. Prediction: p carries over to a fresh pool drawn from the same generator.

Frequency gain: with the frequency order the winning primitive's rank is set by its cross-task count, so log2(plain rank / frequency rank) is about log2 of the library's candidate list length over the count-rank position; demo gains on the 13 covered tasks run 0.42 to 5.18 bits, median 3.36 (bootstrap 90% interval for a median of 13: 2.38 to 4.61).

## Predictions (the free parameter is the number of open tasks n_open per pool, which the key holder releases)
Beta-binomial predictive for coverage from the demo (13 of 68), with the demo evidence at full weight and at half weight (the operator was designed after the demo leak checks, so the demo is optimistic):

| n_open per pool | P(plain covers ≥ 0.08 on one pool) | P(coverage in [0.10, 0.30]) | P(pooled coverage < 0.04, Falsified) | P(pooled covered ≥ 8, the gain-clause floor) |
|---|---|---|---|---|
| 30 | 0.92 / 0.91 | 0.83 / 0.77 | 0.003 / 0.007 | 0.86 / 0.84 |
| 50 | 0.98 / 0.96 | 0.87 / 0.80 | 0.000 / 0.002 | 0.99 / 0.98 |
| 68 | 0.98 / 0.96 | 0.88 / 0.79 | 0.000 / 0.002 | 1.00 / 0.99 |
| 100 | 0.99 / 0.98 | 0.91 / 0.83 | 0.000 / 0.001 | 1.00 / 1.00 |

(first value full weight, second half weight). Gain: resampling the 13 demo gains for m covered tasks gives P(pooled median ≥ 2 bits) = 0.98 / 1.00 / 1.00 and P(pooled median ≤ 0.5, Falsified) = 0.00 at m = 8 / 12 / 20.

**Headline: on this model the clauses of "Supported" are very likely to hold if the generator and pool size match the demo, and "Falsified" is very unlikely.** I place the probability of the Supported verdict at about 0.7 to 0.85 once the per-pool and holdout clauses are included, and of Inconclusive at about 0.15 to 0.3, mostly from the floors (few covered tasks if n_open is below 30) and the holdout clause (13 of 14 on demo gives a thin estimate).

## What the model cannot see (and would make me wrong)
1. **Pool-to-pool heterogeneity.** The demo is one pool, so the model assumes one common p across pools 5 and 6. A different engine mix per pool is not estimable from the demo; the half-weight column is only a proxy.
2. **Selection of the operator on the demo.** The in-sample gain and coverage are optimistic by an amount I cannot bound; the half-weight prior and the lower bound of the gain interval (2.4 bits) are the guard.
3. **The library must contain the winning primitive.** If a sealed pool has fewer chains sharing a helper than the demo (the demo's 2 to 5 other chains), coverage falls toward the singleton-primitive rate, which is 0 by construction (a primitive that occurs in one chain only cannot cover another).
4. **The same open-task definition.** The open set is what neither a single edit nor a greedy two-edit covers on that pool; a stronger or weaker first stage changes n_open and the mix of the remainder.
