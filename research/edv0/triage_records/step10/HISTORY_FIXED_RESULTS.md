# History-fixed order: results (M1 lane, PI follow-up 3). Report-only, dev, R, SELECTED-ON, n = 2 (1 test unit + 1 control).
Procedure fixed first: HISTORY_FIXED_PROCEDURE.md 8a9426f2 (18:55:44Z), clarification 1 3b903e58 (18:56:31Z), CF-accepted.
"Frozen history" = the EMPTY list (the run's pre-run state), NOT the arms' static_history_dev1. Evidence: step10/history_fixed/.
Runs (HISTORY_FIXED_RUNS.jsonl): set1:k3 18:56:42Z-19:13:31Z rc 0; dk5:k5 19:13:44Z-19:36:51Z rc 0; both masked (7275647f), 42 GB
free at start, 0 survivors, one at a time. Single change: run.edv0's OP.order_score called with history = []. Scan stubbed after the
order record (nothing built or checked). No LLM, no network (M2 --llm off).

## Harm first
The 5 in-cap fixes were each their run's first attempt (lane-stated from the ledgers' attempt order, NOT CHECKED by CF), so their
history was already empty: positions 5, 12, 50, 50, 3 unchanged by construction; 0 pushed past 63. Not a measured result.

## Checks
| unit | trees | knowledge hash | order as a set | order as a sequence |
|---|---|---|---|---|
| set1:k3 | D0 f3af5ac9 + 2 admissions e9eededd, adff1f6e, equal to recorded | equal (b37bda06) | equal (361 entries) | equal |
| dk5:k5 | D0 0b52fb42 equal to recorded | equal (74e0c598) | equal (3,860 entries) | equal |

## Positions of E
| unit | live history (recorded) | empty history (this run) | within 63 |
|---|---|---|---|
| set1:k3 | 206 | 206 | no |
| dk5:k5 (control, predicted 296 and same order) | 296 | 296 | no |

## Reading (rule fixed in advance)
Mechanism NOT supported on set1:k3: with SYSTEM's admissions removed from the history, the order is identical and E stays at 206.
Control dk5:k5 behaved as predicted (same order, 296). Why set1:k3 does not move (offline, from the captured pre-order list and the
same order key): all 205 candidates ahead of E are one-constant edits in E's own family-site tier. With an empty history every
template scores 0.5, so the tie-break (library frequency, then list position) still puts them first (E's library frequency is 0).
The same key with the 9 entries of the arms' static_history_dev1 (one-constant 3 of 8 admitted, rate 0.4) puts E at 1, which is
STATIC's in-sample pick. So the difference between STATIC (1) and SYSTEM (206) comes from the arms' frozen history holding 5 failed
one-constant attempts, not from SYSTEM's own admissions. n = 1 test unit; no lever.
Correction: SET1_K3_ARMS.md's explanation ("SYSTEM's own admissions put every one-constant candidate ahead") is withdrawn; see its
addendum.
