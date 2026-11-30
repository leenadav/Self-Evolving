# ACQ-2 prereg: active acquisition against passive labels, primary readout set from H_eff

**DRAFT rev 0** (30 Nov 2026, integration engineer). This is the follow-up to ACQ-1, whose seed-11 verdict was
INCONCLUSIVE. It is frozen by `PREREG_ACQ2.sha256` once it is merged and before any seed-21 or seed-22 bundle exists.
Later changes are new revisions with a new hash. Not decisive. R&D under `research/rnd/`. LLM off, zero spend, no sealed
data. Where this file is silent, PREREG_ACQ1 rev 3 (`d752c40e…`) governs, and after it M09 and M11.

## 0. What changed from ACQ-1, and why

On seed 11 the primary readout, found within k = 8, sat far below the problem's size. The pooled lower bound on calls
was 71.5, against 37.5 on tuning. Neither arm reached 8 calls often: 3 of 30 tasks each, with 2 and 2 discordant
pairs. The design could not tell the arms apart.

**Seed 11 is used here only to plan power (section 6). It is never re-read, pooled or cited as evidence for ACQ-2.**

Changes, adopted from the math lane's recommendation via the PI:
1. The primary is a paired sign test on calls to the site, over the whole budget (section 4). It replaces McNemar at
   k = 8. McNemar stays as a secondary at the grid k set from the tuning median H.
2. The planner's static H and π̂ are reported separately. The ACQ-1 wording "H_eff = 2·mean(A-rand calls) − 1" is
   dropped as a size estimate, because calls count (site, value) queries, not sites.
