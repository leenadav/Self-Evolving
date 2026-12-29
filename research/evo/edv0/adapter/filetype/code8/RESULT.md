# FILETYPE-8 result: passes. The engine starts from nothing, knows more after every cycle and loses more old mistakes than it makes. DEV ONLY, not counted

28 Dec 2026. RULE rev 1 (b09040e5), code at f771ff92: engine.py b3d7a25f, run.py 36576b51, draw.py 0d89995a. One draw (20:13Z, seed `filetype8`), one run (21:02Z). CF and the red team (RT-36) approved the head before the draw.
The first start of the draw (draw.py 1c6bdaea, 19:41Z) crashed on a reply cut off on the way, before any file was chosen; it was fixed, approved again and started from the beginning.
The sample is new files, not new kinds for us: common file types in package registries, and the answers are file endings.

**Outcome line of the run (shortened):** STARTING FROM NOTHING, KNOWS MORE AFTER EACH STEP AND CORRECTS ITSELF MORE THAN AN ORDINARY LEARNER DOES, BETTER THAN ORDINARY METHODS.

**How to read the two comparisons.**
- *MORE THAN AN ORDINARY LEARNER DOES* is what the rule's test gives (0.04 to 0.52 points), but it is not solid, and I would not claim it (a reading after the run, not registered). It comes from build 1 alone; in builds 2 and 3 the ordinary learner has the better balance (table below). The interval resamples owners, not builds.
  In rehearsal 5 the same test gave the opposite. The engine with a random forest in place of our rules has a better balance in all three builds. I had given these words 5%.
- *BETTER THAN ORDINARY METHODS* means exactly this: 0.46 to 0.99 points more right names than the best rival, on three builds of one sample. That rival is the same engine with a random forest in place of our rules.

| bar | result | holds |
|---|---|---|
| 1. at least 10 kinds found well in each build | 14, 12, 13 | yes |
| 2. at least 90% of the names right in each build | 95.7%, 95.4%, 95.6% | yes |
| 3. more right names after cycle 4 than after 2, and after 8 than after 4 | +9.3 to +10.3 points; +3.6 to +4.3 points | yes |
| 4. more early mistakes gone than right names spoilt, in each build and on average; smaller share of wrong names | see below; +2.7 to +3.2 points | yes |
| 5. mimetype's own tests still pass | all pass | yes |

The older, harder bar 4 (half of the early mistakes gone in each build) holds too: 63%, 58%, 52%.

**What it knows after each cycle** (100 answers each; 7,406 plain-text test files):

| cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| right names, build 1 | 4,266 | 5,205 | 5,530 | 5,870 | 5,928 | 5,995 | 6,060 | 6,120 |
| build 2 | 4,497 | 4,938 | 5,618 | 5,832 | 5,948 | 5,998 | 6,092 | 6,124 |
| build 3 | 3,850 | 5,172 | 5,551 | 5,789 | 5,966 | 6,012 | 6,055 | 6,125 |
| kinds found well, builds 1 / 2 / 3 | 4 / 5 / 4 | 8 / 9 / 6 | 11 / 12 / 11 | 12 / 13 / 12 | 12 / 12 / 13 | 13 / 12 / 13 | 12 / 11 / 13 | 14 / 12 / 13 |

Right names grew after every cycle in every build; the number of kinds found well did not (build 2 went from 13 to 11 and back to 12). At the end 86%, 87% and 86% of the files get a name; the rest get none.
Found well in all three builds: C, cfg, Go, Markdown, Protobuf, Python, Ruby, Rust, SQL, TOML, YAML. In two builds: JavaScript, TypeScript, reStructuredText.

**Correcting itself.** Files that had a name after cycle 2, looked at again after cycle 8. "Gone" is right now or no name now. Per build:

