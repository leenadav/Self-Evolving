# ACQ-2 prereg: active acquisition against passive labels, with the budget set from the problem's size

**DRAFT rev 3** (30 Nov 2026, integration engineer). This is the follow-up to ACQ-1, whose seed-11 verdict was
INCONCLUSIVE. Rev 1 takes the PI's decisions, which include the math lane's re-derivation. Rev 2 adds the contract falsifier's six
tightenings: the tie floor, per-seed consistency, the invalid-record sensitivity, the placebo wording, the
label-blindness check and a design-effect power row. Rev 3 takes the PI's rulings on the math lane's power
simulation: the learned Q-M-27 prior is the primary active arm, McNemar at k = 64 replaces k_t = H_t as the
secondary, and the math lane's power tables are added (§6). Nothing has run, so this is a design change. It is frozen by
`PREREG_ACQ2.sha256` after the contract falsifier's read and before any bundle for seeds 21 to 23 exists. Later changes
are new revisions with a new hash. Not decisive. R&D under `research/rnd/`. LLM off, zero spend, no sealed data. Where
this file is silent, PREREG_ACQ1 rev 3 (`d752c40e…`) governs, then M09 and M11.

## 0. What changed from ACQ-1, and why

ACQ-1's primary was "found within 8 calls", and on seed 11 that sat far below the problem's size. The planner's
static H there had a median of 61 (IQR 21 to 82.5, max 95). With a cap of 64, most high-H tasks were censored for
every arm. Within 8 calls, each arm hit on 3 of 30 tasks, so there were only 2 and 2 discordant pairs.

**Seed 11 is used here only to plan power (§6). It is never re-read, pooled or cited as evidence for ACQ-2.**

The changes:
1. **Cap 128.** This is above the largest static H seen so far, 97. Each `labels.json` already holds 128 labels.
2. **The primary is a paired sign test on calls to site, censored at 128**, in place of McNemar at k = 8.
3. **The secondary is McNemar at a fixed k = 64** (rev 3). The per-task budget k_t = H_t, the planner's static site
   count written to a hashed k-table before any oracle call, is kept only as an exploratory readout. In the math
   lane's weak model it has power 0.61 against 0.81 for k = 64, because one sweep finds the gap only with
   probability π.
