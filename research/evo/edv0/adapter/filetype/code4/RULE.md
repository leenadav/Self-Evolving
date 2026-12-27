# FILETYPE-4: does the engine mark its own mistakes? RULE rev 1

Rev 1 answers the CF's and the red team's (RT-27) reviews of 07e3b382: two bars added, both stricter; halves split by linked owners and authors; near copies shown apart; verdict renamed. Nothing drawn.

27 Dec 2026. Lee's card, 17:05Z: "yes, check it" (the engine marks files it is unsure of, an automatic judge checks only those, and it corrects; one run on new files). DEV ONLY, not counted.
No spending, no protocol data, no change to the real mimetype project. Nothing of the sample has been drawn.

**Question.** In FILETYPE-3 we handed the engine labels for 3,443 more files. Here it gets new files WITHOUT labels and must choose the 200 worth asking about. Do its choices hold its mistakes,
and do the rules corrected with those 200 answers make fewer mistakes on other new files than rules corrected with 200 random files?

**A mistake:** a file that mimetype today calls plain text and to which the rules give a wrong name of the four, or no name although it is one of the four. The rules are asked about no other files.

**The loop** (`loop.py`; it names no format). Start: FILETYPE-2's frozen rules and their 2,460 training files, the state whose mistakes started this line of work, not FILETYPE-3's better rules.
1. *Doubt.* For each pool file, the closest any format's vote is to a tie, less a half if more than one format gets a vote. It uses only the engine's own voters.
2. *Ask.* The judge labels the 100 most doubted files, and no others.
3. *Correct.* `repair.correct` of FILETYPE-3, unchanged: old rules repaired, five voters made afresh, 6 of 10 decides.
4. Once more with the corrected rules: another 100. Always corrected from the starting rules with everything asked so far.

The judge is the file's own name checked by the format's parser, as before. So the engine finds where it may be wrong; the right answer still comes from outside.
Files whose parser rejects them were dropped in the draw, so the pool is cleaner than a real stream. Doubt by split votes is a known idea (query by committee), not an invention of this work.

**How it was chosen, disclosed** (spent files; pool and test are the FILETYPE-2 and FILETYPE-3 test samples, then the other way round). Mistakes on the test side:

| | pool FT2, test FT3 (2,813 files) | pool FT3, test FT2 (2,181 files) |
|---|---|---|
| old mistakes in the pool; among the first 100 picks | 82; 38 (3.8 expected at random) | 99; 31 (3.5) |
| before | 99 | 82 |
| 100 own picks, one round | 80 | 74 |
| 200 own picks, one round | 87 | 66 |
| **200 own picks, two rounds (chosen)** | **79** | **53** |
| 300 / 400, three / four rounds | 85 / 90 | 65 / 66 |
| 100 random files (5 and 3 draws) | 93 to 97 | 81 to 86 |
| 200 random files (2 draws) | 96, 93 | not run |
| whole pool labelled | 82 | 60 |

"Part" is meant: the first 100 picks held 38 of 82 and 31 of 99. Two rounds of 100 are the best of the five tried settings (also 50 picks: 90 in the first direction), so those numbers are optimistic. The numbers jump by several files between settings: more rounds were not better.

**Rehearsal** of the whole script, pool FT2, test FT3 (`newhost/filetype4/rehearsal.out`): picks held 59 of the 82 old mistakes (7.5 expected). Test mistakes: before 99, own picks 80, random 90.8 (mean of 5), random with the same
answers 96.3, simple method 87 (its picks held 63 old mistakes), whole pool 82. Intervals for own picks: better than random 0.1 to 0.7 points; against the simple method -0.1 to 0.6. So a simple method may choose about as well.

**Sample** (`draw.py`, once, seed `filetype4`): 1,800 new packages per registry of FILETYPE-2's five, same judge and limits, but up to four times as many files per format. No name, owner or author of any earlier sample
(FILETYPE-3's test packages are asked again for their authors; their owners are excluded from the rows directly); no equal head. Three trial draws of 8 packages per source under another seed checked the code; one crashed on a package name ending in "gz" (fixed in `code3/sources.py`), no rule was run on them and they are deleted. Packages that share a name, owner or author, directly or through others, form one group, and each group goes whole, by hash, to the pool half or the test half; intervals resample groups. A group with over 5% of the downloaded
packages can only be chained by a string many share (such as "unknown" as author); it falls back to one group per first owner, and the number and size of such groups is printed. No GovDocs and no extra sources.

**Two verdicts, by the answers of the built Go programs on the test half:**
- **MARKS A PART OF ITS MISTAKES** if the 200 picks hold at least 5 times as many of the starting rules' pool mistakes as 200 random files would on average, and at least 3 times as many as
  random files with the same engine answers would (exact expectation: a file no voter fires on is never doubted first, so beating plain random files is easy).
- **CORRECTING ON THEM HELPS** if all hold:
  1. fewer mistakes on the test half than before: 90% interval of the drop above 0;
  2. fewer than after 200 random files: 90% interval of (mean of 5 random draws minus own picks) above 0, and fewer than at least 4 of the 5 draws, because the draws themselves
     differ (87 to 96 in the rehearsal);
  3. wrong names <= 2% of the plain-text files that are none of the four;
  4. no format loses more than 3 points of recall;
  5. mimetype's own tests that pass today still pass.

Undecidable if the pool or test half holds fewer than 50 mistakes of the starting rules, or a format has under 100 plain-text files in the test half. No second draw.

**Printed, no bar:** for every arm, mistakes on test files that are near (similarity >= .5) a file that arm labelled, before and after; own picks against random on the test files near none of them; 3 draws of random files with the same mix of engine answers as the picks (is it the doubt, or only that the picks hold more of the four formats?); picks by a simple method (files where the engine disagrees
with the nearest training file, nearest first); the whole pool labelled; what was picked and why. The outcome line carries the totals of all arms, the
range of the random draws, the near-none subset, how many mistakes the simple method marks, and how many had all votes alike.

**Limits known now.** Mistakes on which all voters agree cannot be doubted: in development 21 of 82 and 31 of 99 had all votes for one format or none at all. No claim is made that the engine beats other methods of choosing.

**Prediction.** MARKS: 95%. HELPS: 60%; the likeliest miss is bar 2.

**Frozen inputs** (sha256, first 8): rules before = filetype2/result.json 16411bbf; training rows ea89d496 (`filetype2/train/`); exclusions: filetype3/train keys 3a90b4c2, filetype3/test rows b777703e. Code: the commit in the review
request. No change of bar, method or data after the draw. A crash may be fixed and disclosed; a result is not re-run. **Stop:** report to Lee, whatever the outcome.
