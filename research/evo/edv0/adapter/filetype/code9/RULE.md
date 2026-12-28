# FILETYPE-9: does the same engine, unchanged, work in a different field? Naming the language of a text. RULE rev 0

28 Dec 2026. Lee's card, 21:38Z: "yes, another field" (test the same engine, without changing it, in a completely different field). DEV ONLY, not counted.
No spending, no protocol data, nothing sent to any project. The final side of the data has not been opened.

**The question.** FILETYPE-8's engine starts with no kind, and over eight cycles of 100 answers finds kinds, asks, adds and corrects itself. Its method was shaped over seven rounds on file types. Does it do the same where nothing was shaped for it?

**What is unchanged.** `code8/engine.py` (b3d7a25f), `code8/run.py` (36576b51) and all they use: every setting, question, rule language, rival, level and verdict. Not one line is edited. The new part is `code9/draw.py`, which lays the texts out as FILETYPE-8 laid out files.
So the answers are heard, and the final names given, as "kinds of files", in an isolated copy of mimetype: a kind is now a language. The outcome line's words "the answers are file endings" and "test files" are wrong for this field; read "WiLI's language label" and "test texts".

**Data.** WiLI-2018 (Thoma, Zenodo 841984, ODbL, wili-2018.zip md5 3dc5bd41): 235 languages, 1,000 Wikipedia paragraphs each. It stays out of the repository.
- Only languages that whatlanggo v1.0.1, a detector in Go for 84 languages, does not list (157 of the 235; its list has sha256 7b17cbde, five of its codes are matched to WiLI's by hand in `ALIAS`): knowledge that an existing tool lacks.
- A hash of the language's name puts it on the dev side (78 languages) or the final side (79). The rehearsal used 40 of the dev side. The run uses 40 *other* languages, of the final side: neither the texts nor the languages were tried before.
- 40 languages by hash order, from 1,000 texts for the first down to 150 for the last by even ratios, so some kinds are common and some rare. Equal texts are dropped.
- WiLI does not say which page a paragraph is from. Texts of a language that share two words (five letters or more) found in at most four of its texts are taken as one group; groups are never split between streams and test. This is a guess at the page, not its record.
- Two fifths of the groups are the test part, the rest four streams, each cut in two: eight cycles.

**Verdict:** FILETYPE-8's, as its program prints it (its RULE rev 1): growth after cycles 2, 4 and 8; at least 90% of the names right in each build; more corrected than spoilt and a smaller share of wrong names; mimetype's own tests still pass; the wording after CORRECTS ITSELF; BETTER THAN, AS GOOD AS (97%) or WORSE THAN ordinary methods.
One bar is made harder here, read from the same line: at least **20 of the 40** languages found well after the last cycle in each build (the program asks for 10).
- WORKS IN ANOTHER FIELD if the program's five bars and this one hold, and the ending is not WORSE THAN ORDINARY METHODS.
- WORKS IN ANOTHER FIELD, BUT ORDINARY METHODS DO BETTER if the bars hold and the ending is WORSE THAN.
- DOES NOT CARRY OVER otherwise. Undecidable as in FILETYPE-8. No second draw, no second run.

MORE THAN AN ORDINARY LEARNER DOES is reported with the per-build balances and is claimed only if the engine's balance is the better one in all three builds (FILETYPE-8 showed that the interval alone can rest on one build).

**Rehearsal on the dev side, disclosed** (`rehearsal1_dev.out`, one, nothing tuned after it; 7,509 test texts). The program's bars hold. Right names after cycles 1 to 8: 4,307, 5,886, 6,292, 6,622, 6,893, 7,120, 7,146, 7,190. Languages found well: 36, 34, 33 of 40. 98% of the names right. 1,131 of 1,318 early mistakes gone, 10 right names spoilt.
**But the engine is no better than ordinary methods there:** AS GOOD AS. The ordinary learner that asks where in doubt has 7,237 right names (it leads by 0.4 to 0.9 points), the guesser alone 7,164, the random forest 7,138, asking at random 6,057. At the engine's own fixed level the guesser alone has 7,199: our rules add nothing on languages.
The bar of 20 was written after this rehearsal.

**Limits known now.** Naming a language from a paragraph is an easy, well-known task for character sequences, and half of the engine is exactly such an ordinary learner; a pass shows that the whole loop carries over, not that our rules are needed. It is still text; pictures, sound or numbers are not tried. The labels are the Wikipedia edition's language: a quotation in another language keeps
the edition's label. Some editions hold many near-equal texts written by programs, which makes them easier. The answers are right and come from us. Three builds share one sample. Some of the 40 languages have a close relative among them, some not, as the hash falls.

**Prediction.** WORKS IN ANOTHER FIELD: 90%. BETTER THAN ORDINARY METHODS: 7%. The claim MORE THAN AN ORDINARY LEARNER DOES: 7%.

**Once:** `code9/draw.py --side final`, then `code8/run.py` on it. A crash may be fixed and disclosed before any score is printed; a result is not re-run. **Stop:** report to Lee, whatever the outcome.
