# FILETYPE-4 result: the engine marks half of its mistakes, and correcting on them helps (dev, not counted)

27 Dec 2026. RULE rev 1 (98f69ee8) at commit 1082c40e, OK'd by the CF and the red team (RT-27) before the draw. One draw (9,937 files), one run, nothing changed after it.
The outcome line reads "MARKS A PART OF ITS MISTAKES; CORRECTING ON THEM HELPS". All bars hold.

**What happened.** The FILETYPE-2 rules got 4,074 new plain-text files without labels. In two rounds the engine marked the 200 it doubted most (its voters split); only those 200 got an answer; it corrected its rules with them.
Then the rules were tried on 4,121 other new files.

**Does it mark its mistakes?** Of the 146 mistakes the starting rules make in the pool, the 200 marked files hold **73 (50%)**. As many random files would hold 7.2; random files with the same engine answers 8.7.
So 10 times and 8 times as many (bars: 5 and 3). Round one held 36, round two 37.
52 of the 146 had all votes alike, which doubt cannot see.

**Does correcting on them help?** Mistakes on the 4,121 test files (wrong name, or none for one of the four formats):

| rules corrected with | answers used | mistakes | wrong names on 2,601 others | Python of 366 | Ruby of 393 | Go of 353 | TOML of 408 |
|---|---|---|---|---|---|---|---|
| nothing (before) | 0 | 164 | 66 (2.5%) | 327 | 361 | 343 | 391 |
| **the engine's own picks** | **200** | **117** | **34 (1.3%)** | **338** | **364** | **341** | **394** |
| random files, 5 draws | 200 | 152 to 165, mean 159.2 | 49 to 60 | 324 to 329 | 352 to 361 | 341 to 343 | 388 to 391 |
| random files with the same engine answers, 3 draws | 200 | 146 to 156, mean 152.3 | 51 to 58 | 329 to 337 | 354 to 361 | 339 to 343 | 386 to 392 |
| picks by a simple method (nearest file) | 200 | 126 | 32 | 337 | 357 | 340 | 392 |
| the whole pool | 4,074 | 105 | 21 | 330 | 363 | 343 | 400 |

- Before against own picks: 47 fewer mistakes, 90% interval of the drop 0.7 to 1.5 points. Of these, 32 are wrong names on other files (66 to 34) and 15 are files of the four formats (98 to 83; Python gives most, Go got 2 worse).
- Own picks against random files: 42 fewer on average, interval 0.7 to 1.3 points, and fewer than each of the 5 draws. Random files themselves gave 5 fewer than before on average, from 12 fewer to 1 more.
- Wrong names 1.3% (limit 2%); the largest loss of recall is Go, 2 files of 353; all of mimetype's own tests pass.
- Not only copies: 69 test files are near one the engine had labelled (mistakes on them 12 to 4). On the 3,821 test files near no file labelled by own picks or random draws: before 152, own picks 112, random 150.8
  (interval own against random 0.7 to 1.3 points).

**What it does not show.**
- **Not better than a simple way of choosing.** Marking files where the engine disagrees with the most similar training file holds more of the old mistakes (85 of 146). The rules corrected on those make 126 mistakes against 117, but the interval
  (-0.0 to 0.5 points) includes 0.
- **The answers come from outside.** The engine marks where it may be wrong; the judge (file name plus the format's parser) says what is right. Without the judge there is no correction.
- **Half stays hidden.** 73 of its 146 pool mistakes were not marked.
- The start was FILETYPE-2's rules, not FILETYPE-3's better ones. Whether a second and third cycle on new files keeps helping was not tried.
- With the whole pool labelled it makes 105 mistakes; the interval against own picks (-0.6 to 0.05 points) includes 0.

**What remains wrong:** of the 34 wrong names 16 are Markdown files, then rst 3.

**The sample.** 1,800 packages per registry, public and small; files that fail their parser were dropped, so a real stream would hold more mistakes. No name, owner or author of earlier samples; 1,158 of FILETYPE-3's 1,523 file owners were
given back when asked again, and all 1,523 are excluded from the rows. Linked packages were kept in one half; no group exceeded 5%, so none was split (largest 28 files). Halves: 4,926 and 5,011 files, all types.

**Files** (`/mnt/project-files/newhost/filetype4/`): result.json 22fd1835, run.out 79ef84e8, sample rows 645a29f1, files.tgz 7c3a369c.
