# ACQ-1 prereg: active acquisition against passive labels, at an equal oracle budget

DRAFT rev 1, 29 Nov 2026, integration engineer. Not decisive. R&D under `research/rnd/`. LLM off, zero spend, no
sealed data. It follows M09 section 4 (math lane, #218). Where this file is silent, M09 governs.

## 1. Question

Does choosing which traffic inputs to label (Q-pool) find the gap's site in fewer oracle calls than labels drawn
from the traffic? M09 Prop 2 says it does only when H_eff < 1/β. H_eff is the number of candidates that T's code and
the unlabelled traffic cannot tell apart from the gap.

## 2. Tasks

- **The counted run.** 30 relabel tasks from 30 distinct development families. They come from the relabel-capable
  build, precondition (f) of PREREG_M1_SYNTH, owned by the Engineer, and V11 must pass on that build.
- **Generation.** `discover.py` with traffic 2,000 and β log-uniform in [1e-2, 5e-2], drawn by
  `run_dev.py:beta_for` with seed 11.
- **Ruled-out data.**
  - Seed 5 is the tuning set and is never scored for this study.
  - The seed-5 abstain-only results are development numbers only (section 7).

## 3. Arms, at an equal budget k ∈ {1, 2, 4, 8, 16, 32, 64}

| Arm | What it is | Calls |
|---|---|---|
| P | the frozen A0 M1 (rev 3, `4d17b18b…`, unchanged), R-label, with the first k labels of `labels.json` (`passive_a0.py`) | k labels |
| P0 | the ideal passive floor: the index of the first label that disagrees with T. Descriptive only | that index |
| A-pool | `planner.py --unit site --order pool`: site-level candidates, values round-robin, gap-aligned prior | queries to the loopback oracle |
| A-rand | the same with the site order shuffled, seed 0. The placebo for the prior | the same |

- **The query cap is 64 per (task, arm)** (MF12). It is enforced by `oracle_server.py`, which refuses call 65, and
  every call is logged.
- The cell-level unit (site, value) was tried on the tuning set and is not registered. Its H is about 375, so it is
  dominated by passive.
- The planner's prior and its weights are frozen at the commit that freezes this file.

## 4. Readout and scoring (custody)

- **Primary.** Calls to the first correct site, censored at 64.
- **Also.** P(correct site within k) for each k, and H per task, which is the planner's own candidate count.
- **Scoring.** `score.py` is a pure function of `key.json`, the visible bundle and the reports. The protocol falsifier
  runs it and releases only per-task calls, censoring, purity and the scorer's sha256 (PI custody ruling (a),
  20:46 UTC).
- **Correct site.** A site is correct when it lies within 3 lines of the key site. The key site is T's decisive
  comparison on the key's gap inputs.

## 5. Predictions and decision rule

- **Predictions (M09).**
  - P(k) = 1 − (1 − β)^k.
  - A-rand: P(k) = min(1, k/H_eff).
  - A-pool ≥ A-rand when its prior is informative.
- **Supported** when both of these hold:
  - the paired difference in P(correct site within 8), A-pool − P, has a 95 % lower bound above 0 (exact
    McNemar, one-sided, over the 30 tasks);
  - A-pool wins at least as many tasks as A-rand in calls to site.
- **Falsified** when A-pool ≤ P at k = 8, with McNemar's one-sided p < 0.05 in P's favour.
- **Inconclusive** otherwise.
- **H_eff.** It is estimated as 2 · E[calls to site under A-rand] − 1, with tasks censored at 64 bounded below. It is
  reported beside the verdict with its relation to 1/β.
- **Expectation, stated before the run.** On the tuning set the site-level H is about 36 against 1/β ≈ 42, so the
  expected verdict is "falsified" or "inconclusive" unless the relabel build changes H.

## 6. Isolation

- All code lives in `research/rnd/acq1/`, outside every `program_include`. No frozen arm, `decisive_template` or
  `decisive_analysis` is touched (MF10).
- The arms read only the visible bundle and the oracle socket.
- No knowledge crosses a run (MF11). The learned prior (M09 Q-M-27) is a separate study under E-CUM.

## 7. Development results on the tuning set (seed 5, abstain-only D, 30 tasks)

These count calls to the first oracle disagreement and need no key. Site correctness was not scored. They are not
evidence for this study.

| Arm | Median calls (censored 65) | P(≤ 8) | P(≤ 32) | P(≤ 64) |
|---|---|---|---|---|
| P0 | 21.5 | 0.23 | 0.63 | 0.83 |
| A-pool site | 43 | 0.17 | 0.43 | 0.57 |
| A-rand site | 32.5 | 0.13 | 0.50 | 0.70 |
| A-pool cell | 65 | 0.10 | 0.20 | 0.27 |
| A-rand cell | 65 | 0.03 | 0.10 | 0.33 |

- The medians are H about 36 at site level and about 375 at cell level, against a median 1/β of 41.8.
- A-pool-site against P0: 8 wins, 19 losses. A-pool-site against A-rand-site: 6 wins, 15 losses. So the first prior
  is anti-informative on this set.
- Disclosure: before these runs, the oracle was used once to label all the traffic of the seed-5 tasks, to see where
  gap cells rank. That diagnostic was dropped; the oracle is now used only through the capped, logged server.
