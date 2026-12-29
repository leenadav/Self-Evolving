# FILETYPE-5: does the engine keep getting better over several cycles? RULE rev 1

27 Dec 2026. Lee's card, 21:10Z: "yes, several cycles in a row" (in each cycle new files, 200 automatic checks and a correction, measured on the same new test files; rule and review beforehand). DEV ONLY, not counted.
No spending, no protocol data, no change to the real mimetype project. Nothing of the sample has been drawn. One trial draw of 8 packages per registry under another seed checked the code; no rule was run on it and it is deleted.

**Question.** In FILETYPE-4 one cycle of marking 200 doubted files and correcting took the test mistakes from 164 to 117. Does a chain of four such cycles help, and do cycles 2 to 4 still add something?

**The chain** (`run.py`; `loop.py` and `repair.py` unchanged). Start: FILETYPE-2's frozen rules and their 2,460 training files. In each cycle the engine sees a new stream of files without labels. As in FILETYPE-4 it marks the
100 it doubts most, gets the judge's answers for those only, corrects, marks another 100 and corrects again. It starts the next cycle with the corrected rules and remembers every file it asked about: 800 answers in all.
Correction always starts from the first rules with everything remembered. The marks come from the newest rules. After each cycle the rules are frozen for the test. The test files are never shown to the engine.

**A mistake:** as in FILETYPE-4: a file that mimetype today calls plain text, given a wrong name of the four, or no name although it is one of the four.

**What spent files showed, disclosed** (FILETYPE-2, -3 and -4 samples; mistakes on the test side):

| order | before | cycle 1 | 2 | 3 | random files after 3 (1 draw) |
|---|---|---|---|---|---|
| test = FILETYPE-4's test half (4,121 files) | 164 | 112 | 106 | 101 | 153 |
| test = FILETYPE-2's sample (2,128 files) | 82 | 65 | 58 | 58 | 77 |

**Rehearsal** of the whole script with four streams, test = FILETYPE-4's test half (`newhost/filetype5/rehearsal.out`): before 164, after the cycles 112, 106, 99, 99; random files 153.8, 151.6, 149.2, 142.2 (mean of 5); the simple way
of marking 123, 97, 97, 96, so as good as doubt. Interval of cycle 1 minus cycle 4: -0.05 to 0.7 points: this rehearsal ends in "BUT NO CLEAR GAIN AFTER THE FIRST CYCLE". Wrong names kept falling (66, 40, 30, 24, 17) while from cycle 1 to 4
more files of the four formats were missed (72 to 82).

Most of the gain came in cycle 1. One other way of marking was tried (half doubted files, half files that disagree with the most similar known one): 121, 107, 97 and 69, 47, 55. Not clearly better, so the loop stays as it was. Four cycles
were chosen because the streams allow it, not from a result. The test part is larger than before because a gain of about ten files cannot be told from noise on 4,000.

**Sample** (`draw.py`, once, seed `filetype5`): up to 4,000 new packages per registry, same judge and limits as before, up to ten times FILETYPE-2's files per format. The npm, Go and crates.io lists use other and more slices than before.
No name, owner or author of any earlier sample; no equal head. Packages linked by a name, owner or author form one group (over 5% of the packages: falls back to first owners, as in FILETYPE-4). By hash, two fifths of the
groups are the test part, the rest is split over the four streams. Intervals resample groups.

**Verdict, by the answers of the built Go programs on the test part.** BETTER AFTER 4 CYCLES if all hold:
1. after cycle 4 fewer mistakes than before: 90% interval of the drop above 0;
2. fewer than after 800 random files, 200 from each stream: 90% interval of (mean of 5 draws minus own) above 0, and fewer than at least 4 of the 5 draws;
3. wrong names <= 2% of the plain-text files that are none of the four;
4. no format loses more than 3 points of recall against before;
5. mimetype's own tests that pass today still pass.

Then an ending. **AND KEEPS IMPROVING AFTER THE FIRST** if all of these hold: the 90% interval of (mistakes after cycle 1 minus after cycle 4) lies above 0; it also does on the test files unlike any marked file (similarity under .5),
so near twins cannot carry it; and cycle 4 makes no more mistakes than cycle 2, so one unlucky build of cycle 1 is not enough. Otherwise **BUT NO CLEAR GAIN AFTER THE FIRST CYCLE**.
Random labels also help over more cycles. So the drop from cycle 1 to 4 minus the same drop with random files (mean of 5) gets an interval too, always printed; unless it lies above 0, "KEEPS IMPROVING" is followed by ", BUT NOT CLEARLY MORE THAN RANDOM
LABELS ADD OVER THE SAME CYCLES".

If any of 1 to 5 fails: NO SOUND GAIN OVER 4 CYCLES. Undecidable if the starting rules make fewer than 100 mistakes on the test part, a stream has under 1,000 plain-text files, or a format has under 100 files in the test part. No second draw.

**Printed, no bar:** the mistakes after every cycle, also if one goes up; the same for random files and for a simple way of marking (files where the engine's answer differs from the most similar labelled file, 200 per cycle, also
cumulative, chosen in one round, while doubt re-marks after its first 100); how many of its mistakes the marks held in each cycle, with the expected numbers for random files and for random files with the same answers; test files unlike any marked file, apart.

**Limits known now.** The right answers come from the judge, 200 per cycle. The pools hold only files that pass their own parser. "Keeps improving" is about four cycles on these four formats, not without end. A pass does not say that doubt is
the best way to choose. Whether each single cycle helped is not decided; only first against last.

**Rev 1** (before any draw), from the red team (RT-28): the two extra conditions of "keeps improving" and the comparison with the gain of random labels; from CF: the reason for the prediction and the one-round note. In the rehearsal random files gained as much from cycle 1 to 4 (11.6) as doubt did (13): interval of the difference -0.3 to 0.4 points.

**Prediction.** BETTER AFTER 4 CYCLES: 90%. KEEPS IMPROVING, with or without the addition: 45%; without it: 15%. The rehearsal ended below that bar. It is still near even because the test part should be about twice as large: a gain like the rehearsal's
(13 files of 4,121, about 26 of 8,000) would then lie just above 0. The two extra conditions lower it from the 60% of rev 0.

**Frozen inputs** (sha256, first 8): rules before = filetype2/result.json 16411bbf; training rows ea89d496; exclusions: filetype3/train keys 3a90b4c2, filetype3/test rows b777703e, filetype4/sample rows 645a29f1.
Code: the commit in the review request. No change of bar, method or data after the draw. A crash may be fixed and disclosed; a result is not re-run. **Stop:** report to Lee, whatever the outcome.
