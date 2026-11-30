# Results: back-off store vs its independence control on public M3 dev chains (H-M-24)

The prereg is `PREREG_BACKOFF_STORE.md`, sha256 d392d8bf6f8ffb5f7ecafaeb22df4d4821a58c22ba175e7f3da2522011713d24, merged
in #358 at 7a874955. The script is `backoff_test.py`, sha256 296f92b1b566e9bf56da3ab286b3533cad3a37f9da148f6220b2904961c96041.
Every file in `PINS` matched at run time. It was run once, after the merge, as `env -i PATH=/usr/bin:/bin python3 -B
backoff_test.py --out results/backoff_61_66.json`, and took 7 min 25 s. The output file `results/backoff_61_66.json`
has sha256 d8512480bf0086e7b26cd8dc6600d049c6a9ab0bd011fcd6e9db3bbb917a6353.

## Verdict by the rule: **SUPPORTS**
Mean D = gain(BACKOFF) − gain(BO_IND) = **+0.160 bits** over 540 tasks. The 90% cluster bootstrap over 18 chains gives
[+0.102, +0.218]. The bound is approximate with 18 clusters. The rule is mean > 0 and lower bound > 0, and both hold.

The second reading, which is not a rule: 16 of 18 chain means are positive and 2 negative; the exact two-sided sign
test gives p = 0.0013.

sd of D per task = 0.53, so σ_D was below the prereg's 1.0 scenario.

## Draws
0 draws were skipped, so all 6 × 3 × 3 × 10 = 540 test tasks ran: 60 per (condition, cycle), with stores of 10, 20
and 30 fixes (180 each). The prereg expected about 470, using the Engineer's ~12.5% refusal rate at β = 0.01. That
figure came from the discovery variant. In this plain draw, every draw was accepted.

The mode was checked as active on one draw (seed 61, E1, stage 2, index 0) after the run. It carries `kind_share`
with β = 0.01, and its true fix differs from the default-mode draw of the same index.

## Descriptive, per condition (no per-condition claim)
| cond | n | BACKOFF | BO_IND | FIRST | D |
|---|---|---|---|---|---|
| E1 | 180 | 1.516 | 1.483 | 1.483 | +0.033 |
| E2 | 180 | 1.567 | 1.405 | 1.381 | +0.162 |
| E5 | 180 | 2.979 | 2.696 | 2.724 | +0.283 |

The gains are rank bits against COLD, after the production interleave.

## What this means, and what it does not
- **Means:** at store sizes 10 to 30 on these dev chains, using the exact (shape, kind, vrule) counts, backed off to
  first order, ranks the true fix better than the same store given only first-order information. As the prereg
  states, this means *repeats of the exact recipe within a shape help ranking at these sizes*. It does not mean
  structure beyond reuse.
- **Comparison with M16's table prediction.** Only "E5 is largest" matches it. In M16's α = 3 table E1 and E2 are
  equal (0.291 and 0.289 at n = 30), so E2 > E1 here is not predicted by M16. The rank-scale size is smaller than the
  log-loss prediction, as expected.
- **The pooled effect is carried by E2 and E5.** E1 is near 0 (+0.033). No per-condition claim was registered.
- **BO_IND is no better than first order.** Its mean gain (1.861) is about equal to FIRST's (1.863), so BACKOFF's
  +0.16 over BO_IND is almost the same as its gain over the plain first-order store.
- **Not shown:**
  - Transfer across conditions; the stores are within-condition.
  - Sealed tables.
  - E3 and E4, which were not tested.
  - E-CUM's decisive test.
- **Scope:** dev chains of one generator mode (kind-share, β = 0.01), with stores of 10 to 30 fixes.
- **The data-mode limit stands:** V11 rev 2 (#357) passes this kind-share mode but detects only strong leaks. A weak
  generator artifact that a shape-keyed joint store could learn is not excluded.
- Seeds 61 to 66 are now seen. The outcome is final: no rerun, no other α.
