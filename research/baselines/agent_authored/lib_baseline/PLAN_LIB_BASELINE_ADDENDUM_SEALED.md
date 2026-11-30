# Addendum to PLAN_LIB_BASELINE.md: sealed pools 5 to 8, post-hoc secondary (independently agent-authored, not human-authored)

Written and sha-pinned before any run on a sealed pool. This is a **post-hoc secondary** analysis: the primary M12 verdict is `PREREG_LIBRARY_SEALED.md`
and its amendments; nothing here changes it.
- Code: `lib_baseline.py` sha256 prefix `586ad43851da`, unchanged, copied into the key holder's frozen script directory beside `library.py` (e29a56e6).
  Run by the key holder per pool P in {5,6,7,8}, from that directory, with a fresh `--out` and no `.log` file, and the site check as in A3:
  `env -i python3 -B lib_baseline.py --pool P --prior two_edit_P.json --ref <M12 result for P> --out lib_baseline_P.json` (no `-I`).
  The same open-task set as the M12 run. A pool with `ref_mismatch` > 0 is **void**, is reported as void, and adds nothing to the pooled statistic.
  All four pools are reported even if the thresholds fail.
- Statistic: the per-task gains (FREQ over RANDOM, over COUNT-SHUFFLED) of the covered tasks (both orders pass train and holdout) of all non-void pools are pooled
  by the frozen script `pool_lib_baseline.py` (sha256 recorded in the PR), which reads the four result files and calls `lib_baseline.boot()` unchanged
  (10000 resamples, seed 20261130). No ad hoc pooling. Each pool's own median and covered count are also reported.
- Release: aggregates only (per-pool and pooled medians, intervals, covered counts, void flags) and the k_pass distribution (number of covered tasks with k = 1 and
  with k > 1), pooled and per pool. **No per-task rows** leave the key holder's side.
- Thresholds (as the demo): FREQ over RANDOM pooled median >= 2 bits with bootstrap lower bound > 1 bit, AND FREQ over COUNT-SHUFFLED pooled median >= 1 bit.
  Met = the gain is independently supported on the sealed pools. Not met = the gain is reported as it is, with the M12 verdict unchanged.
- A pool with fewer than 5 covered tasks is reported but adds its tasks to the pool total only; the k_pass distribution is reported as above (the demo had k = 1 everywhere).
- SHORT-FIRST is reported as a secondary heuristic with no threshold.
