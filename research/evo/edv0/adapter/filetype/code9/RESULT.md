# FILETYPE-9 result: the same engine, unchanged, works in another field, naming languages. DEV ONLY, not counted

28 Dec 2026. RULE rev 2 (9a3290a7), code at ba6cb31b: engine.py b3d7a25f and run.py 36576b51, byte for byte those of FILETYPE-8; draw.py 35379c1b, outside.py 55decd28. One draw of the final side and one run (22:25Z to 22:38Z). CF and the red team (RT-39) approved the head before.

**Verdict by the RULE:** WORKS IN ANOTHER FIELD, but names 37% to 42% of the texts in languages it never met, wrongly (mimetype's two English-text tests exempted after a dev failure).
The program's own line: STARTING FROM NOTHING, KNOWS MORE AFTER EACH STEP AND CORRECTS ITSELF (AS A LEARNER THAT HEARS MORE ANSWERS DOES), AS GOOD AS ORDINARY METHODS.

**What that means and does not mean.** The whole loop (find kinds, ask, add, correct) carries over to a field it was not shaped for, on 40 languages that were never tried before and that an existing detector does not list. It is still text, told apart by character sequences, a well-known and easy task.
A pass shows that the loop carries over, not that our rules are needed: ordinary methods do as well, even a learner that asks about texts drawn at random.
"Corrects itself" is true only as it is for any learner that hears more answers: gone minus spoilt is 251, 123, 156 for the engine and 130, 122, 540 for the ordinary learner, and the older, harder bar 4 fails here (45% of the early mistakes gone in build 2).

| bar | result | holds |
|---|---|---|
| 1. at least 10 kinds found well in each build | 28, 28, 28 | yes |
| this field's bar: at least 20 of the 40 languages (written after rehearsal 1) | 28, 28, 28; only 33 languages have the 50 test texts needed to be judged | yes |
| 2. at least 90% of the names right in each build | 96.5%, 96.7%, 96.5% | yes |
| 3. more right names after cycle 4 than after 2, and after 8 than after 4 | +16.4 to +22.8 points; +5.6 to +8.4 points | yes |
| 4. more early mistakes gone than right names spoilt, in each build and on average; smaller share of wrong names | see below; +2.0 to +3.3 points | yes |
| 5. mimetype's own tests, two exempted | none fails in any build; the exemptions were not needed | yes |

**What it knows after each cycle** (up to 100 answers each, 785 to 791 in all; 6,768 test texts):

| cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| right names, mean of 3 builds | 3,500 | 4,440 | 5,347 | 5,772 | 5,989 | 6,115 | 6,204 | 6,238 |
| languages found well, builds 1 / 2 / 3 | 12 / 8 / 9 | 14 / 18 / 16 | 23 / 24 / 23 | 28 / 27 / 25 | 28 / 28 / 26 | 29 / 29 / 28 | 28 / 28 / 28 | 28 / 28 / 28 |

At the end 92% of the texts have the right name; 95% to 96% get a name at all. The same 28 languages are found well in all three builds. After cycle 6 the number no longer grows.
*Not found well, though they have 50 test texts, in every build:* Erzya (112 texts, 96 to 98 of them called Moksha, its close relative), Konkani (138, 41 of them called Sanskrit, 13 right in one build and none in the others), and with them Moksha, Sanskrit and Picard, whose names fall on too many texts of other languages.

**Correcting itself.** Texts that had a name after cycle 2, looked at again after cycle 8, per build:

| | wrong after cycle 2 | of these gone | right names spoilt | gone minus spoilt |
|---|---|---|---|---|
| engine | 426, 277, 323 | 258, 125, 162 | 7, 2, 6 | 251, 123, 156 |
| ordinary learner, asks where in doubt | 285, 282, 687 | 143, 127, 560 | 13, 5, 20 | 130, 122, 540 |
| ordinary learner, asks at random | 497, 810, 1,410 | 343, 638, 1,271 | 6, 10, 21 | 337, 628, 1,250 |
| engine's guesser alone | 231, 182, 212 | 74, 40, 57 | 4, 4, 7 | 70, 36, 50 |
| random forest in place of our rules | 453, 223, 281 | 280, 65, 113 | 6, 4, 8 | 274, 61, 105 |

In all 545 of the engine's 1,026 early mistakes are gone and 15 right names spoilt. The claim MORE THAN AN ORDINARY LEARNER DOES is not made: the engine's balance is better in build 1, by one text in build 2, and much worse in 3, and the interval is below 0 (-2.1 to -0.6 points). A learner with many early mistakes has more to lose. Rivals' levels are chosen at the last cycle and used at cycle 2.
The older, harder bar (half of the early mistakes gone in each build) fails: 61%, 45%, 50.2%. The Erzya texts called Moksha are among the mistakes that stay.

**Compared with other methods**, as many answers or 800, right names at the level most favourable to each:

| | build 1 | build 2 | build 3 | mean |
|---|---|---|---|---|
| engine | 6,240 | 6,242 | 6,232 | 6,238 |
| ordinary learner, asks at random (best rival) | 6,297 | 6,283 | 6,229 | 6,270 |
| ordinary learner, asks where in doubt | 6,191 | 6,063 | 6,499 | 6,251 |
| the engine with a random forest in place of our rules | 6,241 | 6,181 | 6,237 | 6,220 |
| the engine's questions, its guesser alone | 6,000 | 6,024 | 6,126 | 6,050 |

Engine minus the best rival: -1.4 to +0.6 points, no difference shown. At the engine's own fixed level its guesser alone has 6,206 right names, 32 fewer than the engine: our rules add next to nothing here. On file types (FILETYPE-8) the engine led by 0.5 to 1.0 points; that lead does not carry over.

**Languages it never met.** 30 texts of each of 78 other languages, all known to the existing detector and none on either side. The three programs name 975, 875 and 965 of 2,340 (42%, 37%, 41%), every one wrongly. Examples that occur in all three: Hindi as Sanskrit, Persian as South Azerbaijani, Standard Chinese as Cantonese. It cannot say "a language I do not know" when a known one looks alike.

**Predictions.** WORKS IN ANOTHER FIELD 88%: yes. AS GOOD AS as the likely ending: yes. Wrong names on languages never met 25% to 45%: 37% to 42%.

**The exempted tests** (moot, none failed). `utf8_txt` feeds mimetype's sample page `utf8.txt` (English prose with symbols), `arrow_text_prefix` one short English sentence. The other text inputs of `TestDetect` that expect plain text are broken or bare JSON, broken RTF, a line of accented letters in ISO-8859-1 and one word in UTF-16 or UTF-32; none was exempt.

**Limits.** Three builds share one sample. The label is the Wikipedia edition's. WiLI does not say which page a paragraph is from; groups are a guess, and editions written by programs make big ones: 568 of Waray's 586 texts are one group, 224 of Minangkabau's 327. Such a group falls into one part as a whole (Waray has 7 test texts and is not judged). No test text overlaps by 0.5 or more (Jaccard, three-character sequences) with a text of the streams; at 0.3 or more 723 do, 223 of them Crimean Tatar and 98 Tibetan. The answers are right and come from us.

**Sample.** 17,232 texts, 8,706 groups, 2,531 pairs joined for near-equality; streams of 944 to 1,840 texts per cycle. Seven languages have under 50 test texts and are not judged. WiLI-2018, wili-2018.zip md5 3dc5bd41 (checked). Its licence (ODbL) and size keep the texts out of the repository.

**Files** (`/mnt/project-files/newhost/filetype9/`): result.json 366808b0, run.out e27e6e4f, outside.json d8ec6656, draw.out 2db7c278, sample_rows.json 705fe45d, files.tgz bc27b321, two rehearsals. These 40 languages are spent. No second draw, no second run.
