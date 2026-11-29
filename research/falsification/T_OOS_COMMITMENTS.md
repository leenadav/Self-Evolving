# T task source: out-of-space flag under T-space rev 1 (hashes and counts only)

Written 2026-11-29 by the protocol falsifier. No task id or per-task result is in the repository.

## Grammar and method
Grammar rev 1 (research/rnd/t_space, PR #247): t_adapter.py 6b0dc4b2dbb369d7…ebe342, t_space.py a905a773b364e998…f9d0e (full values in GRAMMAR.sha256 there); coverage.py 889ca3aa04c37532… .
Run: Python 3.13.18, `env -i`, no network namespace, `-I -B`, on stripped copies of each pool (engine.py, probes_train.jsonl, probes_holdout.jsonl, task.json only; no oracle.py, claims.json or INDEX.json). A task is in space (`covered_all`) when one candidate of the grammar agrees with every training and holdout probe. Out of space is the complement. The label is judged against the probes' labels only.

## Result files (custody; sha256)
| Pool | sha256 of cov file | In space of 160 | By stage 1/2/3/4 | By MF9 level L1/L2/L3/L4 |
|---|---|---|---|---|
| public-demo (in-sample, the grammar was tuned here) | ab2296fb8eefebbefefd145de8c0cb26435b9737147515115965939765404875 | 61 | 14/16/15/16 | 32/22/7/0 |
| sealed 1 | 70dcf69ed85513d18ee60d1b1ad2b454877db0118213fe803df4d0938c2188f0 | 65 | 16/10/20/19 | 31/21/13/0 |
| sealed 2 | 87f704fee2dac5268b55f786087f72a2053b85793f4f97324bfbb5d5392866ce | 63 | 15/12/16/20 | 29/23/11/0 |

The demo count reproduces the PI's 61 of 160. The sealed pools are the first out-of-sample measurement: 65 and 63 of 160 (41 % and 39 %) against 38 % on the demo.
No L4 task is in space in any pool, as expected from the MF9 level definition (a new relation type). Partial coverage, where a candidate removes some disagreements and adds none, is not counted as in space.
