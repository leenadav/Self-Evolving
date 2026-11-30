# Addendum to PLAN_LIB_BASELINE.md: sealed pools 5 to 8, post-hoc secondary (independently agent-authored, not human-authored)

Written and sha-pinned before any run on a sealed pool. This is a **post-hoc secondary** analysis: the primary M12 verdict is `PREREG_LIBRARY_SEALED.md`
and its amendments; nothing here changes it.
- Code: `lib_baseline.py` sha256 prefix `586ad43851da`, unchanged. Run by the key holder per pool P in {5,6,7,8}:
  `python3 -I -B lib_baseline.py --pool P --prior two_edit_P.json --out lib_baseline_P.json` (same open-task set as the M12 run; `--ref` the M12 result for P so the plain/freq ranks are checked).
  A run with `ref_mismatch` > 0 is void.
- Statistic: the per-task gains (FREQ over RANDOM, over COUNT-SHUFFLED) of the covered tasks (both orders pass train and holdout) of all four pools are pooled;
  the pooled median and the 10000-resample task bootstrap 90% interval (seed 20261130) are reported. Each pool's own median and covered count are also reported.
- Thresholds (as the demo): FREQ over RANDOM pooled median >= 2 bits with bootstrap lower bound > 1 bit, AND FREQ over COUNT-SHUFFLED pooled median >= 1 bit.
  Met = the gain is independently supported on the sealed pools. Not met = the gain is reported as it is, with the M12 verdict unchanged.
- A pool with fewer than 5 covered tasks is reported but adds its tasks to the pool total only; k_pass is reported per task (the demo had k = 1 everywhere).
- SHORT-FIRST is reported as a secondary heuristic with no threshold.
