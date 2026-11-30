# Results: net-greedy two-edit closure on the open T demo tasks (M12)

Prereg: `PREREG_NET_GREEDY.md`, committed in 2463e26 at 07:46:03 UTC. The run started at 07:46:23 UTC, 20 seconds
later, and ended at 07:51 UTC. Code at run time: `net_greedy.py` sha256 `db78f9bc…893ea10e`, unchanged since
2463e26. Pool: `/mnt/project-files/t_public/demo_pool` (public demo pool only; no sealed pool read). Output:
`results/net_greedy.json`, log `results/net_greedy_log.txt`.

## Numbers

| Quantity | Value |
|---|---|
| Open tasks (no greedy cover in `results/two_edit.json`) | 68 |
| Tasks with at least one net-improving first edit | see `n_net_partial` per task |
| Net-greedy fixes that pass training | 2 |
| Of those, also pass the holdout ("covered") | 1 (`tdffd960be65f`) |
| Covered tasks with no clean partial | 1 |
| Holdout pass rate of training passes | 0.5 (1 of 2) |
| Step-2 checks, total | 38,585 |

The covered fix is `r5.a1 drop-atom` followed by `r5.new add-atom v-common`: it replaces an atom rather than
repairing it. The second training pass, `t2e855136c1cc` (`r4.a9 drop-atom`, then `r0.a0 set-const`), fails the
holdout.

## Predictions

- **P1 (at least 5 covered, at least 3 with no clean partial): MISSED.** Only 1 task is covered.
- **P2 (holdout pass rate at most 0.9): HELD**, at 0.5. With 2 training passes this is weak evidence.
- **P3 (overlap with lifted below half): not yet decidable.** Lifted had covered 0 of its first 35 tasks when this
  was written. It is settled in `RESULTS_LIFTED.md`.

## Reading (per section 3 of the prereg)

A miss on P1 means the remaining demo gaps need edit kinds outside T grammar rev 1. That is a grammar question,
not a search question. Allowing harmful intermediate steps does not reach them. The cross-engine donor run
(`PREREG_CROSS_DONOR.md`) tests that reading directly: it adds atoms, rules and helpers taken from other engines.
