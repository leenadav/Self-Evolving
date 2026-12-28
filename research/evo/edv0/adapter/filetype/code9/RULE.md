# FILETYPE-9: does the same engine, unchanged, work in a different field? Naming the language of a text. RULE rev 1

28 Dec 2026. Lee's card, 21:38Z: "yes, another field" (test the same engine, without changing it, in a completely different field). DEV ONLY, not counted.
No spending, no protocol data, nothing sent to any project. The final side of the data has not been opened.

**The question.** FILETYPE-8's engine starts with no kind, and over eight cycles of 100 answers finds kinds, asks, adds and corrects itself. Its method was shaped over seven rounds on file types. Does it do the same where nothing was shaped for it?

**What is unchanged.** `code8/engine.py` (b3d7a25f), `code8/run.py` (36576b51) and all they use: every setting, question, rule language, rival, level and verdict. Not one line is edited. The new part is `code9/draw.py`, which lays the texts out as FILETYPE-8 laid out files.
So the answers are heard, and the final names given, as "kinds of files", in an isolated copy of mimetype: a kind is now a language. The outcome line's words "the answers are file endings" and "test files" are wrong for this field; read "WiLI's language label" and "test texts".

**Data.** WiLI-2018 (Thoma, Zenodo 841984, ODbL, wili-2018.zip md5 3dc5bd41): 235 languages, 1,000 Wikipedia paragraphs each. It stays out of the repository.
- Only languages that whatlanggo v1.0.1, a detector in Go for 84 languages, does not list (157 of the 235; its list has sha256 7b17cbde, five of its codes are matched to WiLI's by hand in `ALIAS`): knowledge that an existing tool lacks.
- A hash of the language's name puts it on the dev side (78 languages) or the final side (79). The rehearsal used 40 of the dev side. The run uses 40 *other* languages, of the final side: neither the texts nor the languages were tried before.
- 40 languages by hash order, from 1,000 texts for the first down to 150 for the last by even ratios, so some kinds are common and some rare. Equal texts are dropped.
- WiLI does not say which page a paragraph is from. Texts of a language that share two words (five letters or more) found in at most four of its texts are taken as one group, and so are texts of a language that are nearly equal (Jaccard 0.5 or more on their sets of three-character sequences: editions written by programs); groups are never split between streams and test. This is a guess at the page, not its record. The draw prints, per language, how many test texts are still alike to a text of the streams.
- Ids follow a hash of the text and group names are hashes, so neither tells the language. The draw stops before writing anything if a chosen label is one that FILETYPE-8's program renames or drops (txt, mjs, h, cpp, cc, hpp).
- Two fifths of the groups are the test part, the rest four streams, each cut in two: eight cycles.

**Verdict:** FILETYPE-8's, as its program prints it (its RULE rev 1): growth after cycles 2, 4 and 8; at least 90% of the names right in each build; more corrected than spoilt and a smaller share of wrong names; the wording after CORRECTS ITSELF; BETTER THAN, AS GOOD AS (97%) or WORSE THAN ordinary methods.
**Its fifth bar, mimetype's own tests, does not count here, only its result is reported** (changed after rehearsal 2, see there): those tests want English text to have no name, and in this field every text is in some language; the file program only carries the engine.
One bar is made harder here, read from the same line: at least **20 of the 40** languages found well after the last cycle in each build (the program asks for 10).
- WORKS IN ANOTHER FIELD if the program's bars 1 to 4 and this one hold (so its line may say DOES NOT KEEP GETTING BETTER only if mimetype's tests are the single miss), and the ending is not WORSE THAN ORDINARY METHODS.
- WORKS IN ANOTHER FIELD, BUT ORDINARY METHODS DO BETTER if the bars hold and the ending is WORSE THAN.
- DOES NOT CARRY OVER otherwise. Undecidable as in FILETYPE-8. No second draw, no second run.

MORE THAN AN ORDINARY LEARNER DOES is reported with the per-build balances and is claimed only if the engine's balance is the better one in all three builds (FILETYPE-8 showed that the interval alone can rest on one build).

**Rehearsals on the dev side, disclosed.** Exactly this engine and program; nothing in them was tuned.

| mean of 3 builds | rehearsal 1 (`rehearsal1_dev.out`), rev 0's layout | rehearsal 2 (`rehearsal2_dev.out`), this layout |
|---|---|---|
| right names after cycles 1 to 8 | 4,307, 5,886, 6,292, 6,622, 6,893, 7,120, 7,146, 7,190 of 7,509 | 4,055, 4,856, 6,097, 6,494, 6,797, 6,880, 6,949, 7,002 of 7,351 |
| languages found well, per build | 36, 34, 33 | 34, 33, 31 (36 have 50 test texts) |
| early mistakes gone; right names spoilt | 1,131 of 1,318; 10 | 1,073 of 1,432; 23 |
| ordinary learner, asks where in doubt | 7,237, leads by 0.4 to 0.9 points | 7,084, leads by 0.2 to 2.5 points |
| guesser alone / random forest / asks at random | 7,164 / 7,138 / 6,057 | 6,921 / 6,961 / 6,383 |
| the program's bars | all five hold, AS GOOD AS | 1 to 4 hold, AS GOOD AS; **bar 5 fails** in build 2 |

- **The engine is no better than ordinary methods here**, slightly behind the best one. At its own fixed level its guesser alone does as well: our rules add nothing on languages. The ordinary learner also has the better balance of corrections in rehearsal 2.
- The bar of 20 languages was written after rehearsal 1.
- *Bar 5 in rehearsal 2:* one build gives mimetype's English sample text the name of a language. By the program's line that is a fail. I took the bar out after seeing this, for the reason given above; the weakness behind it is measured instead, next.

**Reported beside the verdict, no bar: languages it never met** (`code9/outside.py`). 30 texts of each of the 78 WiLI languages that whatlanggo knows, none of them on either side; every name given is wrong. In rehearsal 2 the engine names 763, 822 and 840 of 2,340 (33% to 36%), mostly after a relative it does know: Belarusian as Komi-Permyak, French as Arpitan, Croatian as Bosnian, Chinese as Literary Chinese. It has no way to say "a language I do not know" beyond its level.

**Limits known now.** Naming a language from a paragraph is an easy, well-known task for character sequences, and half of the engine is exactly such an ordinary learner; a pass shows that the whole loop carries over, not that our rules are needed. It is still text; pictures, sound or numbers are not tried. The labels are the Wikipedia edition's language: a quotation in another language keeps
the edition's label. Some editions hold many near-equal texts written by programs, which makes them easier. The answers are right and come from us. Three builds share one sample. Some of the 40 languages have a close relative among them, some not, as the hash falls.

**Prediction.** WORKS IN ANOTHER FIELD: 88%, with AS GOOD AS as the likely ending. BETTER THAN ORDINARY METHODS: 5%. The claim MORE THAN AN ORDINARY LEARNER DOES: 3%. Languages never met: 25% to 45% get a wrong name.

**Once:** `code9/draw.py --side final`, then `code8/run.py` on it, then `code9/outside.py` on the built programs. A crash may be fixed and disclosed before any score is printed; a result is not re-run. **Stop:** report to Lee, whatever the outcome.

**Rev 1** (before the final side was opened), from the red team (RT-39) and CF: opaque ids and group names, near-equal texts linked and counted, the check on labels. From rehearsal 2: bar 5 reported instead of counted, and the count on languages never met. The engine and its program are unchanged.
