# FILETYPE-3 result: CORRECTED (dev, not counted)

27 Dec 2026. RULE rev 1 (6844446a) at commit 205fcdbd, OK'd by the CF and the red team (RT-26) before the draw. One draw (3,351 files), one run, no change after it.

**What happened.** The FILETYPE-2 rules were retrained on 5,903 labelled files, among them 80 of their 82 mistakes and 700 files of other formats. On the same new files, the rules before and after:

| | before | after | bar |
|---|---|---|---|
| wrong names on 1,468 other plain-text files | 31 (2.1%) | 12 (0.8%) | <= 2%, and a clear drop: 90% interval 0.8 to 1.9 points |
| Python named, of 200 | 179 | 180 | >= 85%, loss <= 3 points |
| Ruby | 183 | 180 | same |
| Go | 199 | 196 | same |
| TOML | 190 | 189 | same |

mimetype 1.4.17 itself names 18, 3, 0 and 0 of them. All four formats are ADDED by FILETYPE-2's bars, and all of mimetype's own tests pass. All five bars hold.
The small loss on Go (199 to 196) is within the bar, but its interval (-3 to -0.5 points) excludes 0; for the other three the interval includes 0. The five shuffled runs named 0 files of each format.

**What it does not show.** That repairing the old rules adds anything over making rules afresh from the same files:

| arm | wrong of 1,468 | Python | Ruby | Go | TOML |
|---|---|---|---|---|---|
| before | 31 | 179 | 183 | 199 | 190 |
| **after** (both halves, 6 of 10) | **12** | 180 | 180 | 196 | 189 |
| learned afresh only | 11 | 178 | 181 | 194 | 190 |
| repaired only | 23 | 184 | 182 | 198 | 190 |
| after, without the 82 mistakes | 12 | 180 | 179 | 195 | 188 |
| nearest neighbour, same files | 63 | 182 | 191 | 188 | 196 |
| random forest, same files | 9 | 166 | 178 | 195 | 187 |

- **No better than re-learning.** After has no fewer wrong names than learning afresh (12 against 11; 90% interval of the difference -0.3 to +0.1 points). Rules made afresh alone also pass every format bar.
- With and without the known mistakes in training: 12 and 12 wrong names.
- Repair alone makes 23 wrong names (1.6%), with the highest Python count.
- The labels were supplied. The engine did not find out by itself that it was wrong.

**Formats never trained on** (limit 5%, not part of the bars): 9 wrong before, 5 after of 415: met. Without close relatives of trained formats: 8 before, 3 after of 334: met. For all 415 the interval of the drop includes 0. On these files
the arm without the mistakes did better (2 of 415). These formats had been looked at in development, so they are "never trained on", not "never seen". 58 held-out test files that were near an earlier file were dropped.
A pass is about formats of the kinds it was taught.

**Formats taught in this round, on new files:** 16 wrong before, 4 after of 252 (all from the extra sources).

**Remaining mistakes, main part (12):** pyx 4 of 4 (Cython, close to Python), md 2, tmpl 2, cfg, hcl, jl, fish 1 each.

**Limits.** Small, public, parseable packages; first 4,096 bytes; four formats chosen after screening. 62 of the 66 plain-text GovDocs files come from sites also in training (different files); there were no wrong names on them before or after.
TOML: 111 of the 122 files not near a training file were named; Python 177 of 197, Ruby 178 of 198, Go 196 of 200. The shuffled runs are a weaker check here (see RULE).

**Files** (`/mnt/project-files/newhost/filetype3/`): result.json 813f635a, run.out a00b3e6f, test rows b777703e, test files.tgz a30b86bb.
