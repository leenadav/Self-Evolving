# Addendum to PLAN_LIB_BASELINE_BC.md: sealed pools 9 and 10, post-hoc secondary (independently agent-authored, not human-authored)

Written and sha-pinned before any run on a sealed pool. **Post-hoc secondary.** The primary verdicts are those of Amendments B and C of `PREREG_LIBRARY_SEALED`; nothing here
changes them or any of their steps, floors or readings. Same pattern as `PLAN_LIB_BASELINE_ADDENDUM_SEALED.md` (#310).

## Notes carried from the CF review of #322 (they bind every reading of this secondary)
1. The seed string is `Random("20261130:<tid>:<seed index>:<mode>")` for Part C and `Random("20261130:<tid>")` for Part B; both are in the frozen script.
2. Step 9's demo null reads "label-wise search closes tasks without a frequency prior", and RANDOM stays the null in any sealed write-up of step 9.
3. Part B licenses "Jaccard", not "similarity": SIM2 (difflib) is a robustness check of the definition, not a test of similarity in general.
4. The intervals are wide (n of tens at most); no threshold below is a significance claim.

## Code and invocation (key holder; frozen script directory, beside `library.py`, `lib_replace*.py` and the other frozen M12 scripts)
- `lib_baseline_bc.py`, sha256 recorded in the PR (the file at the merge commit of this addendum). It reads the key holder's own result files and the pool; it imports the frozen
  M12 scripts unchanged.
- Fresh `--out` paths, no `.log`, the site check as in A3, `env -i python3 -B` (no `-I`), run from the frozen script directory. Per pool P in {9, 10}:
  1. `lib_baseline_bc.py b-list --ref-sim lib_replace_sim_P.json --ref-freq lib_replace_P.json` prints the task ids for Part B (train true under both orders).
  2. for each such id T: `lib_baseline_bc.py b-task --pool P --tid T --out b_P_T.json`.
  3. `lib_baseline_bc.py c-list --ref-d lib_replace_d_P.json` prints the task ids re-run for Part C. **Rule:** every task of `lib_replace_d_P.json` is re-run EXCEPT those with `stuck` set, no fixes and `capped` false
     (stuck at the first label with the whole candidate set exhausted, so no order can fix them: they stay open in every draw). Tasks with `capped` true, and tasks stuck after one or more fixes, are re-run
     (the order decides whether a fix is found within the CAP; a later label depends on the earlier fix). The count of excluded tasks is printed to stderr and released.
  4. `lib_baseline_bc.py c-run --pool P --mode rand --seeds 0:10 --out c_rand_P_0-10.json`, the same for `--seeds 10:20`, and the same with `--mode cs`, all with `--ref-d lib_replace_d_P.json`.
     (File names must contain `_rand_` or `_cs_`; the pooling step selects draws by that.)
  5. `c-freq` is run once per pool with `--ref-d lib_replace_d_P.json --out c_freq_P.json` (the reproduction check: it asserts equality with the key holder's own frozen run; an assertion failure voids that pool).
- Check: `c-pool` asserts that every draw covers exactly the c-list ids (so c-list ids plus excluded ids equal the number of tasks in `lib_replace_d_P.json`); a mismatch voids that pool's Part C.
- Pooling: `b-pool --in b_P_*.json (both pools) --ref-sim lib_replace_sim_9.json lib_replace_sim_10.json --ref-freq lib_replace_9.json lib_replace_10.json --out OUT` and
  `c-pool --in c_rand_*.json c_cs_*.json (both pools) --ref-d lib_replace_d_9.json lib_replace_d_10.json --out OUT`, once per pool and once for both pools together. Task ids are unique across pools
  (the script asserts it). A pool with `ref_mismatch` > 0 (Part B) or a failed `c-freq` assertion (Part C) is **void**, is reported as void and adds nothing to any pooled statistic.
  **All pools and both parts are reported even if every rule fails.**

## Statistic and rules (the same as the demo plan)
Part B: per-task gains of SIM over FREQ, RANDOM (expected log2 over 5000 permutations), SIM-SHUFFLED (200 draws) and SIM2; median, mean, 10000-resample task bootstrap 90 percent interval of the
median, seed 20261130. Reading: **supported** if median SIM over RANDOM ≥ 1.0 with lower bound > 0.5 and median SIM over SIM-SHUFFLED ≥ 1.0; **not supported** if the first median < 0 or the
second < 0.5; otherwise inconclusive; fewer than 5 tasks passing training under both orders is reported as inconclusive. SIM over SIM2 has no threshold.
Part C (rule adapted for the pool size from the demo plan, whose threshold was a mean of at least 4 covers of 18): 20 draws per mode. RANDOM mean covers of the tasks open after step 8b/A (the denominator is the number of tasks in `lib_replace_d_P.json`) as a fraction, beside FREQ's covers: if
RANDOM's mean covers are within one task of FREQ's, or at least 0.8 of FREQ's, the coverage is attributable to the decomposition and not to the frequency order; if RANDOM's mean covers are at most
half of FREQ's, the frequency order is needed. Otherwise inconclusive. Paired checks ratio and holdout rates are reported without a threshold.

## Release (aggregates only)
Only the `summary` object of each `b-pool` output and the whole (aggregate) `c-pool` output are released: counts, medians, intervals, the k_pass distribution (k = 1 and k > 1 counts), the number of tasks excluded from the Part C re-runs (`excluded_open`) and re-run (`rerun`) per pool and pooled, void flags.
The `b-pool` output's `tasks` object, every `b-task`, `c-run` and `c-freq` file, and all per-task rows stay in the key holder's custody (their sha256 recorded). No fix text, atom or task id leaves custody.
