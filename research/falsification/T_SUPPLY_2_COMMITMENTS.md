# T task source: supply 2 (sealed 3 and sealed 4), hashes and counts only

Written 2026-11-30 by the protocol falsifier, before any arm runs on these pools. No task id or per-task result is in the repository.

## Procedure (the same as pools 1 and 2)
Generator taskgen/1 (custody; the sealed generator is not published), 40 chains x 4 stages = 160 tasks per pool, seeds `Tsealed-3-<salt>` and `Tsealed-4-<salt>` with the same custody salt as pools 1 and 2 (salt not published). Each pool passed the generator's independent pool checker (160 tasks, 40 per intended level). Engine files are hash-disjoint across all five pools (demo, sealed 1 to 4). Labels: MF9 rule d37294a9c9fd882d (full value in the MF9 freeze). Out-of-space flag: T-space grammar rev 1 (t_adapter 6b0dc4b2dbb369d7, t_space a905a773b364e998, coverage 889ca3aa04c37532), run with `env -i`, no network namespace, `-I -B`, on stripped copies (engine.py, probes, task.json only). The selection rule is unchanged: no filtering toward in space. The counts are what the draw gave.

## Commitments (custody sha256)
| Pool | Pool manifest sha256 | Labels file sha256 | Coverage file sha256 |
|---|---|---|---|
| sealed 3 | 4c187501df68619621ffefe1e154f35a2e0c1f16ca9be5cb5cebdf407bf531f3 (sha of its MANIFEST.sha256 file) | 5e31be944fad879a73d8643a3fa3df59a13b0b82f5ea0615124afea2aa0cd0cc | 4d3644a594d1d1988fa192993e2859eaddc3dbfcaf384a58a66dd5366e009e0c |
| sealed 4 | f9d7c16a9f7aead0e19ef2ea0f0331e4574a08be8f468ae5c183c802cb17324e (same) | 807deb317982b72afeb33274d5c94851dd0f508a263c386168c96aa0eb159045 | e5db4fbb8af059acc12bcfe1d6ef6e8c73ad3a8056070c3c27ea2fe5663e51b0 |

(The manifest values are the generator's printed pool manifest sha256.)

## Counts
| Pool | MF9 L1/L2/L3/L4 (all 160) | In space of 160 | In space by stage 1/2/3/4 | In space by MF9 level L1/L2/L3/L4 |
|---|---|---|---|---|
| sealed 3 | 40/40/40/40 | 60 | 14/14/17/15 | 23/23/14/0 |
| sealed 4 | 40/40/40/40 | 62 | 19/18/13/12 | 28/22/12/0 |

In space over the four sealed pools: 65 + 63 + 60 + 62 = 250 of 640 (39 %). Over the two new pools: 122 of 320 (38 %). L4 is out of space in every pool, as the level definition implies.