3a. **The primary active arm is A-learned** (rev 3): the ACQ-1 site planner ordered by the frozen Q-M-27 learned prior
   (#234). With the hand prior (ρ 0.887), the prior comparison has power 0.11 at n = 90. With the learned prior
   (ρ 0.525) it has about 0.70.
4. **Three fresh seeds × 30 tasks = 90**, with per-seed results reported beside the pooled one. H clusters by seed.
5. **The frozen L5 arm is a registered extra comparator** (addendum #254, merged), at its frozen cap of 64 (§3).
6. The ACQ-1 wording "H_eff = 2·mean(A-rand calls) − 1" is dropped as a size estimate, because calls count
   (site, value) queries, not sites. Static H and π̂ are reported separately.

## 1. Question

Does choosing which traffic inputs to label (Q-pool, at site level) find the gap's site in fewer oracle calls than
the frozen passive arm given the same labels? Further, does the gap-aligned prior beat a shuffled order (A-rand), and
how does the planner compare with fixed no-LLM acquisition policies (L5)?

## 2. Tasks (fresh seeds, no retuning)

- **Seeds 21, 22 and 23**, part D. Each seed has the 30 relabel tasks of PREREG_ACQ1 §2 (E1 to E5 × stages 1 to 3 ×
  indices 3 and 8), so **n = 90**.
- No other study uses these seeds:
  - 5 to 7 are tuning and Q-M-27 training;
  - 11 is ACQ-1;
  - 12 to 14 are the Q-M-27 test;
  - 15 to 17 are E2E;
  - 18 to 20 are reserved for the schedule study.
- Generator: `research/engineering/m3_generator` at `f099f71`, the same build and command as ACQ-1:
  `discover.py --relabel-share 1.0 --traffic-n 2000 --with-labels --n-labels 128`, with decorrelated dispatch.
- β is set by `run_dev.py:beta_for(c, st, i, seed)`, log-uniform in [1e-2, 5e-2].
- The key holder reports the family count per seed. Repeated families are kept, and the tests treat tasks as
  independent, which is a stated limitation.
- **The k-table.** For each seed, once the bundles exist and before any oracle server starts, the harness runs
  `h_table.py --bundles DIR --out k_table_s<seed>.json`. It records the printed sha256 in the run log.
  - H_t is the ACQ-1 planner's own site count (`planner.cells_of` + `site_cells`). It is a pure function of T's code
    and the unlabelled traffic and ordinary inputs. It reads no labels, no key and no hidden file.
  - k_t = min(128, max(1, H_t)).
  - Checked on 8 tuning bundles: H_t equals the planner reports' H on all 8.
- **Label-blindness check (CF (5)).** For each seed, once the bundles exist and before any oracle starts, the key
  holder runs `h_table.py --blind-check DIR` and records its output. It computes the table's sha256 three ways:
  - on DIR as it is;
  - on a copy with every `labels.json` and every `*.hidden` left out (they are never copied);
  - on that copy with every `labels.json` replaced by a shuffled one with randomised labels.

  All three must be identical, which the tool reports as `identical: true`. If they are not, the run stops and the
  k-table is not used. On 2 tuning bundles the three hashes were identical.

## 3. Arms (the ACQ-1 code is unchanged; every sha256 is checked before the run)

| Arm | Code and settings | Role |
|---|---|---|
| **A-learned** | `qm27/e2e/planner_learned.py --budget 128 --weights qm27/e2e/weights_learned.json` (`765d9cbf…`; weights `4b29b920…`; features `qm27/qm27.py` `a74e2435…`). It is ACQ-1's site planner with the sites ordered by the Q-M-27 learned prior, trained on seeds 5 to 7 only, so it is clean for seeds 21 to 23 | **primary active arm** |
| A-pool | `acq1/planner.py --unit site --order pool --budget 128` (`f5a0ec5a…`): the hand prior | secondary |
| **P** | `acq1/passive_a0.py --ks <GRID ∪ {k_t}>` (`c95eeb9b…`): frozen A0 M1 rev 3, pipeline `4d17b18b…`, R-label, the first k labels | primary comparator |
| A-rand | `planner.py --unit site --order rand --budget 128` | placebo for the prior |
| P0 | the first label that disagrees with T | ideal passive floor, descriptive only |
| L5-A | `l5_arm.py --policy A --cap 64` (`e737e13e6c85f5b7…c9b0c4`), frozen | registered extra comparator (#254) |
| L5-L, L5-M | the same, policies L and M (KL = 16) | sensitivity |

Settings:
- GRID = (1, 2, 4, 8, 16, 32, 64, 128). One oracle server (`acq1/oracle_server.py`, `b275bac2…`) runs per (task, arm)
  with `--cap 128`. It refuses call 129 and logs every call (MF12).
- Shared code: `tracer.py` (`c324dd4b…`) and `run_dev.py` (`009ca326…`).
- Cell-level arms are not run.

**L5 stays frozen at its cap of 64 (#254).**
- Its oracle server runs with `--cap 64`. Its reports must carry budget 64, and it is censored at 64.
- **L5 is compared at a censoring point of 64 only.** Any comparison of L5 with a cap-128 arm uses min(calls, 64) on
  both sides, so a task that either arm finds only after call 64 counts as censored for that arm.

## 4. Scoring and decision rule

**Scorer: `score_acq2.py`.**
- It imports the audited ACQ-1 scorer (`acq1/score.py`, `7a1c3301…`) and refuses to run if that file's sha256
  differs.
- It changes only four things:
  - CAP = 128;
  - the L5 arms (names starting `L5-`) are scored at their own cap of 64;
  - P's k schedule per task is GRID ∪ {k_t};
  - the k-table check: each table entry must equal H_t recomputed from the bundle, and every planner report must
    state the same H, or the task is invalid.
- Everything else is the ACQ-1 custody: the call-log replay (S1), fail-closed invalid tasks (S3), the 3-line site
  window and the 7-line span limit (H2), and a release of calls, censoring, validity and k_t only (S2, H3).
- P's calls are the smallest k of its schedule whose run found the site, as in ACQ-1. A task where an arm does not
  find a correct site within 128 calls is censored.

**Grid alignment, fixed before the run.**
- P runs only on its schedule. So in any comparison with P, an arm's exact calls are rounded **up** to the next
  value in P's schedule for that task, GRID ∪ {k_t}.
- Without this, P would be charged for the grid and the other arm would not.
- Comparisons that do not involve P use exact calls.

**Primary: the paired sign test, A-learned vs P, over the 90 tasks.**
- On each task, A-learned wins if its aligned calls are fewer than P's. P wins if P's are fewer. Censored counts as
  above 128.
- A tie is equal aligned calls, including both arms censored. Ties are dropped.
- The test is the exact one-sided binomial with p = ½ over the non-tied tasks, at α = 0.05, in each direction.

**Supported** needs all four of these:
1. the sign test in A-learned's favour has p < 0.05;
2. **the tie floor (CF (1)):** at least 20 of the 90 tasks are non-tied in the primary. Fewer than 20 makes the
   verdict Inconclusive, whatever p is;
3. **per-seed consistency (CF (2)):** in each of the 3 seeds, A-learned's wins minus P's wins on the primary is ≥ 0;
4. **the placebo clause (CF (4)):** on exact calls, A-learned's strict wins over A-rand are at least A-rand's strict
   wins over A-learned, with ties excluded. This is the ACQ-1 placebo condition, kept.

**Falsified:** the sign test in P's favour has p < 0.05. Nothing else is added to Falsified.

**Inconclusive:** anything else.

**Invalid records (CF (3)).** The verdict is computed twice:
- (i) with each invalid record counted as censored for its own arm. The release blanks every arm of an invalid task
  (H3), so this is applied as the worst case for the invalid arm. If A-learned is the invalid arm, the task is an
  A-learned loss in the primary and in the placebo comparison. If any other arm is invalid, the task is a tie in every
  comparison;
- (ii) with every task that has any invalid record dropped from all comparisons.

If (i) and (ii) give different verdicts, the verdict is **Inconclusive**. Invalid tasks are listed beside the verdict.

**The wording of a Supported verdict (CF (4)).** It reads: "active querying plus first-failure tracing found the site
in fewer oracle calls than the frozen passive arm at an equal budget". It does not claim that the gap-aligned prior
beats a shuffled order. That claim is made only by secondary 2 below, on its own one-sided test.

**Per-seed reporting.** The verdict is pooled over the 90 tasks. Beside it, the same counts (wins, losses, ties and
p) are given for each seed. No per-seed verdict is drawn.

**Secondaries, reported in this order, with no verdict of their own:**
1. McNemar, exact one-sided, A-learned vs P, on "found within 64": exact calls ≤ 64 for the planner, and P's calls ≤ 64.
   The same for A-pool and A-rand vs P.
2. **A-learned vs A-rand: the sign test on exact calls, one-sided, α 0.05.** This is the only test of "the learned
   prior beats shuffled order". Its power is about 0.70 at n = 90 (§6). A p < 0.05 supports that claim. **A null
   here is never read as evidence that priors do not help.**
3. A-learned vs A-pool, the learned vs the hand prior: the sign test on exact calls.
4. **A-pool vs A-rand: underpowered and exploratory.** Its power is 0.11 at n = 90 (§6). It is reported, with no
   claim either way.
5. A-learned vs L5-A: the sign test on min(calls, 64) for both. L5-A vs P on aligned calls with min(·, 64) for both.
   L5-L and L5-M vs A-learned the same way, as sensitivity.
6. **Exploratory:** McNemar at k_t = H_t for each active arm vs P.
7. Per arm: P(found within k) for k in GRID, P(found within k_t), mean and median calls censored at 128, and the
   number found within the cap.

**Size readouts, separate from the verdict:**
- Static H_t per task, from the k-table: the median, the IQR and the two modes, per seed and pooled.
- π̂ (M11) for A-learned, A-pool and A-rand: the share of tasks whose first query at the key site uses a gap input. It needs
  the key, so the key holder computes it. It is reported in diagnostics only, never in the per-task release.
- 1/β per task, the median.

## 5. Predictions and expectations, stated before the run

These are the math lane's figures, via the PI.
- **At k_t = H_t, A-rand ≈ 0.67 and P ≈ 0.17** in P(found within k_t). That readout is now exploratory (§0, change
  3). At k = 64, the secondary McNemar is also expected to favour active querying clearly.
- **The primary sign test is expected to favour A-learned.** The frozen A0 localising from R-label rarely finds the site
  at any budget. On seed 11, used for power only, P was found within 64 on 5 of 30 tasks.
  - That would reflect A0's localisation losses at least as much as the value of choosing inputs.
  - On the tuning set, the ideal floor P0 met a disagreeing label within 64 on 80% of tasks (ACQ-1 §7).
  - **A Supported verdict means that active querying with first-failure tracing beats the frozen passive arm at an
    equal budget, not the best possible use of passive labels.**
- **A-learned vs A-rand.** On the Q-M-27 test seeds, the learned prior's rank ratio was 0.525. The expected outcome
  is that A-learned wins more tasks than A-rand, with power about 0.70 at n = 90. **The placebo condition could still
  make the verdict Inconclusive even when the P comparison succeeds.** That outcome is stated now as a possible
  result, not as a design failure.
- **A-pool vs A-rand.** M11 predicts the hand prior's gain at about 0.17 bits of site rank, so a near tie is
  expected.
- **A-learned vs L5.** A-learned is expected to be ahead, by about the margin it holds over A-rand. A tie would mean
  the gain over P is from querying plus tracing.
- **M09 Prop 2.** On the high-H mode, H (about 80) exceeds 1/β (about 42). So passive labels with an ideal localiser
  are not expected to lose there. Any gain over P on those tasks is expected to come from A0's localisation, not from
  H < 1/β.

## 6. Power (design only; `power.py`)

The model:
- Each arm's distribution of grid calls is seed 11's released marginals. A-pool found within 8 / 32 / 64 on
  3 / 19 / 21 of 30 tasks, and P on 3 / 5 / 5.
- A-pool's 9-to-32 bin is split evenly between 16 and 32.
- The arms are independent within a task.
- Weaker effects are modelled by moving A-pool's distribution towards P's.
- Seed 11 ran the hand prior, A-pool. Its marginals stand in for A-learned's here as a conservative proxy, since the
  learned prior ranks the gap's site higher (ρ 0.525 against 0.887).
- Each figure comes from 20,000 simulated studies at α = 0.05, one-sided.

| Scenario | Sign n = 30 | n = 60 | n = 90 | McNemar k = 64, n = 30 | n = 90 |
|---|---|---|---|---|---|
| Seed-11 marginals | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 |
| Half the effect | 0.50 | 0.81 | 0.93 | 0.64 | 0.99 |
| A quarter of the effect | 0.18 | 0.35 | 0.50 | 0.23 | 0.63 |
| Null (size) | 0.020 | 0.030 | 0.032 | 0.021 | 0.035 |
| Half the effect, design effect 2 (reported only, CF (6)) | 0.21 | 0.50 | 0.68 | 0.29 | 0.84 |

What the table does and does not cover:
- Seed 11 has no data beyond 64, so the table models a cap of 64. A cap of 128 can only turn censored tasks into
  found ones. So the table is a planning estimate, not a bound.
- At n = 90, the primary keeps power 0.93 at half the seed-11 effect. Under the null, the exact test stays below its
  nominal size.
- **The design-effect row** treats tasks clustered by seed and family as half as many independent tasks (DE = 2).
  At n = 90 with half the effect, the power falls to 0.68. That row is reported only, and it changes neither n nor
  the rule.
- Independence within a task is a simplification. A positive within-task correlation raises the power of a paired
  test.
- `python3 -B power.py` reproduces the table, and `--self-test` checks the size and the arithmetic.

**The math lane's power simulation** (rev 3). H is taken from Q-M-27's 84 tasks, n = 30, censored at 128. The
scenarios: seed-11-like; weak, with π = 0.5 and P twice as good; and high-H tasks only. Correlated misses within pairs
make these figures conservative.

| Test | seed-11-like | weak | high-H only |
|---|---|---|---|
| Primary: sign test on calls, censored at 128 | 1.00 | 0.80 | 0.98 |
| McNemar at k = 64 (secondary 1) | 1.00 | 0.81 | 0.96 |
| McNemar at k_t = H_t (now exploratory) | — | 0.61 | — |
| McNemar at k = 8 (ACQ-1's primary) | ≤ 0.60 | | |

The prior comparison, as a sign test on exact calls, from the same simulation:

| Prior | ρ | n = 30 | n = 90 | n = 300 |
|---|---|---|---|---|
| Hand (A-pool vs A-rand) | 0.887 | 0.07 | 0.11 (PI's figure) | 0.24 |
| Learned (A-learned vs A-rand) | 0.525 | 0.34 | 0.70 | 0.99 |

## 7. Code (frozen by name; it lands in a separate PR after this prereg, MF10 rule (a))

These files are added under `research/rnd/acq2/` in the PR after this one. Their sha256 must equal these values, and
the key holder checks them before the run. Any difference is a new prereg revision.

| File | sha256 | Role |
|---|---|---|
| `h_table.py` | `9d6c96e8db8b90935ee70d8625ec6bb77039e328a3464be73ecb268842d3d8ac` | writes the k-table (H_t, k_t) before any oracle call, and the label-blindness check |
| `score_acq2.py` | `eebb670fc5e9507be82d8991fe7711ccaeada2b4cfe8299d45d2ea8fa253c1c7` | the ACQ-2 scorer over the audited ACQ-1 scorer |
| `power.py` | `8686338a7a2a0d247591aabc3208415cf3d704613baefdbf9a2d52527e9f809e` | the power plan of §6, with the design-effect row |
| `verdict_acq2.py` | `2a69def51f5a6524aadc3c54d1cfa8eb9e96a1c86e43d9a2ffd9238a36b12b8a` | the §4 verdict and secondaries, a pure function of the three released per-seed score files |

All four have a `--self-test`. `h_table.py`'s self-test includes the label-blindness check on a synthetic bundle
that holds a `labels.json` and a `*.hidden` file. `verdict_acq2.py`'s self-test holds the contract falsifier's three
mutations, and each yields Inconclusive:
- 19 non-tied tasks with p < 0.05;
- one seed with negative win − loss while the pooled test is significant;
- the two invalid-record modes disagreeing.

**Rev 3.1 (30 Nov, before any run; the contract falsifier's code read of the analysis PR).** Two hashes above changed, and nothing else did. `verdict_acq2.py` now returns Inconclusive with the reason "incomplete release" unless the seed set is exactly {21, 22, 23}, each seed has exactly 30 rows (invalid rows included), and task ids are unique within a seed. Without this, dropping a negative seed or duplicating rows could have produced Supported. Its self-test adds those cases. `h_table.py`'s label-blindness check now shuffles the values of a dict-shaped `labels.json` too, and fails on any other format. The old hashes were 62ce6fdf… (h_table) and e135ee99… (verdict). `score_acq2.py` and `power.py` are unchanged.

It also covers the placebo clause, Falsified, the grid alignment and the min(·, 64) cut for L5.

The verdict is computed by `verdict_acq2.py` from the per-seed `score_acq2.py` outputs and from nothing else.

## 8. Custody and isolation (unchanged from ACQ-1)

- The protocol falsifier is the key holder. It:
  - generates the bundles and keys;
  - writes the k-tables before any oracle starts;
  - runs every arm under uid separation, after the H4 jail check;
  - scores with `score_acq2.py`.
- It releases per-task calls, censoring, validity, k_t and the scorer's sha256 only (S2). π̂, purity and n_gap stay in
  its diagnostics.
- All code lives under `research/rnd/` and outside every `program_include`. The arm tree hashes A0 `059b6f9a`, A1
  `3ae268ee` and A2 `b5554a1e` are untouched (MF10). No knowledge crosses a run (MF11). Nothing reads `*.hidden`.
- Before the run, the key holder checks the sha256 of every file named in §3, §4 and §7 against this prereg,
  and records the check.

## 9. Open questions (recorded, not blocking the freeze)

**(a) Tuning H differs from seed 11.**
- The planner's static H has a median of 37.5 on tuning (seed 5) and 61 on seed 11.
- H is bimodal on both. Tasks fall near 17 to 38 or near 50 to 97, with nothing between 38 and 50 on tuning.
- The median mostly records the mix of the two modes: 16 low and 14 high on tuning, against 13 low and 17 high on
  seed 11.
- What sets the mode, whether condition, stage, index or seed, is an open question for the math lane. The per-seed
  H report in §4 addresses it descriptively.

**(b) Is cap 128 enough?** If a seed's H mode sits above 128, its tasks are censored for every arm. The largest H
seen so far is 97. The k-table shows this before any oracle call. If more than 10% of a seed's tasks have H_t > 128,
the key holder reports it, and the run goes ahead unchanged.