3. The frozen L5 arm is added as a registered extra comparator (section 3; addendum PR #254).
4. Fresh seeds, and n = 60 from power.

## 1. Question

Does choosing which traffic inputs to label (Q-pool, at site level) find the gap's site in fewer oracle calls than
the frozen passive arm with the same number of labels? Two further questions: does the gap-aligned prior beat a
shuffled order (A-rand), and how does the planner compare with fixed no-LLM acquisition policies (L5)?

## 2. Tasks (fresh seeds, no retuning)

- **Seeds 21 and 22**, part D, with the 30 relabel tasks per seed of PREREG_ACQ1 §2 (E1 to E5 × stages 1 to 3 ×
  indices 3 and 8), so **n = 60**. Neither seed has been generated or used by any study: seeds 5 to 7, 11, 12 to 14
  and 15 to 17 are used, and 18 to 20 are reserved for the schedule study.
- Generator: `research/engineering/m3_generator` at `f099f71`, the same build and the same command as ACQ-1
  (`discover.py --relabel-share 1.0 --traffic-n 2000 --with-labels --n-labels 128`, decorrelated dispatch).
- β: `run_dev.py:beta_for(c, st, i, seed)`, log-uniform in [1e-2, 5e-2].
- The family count is reported by the key holder, as in ACQ-1. Repeated families are kept, and the sign test treats
  tasks as independent, which is a stated limitation.
- The L5 arm runs on the same 60 tasks, bundles and oracle configuration (PR #254).

## 3. Arms (code unchanged from ACQ-1; sha256 must match before the run)

| Arm | Code | Role |
|---|---|---|
| **A-pool** | `acq1/planner.py --unit site --order pool` (`f5a0ec5a…`) | primary active arm |
| **P** | `acq1/passive_a0.py` (`c95eeb9b…`): frozen A0 M1 rev 3, pipeline `4d17b18b…`, R-label, first k labels | primary comparator |
| A-rand | `planner.py --unit site --order rand` | placebo for the prior |
| P0 | first label that disagrees with T | ideal passive floor, descriptive only |
| L5-A | `l5_arm.py` (`e737e13e6c85f5b7…c9b0c4`), policy A, frozen and untuned | registered extra comparator |
| L5-L, L5-M | the same, policies L and M (KL = 16) | sensitivity |

Shared code: `tracer.py` (`c324dd4b…`), `oracle_server.py` (`b275bac2…`), `score.py` (`7a1c3301…`), `run_dev.py`
(`009ca326…`). The **cap is 64** calls per (task, arm), enforced by the oracle server (MF12). Cell-level arms are not
run.

## 4. Readouts and decision rule

**Calls to site.** This is the scorer's per-task `calls` and `censored`, unchanged (S1 to S3, H1 to H4). A task
where the arm does not find a correct site within 64 calls is *censored*.

**Grid alignment, fixed before the run.** P runs only at k ∈ KS = (1, 2, 4, 8, 16, 32, 64). So its calls are the
smallest grid k whose run found the site. For any comparison with P, a planner's or L5's calls are therefore
rounded **up** to the next value in KS before comparing. Without this, P would be charged for the grid and the
active arm would not. Comparisons that do not involve P use exact calls.

**Primary: the paired sign test, A-pool vs P, over 60 tasks.**
- On each task, A-pool *wins* if its grid calls are fewer than P's, and P wins if P's are fewer. Censored counts as
  greater than 64.
- Equal grid calls are a tie, including both censored. Ties are dropped.
- The p-value is the exact one-sided binomial with p = ½, over the non-tied tasks, in each direction.

**Supported** needs both of these:
- the sign test in A-pool's favour has p < 0.05;
- on exact calls, A-pool wins at least as many tasks as A-rand. This is the ACQ-1 placebo condition, kept.

**Falsified:** the sign test in P's favour has p < 0.05.

**Inconclusive:** anything else.

An invalid record counts as censored for its own arm. Invalid tasks are listed beside the verdict.

**Secondaries, reported in this order, with no verdict of their own:**
1. McNemar, one-sided exact, A-pool vs P, on "found within k", at **k = 64**. This is also the smallest grid k at
   or above the tuning median H of 37.5, so the two secondaries the math lane named coincide, and it is reported
   once.
2. The same at k = 32, as a description of the budget below the tuning median.
3. A-pool vs A-rand, the sign test on exact calls.
4. A-pool vs L5-A, the sign test on grid calls, because L5 counts exact calls and is rounded only when compared with
   P. L5-A vs P, and L5-L and L5-M vs A-pool, as sensitivity.
5. Per arm: P(found within k) for each k in KS, the mean and median calls with censoring at 64, and the number found
   within the cap.

**Size readouts, separate from the verdict:**
- The planner's static H per task, which is its site count from T's code and the traffic before any call. Reported
  as a median and a distribution.
- π̂ (M11) for A-pool and A-rand: the share of tasks whose first query at the key site uses a gap input. It needs
  the key, so the key holder computes it. It goes in `--diagnostics` output only, never in the per-task release.
- 1/β per task, the median.

## 5. Predictions and expectation, stated before the run

- **A-pool vs P (primary).** The expected result is **Supported on the P condition**. On seed 11 (power planning
  only), P found the site within 64 labels on 5 of 30 tasks, against 21 of 30 for A-pool. The P arm is the frozen A0
  localising from R-label. Its weakness is likely A0's localisation, not passive labelling as such: on the tuning
  set, the ideal floor P0 met a disagreeing label within 64 on 80% of tasks (ACQ-1 §7). A Supported verdict therefore means that active querying with
  first-failure tracing beats the frozen passive arm at an equal budget. It does not mean that it beats the best
  possible use of passive labels.
- **A-pool vs A-rand.** M11 predicts the hand prior's gain at about 0.17 bits of site rank. That is a small effect
  that this n is not powered to detect. The expected outcome is a near tie, with A-pool slightly ahead. **The placebo
  condition could therefore make the verdict Inconclusive even if the P comparison succeeds.** That outcome is
  stated now as a possible result, not a failure of the design.
- **A-pool vs L5-A.** The expected outcome is a tie. On seed 11, the fixed L5 policies (means L 32.3, A 37.0,
  M 34.9) were close to A-pool (33.6). If so, the gain over P comes from querying plus tracing, and the site prior
  adds little. The learned prior is the separate study Q-M-27 / E2E.
- **M09 Prop 2 does not predict a win for A-rand here.** On the tuning set, the planner's static H on the high half of
  the tasks has a median of 77.5, against a median 1/β of 41.8, so H > 1/β there. Any gain over P is expected to come from P's localisation losses,
  not from H < 1/β.

## 6. Power (design only; `power.py`)

The model:
- Each arm's grid-calls distribution is taken from seed 11's released marginals: A-pool found within 8 / 32 / 64 on
  3 / 19 / 21 of 30 tasks, and P on 3 / 5 / 5.
- A-pool's 9-to-32 bin is split evenly between 16 and 32.
- The two arms are independent within a task.
- Weaker effects are modelled by moving A-pool's distribution towards P's.
- Each figure comes from 20,000 simulated studies at α = 0.05, one-sided.

| Scenario | Sign test, n = 30 | Sign test, n = 60 | McNemar k = 64, n = 30 | n = 60 |
|---|---|---|---|---|
| Seed-11 marginals | 0.94 | 1.00 | 1.00 | 1.00 |
| Half the effect | 0.50 | 0.81 | 0.64 | 0.93 |
| A quarter of the effect | 0.18 | 0.35 | 0.23 | 0.46 |
| Null (size) | 0.020 | 0.030 | 0.021 | 0.032 |

The design choice: n = 30 is enough only if the seed-11 effect holds in full. **n = 60 keeps 0.8 power at half that
effect**, so two seeds are registered. Under the null, the exact test stays below its nominal size. Independence
within a task is a simplification. A positive within-task correlation would raise the power of the paired test.

`python3 -B power.py` reproduces the table, and `--self-test` checks the test's size and the arithmetic.

## 7. Custody and isolation (unchanged from ACQ-1)

- The protocol falsifier is the key holder. It generates the bundles and keys for seeds 21 and 22, runs every arm
  under uid separation (the H4 jail check first), and scores with `score.py`.
- It releases per-task calls, censoring, validity and the scorer's sha256 only (S2). π̂, purity and n_gap stay in
  its diagnostics.
- All code lives under `research/rnd/`, outside every `program_include`. The arm tree hashes A0 `059b6f9a`, A1
  `3ae268ee` and A2 `b5554a1e` are untouched (MF10). No knowledge crosses a run (MF11). Nothing reads `*.hidden`.
- Before the run, the key holder checks the sha256 of every file named in §3 against this prereg and records the
  check.

## 8. Open before the freeze

**(a) The planner's static H on tuning differs from seed 11.**
- On tuning (seed 5) the median is 37.5. On seed 11 (label-free release) the median is 61, with IQR 21 to 82.5 and a
  maximum of 95.
- H is bimodal on both. Tasks fall near 17 to 38 or near 50 to 97, with nothing between 38 and 50 on tuning. So the
  median mostly records the mix of the two modes: 16 low and 14 high on tuning, against about 13 low and 17 high on
  seed 11.
- What sets the mode, whether the condition, the stage or the index, is an open question for the math lane. It
  matters because a single grid k or a single cap fits only one mode.

**(b) The cap.**
- With H near 80 on the high mode and one or more calls per site, a cap of 64 censors most high-mode tasks for
  every arm. So the primary sign test decides mostly on the low mode and on P's failures.
- The options under review:
  - Keep 64, as in this draft. The scorer is unchanged.
  - Raise the cap to 128, with KS extended to 128. Each task's `labels.json` already holds 128 labels. This needs a
    scorer revision, `score.py` constants CAP and KS in a new frozen file, plus a contract falsifier audit before the
    freeze. No power figure exists for it, because seed 11 has no data beyond 64.
  - A per-task k = ceil(H/2), with H from the planner before any call. This sets the k of the McNemar secondaries
    per task. It does not change the primary, which uses the whole budget.
- The choice is fixed in rev 1, before any seed-21 bundle exists, and the reason is recorded here.