| | wrong after cycle 2 | of these gone | right names spoilt | gone minus spoilt | wrong share, cycle 2 to 8 |
|---|---|---|---|---|---|
| engine | 431, 436, 341 | 273, 255, 176 | 25, 17, 16 | 248, 238, 160 | 7.7 to 4.3%, 8.1 to 4.6%, 6.2 to 4.4% |
| ordinary learner, asks where in doubt | 293, 471, 357 | 152, 281, 185 | 11, 15, 8 | 141, 266, 177 | 5.9 to 4.0%, 8.9 to 4.4%, 6.6 to 4.3% |
| engine's guesser alone | 337, 350, 322 | 211, 194, 151 | 12, 8, 11 | 199, 186, 140 | 6.4 to 4.0%, 7.2 to 4.2%, 6.0 to 4.0% |
| random forest in place of our rules | 438, 495, 351 | 275, 306, 171 | 12, 9, 6 | 263, 297, 165 | 7.6 to 4.2%, 8.8 to 4.3%, 6.3 to 3.8% |
| ordinary learner, asks at random | 190, 179, 262 | 55, 79, 71 | 1, 1, 2 | 54, 78, 69 | 4.0 to 4.1%, 3.9 to 4.4%, 5.0 to 4.3% |

The rivals' levels are chosen at the last cycle and used at cycle 2 as well. Asking at random corrects least because it had made few early mistakes; that does not make it a weaker corrector. The answers are right and come from us; nobody tells the engine which old names were wrong.
Of the engine's 1,208 early mistakes 511 got the right name, 193 lost their name and 504 are still wrong.

**Compared with other methods**, 800 answers each, right names at the level most favourable to each:

| | build 1 | build 2 | build 3 | mean |
|---|---|---|---|---|
| engine | 6,120 | 6,124 | 6,125 | 6,123 |
| the engine with a random forest in place of our rules (best rival) | 6,057 | 6,078 | 6,074 | 6,070 |
| ordinary learner, asks where in doubt | 5,789 | 5,931 | 5,985 | 5,902 |
| the engine's questions, its guesser alone | 5,625 | 5,778 | 5,922 | 5,775 |
| ordinary learner, asks at random | 5,588 | 5,634 | 5,704 | 5,642 |

A second half beside the guesser helps here: the engine leads the guesser alone (5,775, at its most favourable level) by 348 names, the version with a random forest by 295. Our rules as that second half are about 50 names ahead of a random forest. The two halves separately, at the engine's own fixed level instead of a matched one: rules alone 5,774, guesser alone 5,910, with 95.7%, 95.2% and 96.0% of its names right against the engine's 95.7%, 95.4% and 95.6%. The matched level costs the guesser names in builds 1 and 2 for a difference of 0.1 to 0.2 points; at its own level the engine leads it by 213 names, not 348.

**In the program.** Go and Python agree on all 7,406 files in all three builds; cycles 1 to 7 are Python only. The guesser adds a table of about 17 MB.

**Prediction.** All five bars 85%: they hold. BETTER THAN ORDINARY METHODS 70%: it is. MORE THAN AN ORDINARY LEARNER DOES 5%: the test says yes, with the reading above.

**Limits.** Three builds share one sample. Half of the engine is an ordinary learner. Bar 4 was made easier after rehearsal 3 (disclosed in the RULE). The bound of 0.97 for AS GOOD AS is a choice and was not needed. Only rehearsal 5 ran the frozen code. The kinds were known to us and shaped the method over seven earlier rounds;
whether the engine does the same outside file types is not tested. No wrong answers were put in.

**Sample.** 22,176 files; in the test part 8,853, of which 7,406 are plain text and judged. Streams 1,329 to 1,520 plain-text files per cycle. 7,750 packages dropped for sharing a name, owner or author with earlier files.
Registries change: asking again gave back 30,787 of the 35,198 earlier owners; all 35,198 are excluded from the saved rows of the earlier samples.

**Files** (`/mnt/project-files/newhost/filetype8/`): result.json 19962692, run.out 7337f21c, draw.out b514b2fa, draw_crash.out, sample_rows.json 1f72314e, files.tgz 9271c313, five rehearsals. This sample is spent. No second draw, no second run.
