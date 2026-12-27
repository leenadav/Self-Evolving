# FILETYPE-5: does the engine keep getting better over several cycles? RESULT rev 1

27 Dec 2026. DEV ONLY, not counted. RULE rev 1 7de2c357, code at 591c4bd7, both reviewers OK on that head. One draw, one run. Data in `newhost/filetype5/` (rows 3ffa7303, result.json 83cd4eae, run.out 1103c16e).

**BETTER AFTER 4 CYCLES, BUT NO CLEAR GAIN AFTER THE FIRST CYCLE.** After four cycles the corrected rules make fewer mistakes on new files than before: 202 instead of 268 of 8,293. The best point was reached after cycles 2 and 3 (187, 185); after the
fourth it was 202. The correction step takes every cycle's result as it comes and does not check whether it got better.

| test mistakes of 8,293 | before | cycle 1 | cycle 2 | cycle 3 | cycle 4 |
|---|---|---|---|---|---|
| doubt (the engine marks 200 per cycle) | 268 | 226 | 187 | 185 | 202 |
| - wrong names, of 5,233 other files | 112 | 88 | 59 | 58 | 43 |
| - files of the four formats missed or misnamed, of 3,060 | 156 | 138 | 128 | 127 | 159 |
| 200 random files per cycle, mean of 5 draws | 268 | 263.6 | 247.6 | 238.6 | 233.4 (227 to 244) |
| simple way: disagrees with the most similar labelled file, one round | 268 | 205 | 232 | 186 | 188 |

By cycle 4 the whole gain is in wrong names (112 to 43). Missed or misnamed files of the four formats are back where they started (156 before, 159 after), and Python fell from 674 right answers after cycles 1 and 2 to 654.

**Bars for "better": all hold.** Drop against before 0.50 to 1.08 points (90% interval); against the mean of the random draws 0.16 to 0.60, and fewer mistakes than 5 of 5 draws; wrong names 43 of 5,233 (0.8%, limit 2%); right answers Python 666 to 654
of 720, Ruby 728 to 718 of 773, Go 764 to 763 of 776, TOML 746 to 766 of 791 (largest loss 1.7 points, limit 3); mimetype's own tests pass.

**"Keeps improving": one of three conditions holds.** Cycle 4 against cycle 1: 0.04 to 0.55 points, above 0. On the 7,943 test files unlike any file marked by doubt: -0.05 to 0.48, not above 0. Cycle 4 has more mistakes than cycle 2 (202 against 187).
The last two conditions came from the red team before the draw; by the rule's first version the ending would have been "keeps improving".
From cycle 1 to 4 random files gained 30 mistakes and doubt 24 (interval of the difference -0.35 to 0.19 points): what doubt gained after the first cycle cannot be told from what random labels give. Still, after four
cycles doubt is ahead of random files at the same number of answers (202 against 233.4, interval above 0).
Cycle 4 against cycle 3: -0.40 to -0.01 points (printed, not a bar), so the interval over test files excludes 0. But the builds of one chain vary by
about that much (the simple chain moved +27, then -46), so it is not shown that a fourth cycle is worse in general.

**A simple way of choosing does about as well.** After cycle 4 it has 188 mistakes against 202; the interval of the difference (-0.39 to 0.06) includes 0. Its numbers jump too (205, 232, 186, 188).

**Marked mistakes per cycle:** 71 of 110, 64 of 99, 51 of 97, 45 of 73 (4.6 to 7.0 expected at random; 4.9 to 8.0 with the same answers). The mistakes are those of the rules at the start of each cycle, so these are not rates of one set of rules.

**Cost:** 200 answers of the automatic judge per cycle, 800 in all.

**Limits.** The answers come from the judge. The files all pass their own parser. Four formats, four cycles, one chain; the build of each cycle varies, as the random draws show. "Unlike any marked file" looks at the files marked by doubt only. Why
the number went up at cycle 4 was not tested.

**Prediction check.** BETTER: 90%, came true. Any form of KEEPS IMPROVING: 45% (15% for the form without the random-labels addition), did not.

**Recommendation (mine).** Give the engine a check of its own before it takes over a correction: it keeps some of the labelled files aside, compares the new rules with the current ones on them, and keeps the current ones if the new are not better.
First on spent files; if it helps there, one new rule and one new run. Files picked by doubt are not like ordinary files, so the next rule must say how the files kept aside are chosen (random ones, or both kinds). These test files are spent.
