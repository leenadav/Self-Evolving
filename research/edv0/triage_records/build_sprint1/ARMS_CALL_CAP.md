# The arms honour SYSTEM's --replay-call-cap (14 Dec 2026)

**Dev, R, report-only. One arm (CONVENTIONAL), one set (dev set 1), no counted use.** The cap value S = 20 is SYSTEM's choice (SELECTED-ON), not a result.

## Why

ARMS-COST-PARITY found that the arms ignored SYSTEM's `--replay-call-cap` (#447), and #475 made check_setup refuse any mismatch. Without this change, a counted run could never use the cap.

## Change

- Arms `dev_run.py --replay-call-cap S` checks S with the same rule as SYSTEM's Run: a positive int, never a bool. It then sets the shared adapter's `replay_call_cap`, the attribute SYSTEM's Run sets. The adapter's `dev_verify` passes it to both of its projections, anchor and candidate.
- The output records `replay_call_cap_s` only when on. That is the key that check_setup compares with SYSTEM's run_start.
- Off leaves the adapter and the output untouched.
- The flag is refused with `--gate isolated`, because no isolated-gate trace exists for the cap.
- The check_setup message no longer says that the arms do not honour the cap.

## Tests

`tests/test_call_cap.py` has 7 tests:
- validation gives the same verdict as SYSTEM's own `Run.__init__` on 10 values, and SYSTEM refuses the 6 bad ones;
- off leaves the adapter untouched, and on sets the same attribute as SYSTEM's Run;
- a really blocking replay under the real `adapter.dev_verify`: both projections get call_cap = S, and the blocked candidate replay stops at S;
- the CLI refuses the flag with the isolated gate, and refuses 0 and -1.

The suite has 143 tests OK, and ruff with the CI config is clean.

## Evidence runs

CONVENTIONAL on dev set 1 with the #443 SET1ID settings (stub gate, cap = cand-cap = 64, seed 0, d10 dev state). The normaliser is the SET1ID one from #443: it drops keys containing "cpu" or "elapsed", plus code, wall_s and adapter_costs.

| Run | Code | Flag | rc | Result |
|---|---|---|---|---|
| E1 old | main 4e8aedc9 | off | 0 | normalised output equal to E1 new |
| E1 new | this change | off | 0 | equal to E1 old (normalised sha 9577d85e… on both) |
| E2 | this change | `--replay-call-cap 20` | 0 | `replay_call_cap_s` 20 recorded; 0 replay timeouts; normalised output without that key equal to E1 new |

- S = 20 comes from SYSTEM's recorded run_start in `run_e17076bf/cap20_run.jsonl` (sha256 b5f9b152…), the #447 compared run.
- check_setup `--system-run-start` gives:
  - E2 against that run_start (20): pass;
  - E2 against the paired off run_start (None): refused;
  - E1 new (off) against the run_start with 20: refused.
- E2 shows only that the attribute was set and the key recorded. **It shows nothing about enforcement**, because no replay timed out on dev set 1. Enforcement on both projections rests on the blocking-replay unit test.

## Why no plan_compare run

plan_compare never calls `dev_verify`. `grep -c dev_verify plan_compare.py` returns 0, on plan_compare.py sha256 2632ae5c…. The cap affects only dev replays, so a plan_compare run with the cap on would equal the off run by construction. The CF agreed that it would be vacuous.

## Limits and declarations

- The flag is off in every compared or counted run so far.
- Counted use of a cap needs the usual freeze, a Lee-signed prereg and the CF's clearance.
- The arms freeze v7 is already stale, and this PR does not renew it.
- `--parent-relative-cap` (#471) needs the same check once it merges.

## Where the evidence is

Outputs, logs, RUNS.md, SHA256SUMS and the two run_start lines are in the project folder `edv0/triage_plan/step12/arms_call_cap/`. They are not committed, because the outputs hold per-gap ids.
