# FILETYPE-6: can the engine tell a harmful correction and undo it? RESULT rev 1

28 Dec 2026. DEV ONLY, not counted. RULE rev 1 c613078b, code at 557de704, both reviewers OK on that head. One draw, one run. Data in `newhost/filetype6/` (rows e43438c7, files.tgz ab1fbc92, result.json c3820522, run.out 956e9399).

**CHECKING ITSELF LIMITS THE HARM OF WRONG ANSWERS, AND COSTS LITTLE WHEN ALL ANSWERS ARE RIGHT.** In full: it limits the harm of 70% wrong answers that we put in among the marked files of one cycle, with right answers from the check itself. If its own checks
were wrong, the engine could not tell. The bars were set at 70% after a rehearsal with 30% had failed.
"Costs little" is not a measurement here: with right answers nothing was refused, so both engines were the same by construction and the difference is exactly 0. In the second rehearsal one good correction was refused there (185 against 184 mistakes).

| test mistakes of 8,214; before 290, after the first cycle 215 | checks each correction | takes everything over | corrections from wrong answers refused |
|---|---|---|---|
| 70% wrong in cycle 2, mean of 5 draws | 188.4 (184 to 191) | 238.0 (226 to 248) | 5 of 5 |
| 30% wrong (no bar) | 191.4 (180 to 210) | 213.0 (196 to 235) | 3 of 5 |
| all answers right, one chain | 169 | 169 | nothing refused |

| wrong names on 5,053 other files; before 134 | checks | takes everything over |
|---|---|---|
| 70% wrong, five draws | 60, 62, 67, 65, 61 | 53, 46, 49, 52, 46 |
| 30% wrong | 49, 55, 66, 61, 63 | 49, 43, 56, 52, 46 |
| all right | 47 | 47 |

The engine that checks makes a few more wrong names than the other (all under the 2% limit) and fewer mistakes on the files of the four formats: with 70% wrong answers 123 to 129 of
3,161 against 175 to 199.

**Bars, 70% case: all hold.** Fewer mistakes than taking everything over: 0.46 to 0.75 points (90% interval), in 5 of 5 draws; than before: 0.96 to 1.50; wrong names at most 67 of 5,053 (1.3%); no format below its recall before (means: Python 689.4 against 677
of 733, Ruby 746.6 against 742 of 782, Go 797.0 against 796 of 812, TOML 802.6 against 790 of 834); mimetype's own tests pass in all 6.
**The 30% case fails bar 1:** the interval is above 0 (0.17 to 0.36 points) but the check is better in 3 of 5 draws only (one equal, one worse: 210 against 199). Its wrong answers are a part of those of the 70% case, so it is not a separate confirmation.

**The decisions.** The first correction is common to all 11 chains; it was taken over and was better. After it the checking engine decided 22 times in all. By the test files, which it never sees, 21 were right: 13 corrections taken over were all better, 8 of the 9 refused were worse. The wrong one refused rules with 199
mistakes and kept 210. The chains share files and the first cycle, so these are not 22 independent cases.

**Cost:** per cycle 150 answers for marked files and 21 to 50 for the check, and one more batch of files to check the last correction on.

**Limits.** The errors are ours, random, in one known cycle that forgetting removes whole. Nothing is shown for a bad first cycle, for errors spread over all cycles, or for wrong checks. A pass confirms the second rehearsal on new files; it does not show that 70% was a
natural choice. Trying a new version on fresh files before use is common practice; shown is that it works in this loop. Four formats, files that pass their own parser.

**Prediction check.** LIMITS THE HARM 90%: came true. COSTS LITTLE 35%: came true, because nothing was refused. 30% case by bar 1, 50%: did not hold.

**Recommendation (mine).** The engine now adds formats it is given, marks doubtful files, corrects, and holds back a harmful correction. It is still told which formats exist. Next: let it notice by itself a kind of file that nobody told it about, ask one question about it, and
add it. First on spent files. These test files are spent.
