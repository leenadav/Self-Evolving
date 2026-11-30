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

## Limits
- The cost is the rank of the TRUE fix text, not the first candidate that passes the local gates, so alternative accepted candidates
  (V3) would lower both costs; the bound is on the true-fix rank.
- The null-store test as written checks the tie-break to COLD and the interleave, not a store trained on uninformative data. A
  SHUFFLED-label store (the E-CUM SHUFFLED arm) needs trained stores and is not part of this audit.
- The three representations are simple count stores written here; the real K-builder output is not read.
