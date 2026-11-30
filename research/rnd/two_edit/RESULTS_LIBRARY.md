# Results: cross-chain primitive library with a frequency prior (M12)

Prereg: `PREREG_LIBRARY.md`, committed in 5b17799 at 08:12:34 UTC, before the run. The shas match
`PREREG_LIBRARY.sha256`. Public demo pool only. Output: `results/library.json`, log `results/library_log.txt`.

## Numbers

| Quantity | Plain order | Frequency order |
|---|---|---|
| Training passes (of 68 open) | 14 | 14 |
| Covered (train and holdout) | **13** | **13** |
| Holdout pass rate | 0.93 | 0.93 |

On the 13 tasks both orders cover, the frequency order found the fix sooner on **13 of 13**. The median gain is
**3.36 bits** (mean 3.32). The plain ranks run from 32 to 4,349 with a median of 1,385. The frequency ranks run
from 24 to 180 with a median of 80. A task offers a median of about 5,200 library candidates. Seven covers copy in a
helper the target never had (`_xor8` four times, `_csum16` twice, `_sl` once). The other six reuse helpers the target
already had in a new atom. The winning primitive appears in 2 to 5 other chains.

## Predictions
- P1 (plain covers at least 6): **HELD**, with 13.
- P2 (median gain at least 2 bits): **HELD**, at 3.36.
- P3 (frequency better on at least two thirds): **HELD**, on 13 of 13.
- P4 (frequency covers at least as many): **HELD**, 13 against 13.
- P5 (holdout at least 0.8): **HELD**, at 0.93.

## Reading
1. With the leak removed (no material from the target's own chain at any stage), harvesting primitives from
   unrelated tasks closes **13 of the 68** gaps that grammar rev 1, net-greedy and lifted pairs could not. That is
   92 → 105 of 160 on the demo pool. Seven of these are the L4 situation: the fix needs a dependency type
   the engine never used.
2. How many tasks share a primitive is itself knowledge. Ordering by it cuts the search about tenfold (3.4 bits)
   with no loss of coverage. This is a concrete cumulative-knowledge mechanism: the store holds primitives with
   cross-task counts. It adds a primitive layer to M11's factorised store.
3. This is the demo pool, and the operator was designed after looking at it (the leak checks pointed to it). It
   needs fresh pools before anything is claimed: `PREREG_LIBRARY_SEALED.md`.
