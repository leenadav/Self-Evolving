# FILETYPE-10 result (29 Dec 2026): about half the wrong names on kinds it never met, for about 5% of its right names

DEV ONLY, not counted. RULE rev 1 (f42dc42b) at 49af2c55, after CF's and the red team's OK. One draw (rows.json 9f3c5ff7), one run (result.json 16733643), no crash, nothing changed since.
19,943 texts: 20 known languages, 19 that turn up from cycle 5 on, 78 that are only in the test (the draw left out 2,340 of their 76,799 texts, those that FILETYPE-9 had tried).

**OUTCOME: KNOWS WHAT IT DOES NOT KNOW, ASKS AND ADDS IT, BETTER THAN ORDINARY WAYS TO REFUSE (on texts of unmet kinds; with all wrong names counted after cycle 8, *cautious* is slightly ahead), BUT DOES NOT FIND NEW KINDS SOONER THAN BEFORE.** All five bars hold in each build. The words in brackets are mine; the program's line does not have them.
The headline means no more than: on never-met languages wrong names fall from 36% to 18% of the texts, at a price of about 5% of the right names. The rule's own reading of it, "refuses most texts of languages it has not met", was loose: 82% get no name, but 64% got none without the check either.

| three builds | engine | without the check | before (FILETYPE-8) | best ordinary way, mean |
|---|---|---|---|---|
| unmet kinds with a wrong name after cycle 4, of 5,540 | 814, 789, 760 | 2,439, 2,305, 2,330 | 2,411, 2,578, 2,298 | *nearest* 1,132 |
| never-met kinds with a wrong name after cycle 8, of 2,340 | 431, 416, 444 | 851, 842, 851 | 829, 818, 870 | *cautious* 468 |
| right names of known kinds after cycle 4, of 3,865 | 3,640, 3,648, 3,643 | 3,768, 3,781, 3,775 | 3,754, 3,778, 3,777 | |
| right names, known and new, after cycle 8, of 7,065 | 6,287, 6,332, 6,310 | 6,665, 6,677, 6,660 | 6,294, 6,557, 6,446 | |
| wrong names, known and new, after cycle 8 | 135, 75, 92 | 193, 117, 126 | 496, 255, 386 | |
| right names of new kinds after cycle 5, of 3,200 | 1,260, 1,867, 1,733 | 1,374, 2,020, 1,910 | 1,395, 1,443, 1,543 | |

- **Bar 1:** wrong names on unmet kinds are about a third of those without the check. **Bar 2:** 96.6%, 96.5%, 96.5% of the right names kept; the bar is 90%, and the 95% it once asked holds too.
- **Bar 3:** 10, 10 and 9 of the 13 new languages with 50 test texts are found well. **Bar 4:** 97.9%, 98.8%, 98.6% of the names of met kinds are right.
- **Bar 5:** 18.4%, 17.8%, 19.0% of never-met texts get a wrong name, against 36.4%, 36.0%, 36.4% without the check; 15.9 to 19.9 points fewer (90% interval).
- **Ordinary ways to refuse,** thresholds tuned on the test: 3.6 to 8.9 points more wrong names than the engine after cycle 4, 0.5 to 2.7 points more after cycle 8. The best of the three is picked on the test too, and closely: 1,403 wrong names for *cautious* against 1,426 for *nearest* after cycle 8, three builds together.
- **New kinds sooner:** the interval is -2.2 to 12.8 points; two builds are ahead of *before* and one behind. Not shown.
- **Price:** 378, 345 and 350 right names fewer than without the check after cycle 8, 5.7%, 5.2% and 5.3%. Against FILETYPE-8's engine: 7, 225 and 136 fewer right names, with 135, 75 and 92 wrong names on known and new kinds against its 496, 255 and 386.

**What limits this.**
- *At the end the engine is level with an ordinary way, and slightly behind it when all wrong names are counted.* After cycle 8, at as many right names, wrong names on known, new and never-met kinds together are 566, 491, 536 for the engine and 513, 487, 517 for *cautious*: behind in each build, by 53, 4 and 19. It is ahead only on never-met texts there, and clearly ahead after cycle 4. The rule's ending counts only unmet kinds. I looked at this sum after the run.
- *Close relatives still pass as known.* Of the 30 texts each, 28 Arabic ones are called Egyptian Arabic, 27 Nepali ones Doteli, 24 to 27 Indonesian ones Banjar, 26 to 27 Russian ones Rusyn. The twelve commonest confusions are 65% to 69% of the wrong names on never-met texts.
- *New languages not found well:* Rusyn, Wu Chinese and Chavacano in each build, Slovak in one.
- The final set was drawn once, but the check was shaped on languages of the same collection. The answers are right and come from us. The engine says only that it does not know; the name comes from our answer.
- Python only; nothing here is built into the Go copy. Text only. Groups are a guess at the page, exist within one language only, and serve as owners. Three builds share one sample.

**Prediction against result.** All bars hold (70%): yes. BETTER THAN (10%): yes, by the rule. SOONER (40%): no. **Missed:** never-met texts with a wrong name were predicted at 7% to 16% and came out worse, at 18% to 19%; without the check 40% to 55% was predicted and 36% came out. The predictions were made after seeing both rehearsals.
