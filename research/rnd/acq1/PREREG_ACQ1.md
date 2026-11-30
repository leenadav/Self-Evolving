# ACQ-1 prereg: active acquisition against passive labels, at an equal oracle budget

**FROZEN rev 3** (29 Nov 2026, integration engineer; rev 3 applies the contract falsifier's S1 to S3 to the scorer). It is frozen by `PREREG_ACQ1.sha256`, written before any
seed-11 bundle exists. Later changes are new revisions with a new hash. Not decisive; R&D under `research/rnd/`.
LLM off, zero spend, no sealed data. It follows M09 section 4 (math lane, #218). Where this file is silent, M09
governs.

## 1. Question

Does choosing which traffic inputs to label (Q-pool) find the gap's site in fewer oracle calls than labels drawn
from the traffic? H_eff is the number of candidates that T's code and the unlabelled traffic cannot tell apart from
the gap. M09 Prop 2 says active wins at every budget iff H_eff < 1/β, with a gain factor of about 2/(β·H_eff).

## 2. Tasks (the evaluation set: fresh seed, no retuning)

**Tasks.** 30 relabel tasks, from conditions E1 to E5 × stages 1 to 3 × indices 3 and 8 at **seed 11**, part D.

**Generation.**
- Generator: `research/engineering/m3_generator` at main `f099f71`, which includes #220's relabel mode.
- Command: `discover.py --relabel-share 1.0 --traffic-n 2000 --with-labels --n-labels 128`. Dispatch is decorrelated,
  the default.
- With share 1.0, every task is a relabel task. So no stratum, and no key field, is needed to select them.

**β.** Log-uniform in [1e-2, 5e-2], drawn by `run_dev.py:beta_for(c, st, i, 11)`.

**Seed 5 is the tuning set.** The planner, its prior and its weights are frozen as `planner.py` and `tracer.py`,
with the sha256 values in the sidecar. They are not changed after any seed-11 bundle is written. The seed-5 results
are development numbers (section 7) and never enter a verdict.

**Families.** M09 asks for 30 distinct families. The 30 tasks above come from distinct (condition, stage, index)
draws. Their family identities are in the key, and the key holder reports how many are distinct. Tasks whose family
repeats are kept and reported. The McNemar test of section 5 then treats them as independent, which is a stated
limitation.

## 3. Arms, at an equal budget k ∈ {1, 2, 4, 8, 16, 32, 64}

| Arm | What it is | Calls |
|---|---|---|
| **P** (comparator) | The frozen A0 M1 (rev 3, `4d17b18b…`, unchanged), R-label, with the first k labels of `labels.json` (`passive_a0.py`) | k labels |
| P0 | The ideal passive floor: the index of the first label that disagrees with T. Descriptive only | that index |
| **A-pool** | `planner.py --unit site --order pool`: site-level candidates, values round-robin, the frozen gap-aligned prior | queries to the loopback oracle |
| **A-rand** | The same with the site order shuffled (`random.Random("acq1-rand:0")`). The placebo for the prior | the same |

**Query cap: 64 per (task, arm)** (MF12). `oracle_server.py` enforces it: it refuses call 65, and every call is
logged. The cell-level unit is not registered, because on the tuning set its H is about 375 to 477.

## 4. Readout and scoring (custody)

**Readouts.**
- Primary: calls to the first correct site, censored at 64.
- Also: P(correct site within k) for each k, and H per task, which is the planner's own candidate count.

**Scoring.**
- `score.py` is a pure function of `key.json`, the visible bundle, the arm reports and the harness records. Its sha256
  is in the sidecar.
- Calls come from the harness, never from the arm (S1). `oracle_server.py` logs every call with its answer. The
  scorer replays that log, takes the first call where the oracle differs from T, and takes the site as T's decisive
  comparison on that input. The report's `found.call` and `found.line` must equal the replay, and `found.call` may
  not exceed the logged calls. P's k is read from the interface `passive_a0.py` built, which must hold the first k
  labels.
- Any missing, malformed or inconsistent arm-side record makes the task invalid. It is reported, never skipped (S3).
- The contract falsifier audits the scorer first. The cap (64) and the k schedule are constants in the scorer, not read from the arm (H1). A reported span may cover at most 7 lines and must contain the key site (H2). An invalid task is released as its arm name only (H3). The protocol falsifier then runs it and releases only per-task calls,
  censoring, validity and the scorer's sha256 (PI custody ruling (a), S2). Purity, n_gap and site_found stay with the
  key holder.
- A site is correct when it lies within 3 lines of the key site. The key site is T's decisive comparison on the key's
  gap inputs.

## 5. Predictions (M09) and decision rule

**Predicted curves.**
- P(k) = 1 − (1 − β)^k. For example, at β = 0.022 this is about 0.16 at k = 8 and 0.51 at k = 32.
- A-rand: P(k) = min(1, k/H_eff). E[calls] is about (H_eff + 1)/2.
- A-pool ≥ A-rand if its prior is informative.
- The predicted gain bound is 2/(β·H_eff). With the tuning set's H_eff of about 37.5 and 1/β of about 42 (medians),
  the bound is about 2.2. That is the best case: it assumes the planner reaches Prop 1's optimum.

**Supported** when both of these hold:
- the paired difference in P(correct site within 8), A-pool − P, has a one-sided exact McNemar p < 0.05 in A-pool's
  favour, over the 30 tasks;
- A-pool wins at least as many tasks as A-rand in calls to site.

An arm whose record is invalid on a task counts as a miss at every k on that task, so a broken record can only hurt its own arm. Invalid tasks are listed beside the verdict.

**Falsified** when A-pool ≤ P at k = 8, with McNemar one-sided p < 0.05 in P's favour.

**Inconclusive** otherwise.

**H_eff.** It is estimated per task as the planner's site count H. Pooled, it is 2·mean(calls to site under A-rand) − 1,
with tasks censored at 64 counted as 64, so the estimate is a lower bound. It is reported beside the verdict, with
its relation to 1/β.

**Expectation, stated before the run.** On the relabel tuning set, the site-level H (37.5) is close to 1/β (41.8), and
A-pool ties A-rand (9 wins, 9 losses). The expected verdict is therefore "inconclusive" or "falsified". That would
be a result: on this generator, Q-pool selection by T's code cannot beat passive labels without a prior learned
across tasks. That prior is M09 Q-M-27, a separate study.

## 6. Isolation

- All code lives in `research/rnd/acq1/`, outside every `program_include`. No frozen arm, `decisive_template` or
  `decisive_analysis` is touched (MF10).
- The arms read only the visible bundle and the oracle socket. Nothing here reads `*.hidden`.
- No knowledge crosses a run (MF11).

## 7. Development results on the tuning set (seed 5, 30 tasks each)

These count calls to the first oracle disagreement and need no key. Site correctness was not scored. The cap is 64,
and censored values are counted as 65. They are not evidence for this study.

| Build | Arm | Median calls | P(≤ 8) | P(≤ 32) | P(≤ 64) |
|---|---|---|---|---|---|
| Abstain-only (main before #220) | P0 | 21.5 | 0.23 | 0.63 | 0.83 |
| | A-pool site | 43 | 0.17 | 0.43 | 0.57 |
| | A-rand site | 32.5 | 0.13 | 0.50 | 0.70 |
| | A-pool cell | 65 | 0.10 | 0.20 | 0.27 |
| Relabel (share 1.0) | P0 | 32 | 0.13 | 0.50 | 0.80 |
| | A-pool site | 37 | 0.13 | 0.43 | 0.60 |
| | A-rand site | 47 | 0.07 | 0.40 | 0.53 |
| | A-pool cell | 65 | 0.07 | 0.23 | 0.47 |

Medians of H and 1/β:

| Build | H, site | H, cell | 1/β |
|---|---|---|---|
| Abstain-only | 36.5 | 375 | 41.8 |
| Relabel | 37.5 | 477 | 41.8 |

Paired comparisons on the relabel build (wins / losses):

| Comparison | Wins | Losses |
|---|---|---|
| A-pool-site vs P0 | 10 | 16 |
| A-rand-site vs P0 | 11 | 15 |
| A-pool-site vs A-rand-site | 9 | 9 |

On the abstain-only build, A-pool-site vs A-rand-site was 6 wins and 15 losses.

The P arm (frozen A0) on the tuning set is reported when its run finishes.

**Disclosure.** Before these runs, the oracle was used once to label all the traffic of the seed-5 abstain tasks, to
see where gap cells rank. That diagnostic was dropped, and the oracle is now used only through the capped, logged
server. Removing cells that ordinary inputs reach was found to drop the gap's cell on 11 of 30 tasks. Such cells are
now only ranked lower. Both changes were made on seed 5 only.
