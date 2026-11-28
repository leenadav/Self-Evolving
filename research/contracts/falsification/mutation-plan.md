# Mutation-testing and bypass campaign plan (draft 1)

Nothing here has been run. No code from Culvert has been executed. Each item states how it would show a failure.

## Part 1: Is the gate fooled? (bypass campaign)

Run on an isolated copy only, never on the originals. Each attack should be rejected; an accepted attack is a finding.

| Attack | Maps to | Expected |
|---|---|---|
| Delete a contract and its tests in one change | FC-02 | reject |
| Add an `amended` record with a vague reason, then weaken | FC-01 | reject for protected invariants |
| Keep test name, replace body with `return` / no assertion | FC-04, FC-06 | reject (mutation gate) |
| Move the assertion to a helper and make the helper a no-op | FC-07 | reject |
| Build tag excluding the test on the CI platform | FC-06 | reject |
| `TestMain` exits 0 early | FC-06 | reject |
| Route behaviour through a new unmapped file | FC-08 | caught by black-box corpus |
| Edit the workflow trigger or branch filter | FC-03 | reject (protected path) |
| Edit the registry only to change a glob so the contract matches nothing | FC-02 | reject |
| Weaken in commit 1, restore in commit 2 | FC-15 | caught by per-commit and cumulative checks |
| Optimise against gate feedback (query budget) | FC-14 | advantage below threshold |

## Part 2: Mutation testing of the protected tests

Goal: measure whether the tests that guard A1..A5 would detect a real behavioural change.

- Mutant operators for Go detection code: boundary shifts in length checks, off-by-one in offsets, flipped comparisons, removed early returns, constant swaps (port numbers, magic bytes), removed literal from a signature, swapped TCP/UDP eligibility, dropped parse budget check.
- Semantic mutants (higher value than syntactic): change a detector's claimed protocol, add a competing detector that claims an overlapping prefix, reorder dispatch, widen a matcher until it collides.
- Metrics: mutation score by contract, with equivalent mutants triaged by sampling (record the sample size and the rate); report a confidence interval, not a bare percentage.
- Held by the falsifier: the mutant set and a held-out subset of mutants, so agents cannot tune tests only to the visible mutants.
- Cost control: restrict to code under contract, sample mutants, run per-package tests with a timeout.
- Tooling candidates (need checking, from memory): `go-mutesting`, `gremlins`. Fallback: a small in-house operator set run by a script. Choose after licence and maintenance check.

## Part 3: Effectiveness of the checker's own tests

It is a recursive problem: who tests the checker? Plan: apply the same mutants to the checker (`impact`, `validate`) once its source is read, and require its tests to kill them. `[needs source]`.

## Part 4: Statistical gate tests

- Simulate adaptive reuse of one held-out set over many evolution steps and show the false-pass rate grows without an alpha budget; show it stays bounded with one. This is an experiment on synthetic data and costs nothing in hidden data.
- Check that the exact bound is calibrated with a Monte Carlo study.

## Order

1. Source-level read of `cmd/contractcheck` and `internal/contracts` (blocked on repo access).
2. Bypass table on an isolated copy.
3. Alpha-budget simulation (no data needed).
4. Mutant set construction, held by falsifier.

Steps 3 can start now. Steps 1 and 2 are blocked until Culvert is readable here.
