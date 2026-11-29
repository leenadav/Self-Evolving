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

## Amendment A1 (29 Nov 2026, about 22:10 UTC; PI request after M11 part B)

**Disclosure.** The planner-arm reports and oracle logs for seeds 15 to 17 were written at about 21:20 UTC, under rev 1.
Nobody has scored them, and nobody has looked at their calls. No key is held by this lane. The P arm is incomplete:
2 of 90 tasks. A1 changes no arm, schedule or primary. It adds one arm, secondaries and a frozen prediction.

**A1.1 Arm added: A-notraffic.** The Q-M-27 learner refitted on seeds 5 to 7 without mass, ord and ord0
(`fit_notraffic.py` → `weights_notraffic.json`, sha256 `5587273f…`). It is run under the same planner, cap and
oracle as A-learned. Why: M11 part B shows that mass and ord0 can re-find the planted region (supp(G) \ supp(D)),
which a real T does not offer. A descriptive check on the already-seen seeds 12 to 14 gives a rank ratio of 0.682
(68 wins / 16 losses), against 0.525 with those features.

**A1.2 Secondaries added** (the primary of section 5 is unchanged):
- paired log2(calls A / calls P) per task, with censored calls counted at 64. One-sided sign test, ties dropped. For
  A-learned, A-notraffic and A-nomass, each against P;
- McNemar at k = 8 for A-notraffic against P;
- k = 32 and k = 64 for every arm, reported in the same table as k = 8 and with equal prominence.

**A1.3 Frozen from the training seeds 5 to 7 (86 tasks with a known site):**
- ρ̂, the learned/random mean-rank ratio, leave one seed out: 0.59, 0.62 and 0.42 (mean 0.54).
- π̂, the share of tasks whose first queried input at the first gap site in the learned order is a gap input,
  checked with the development generator's own fE on training seeds only:
  - 0.58 (50 of 86) under ACQ-1's value order, the one this test uses;
  - 0.87 (75 of 86) under the mass-first value order. That is not used here, and it is the same suspected artefact.

**A1.4 Prediction line (M11).** With π ≈ 0.57, the site prior alone is worth about 0.15 bits of calls. M11 predicts
**no detectable gain at 90 tasks: about 38 calls for A-learned against about 42 passive**. That prediction stands
beside the dev-based one in section 6. If A-learned wins, the M11 line counts it as evidence for the artefact
unless A-notraffic also wins.

**A1.5 Not in this test.** The overlap build, with the gap region inside D at the site, needs a generator option that
does not exist. It is requested from the generator's owner and belongs to the schedule study's prereg as a
co-primary (seeds 18 to 20).

## A1.6 Custody record (CF conditions, 29 Nov 22:47 UTC)
- **(a) Manifest.** `MANIFEST_E2E_PRE_SCORE.txt` (sha256sum format, file sha256 `ba3ac636…0b0b`; not named .sha256 because its paths point into the runner scratch, not the repository) lists 925 files: every planner-arm report
  and oracle call log for seeds 15 to 17 (A-learned, A-nomass, A-notraffic, A-pool-site, A-rand-site, 90 tasks each),
  and the 25 P.json files finished by 22:47:16 UTC.
  - **The manifest was taken after the P runs started.** P began at about 21:20, was paused at about 21:45 and was
    resumed at about 22:15. The manifest also comes after the A1 commit.
  - Read access: only this integration-engineer session's container scratch space. Nothing was copied to shared
    storage, and no other session or person had access.
- **File times per arm** (UTC mtimes of the reports and call logs; 180 files per planner arm):

  | Arm | Earliest | Latest |
  |---|---|---|
  | A-learned | 21:19:31 | 21:27:16 |
  | A-nomass | 21:19:32 | 21:27:17 |
  | A-pool-site | 21:19:33 | 21:27:18 |
  | A-rand-site | 21:19:34 | 21:27:19 |
  | A-notraffic | 22:04:53 | 22:06:31 |
  | P (25 P.json in the manifest) | 21:44:20 | 22:46:25 |

  The four planner arms written before A1 all date from 21:19 to 21:27. A-notraffic dates from 22:04 onward.
- P files written after the manifest will be listed separately in the final handoff manifest, as "after the 925".
- **(b) A-notraffic** ran only after the A1 commit (354badb, 22:04:05 UTC). Its first report was written at
  22:04:53 UTC, with `fit_notraffic.py` and `weights_notraffic.json` (5587273f…) in the sidecar.
- **(c) Secondaries.** Every A1.2 secondary is exploratory. The primary stays A-learned against P (section 5).
- **(d) Nothing read.** No call count, score or key for seeds 15 to 17 was read before A1 or since. The runner prints
  only task directory names, and no report was opened. The keys were moved unread into `keys_for_key_holder/`.
