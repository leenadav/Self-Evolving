# F_RULE: FLOOR-1 with independent seeds (Engineer, 11 Dec 2026). A written rule for CF clearance; no further code until cleared.

> LANDING NOTE (12 Dec 2026): records only. The counts below are POST-HOC, SELECTED-ON, dev, R, n = 2 knockouts, 1 of 2 passes. THE COUNT HAS NO CONTROL ON ONE OF THE TWO: the original-seed control on dk4 died on ENOSPC (disk full) and has not been rerun, so for dk4 there is no comparison against FLOOR-1 with the gap's own seeds. A rerun is a separate follow-up that needs the CF's rerun reason first. Nothing here is a gate, a lever or a counted use. The CF's scan covers dk3 names only; the dk4/DK5 names rest on the key holder's check.


Status: PR #428 (head ff4cd0e6c90bd7531ee8fffa638ab15c34593582) is DRAFT, code unchanged, nothing rerun or tuned on its counts. The rule below describes what that code does. This file was written AFTER the run, so every count in it is POST-HOC and SELECTED-ON (dev, R, n = 2 knockouts picked because they were the supplied FLOOR losses). No gate, no counted use.

## What the rule is
Evidence floor = 8 inputs in a gap (unchanged). FLOOR-1 (#420) lets rows generated from a gap's own seeds join its cluster; the CF's 6 Dec condition is that generated rows may count only when they come from seeds disjoint from the gap's own seeds. This rule implements that and only that.
1. Disjoint seed pool (computed by `floor_acquire.independent_pool`): the gap's own inputs are the ids in the M1 gap's input cluster. The gap's seed labels are the supplied expected labels of those inputs that are labelled. The pool = every labelled dev input OUTSIDE the gap whose supplied expected label is one of those labels, sorted by input id, the first 8 (MAX_INDEP_SEEDS). A pool seed is never one of the gap's own inputs by construction, and the record states `disjoint_from_own` per gap.
2. Generation: the same closed operators (len, pad, splice) and the same keep rule as FLOOR-1 (the base build answers the seed's label, the loop's build does not), applied only to pool seeds. A gap's own seeds generate nothing under the flag.
3. No disjoint seed means the floor is NOT met. A gap with an empty pool gets no rows and stays under the floor; nothing relaxes the floor, the pool cap or the keep rule to make it pass. (Seen: 4 of the 6 dk2 gaps and 3 of the 5 dk4 gaps have pool 0.)
4. Rows count toward the floor only (triage evidence count), never toward gain, admission, ordering or stopping. The rows stay in the run's own floor1 directory and never enter supplied traffic, the holdout or any gate path (unchanged from FLOOR-1). Pass 2 records `n_own`, `n_generated` and `passes_floor`.
5. No threshold, cap or operator changes: floor 8, caps 64 / 512 / 2048 / 24, operators, and the keep rule are those of #420. The only new constant is the pool cap 8, fixed here before any further run.

## Who holds what
- Seed labels and the pool are R, supplied arm only: the labels are the traffic file's supplied labels held in the adapter (`by_id[...]["expected"]`), and the keep rule uses the base build as an answer key. `acquire` refuses `m1_arm == R-none`, so the withheld arm never uses the pool. Nothing here is a D signal.
- Seed ids are the adapter's dev input ids (hash ids over the input bytes), held by the run; the held-out split is refused (`seed_rows` rejects non-dev rows and refuses holdout and sealed paths).
- Gap membership (which ids are "own") comes from the loop's own M1 report on the corpus, not from the knockout.

## Predictions (stated before any further run; on the post-hoc counts below they are descriptions, not tests)
- dk2:k2: does not pass (own n = 3, pool 8, 3 kept rows, 3 + 3 < 8).
- dk4:k1: passes (two gaps with own n = 5 and 2 and pools 7 and 8 give 21 and 24 kept rows, so 26 and 26 >= 8).
- Count: 1 of 2.

## Counts already observed (POST-HOC, SELECTED-ON, dev, R, supplied A, stage classifier pass 2; n = 2)
- dk2:k2 not past S1 (S1 2, S2 0). dk4:k1 past S1 (S1 0, S2 1).
- Original-seed control on dk2 (FLOOR-1 as in #420) reproduces the recorded S1 1, S2 1.
- The original-seed control on dk4 died on ENOSPC (disk full) and was NOT rerun; the recorded #420 result for dk4 stands (FLOOR1_RESULTS). I rerun it only if the CF asks.
- Flag off, set1 dev: ledger_norm sha 1296350260199aec53211715718ae61e9e7a414ab5a222fb7a3d9d656f444f9d = b6d, 146 records.

## What this does not show
Same-label pool is my reading of "disjoint seeds"; a pool by other criteria (any labelled input, a different family) is a different rule. Independence here is of the SEED INPUTS only: the pool inputs share the gap's label, so a bug that affects the whole label class makes the generated rows correlated evidence of one fault. The rule does not make the floor stronger evidence, only independent in its inputs.
