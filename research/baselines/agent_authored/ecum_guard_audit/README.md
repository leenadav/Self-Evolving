# E-CUM guard audit (independently agent-authored, not human-authored)

Implements the contract falsifier's E1 must-fix (property-based adversarial audit of the guard) and the null-store test of the
rev 4 asks. Written without reading kprior's interleave code. Public M3 development seeds only (seed 5, conditions E1 to E5,
stages 1 to 4, indices 0 to 4 = 100 tasks), no sealed data, no LLM, no hidden directory read.

Files: `audit.py` (`--self-test`, `--seed 5 --out ...`), `results/audit_seed5.json` (per task and order), `results/audit_seed5.summary.txt`.

## What it checks
- **Worst case.** For each task and for three COLD orders (the generator's enumeration, a seeded shuffle, the reverse), the
  store's order puts the true fix LAST. It is interleaved with the COLD order, skipping candidates already tried, and the cost
  (candidates tried until the true fix) is compared with the bound.
- **Exact bound.** COLD-first interleave: cost <= 2r - 1. **STORE-first interleave: cost <= 2r, not 2r - 1** (the store's slot
  comes first, so the worst-case cost at COLD rank r is 2r). The text of the rev 4 ask ("cost <= 2 * cold - 1") holds only for
  COLD-first; with the store-first order that M11 and the plan use, the worst task is exactly 1 bit (log2 2) above COLD.
- **Null store.** For three candidate representations built from NO accepted fixes (factorised layers, a joint recipe table, tag
  counts), the interleave must cost exactly r on every task (an empty store scores 0 everywhere, ties go to the COLD position).

## Results (seed 5, 100 tasks, 300 task-order rows)
| | store-first | cold-first |
|---|---|---|
| bound violations | 0 | 0 |
| minimum margin (bound minus worst cost) | 0 (the bound is attained) | 0 (attained) |
| largest worst-case cost over COLD | 1.00 bit | 0.99 bit |

Null store: cost = r on 300 of 300 rows for each of the three representations (the first 30 tasks, 90 rows: 90 of 90).
The self-test (synthetic, 40 tasks) also shows the checker would catch a non-interleaved store (a store prefix before COLD exceeds 2r).
Determinism: the summary is identical on repeated runs with the same seed.

## v2 and production wiring (rounds with the CF; `--v2`, `--prod`)
Run: `python3 -B audit.py --prod --seed 5 --out results/audit_prod_seed5.json` (the production check),
`--v2 --seed 5 --out results/audit_v2_seed5.json` (kprior's public interface plus my own formulations).

**Production check** (`--prod`; `research/rnd/ecum/interleave.py` sha256 7ebb6882…c55164 is verified against the frozen
hash before use and called as a black box through `arm_order`, `interleave` and `store_order`; stores come from the real
`accept_log.append` + `k_builder.build`, SHUFFLED from `k_builder.shuffle`; all bound comparisons are integers):
- 100 tasks x 3 COLD orders x stores {synthetic worst (true fix last), decoy fix set, cover-all fix set}: **0 violations of
  cost <= 2r**, minimum margin 0 (the bound is attained).
- The production order equals my pointer-merge interleave on every case (0 mismatches). The **positional (zip) merge is a
  different definition and is non-production**: it differs on 496 of the cases; it is kept only as a labelled column.
- **FINDING (fixed by the IE in PR #272): the first interleave.py (sha 7ebb6882…) did not give COLD for an empty store**:
  `arm_order(cands, None)` differed from COLD on 285 of 300 task-order cases (per-task vocabulary sizes made the empty-store
  score differ by template), so FRESH was not SELF with an empty store (+0.025 bits mean, +0.43 worst). The audit exited 1 on it. At the
  fixed hash (6a0f711c…bf381df, PR #273; 70447cb0 and 3eeb0668 gave the same numbers) `arm_order(cands, None)` equals COLD on 300 of 300, EMPTY gain is
  exactly 0, and `--prod` exits 0. The audit pins the final hash (override with `ECUM_PROD_SHA`, `ECUM_DIR` for a PR checkout).
- Stores trained on 20 E1 fixes, tested on 80 E2 to E5 tasks (fixed interleave): TRUE +0.54 bits (worst task +1.00 bit, the
  bound), SHUFFLED (`k_builder.shuffle`) +0.24 bits (worst +0.87), EMPTY 0.00.
- kentries/1 only; the other two representations are not built by the IE's code yet.

**kprior and own-formulation check** (`--v2`; kprior called only through `kp_common`'s public functions, file sha256
33dd0f1b…5f64, no interleave exists there): 4,200 rows, 0 violations, 27 tasks with >= 2 accepting candidates all satisfy
first accept <= 2x the cold rank of the first accepting candidate (min margin 296). Adversarial stores from the real
kprior builder and from my joint and tag-count stores (a decoy set and a cover-all set that gives every other factor value
a count): the true fix's store rank averages 0.51 to 0.87 of n (it ties with candidates sharing none of its factors, so
it is not always last). Builder-from-empty-log (kprior): equals COLD on 15 of 100 tasks, +0.43 bits worst; SHUFFLED
(`shuffled_counts`) -0.36 bits mean.

## Limits
- The cost is the rank of the TRUE fix text; multi-accept is covered separately (27 tasks).
- Adversarial stores for kentries/1 are built from fix sets, so the true fix is often tied rather than last; the synthetic
  worst store (true fix last) is what attains the bound.
- Only kentries/1 and my own count stores are covered; representations 2 and 3 of the pilot are not.

## Representation audit (`rep_audit.py`, PI request 30 Nov, CF condition)

Runs the same guard audit for **every representation in `representations.REGISTRY`** through the IE's interface (`rep.build` on logs written by the production `accept_log.append`, `rep.shuffle`, `rep.store_order`, `representations.arm_order`), `interleave.py` pinned at 6a0f711c. 100 public M3 dev tasks (seed 5) x 3 COLD orders x 4 stores (a decoy store chosen as the worst of 6 decoys under that representation, a cover-all store, the E1-trained store and its production SHUFFLED) = 1200 checks per representation, plus the empty-log store and `b""` on every task and order.

    ECUM_DIR=<dir holding representations.py> python3 -B rep_audit.py --self-test
    ECUM_DIR=... python3 -B rep_audit.py --seed 5 --out results/rep_audit_seed5.json

Result on PR #280 head 7b00b76e (kentries/1, kjoint/1): 0 violations of cost <= 2r, 0 violations of the full guard (COLD position p at arm position <= 2p for every p), max position ratio 2.0 (attained), min margin 0, empty-log store and `b""` equal COLD on every task (0 exceptions). kentries/1 reproduces the earlier production numbers (TRAINED +0.5435, SHUFFLED +0.2395, empty 0). kjoint/1: TRAINED +0.4325, SHUFFLED -0.0263 on the same 80 tasks (one train set, E1, tested on E2 to E5). That single split is not representative: on the 360-task chains of `ecum_placebo_decomp`, kjoint/1's SHUFFLED gains +0.60 bits (SELF +1.32), so its placebo is not cleaner than kentries/1's. plib/1 (registered by #286) on main, same audit: 1200 checks, 0 violations of cost <= 2r and of the 2p guard, max ratio 2.0, empty = COLD 0 exceptions, TRAINED +0.5135, SHUFFLED +0.1579 on the 80-task split. All three representations pass; the result file holds all three. The representation files' hashes are recorded in the result JSON; the freeze run must pin them.

## Pre-freeze gate (`prefreeze_gate.py`)

One call for the representation the pilot picks: the guard audit of `rep_audit.py`, the SHUFFLED decomposition of `ecum_placebo_decomp/decomp_rep.py` and a harm-line flag (95% lower bound of the unrelated-chain store's cost increase over FRESH above 1 bit), on fresh public dev seeds given on the command line (5, 11 and 17 are refused: earlier runs). `GATE OK` needs the guard audit to pass and no harm flag; the decomposition (SELF, SHUFFLED, IRRELEVANT - FRESH, SELF - SHUFFLED) is reported, never thresholded.

    python3 -B prefreeze_gate.py --rep <name> --audit-seed <S> --decomp-seeds <A,B,C> --out DIR

`GATE OK` is a diagnostic flag, not evidence for H-CUM or D2 (CF, 30 Nov). The report records the gate's own code sha256 and the interleave pin for the freeze-manifest row.
