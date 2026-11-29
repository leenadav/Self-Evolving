# Q-M-27 prereg: a site prior learned across tasks, against random order, ACQ-1's hand prior and a count prior

**FROZEN rev 1** (29 Nov 2026, integration engineer). `PREREG_QM27.sha256` freezes this file, `qm27.py` and
`weights.json` before any bundle of the test seeds 12, 13 and 14 exists. R&D under `research/rnd/`, not decisive. LLM
off, zero spend, no key, no oracle server, no `*.hidden` (the generator's key directories are deleted unread as each
bundle is written). Seed 11 is ACQ-1's evaluation set and is refused by `qm27.py`.

## 1. Question (M09 Q-M-27)
ACQ-1's tuning set showed H_eff ≈ 37 close to 1/β ≈ 42, and the code-only hand prior tied random order. So the
optimum of one test per candidate is (H_eff+1)/2 and active cannot beat passive. A prior learned on other tasks
moves that only if it lowers E[rank of the gap's site] below (H+1)/2. Does it?

## 2. Data
- M3 generator (main `6875826`), part D, relabel share 1.0, traffic 2,000, 128 labels: the ACQ-1 command, with β from
  `run_dev.beta_for`. 30 tasks per seed (E1 to E5 × stages 1 to 3 × indices 3 and 8).
- Training: seeds 5, 6 and 7 (86 tasks with a known site; 4 have none). Test: seeds 12, 13 and 14 (90 tasks).
- Candidates: ACQ-1's site-level candidates (`planner.site_cells`), H per task.
- A task's gap sites are T's decisive comparisons on the labels.json entries whose label differs from T's answer.
  This is the passive-label view of the gap, not the key. A test task with no such entry is excluded and counted.

## 3. Arms (all rank the same candidates of the same task)
- **LEARNED**: a conditional logit (softmax within a task) on name-free features: depth, nearness, traffic mass,
  ordinary hits, line position, and the comparison's shape (operator, operand node type, constant or not, in a loop).
  L2 0.01, 300 epochs, rate 0.1. The weights are `weights.json`.
- **RANDOM**: expected first-hit rank (H+1)/(g+1), with g gap sites.
- **HAND**: ACQ-1's frozen pool prior (`planner.order "pool"`).
- **COUNT**: the K-prior baseline of the same kind (#229). It uses Dirichlet counts (α = 1) of the gap sites' shapes on
  the training tasks and ranks by P(shape | gap). Ties go by node id.

## 4. Primary and decision
- Primary: per task, LEARNED's rank of the first gap site against RANDOM's expected rank. A one-sided sign test over
  the test tasks, with ties dropped.
- **Supported** when the sign test gives p < 0.05 and the ratio of means (LEARNED / RANDOM) is below 1.
- **Falsified** when the ratio of means is at least 1.
- **Inconclusive** otherwise.
- Secondary, reported without a verdict: sign tests of LEARNED against HAND and against COUNT, and the ratio of means
  for each arm.

## 5. Prediction, stated before the test bundles exist
- Leave-one-seed-out on the training seeds gave LEARNED / RANDOM mean-rank ratios of 0.59, 0.62 and 0.42, with 24 to
  25 wins out of 28 or 29 tasks.
- COUNT gave about 1.0 (0.96 to 1.01), and HAND gave 0.86 on the training seeds.
- Ablations: traffic features alone gave 0.68 to 0.74, and code features alone 0.71 to 0.79. Both carry signal, and
  the combination carries more.
- Predicted on the test seeds: a ratio of 0.45 to 0.7, Supported.

## 6. What a Supported result would and would not mean
- It would mean that E[rank] is well below (H_eff+1)/2 on fresh tasks of the same generator. By M09 Prop 2, the break-even
  is then ρ·H_eff < 1/β, with ρ the ratio, so the learned prior moves this generator to the active side.
- It would not show transfer to another generator or another engine. The prior learns this generator's regularities,
  such as a gap site carrying at least β of the traffic.
- Rank is not calls. Site-level calls also depend on which value of the site is queried first. The end-to-end test is an
  ACQ-1-style run with the learned order, a separate prereg.
- Its training sites come from the passive labels, which is knowledge from earlier tasks. That is allowed as a hashed
  program-tree file (MF11) and is not a reference slot.
