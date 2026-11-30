# E-CUM full accounting on the M3 pilot's chain A (kentries/1): checks per solved task and solved at a common budget

Math lane, 30 Nov 2026. **Exploratory: pilot numbers from one chain, not evidence for any E-CUM hypothesis.** **Descriptive support for the E-CUM readouts.** It adds no hypothesis, line or verdict. It
uses only chain A of the M3 pilot (public part-D draws, seeds 2026120101 to 2026120104, already consumed), with the
rows that the integration engineer copied unchanged to `/mnt/project-files/ecum_pilot_m3/rows/A_E{1..4}_kentries/`.
sha256(rows.jsonl) equals SEAL.rows_sha256 for all 4 runs, and no harm stop fired. Code: `full_accounting.py`
(`--self-test`).

## What is computable now, and what is not
- **Computable from H0 rows:** queries per task, censoring, the validity bit, and K-builder CPU per arm and cycle
  (`kbuilder_cpu_s` in the run log's hand-over events).
- **Not computable: the MF5 charge in query units.** τ (median CPU seconds per A0 query) was never measured, because
  H0 logs no per-task CPU. The readout below is therefore **uncharged**. The bound on what τ can change: the largest
  K-builder CPU of any arm and cycle on chain A is 0.0042 s, so the charge is at most 0.0042 / (32 τ) queries per task.
  It is under 1.3 queries per task when τ ≥ 1e-4 s, under 2% of SELF's lowest late mean (82). It matters only if τ is
  below about 1e-5 s. The IE's 15-minute A0-only rerun under H1 measures τ.
- **DEV-STORE's acquisition is not logged by any harness** (HARNESS_LEDGER_FIELDS.md). Its dev-log script must
  record its own checks, or the full accounting of DEV-STORE cannot be done.

## Chain A, uncharged (Q = 4096; n = 64 late tasks, cycles 3 and 4; 128 for the whole chain)
**CPV = total checks / tasks whose post-arm validity bit is true is the primary rate** (as #367 defines it). CPS = total
checks / dev-accepted tasks is reported beside it.

| cond | arm | late CPV | late CPS | late valid / 64 | whole-chain CPV | whole-chain CPS |
|---|---|---|---|---|---|---|
| E1 | FRESH | 1,215.4 | 1,044.5 | 55 | 1,209.2 | 1,039.1 |
| E1 | SELF | 93.8 | 82.1 | 56 | 374.6 | 324.9 |
| E1 | SHUFFLED | 121.1 | 105.9 | 56 | 408.0 | 353.8 |
| E1 | ORACLE (bound arm) | 175.6 | 104.2 | 38 | 131.1 | 92.2 |
| E2 | FRESH | 1,360.2 | 1,147.7 | 54 | 1,280.9 | 1,090.7 |
| E2 | SELF | 211.9 | 178.8 | 54 | 438.3 | 373.2 |
| E3 | FRESH | 1,208.8 | 1,133.2 | 60 | 1,206.0 | 1,083.5 |
| E3 | SELF | 205.7 | 192.9 | 60 | 423.2 | 380.3 |
| E4 | FRESH | 965.3 | 950.2 | 63 | 1,076.1 | 992.0 |
| E4 | SELF | 130.3 | 128.2 | 63 | 377.4 | 347.9 |

Uncharged (τ unmeasured). Solved at a common per-task budget, late window, SELF / SHUFFLED / FRESH: at Q/64 = 64 checks, E1 43 / 40 / 0, E2
39 / 38 / 0, E3 27 / 25 / 0, E4 40 / 37 / 0; at Q/16 = 256, E1 59 / 56 / 0, E2 54 / 50 / 0, E3 46 / 46 / 0, E4
55 / 53 / 0.

Uncharged (τ unmeasured). Common cumulative budget, whole chain in chain order, B = ¼ of FRESH's whole-chain total (about 32,000 to 35,000
checks): SELF solves 36, 54, 49 and 30 tasks on E1 to E4, and FRESH 32, 33, 33 and 30. At B = ½ SELF solves all 128
and FRESH 61 to 67.

## Readings (descriptive, one chain, the four variants share cycles 1 and 2)
1. **Nothing is censored at Q = 4096.** Every arm dev-accepts all 128 tasks, so CPS equals the mean cost and the
   per-task budget at Q is uninformative. The informative budgets are Q/64 and Q/16. Accounting does not change the
   picture here: SELF is 5.9 to 13.0 times cheaper per valid fix (CPV) than FRESH in the late window (5.9 to 12.7 on
   CPS), and about 2.8 to 3.2 times over the whole chain (on both), where its early cycles count. **Most of that is
   not structure:** SHUFFLED costs only 1.02 to 1.29 times SELF per valid fix (E1 121.1 vs 93.8, E2 241.3 vs 211.9,
   E3 240.4 vs 205.7, E4 132.3 vs 130.3), so most of the gain over FRESH is carried by the store's edit marginals
   (ledger row 23), which a shuffled store keeps. IRRELEVANT is 1.09 to 1.32 times cheaper than FRESH per valid fix.
   This readout is therefore a reuse (R) result with a base-rate carrier. It is not evidence for the discovery
   mechanism (D), and not for H-CUM.
2. **Dev-accepted is not solved.** 1 to 10 of 64 late accepts per arm fail the post-arm validity bit for every arm but
   ORACLE, which has the most: 26 of 64 invalid on E1 (15, 2 and 1 on E2 to E4). ORACLE is fast to *a* dev-passing fix, not to the valid one. So ORACLE is an
   upper bound on dev-accept cost only. Measured as checks per valid fix, SELF beats it on E1 (93.8 vs 175.6). Any
   readout that reports "solved" should say which of the two it counts.
3. **The cumulative readout depends on task order.** In chain order, cycles 1 and 2 come first, and SELF's
   advantage there is small, so at ¼ of FRESH's budget it solves only 0 to 21 more tasks. At ½ it has solved
   everything.
4. **DEV-STORE's acquisition is large under full accounting.** If its dev log costs what FRESH paid per task here
   (992 to 1,091), 96 dev tasks cost about 95,000 to 105,000 checks. That is about 1.3 to 1.7 times FRESH's whole
   late-window spend on chain A (61,000 to 73,000). Charged up front, DEV-STORE cannot beat FRESH at a
   common budget of 1× FRESH's late total, whatever its per-task D_dev. SELF has no such term, because its store is
   a by-product of tasks it must solve anyway (M17 §1). This is an M3 extrapolation from chain A's FRESH costs and does not
   transfer: the decisive chain is taskgen/2, whose per-task FRESH cost is unmeasured. The taskgen/2 figure needs
   the dev draw's own log, which #367's logging rule now requires. It suggests that #360 report D_dev (acquisition-free, as registered) beside a
   full-accounting line for DEV-STORE that includes its dev-log checks.

## Limits
- One chain, uncharged (τ unmeasured), no stop fired.
- The validity bit is the generator's sealed gate on the accepted candidate. On M3 it is a public-generator property,
  not the decisive chain's key holder's gate.
- M3 fails V11 (#297). No arm reads traffic, so costs are unaffected.
