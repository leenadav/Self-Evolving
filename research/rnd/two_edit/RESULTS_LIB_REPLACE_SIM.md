# Results: similarity order for one-atom replacement (M12) — EXPLORATORY

Prereg: `PREREG_LIB_REPLACE_SIM.md`. It was hash-frozen with a copy in the project files at **11:36:06Z**, and the
run started seconds later. The prereg was pushed to git only afterwards (c9bd1c9; that commit message wrongly says
11:30). Per the PI's ruling this is an **exploratory** result: the file-time freeze is recorded, but it is not a
git-pinned confirmatory test. Public demo pool only, never pools 5 to 8. Three disjoint shards ran the frozen
script. Output: `results/lib_replace_sim.json`, log `results/lib_replace_sim_log.txt`.

## Numbers (the same 33 tasks and candidate set as lib_replace)

| Quantity | lib_replace (frequency order) | lib_replace_sim (similarity order) |
|---|---|---|
| Covered | 8 | **9** |
| Holdout pass rate | 0.80 | **0.90** |
| Checks, total | 925,722 | 840,352 |
| Median log2 gain in checks to the fix (10 tasks that pass training in both) | — | **3.99 bits** (range 1.2 to 8.8) |

The fix is found at rank 46 to 797, against 360 to 27,951 before.
- t49dd0f76c29c: 27,951 → 61.
- t189ad5a384d2: 19,590 → 136.
- t2e855136c1cc (marl): the frequency order found a wrong common atom first, which failed the holdout. The similarity
  order finds the right nibble relation at rank 65, and it passes the holdout.

## Predictions
- P1 (6 to 9 covered): **HELD**, 9.
- P2 (median gain at least 2 bits): **HELD**, 3.99.
- P3 (holdout at least 0.7): **HELD**, 0.90.

## Reading
1. **The host tells you what to borrow.** The atom to replace already resembles its replacement: same reader, same
   offsets, same constants (Jaccard 0.6 to 0.8 for 8 of the 9 fixes). Ordering borrowed atoms by their likeness to
   the host atom they would replace is a host-knowledge prior on the **library** dimension. It saves 4 bits, and it
   also chooses better: one more holdout pass, one fewer holdout failure.
2. **This matches the earlier negative result.** The site prior acted on the wrong dimension (RESULTS_LIB_REPLACE_S.md).
   The joint order acts on the right one.
3. **For M2:** a replace operator should rank (site, borrowed atom) pairs by similarity first and by cross-task
   frequency second. A confirmatory test needs a fresh pool with the prereg pushed first. Amendment A (pools 7 and 8)
   runs the frequency-ordered lib_replace, so it does not test this order.
