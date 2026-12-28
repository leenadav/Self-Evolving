# FILETYPE-6: can the engine tell a harmful correction and undo it? RULE rev 1

28 Dec 2026. Lee's card, 05:45Z: "yes, add a self-check" (the engine compares every correction with the version before and takes it over only if it is better; first on old files, then one run). DEV ONLY, not counted.
No spending, no protocol data, no change to the real mimetype project. Nothing of the sample has been drawn. One trial draw of 8 packages per registry under another seed checked the code; no rule was run on it and it is deleted.

**The check.** A correction made in one cycle is tried on the next cycle's new files, before anything else is done with them. The engine finds the files on which the old and the new rules answer differently, takes up to 50 of them at random and asks
the judge about those only. It takes the correction over only if the new rules are right more often than the old ones (a tie keeps the old). Otherwise it keeps the old rules and forgets the answers that correction was made from. The
answers of the check itself are always remembered. Then it marks 2 x 75 files and corrects, as in FILETYPE-4 and -5 (`loop.py`, `repair.py` unchanged).
Four streams: three corrections, each checked on the next stream; at most 200 answers per stream.

**Two situations, same files.**
1. *Wrong answers in one cycle.* In the second cycle each answer for a marked file is wrong with chance 70% (another one of: the four formats, none of them; the same wrong answer for the same file in both engines). Five draws of these errors.
   All other answers, those of the checks included, are the judge's. The same again with 30%, printed without a bar.
2. *All answers right.* One chain.

**Compared with** the same engine that takes every correction over and forgets nothing. It does the same comparisons and hears the same kind of answers, as many; the decision is the only difference. The first cycle is common to all.

**What spent files showed, disclosed** (test mistakes; before 268 of 8,293 in orders A and B, 392 of 10,323 in C):

| development, one chain each | with the check | without (200 marked per cycle, no comparisons) |
|---|---|---|
| all right, order with FILETYPE-3's sample first | 196 | 192 |
| all right, order C | 263 | 266 |
| 30% wrong in cycle 2, orders A, B | 177, 209 | 234, 232 |
| 70% wrong in cycle 2, orders A, B | 186, 203 | 295, 332 |

So with right answers the check does not help; its use is against harm. That is why the bars are about wrong answers. In this table the engine with the check also heard right answers from its checks, which the other did not, so it flatters the check. Two other forms were dropped: comparing on the unmarked files of the same cycle (too few differences: 1 to 15), and choosing old or
new for each format apart (201 and 256, no better).

**Two rehearsals of the whole script on FILETYPE-5's sample, disclosed.** The first (`newhost/filetype6/rehearsal1.out`) had only 30% wrong answers and ended in NO SOUND GAIN: such errors hardly hurt the engine that takes everything over (mean 209.8 against
200.2, 187 with right answers), and the check was better in 2 of 5 draws only. **So the bars were moved to 70%, where there is harm to undo, after seeing that.** The second (`rehearsal2.out`, streams in reverse order, this script before rev 1) passes every bar:

| test mistakes of 8,293, before 268, after the first cycle 216 | checks | takes everything over | corrections from wrong answers refused |
|---|---|---|---|
| 70% wrong, mean of 5 draws | 191.2 (173 to 205) | 286.8 (274 to 311) | 5 of 5 |
| 30% wrong | 204.4 (193 to 216) | 221.2 (204 to 234) | 4 of 5 |
| all right | 185 | 184 | - |

With right answers it also refused one correction that was no worse (184 against 185).

**Sample** (`draw.py`, once, seed `filetype6`): as FILETYPE-5: same lists, judge, limits, linked groups, four streams (three fifths of the groups) and test part (two fifths). No name, owner or author of any earlier sample, FILETYPE-5's
included; no equal head. Intervals resample groups.

**Verdict, by the answers of the built Go programs on the test part.** CHECKING ITSELF LIMITS THE HARM OF WRONG ANSWERS if all hold (with wrong answers, mean over the 5 draws, unless said otherwise):
1. fewer mistakes than the engine that takes everything over: 90% interval of the difference above 0, and fewer in at least 4 of the 5 draws;
2. fewer mistakes than before the first cycle: 90% interval above 0;
3. wrong names <= 2% of the plain-text files that are none of the four, in every one of the 6 chains that check (right answers, five draws of 70%);
4. no format loses more than 3 points of recall against before;
5. mimetype's own tests that pass today still pass, in all 6.

Then an ending: AND COSTS LITTLE WHEN ALL ANSWERS ARE RIGHT if, with right answers, the 90% interval of (with the check minus without) lies below 0.1 points, or below 5% of the
mistakes of the engine without the check if that is more (about 8 to 10 files); otherwise BUT ITS COST WHEN ALL ANSWERS ARE RIGHT IS NOT SETTLED. With one chain and builds that vary, the interval is about 0.25 points to each side unless the check
refuses nothing, so the second ending is the likely one; it does not mean that a cost was found.
If any of 1 to 5 fails: CHECKING ITSELF SHOWS NO SOUND GAIN. Undecidable if the starting rules make fewer than 100 mistakes on the test part, a stream has under 1,000 plain-text files, or a format has under 100 files in the test part. No second draw.

**The result line itself says** that the wrong answers were put in by us in one cycle, that the checks heard right answers, that the bars were set at 70% after the 30% rehearsal failed bar 1, and how the 30% case does by bar 1.

**Printed, no bar:** everything above for 30% wrong answers; every check of every chain: how many files differed, how many were asked, who was right how often, the decision, and the test mistakes of both versions, so also the decisions that were wrong.

**Limits known now.** The wrong answers are made by us, at random, in one known cycle, and only for the marked files; the checks hear right answers. If the checks were wrong too, the engine could not tell. The judge is a parser, so such errors are a model of a bad
source, not something seen. The check needs up to 50 answers per cycle and a next batch of files. Trying a new version on fresh files before use is common practice; what is tested is whether it works in this loop. 70% is a source that is wrong more often than right; nothing is claimed for
other shares beyond the two shown. For the same draw the wrong answers of the 30% case are a part of those of the 70% case, so the two are
not independent. A pass confirms the second rehearsal on new files; it does not show that 70% was a natural choice. The first correction is never made from wrong answers here. Each chain is one build; builds vary.

**Rev 1** (before any draw), from the red team (RT-30): the limit for "costs little" was 0.5 points (about 41 files, too lenient); the result line carries the limits of the claim and the 30% case.

**Prediction.** LIMITS THE HARM: 90%. AND COSTS LITTLE, given that: 35%. The 30% case, by the same bar 1: 50%.

**Frozen inputs** (sha256, first 8): rules before = filetype2/result.json 16411bbf; training rows ea89d496; exclusions: filetype3/train keys 3a90b4c2, filetype3/test rows b777703e, filetype4/sample rows 645a29f1, filetype5/sample rows 3ffa7303.
Code: the commit in the review request. No change of bar, method or data after the draw. A crash may be fixed and disclosed; a result is not re-run. **Stop:** report to Lee, whatever the outcome.
