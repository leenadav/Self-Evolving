# PREREG_LIB_NULL: exact random-order null for the frequency prior (math lane, M12)

Frozen 2026-11-30T09:24:29Z before any run. Script `lib_null.py` sha256 `f954f9aef94e8ff404bee031688b7063c4b26484495dc527d974f8cd09d9d9dc`. Imports library.py
(sha e29a56e6…, unchanged). Public demo pool only; LLM off; no oracle, claims, INDEX or sealed data.

## Question
RESULTS_LIBRARY.md measured the frequency order against the plain first-appearance order (median gain 3.36 bits).
The plain order is arbitrary, so that gain could reflect a bad baseline. Here every candidate of the same set is
evaluated on the 14 tasks the frequency order covered (train), giving the exact expected rank of a uniformly random
order, E = (N+1)/(h+1), and of the frequency order with random tie-breaking.

## Population
The tasks with `freq.train` true in results/library.json (14). Selection is on the frequency order's own success,
so the comparison is conditional on coverage; it says nothing about the 54 uncovered tasks.

## Predictions (written before the run)
- P1: freq rank < E_uniform in at least 11 of 14.
- P2: median log2(E_uniform / freq rank) >= 2 bits.
- P3: E_freq_tierandom <= E_uniform in at least 12 of 14 (the key, not the tie-break, carries the gain).
- P4: pooled holdout fraction over ALL training-passing candidates < 13/14 (an arbitrary passing fix generalises
  worse than the frequency-first fix).
- P5: median AUC of the key for passing >= 0.7.
A missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B lib_null.py run --pool /mnt/project-files/t_public/demo_pool --library results/library.json --out results/lib_null.json`
