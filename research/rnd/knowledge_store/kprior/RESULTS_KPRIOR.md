# K-prior (Dirichlet count prior): results, as pre-registered

Prereg `PREREG_KPRIOR.md`: v1 committed `f56bc09` (2026-11-29 20:44:28 UTC, sha256 `0e8be26d…68f2`), amendment A1 committed `3aef80c`
(20:50:11 UTC, file sha256 `eda8bb3d4def13bd0c7e5ebb272d9e5c5a00249b91d9af4a060779c914ce8a63`). Learning run (seed 11) started after the v1 commit and ended 20:51:34 UTC (420 s);
first evaluation task built 20:51:44 UTC (`results/eval_start_utc.txt`), i.e. 7 min 16 s after v1 and 1 min 33 s after A1. Zero LLM spend, no network,
public M3 generator at `3fde511` (E1 to E4, stage 1, family part D, development seeds 11 and 13), no hidden or sealed data read.

## Verdict (primary, E1, the frozen rule): **HELPS**

d(COLD, KPRIOR) = **+2.105 bits** of log2 check calls, 95 % CI [1.489, 2.713] (>= 0.5 and lower bound > 0); d(SHUFFLED, KPRIOR) = +3.337, CI
[2.794, 3.886] (lower bound > 0). All three HELPS conditions hold.

## IC-1
KPRIOR's order differs from COLD's on **100 of 100** evaluation tasks in every condition (`results/ic1*.json`), checked before any check or submit call.

## E1, 100 evaluation tasks (seed 13), check cap 5000, store from 200 learning tasks (seed 11)
| arm | mean log2 checks (restricted) | restricted mean checks | median checks | coverage within cap | mean submits | mean harm |
|---|---|---|---|---|---|---|
| COLD | 7.858 | 548.0 | 242 | 1.00 | 1.15 | 0.00002 |
| KPRIOR | 5.753 | 179.7 | 61.5 | 1.00 | 1.13 | 0.00002 |
| SHUFFLED | 9.090 | 776.9 | 688 | 1.00 | 1.15 | 0.00001 |
| MIXTURE (w = 0.5) | 7.648 | 418.4 | 291.9 | 1.00 | 1.15 | 0.00002 |

- No run was censored (coverage 1.00 everywhere), so the restricted means equal the plain means. Space size N: median 1359 (1008 to 2976).
- Submits sit at 1.0 to 1.3 in every arm and condition, as the prereg expected; that is why the primary is check calls.
- KPRIOR costs more than COLD on 23 of 100 tasks. MIXTURE: d(COLD, MIXTURE) = +0.210 [-0.326, 0.729]; it costs more than COLD on 48 of 100.
- Store: 200 accepted fixes (200 of 200 learning tasks accepted within the cap), 56 non-zero counts, 1097 bytes of counts
  (`store.json` sha256 `75004aa5…7bac4d`). Build compute: 420 s wall, 109,826 check calls, 217 submit calls (one core).
- Smallest effect detectable at n = 100: about 0.87 bits.

## Amendment A1: eta and the table-shift check (same store, learned on E1)
| condition | d(COLD, KPRIOR) [95 % CI] | predicted (M10) | | d(COLD, MIXTURE) [CI] | eta KPRIOR: mean per task / gain over ceiling | rule label |
|---|---|---|---|---|---|---|
| E1 (same tables) | +2.105 [1.489, 2.713] | +0.94 (after 10 fixes) | INCONSISTENT (higher) | +0.210 [-0.326, 0.729] | 0.856 / 0.940 | HELPS |
| E2 (keys 5 to 8 fresh) | +1.764 [1.117, 2.409] | +1.37 | consistent | +0.259 [-0.243, 0.742] | 0.771 / 0.755 | HELPS |
| E3 (all keys fresh) | +0.580 [0.154, 1.005] | -1.76 | INCONSISTENT (sign) | -0.475 [-0.933, -0.045] (predicted -0.32: consistent) | 0.361 / 0.238 | HELPS |
| E4 (key swap) | +0.514 [-0.120, 1.157] | -0.39 | INCONSISTENT (higher) | -0.506 [-1.100, 0.080] | 0.617 / 0.262 | NO DETECTABLE EFFECT |

d(SHUFFLED, KPRIOR): E2 +2.972 [2.349, 3.556], E3 +1.100 [0.666, 1.531], E4 +1.541 [1.063, 2.028]. Coverage 1.00 and harm below 0.0001 in every arm
and condition. Ceilings (public tables, `results/ceiling.json`, before the run): expected 2.263 (E1), 2.315 (E2), 2.411 (E3), 2.051 (E4) bits; over the
sampled tasks 2.238, 2.335, 2.438, 1.962. Full output: `results/analysis*.txt`.

Reading it (my interpretation; not part of the rule, and not tested here):
- The positive control works: on E1 the count prior recovers about 0.94 of the recipe-table ceiling (gain / ceiling), and 2.1 bits in absolute terms.
  The store had 200 fixes against M10's "after 10 fixes", so the E1 mismatch with +0.94 is expected, not a refutation.
- Under shift the store does **not** lose against COLD, contrary to M10's E3 and E4 predictions. A likely reason (post hoc): the store has three
  factors, and two do not shift between E1 and E3/E4. The offset factor (192 of 200 accepts at offset 0) and the key frequencies inside the
  template factor (the key weights PI are the same in every condition) still help. M10's ceiling and predictions count the recipe table only.
  A factor ablation would test this. It was not pre-registered and was not run.
- The stochastic MIXTURE does not "bound harm" relative to COLD: mixing with a uniform random order makes it close to random search, about 0.5 bits
  worse than COLD under E3 and E4, and it never beats KPRIOR. The space order is far better than random, so a uniform mixture is the wrong safety net here.
  Mixing with COLD's order instead was not tested.

## Deviations
- None from the design. n_learn = 200 and n_eval = 100 as registered, with no infeasible draws and no learning/evaluation overlap in any condition.
- Process note: a concurrent session in the same working tree checked out another branch at 21:01:04 UTC. That was after every run had finished
  (rows files written between 20:59:15 and 21:00:53), and all code had been imported at 20:51. The runs therefore used the generator at `3fde511`
  and the committed code. Analysis and this commit were done in a separate git worktree of `rnd-kprior`, so the other session's checkout was not touched.
- The analysis was first attempted in the shared tree after that checkout and failed (missing file) before printing anything. It was re-run in the worktree.

## Files
`store.json` `75004aa5bacd10c41612dcc4eb4183678475d50bfc24ce4cd3fb5f83bc7bac4d`; `results/rows.json` `293e0738…5780`, `rows_E2.json`
`eebaa8f0…a8e`, `rows_E3.json` `54749a17…e00`, `rows_E4.json` `03dea4b7…dfe`; logs `results/learn_log.txt`, `results/eval_log*.txt`.
