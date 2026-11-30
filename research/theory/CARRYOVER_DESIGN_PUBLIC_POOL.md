# Design: carry-over of promoted knowledge across cycles, on the public demo pool (theorist draft for the math lane to preregister)

Status: a design, not a prereg and not a result. Public demo pool only (the pool of the library-line demos: about 39 chains, about 156 engines, 68 open tasks). No sealed pool is used. The math lane freezes the numbers, the scripts and their hashes before running. Builds on `CUMULATIVE_KNOWLEDGE_VIEW_OPERATORS.md` §3.

## 1. Question
Does an atom that a cycle admitted through Amendment E's guard get used, and used correctly, by a later cycle? The claim under test is only "promoted knowledge is usable and a wrong one is visible", not that the engine improves.

## 2. Cycles
Order the pool's chains by chain id and assign them to cycles in rounds: cycle 1 is chains 1 to ceil(n/4), cycle 2 the next block, and so on to 4 cycles (as in rev 6, K = 4). The order is by id, fixed before running, and never by results. Cycle n+1 sees only the library state produced up to cycle n. Primary comparison is cycle 4 against the state after cycles 1 to 3; cycles 2 and 3 are reported as a curve.

## 3. Promotion rule (uses E)
After each cycle, over its open tasks (those the base library and A's steps leave uncovered):
1. Run E2 (unguarded refit) and E3 (guard2: admit iff |C| >= 4 and the atom accepts at most 1/16 of the near-miss set C; parameters as frozen in Amendment E).
2. **Promote** an atom iff E3 admits it, it covers its source task (`all`), and it passes the holdout (`train` true and all probes true, `all` true). E2-only atoms are never promoted.
3. A promoted atom is stored as a library entry (its FORM plus its constants, with a count of 1; counts update by the B frequency rule as later tasks use it).
Parameters CMIN and RATE are the frozen E values; no retuning on this pool.

## 4. Arms for each cycle n+1
- **Carry:** base library plus all atoms promoted in cycles 1 to n.
- **Base:** base library only (no promotion). Reference for "does carry-over change anything".
- **Placebo-size:** base plus the same number of atoms, taken from E4 (random-contrast) admissions of cycles 1 to n, or if E4 admits too few, from a label-shuffled copy of the Carry atoms (constants permuted among atoms). Reference for "is it the content or just a larger library".
- **Unguarded carry:** base plus atoms E2 admitted and holdout-passed (not E3-gated). Shows what the guard buys across cycles: the same promotion path without it.

All arms use the same operator order and budget on cycle n+1; only the library differs.

## 5. Statistics (counts, not rates; n is a few dozen)
For cycle 4 and pooled over cycles 2 to 4:
- **Uses:** tasks covered whose covering atom is a promoted atom (Carry) or a placebo atom (Placebo-size).
- **Gain:** covers of Carry minus covers of Base.
- **Wrong covers:** tasks where an arm's accepted atom is true on train and false on the task's own holdout probes (same definition as E's wrong). Reported for Carry, Unguarded carry and Placebo-size.
- **Library inflation:** number of candidates evaluated per open task, Carry vs Base, since a larger library can slow search.

## 6. Predictions, committed before the run [P]
- P1: Carry uses >= 2 promoted atoms pooled over cycles 2 to 4: 0.55 (my coverage-per-pool estimate of ~0.2 and E3 admitting ~4 per 28 tasks gives few atoms to use, so a small count is likely).
- P2: Carry uses > Placebo-size uses: 0.65.
- P3: Gain >= 1 at cycle 4: 0.45; Gain <= -1 (net loss): 0.05.
- P4: Unguarded carry has >= 1 more wrong cover than Carry: 0.40 (needs E2 wrongs to be promoted, which holdout-passing already screens, so the guard adds less across cycles than within one).
- P5: Library inflation under Carry is under 10% extra candidates: 0.80.

## 7. Readings
- **Supports "promoted knowledge is used":** P1 and P2 both met and Wrong covers (Carry) <= Base wrong covers.
- **Does not support:** Carry uses <= Placebo-size uses with Carry uses >= 2 (content does not matter), or Carry wrong covers > Base wrong covers.
- **Inconclusive:** fewer than 2 promoted atoms exist at cycle 4. I put 0.30 on this.
Misses are reported plainly. Because the pool was used to develop the library line, this is a mechanism check and not confirmatory; the confirmation is the rev 6 chain.

## 8. Open choices for the math lane
(a) Promotion by holdout alone (drop E3) as an extra arm: it is the "Unguarded carry" arm here, keep it. (b) Whether cycles by chain block leak sharing between chains (a chain's engines share primitives within the chain): block by chain and never split one across cycles. (c) Seeds: none needed; the design is deterministic given the order.
