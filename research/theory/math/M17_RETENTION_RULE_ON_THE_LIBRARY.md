# M17. The external retention rule H(p·s − c − h) > D applied to our primitive library

Math lane, 30 Nov 2026. **Exploratory. Every rank, cost, share and threshold below is a DEMO-pool number** (pools 9/10 give only p). The rule comes from an external report Lee shared. It is a claim to test,
not an established fact. Numbers are from the public demo pool (`two_edit/results/library.json`,
`RESULTS_CARRYOVER.md`, `RESULTS_PIPELINE_MATRIX.md`) and from the key holder's released totals for pools 9/10. No
sealed file was read. Unit: candidate checks.
Code: `rnd/retention/retention_terms.py` (`--self-test`, `--cap N`).

## 1. The terms, estimated

| Term | Meaning | Estimate | Source |
|---|---|---|---|
| p | compatible-task rate, per task in the stream | **0.08125** (13 of 160 demo tasks; 13 of 160 in each of pools 9 and 10) | library.json; released 9/10 totals |
| s | gross saving per compatible task | **V − 88**: a solved gap that the fresh ladder cannot close at any budget, minus the library's median search (rank 88) | library.json |
| c | upkeep per task | **1,808.5 checks**: the library's exhaust on the 54 open tasks it does not cover (of 68), summed (289,366 checks, a MEAN of 5,358.6 per miss; the median is 5,205) and spread over 160 tasks: 289,366 / 160 | library.json |
| h | expected interference per task | **p_train × (1/14) × W = (14/160)(1/14)W = W/160**: 14 training passes in 160 tasks, 1 of them fails the holdout; W is the cost of a wrong accepted fix. Carry-over: 1 wrong in 3 uses (RESULTS_CARRYOVER.md, Unguarded row: 2 correct, 1 wrong, 198 checks; the guarded Carry row is identical), 0 with H-M-23 (RESULTS_CARRYOVER_HM22.md) | library.json; RESULTS_CARRYOVER(_HM22) |
| D | acquisition cost | **≈ 0 checks, ASSUMED, not measured**: primitives are harvested from fixes already accepted in other chains; the indexing cost is not measured. D ≈ 0 holds only if the harvested fixes cost nothing extra in the chain | design of `library.py` |

Two points matter for reading these terms.
- **D ≈ 0 makes H irrelevant.** With D ≈ 0 the rule reduces to p·s > c + h per task, at any H, including the E-CUM
  chain's H = 96 (K = 4 cycles of 32 tasks, with knowledge from cycle 1 used in cycles 2 to 4). The external rule's
  amortisation question does not arise for by-product knowledge. It returns only if acquisition costs extra checks,
  e.g. an active probing step.
- **s is not a speed-up.** The fresh strong algorithm (the frozen ladder) fails on every task the library covers. So s
  is the value V of a solved gap, not a saved search, and the rule becomes a statement about V.

## 2. Does the library pass?
0.08125·(V − 88) > 1,808.5 + W/160, which gives V > 88 + 22,258 + W/13, i.e. **V > about 22,350 + W/13 checks** (about 22,300 to 22,400 depending on rounding p to 0.081). The library pays only if one closed gap is
worth at least about 22,300 candidate checks, plus 1/13 of the cost of a wrong fix. Equivalently, the library spends
22,549 checks per solved task: (3,774 on the 14 training passes, the sum of their frequency ranks, + 289,366 on the 54 misses) / 13 holdout covers. **98.7% of its checks go to tasks it does not cover**: 289,366 / 293,140 (demo). Whether 22,300 is acceptable
is a value judgement about a closed gap, not a number the data gives.

**Where the cost is, and the obvious lever.** The cost is almost all upkeep c: exhaustive search on incompatible
tasks. A rank cap cuts it. With the search stopped at rank 200, the same demo data give:
- 13 covers kept, with holdout 13 of 13;
- c = 69 per task;
- 937 checks per solved task, so the threshold drops to V > about 930.

The only cover lost is the rank-2,592 training pass, and that is the one that failed the holdout, so h also drops to
0. **This cap was read off the same demo data, so it is post hoc.** The released 9/10 totals give medians only (gain
3.27 bits), not the rank distribution. Whether 200 keeps the covers on fresh pools needs a preregistered test, with
the cap fixed before the draw.

## 3. Re-expressing "bits saved vs ladder" as cost at a common cumulative budget
Our bits metric is log2(plain rank / frequency rank) on tasks both orders cover. As a cumulative-cost metric it has
three gaps.
1. **It conditions on success.** Uncovered tasks drop out, but they carry 98.7% of the library's checks. A
   cumulative-budget metric charges them. The rank-cap result above is invisible in bits and dominant in cost.
2. **It is a log-ratio, not an additive cost.** A 3.4-bit gain on a 1,385-check search saves about 1,300 checks.
   That is small next to the 289,366 spent on the misses. Medians of log-ratios do not add up to a budget.
3. **It is relative to an order, not to a fresh algorithm.** Both orders use the library. Against the fresh ladder
   the comparison is success versus failure, not speed.

**What changes for the p/c lesson of #339.** Simon–Kadane ordering by p/c needs unconditional rates on a common input,
and ladder-residual rates are order-conditional. A common-budget metric does not remove that: it is the objective
the ordering serves. The fix stays the operator matrix (every operator on every open task, CPU per task). In
cumulative-cost terms each operator's c is mostly its exhaust cost on misses, so a cap changes c, and with it the
p/c order, more than any change in p. Concretely:
- capped library c ≈ 200 per open task;
- uncapped library c ≈ 5,200;
- the capped library's p/c is about 25 times higher, which would move it ahead of costlier steps in a routed order.

## 4. Proposals (nothing changed)
1. Report the library, and E-CUM stores, as checks per solved task at a common budget, beside bits on co-covered
   tasks. The two can disagree by an order of magnitude.
2. A rank cap is not to be preregistered alone (PI, 30 Nov): it goes into the Theorist's Amendment I as a pre-declared
   gate × cap factor if the arm count stays affordable, or into a separate amendment on the pair after. The cap value is fixed before the draw. Readouts: covers and holdout at the cap
   against uncapped, and checks per solved task at common-budget fractions as a primary readout beside bits.
3. Treat D as near zero only for by-product knowledge. Any acquisition step that spends checks (active probes,
   placebo-matched extraction) brings H back in. The E-CUM H = 96 then sets the break-even D = 96·(p·s − c − h).

## Limits
- Demo pool for every rank and cost; the operator was designed on it.
- V and W are unknown, so the pass/fail statement is conditional on them.
- The "fresh strong algorithm" is our frozen ladder, not an external solver.
- The external rule is taken as stated, and its derivation was not checked.
