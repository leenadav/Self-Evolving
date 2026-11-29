# Q-M-27 E2E prereg: the learned site order inside ACQ-1's planner, against the frozen-A0 P arm, in oracle calls

**FROZEN rev 1** (29 Nov 2026, integration engineer). `PREREG_E2E.sha256` freezes this file, `planner_learned.py`,
`run_e2e.py`, `fit_nomass.py` and both weight files before any bundle of seeds 15, 16 or 17 exists. It is R&D under
`research/rnd/` and not decisive. LLM off, zero spend. ACQ-1's prereg (rev 3) governs wherever this file is silent:
the oracle, the cap, the scorer, custody and the site rule.

## 1. Question
Q-M-27 (#234) showed that a learned prior halves the gap site's rank: the ratio is 0.525 on seeds 12 to 14. Does that
become fewer oracle calls to the correct site than the passive comparator, at an equal budget?

## 2. Tasks
- Seeds 15, 16 and 17, 30 tasks each (90 in all). The tasks are E1 to E5 × stages 1 to 3 × indices 3 and 8, with part D,
  relabel share 1.0, traffic 2,000 and 128 labels: ACQ-1's command and β rule.
- `run_e2e.py` refuses seeds 11 to 14.
- Each key is moved unread into `keys_for_key_holder/` for the protocol falsifier.

## 3. Arms (cap 64 per (task, arm), each against its own capped and logged oracle)
| Arm | What it is |
|---|---|
| **A-learned** | ACQ-1's site-level planner, with sites ordered by the frozen Q-M-27 weights (`weights_learned.json` = `qm27/weights.json`) |
| A-nomass | The same, with weights refitted on seeds 5 to 7 without the traffic-mass feature (`weights_nomass.json`). This is the ablation |
| A-pool-site, A-rand-site | ACQ-1's frozen arms, unchanged |
| **P** | The frozen A0 M1, R-label, with the first k labels (`acq1/passive_a0.py`) |

## 4. Scoring
- The key holder runs `acq1/score.py` (sha256 in ACQ-1's sidecar) on the reports, call logs and P work directories.
- It releases per-task calls, censoring and validity only.

## 5. Decision rule (primary: A-learned against P, P(correct site within 8))
- **Supported**: the one-sided exact McNemar test over the 90 tasks gives p < 0.05 in A-learned's favour.
- **Falsified**: A-learned ≤ P at k = 8, with p < 0.05 in P's favour.
- **Inconclusive**: otherwise.
- An arm whose record is invalid on a task counts as a miss on that task.
- Secondary, reported without a verdict:
  - the same test at k = 32 and at k = 64;
  - A-learned against A-rand-site and against A-pool-site;
  - A-nomass against P and against A-learned. The mass ablation answers whether the gain only re-encodes the β floor,
    since a gap site carries at least β·N of the traffic.

## 6. Prediction, stated before the test bundles exist
These are development numbers from seed 5, calls to the first oracle disagreement, with no key. Seed 5 is a training
seed of the weights, so they are optimistic.

| Arm | Median calls | P(≤ 8) | P(≤ 32) | P(≤ 64) |
|---|---|---|---|---|
| A-learned | 25 | 0.27 | 0.57 | 0.63 |
| A-nomass | 30.5 | 0.27 | 0.50 | 0.63 |
| A-pool-site | 37 | 0.13 | 0.43 | 0.60 |
| A-rand-site | 47 | 0.07 | 0.40 | 0.53 |
| P0, the ideal passive floor | 32 | 0.13 | 0.50 | 0.80 |

- Rank is not calls. The median learned rank is 6, but the median call count is 25. The site-level schedule goes round
  robin over sites, and the gap site's first value is often not a gap input.
- Predicted on seeds 15 to 17:
  - A-learned's P(≤ 8) is 0.2 to 0.3, and P's is at most 0.15.
  - The primary is **Supported or Inconclusive**. At 90 tasks, the expected discordant split is about 20 to 9, which
    is near the p = 0.05 line.
  - At k = 64, A-learned is expected to lose to P, since P0 already reaches 0.80.
  - A-nomass sits between A-learned and A-rand. A-nomass ≈ A-learned would mean mass is not the source of the gain.

## 7. Known limits
- The schedule is ACQ-1's, unchanged. A schedule that turns rank into calls, for example spending more values on the
  top sites, is the next step, and it is not tuned here.
- This is a single generator, so it is not a transfer test.
