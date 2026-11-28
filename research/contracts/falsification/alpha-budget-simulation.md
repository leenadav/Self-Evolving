# Alpha-budget simulation (draft 2)

Question (FC-10): if a hidden holdout is reused across many evolution steps, how fast does a bad change slip through, and what does the corrective cost?

Script: `experiments/alpha.py` (Python standard library, seed 20261128, 1500 trials per row). No hidden data and no real traffic used; all draws are synthetic binomial.

## Setup

- Holdout of n = 2000 benign messages. Protected bound on false-positive rate: 1.0%.
- Gate: one-sided exact binomial test; pass if the observed false-positive count is at most the critical value that makes P(pass | rate = bound) at most alpha.
- Every candidate truly violates the bound at 1.2% (a small, realistic violation).
- K candidates are scored on the same holdout; the engine ships the best-scoring one. Candidate errors on the holdout are modelled as independent draws, which is simpler than a real search (a real adaptive search usually does at least as well at finding lucky candidates).

## Result: probability that a violating change ships

| K attempts on the same holdout | Fixed alpha = 0.05 (critical count 12) | Bonferroni alpha/K |
|---|---|---|
| 1 | 0.004 | 0.004 |
| 5 | 0.022 | 0.003 |
| 20 | 0.108 | 0.005 |
| 100 | 0.396 | 0.003 |

The nominal 5% guarantee is per test. Over a run of changes the false-pass rate grows roughly with K (about 40% at K = 100 here), despite each individual test being valid.

## Result: the price of the fix (power)

A genuinely good candidate (true rate 0.5%) passes with probability:

- 0.81 for a single test at alpha 0.05,
- 0.34 with Bonferroni at K = 20,
- 0.12 with Bonferroni at K = 100.

## Reading

- A fixed hidden set reused without accounting is not a statistical guarantee; it degrades silently. This supports A6/A7 needing a pre-registered alpha budget (acceptance-criteria.md).
- Correcting with Bonferroni protects the false-pass rate but rejects most good changes at fixed n. So the real choices are: more hidden data per step, fresh data per step (retiring sets), a sequential method such as alpha-investing, or a smaller number of evaluated candidates. Hidden-data volume is therefore a binding resource, which is why the durable private store matters.
- Limits: independent-candidate model, a single bound, one noise level. This shows direction, not magnitudes for the real engine. It does not test the reusable-holdout mechanism (Dwork et al.), which could be simulated next.

Reproduce: `python3 -I research/contracts/falsification/experiments/alpha.py`.
