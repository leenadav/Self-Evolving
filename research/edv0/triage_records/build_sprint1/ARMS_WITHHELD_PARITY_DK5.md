# Arms parity, WITHHELD labels, on the DK5 patch set, default path (14 Dec 2026)

Report-only. **Dev, R. Not a counted use. No rule is chosen.**

#472 covered withheld parity on dev set 1 only. The CF named the patch sets as the remaining gap. The PI cut the scope to the default path: `none`, the path any counted run takes. DK5 W1, W2-10 and W2-30, and all of dk3, are not run. No widening rule passed the LOC rule application (12 Dec), so no counted use of one is in sight. If a widening rule is ever proposed for counted use, its DK5 parity becomes a precondition again.

## Code change in this PR

Before this PR, `plan_compare.py` could build only the builtin set-1 knockouts. This PR adds `--knockout-patch` (repeatable) and `--base`. D0 is now built by `dev_run.build_d0` (#444), the same D0 build that the arms' `dev_run` and SYSTEM's `run/dev_run.py` use.

- With the flags absent, the call is the old builtin set-1 call.
- The output gains `knockout_patches` (path and sha256) and `base` only when they are given.
- There are 2 new tests in `tests/test_knockout_patch.py`. Both fail without the change. The suite has 128 tests OK, and ruff with the CI config is clean.

The run below used main 42ab3ffa plus exactly this diff (sha256 f37082f2…).

## Procedure

The procedure is the one #431 used: `plan_compare.py --labels withheld`, then `check_setup.py --plan-compare`. A run passes when, on every gap, only_system = 0 and only_arm = 0, and the list, order, knowledge, triage and plan are identical.

The inputs come exactly from the DK5 harness spec:
- the harness DK5 traffic file;
- base e5c0f90;
- the six DK5 knockout patches, in spec order;
- seed 0 and cand-cap 40.

## Result

| Set | Rule | rc | Gaps | only_system | only_arm | check_setup | SYSTEM list per gap | Output sha256 |
|---|---|---|---|---|---|---|---|---|
| DK5 | none | 0 | 4 | 0 | 0 | pass, exit 0 | 370 / 200 / 200 / 206 (sum 976) | 61d1a3e247664d30b2c7896cf5cba98f09e67d06151be686f18defc839e26830 |

Custody checks:
- The D0 tree is 0b52fb427a60c8b8962271982291c46049fac21985e7ed55708382c4a77231ee, the same as the tree of the recorded DK5 run 6 (0b52fb427a60c8b8).
- The six patch sha256s recorded in the output equal the DK5 folder's SHA256SUMS.

## Run log

- A W1 run started alongside it at 13:27Z. I stopped it at 15:00Z, before it ended, to free CPU for the default run, because gap 1's M2 was heading for its 7200 s timeout. It was never read.
- Gap 1's M2 took about 1 h 40 min. The full run took about 2 h 15 min.

## Limits

- One patch set, one seed, the default rule only.
- Parity is a membership and order check of the planned candidate lists. It says nothing about closures.

## Where the evidence is

The output, log, RUNS.md, SHA256SUMS and the diff are in the project folder `edv0/build_sprint1/arms_withheld_parity_patchsets/`. They are not committed, because they hold per-gap candidate ids.
