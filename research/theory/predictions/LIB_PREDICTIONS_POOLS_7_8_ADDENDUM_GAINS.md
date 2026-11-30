# Addendum to LIB_PREDICTIONS_POOLS_7_8.md: what the released pool 5/6 gain lists add (theorist)

**LABEL: written after the 7/8 release (11:48:41Z); post-release, not blind, never scored.** (Fuller text: written after the pools 7/8 primary totals were released (about 11:48:41Z to 11:48:50Z by the PI's and key holder's records; this addendum's commit a0b10655 is 11:48:58Z). It does NOT count as a prediction and is NOT scored. I had not seen any 7/8 total when I wrote it, but the timestamps cannot demonstrate that. Only the main file (d3fb0ef0, commit ba1c4ab0) is scored.) The analysis of the pool 5/6 gain shape below stands as a post-hoc description.

**Order of events, stated plainly.** The main file (sha256 d3fb0ef0ce10703d1c994709adfe41b55a80627097cbbc698b4d917d6ba47694, commit ba1c4ab03151b1e5274fa6883642248f341b5442, 11:48:01Z) was written from the released TOTALS only. The key holder released the per-covered-task gain lists of pools 5 and 6 at 11:47:35Z (compact-JSON sha256 2ec9f9aa6ea5685d4ea00c129f2ce38e9a4901682cbaee42338abea65fc3ddf7), and I read them AFTER the main file was written. So the main file does NOT use the gain lists. This addendum does, and uses no other custody data. I have read no pool 7 or 8 output. Code: `lib_gain_shape.py` (sha256 23d182580b7bfdb1574493d1f671a731119c686cfb93de927e4632126a4aba53). The main file stays the primary record; this addendum is a labelled refinement and is scored separately.

## What the lists show
- Pool 5 (14): 2 gains below 0.2 bit, none in 0.2 to 2, 12 at 2.4 or more; median 3.34, max 5.93.
- Pool 6 (19): 8 gains below 0.2 (six slightly negative, to −0.12), 3 in 0.4 to 0.7, 8 in 2.5 to 3.23; median 0.42, max 3.23.
- Low-gain share 2/14 vs 8/19: Fisher p = 0.13 (not established). Gains of 4 bit or more, 4/14 vs 0/19: p = 0.024 (suggestive; one of several looks, not corrected).
- The distribution is bimodal: a near-zero cluster (the two orders find the fix at the same rank) and a cluster at 2.4 to 3.2 or higher. The pool median is therefore unstable: it sits in the high cluster when the low share is below one half and drops into the low cluster when it exceeds one half. Pool 6's 0.42 is a consequence of 8 + 3 of 19 being at or below 0.67, not of a shifted distribution.
- Pool 6 has no gain above 3.23, pool 5 has four above 4.4. That fits H-A of the main file (low plain headroom in pool 6, a ceiling on log2(plain rank)) better than H-B or H-C, but plain ranks are not released, so it stays a hypothesis.

## Refined predictions for pools 7 and 8 (replace item 4 and 5 of the main file; the rest stands)
Model: each covered task is low (< 0.2 bit) with probability q (Beta(11, 24), from 10 of 33), otherwise a gain resampled from the 23 non-low gains of pools 5 and 6; covered counts from the main file's coverage model; the two pools are treated as exchangeable (this understates between-pool spread, so I shrink).
- Pooled median gain over 7 and 8: 5/25/50/75/95% = 0.0 / 2.4 / 2.9 / 3.1 / 3.1 bit; model P(≥ 2 bit) = 0.79, P(≤ 1 bit) = 0.17. After shrinkage for the unmodelled between-pool spread I record **P(pooled median ≥ 2 bit) = 0.70** (main file: 0.60).
- Per pool: P(a pool's median is below 1 bit) = 0.25.
- Share of covered tasks with gain below 0.2 bit, pooled over 7 and 8: median 0.30, 90% interval 0.12 to 0.50.
- Frequency-worse (gain < 0) share of covered, pooled: median 0.15, 90% interval 0.03 to 0.30 (pools 5 and 6: 1 of 14 and 6 of 19 were frequency-worse).
- Maximum gain in a pool of at least 4 bit: probability 0.55 per pool.
