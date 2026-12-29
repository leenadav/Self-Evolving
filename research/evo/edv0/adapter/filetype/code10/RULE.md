# FILETYPE-10: does the engine know what it does not know? RULE rev 1

29 Dec 2026. Lee's card, 08:20Z: "yes, teach it" (teach the engine to say "I do not know this" instead of guessing: notice a kind it never met, ask about it and add it). DEV ONLY, not counted.
No spending, no protocol data, nothing sent to any project. The final set has not been drawn; no text of its 39 languages has been read.

**The question.** In FILETYPE-9 the engine gave 37% to 42% of the texts in languages it had never met a wrong name, mostly a relative's. Can it (a) say "I do not know this" to them, (b) without losing the right names it has, and (c) when new kinds turn up midway, notice, ask and add them?

**What is new** (`code10/familiar.py`). The engine keeps a memory: per kind, the texts it heard about plus those it is sure of and that look familiar. A text is familiar as a kind if it looks as much like the kind's own texts as these look like each other. Two signs are used:
the share of its four-byte sequences (UTF-8, so one to four letters by script) that the kind's texts hold, and the nearness of the nearest of them (weighted character sequences). Each is taken as a rank among the kind's own texts, each of which is compared only with texts of other groups; the two ranks are averaged and ranked again, the new text counted in.
At or below 0.05 the text gets no name. So the engine expects to refuse about 5% of what it does know; no unknown text, and no label of one, sets that number. A kind with fewer than 3 groups in memory gives no names; one with fewer than 19 texts has too few to refuse by.
- *Asking:* from cycle 2 on, up to 50 of the 100 questions go to unfamiliar texts, grouped as on the first day, the groups taking turns with their most typical texts. The rest are asked as in FILETYPE-8.
- *Learning:* rules are learned only from sure names that are familiar too.
- Everything else is FILETYPE-8's `engine.py` (b3d7a25f), unchanged.

**Data** (`code10/draw.py`). WiLI-2018 as in FILETYPE-9 (Zenodo 841984, ODbL, md5 3dc5bd41; stays out of the repository), its groups, sizes (1,000 texts down to 150) and near-equal links. Three roles:
- *known*, in all eight cycles, and *new*, only from cycle 5 on: they take turns down one list, so both have common and rare languages. The final list is the 39 languages of FILETYPE-9's final side that its run did not use: 20 known, 19 new.
- *never*, only in the test: 30 texts of each of the 78 languages that whatlanggo lists. In FILETYPE-9 I saw which names its engine gave to 30 texts of each of these languages; those 2,340 texts are left out, and the draw prints how many.
- 40% of the groups of known and new languages are the test. The engine is told nothing about roles.

**Compared.** Three builds each:
- *before*: FILETYPE-8's engine, unchanged, on the same texts.
- *no check*: this engine's names before it refuses.
- Three ordinary ways to refuse, on this engine's own names: *cautious* (a higher level), *centre* (similarity to the kind's average text), *nearest* (similarity to the kind's nearest text; it uses this engine's memory). Each gets the threshold, chosen on the test, at which it keeps just as many right names as the engine: the most favourable one, which no real user could know.
- *sequences* (one of the two signs alone) is reported, no bar.

**Bars, in each build.**
1. After cycle 4, before any new kind came: texts of kinds it never met (new and never) with a wrong name are at most half of *no check*'s.
2. After cycle 4 it keeps at least 90% of *no check*'s right names of known kinds. (Loosened from 95% after a rehearsal; whether 95% holds is printed beside it.)
3. After cycle 8 at least half of the new kinds with 50 test texts are found well (FILETYPE-8's measure).
4. After cycle 8 at least 90% of the names it gives to texts of known and new kinds are right.
5. After cycle 8 fewer never-met texts have a wrong name than in *no check* (lower end of the 90% interval over groups above 0, builds averaged).

KNOWS WHAT IT DOES NOT KNOW, ASKS AND ADDS IT if all hold, else DOES NOT KNOW WELL ENOUGH WHAT IT DOES NOT KNOW with the misses. The headline means no more than: it refuses most texts of languages it has not met, at a price of about 5% of its right names; RESULT says so beside it. Then two endings, each read off the lower end of a 90% interval above 0:
- BETTER THAN ORDINARY WAYS TO REFUSE if it gives fewer wrong names than the best of the three both after cycle 4 (new and never) and after cycle 8 (never); otherwise NO BETTER THAN, which means not shown better than the best of three whose thresholds were tuned on the test.
- AND FINDS NEW KINDS SOONER THAN BEFORE if after cycle 5 it has more right names of new kinds than *before*; otherwise BUT DOES NOT.

The outcome line, an undecidable one too, always goes on with the cost: the right names of known and new kinds after cycle 8 for the engine, for *no check* and for *before*. Undecidable: fewer than 8 new kinds with 50 test texts.

**Rehearsals, disclosed.** Two sets of 40 old languages: *dev* (known and new = FILETYPE-9's rehearsal languages, never = its run's) and *spent* (the other way round). Rehearsal 1 used the first sign alone, took unfamiliar texts to ask about at random, and had bar 2 at 95%. It passed the bars, but *nearest* refused better at the end,
and a language was swallowed by a close relative in two builds. So the second sign and the asking by groups came in. In shortened trials without rules one language with six texts in memory lost nearly all its right names; so the new text is counted in. Rehearsal 2 is this program (run.py 4c758ff0, familiar.py e8592a71; since then the place of an import, a self-check, the word "byte" and the wording of the outcome line changed):

| three builds | dev | spent |
|---|---|---|
| wrong names on unmet kinds after cycle 4: engine | 908, 806, **1,029** of 4,682 | 401, 417, 403 of 4,796 |
| the same: *no check* / *before* | 2,182, 2,056, 2,057 / 2,148, 2,096, 2,190 | 1,787, 1,874, 1,904 / 1,782, 1,873, 1,840 |
| the same: best ordinary way, mean | *nearest* 1,255 | *cautious* 376 |
| right names of known kinds kept after cycle 4 | 3,609 of 3,707; 3,636 of 3,748; 3,637 of 3,737 | 3,046 of 3,187; 3,048 of 3,179; 3,060 of 3,186 |
| never met, wrong names after cycle 8: engine | 143, 105, 127 of 1,200 | 129, 126, 126 of 1,200 |
| the same: *no check* / *before* | 609, 565, 609 / 629, 558, 627 | 542, 608, 527 / 527, 504, 520 |
| the same: best ordinary way, mean | *nearest* 139 | *nearest* 178 |
| right names, known and new, after cycle 8: engine | 6,298, 6,630, 6,411 | 6,178, 6,208, 6,196 |
| the same: *no check* / *before* | 6,634, 6,978, 6,758 / 6,616, 7,006, 6,599 | 6,559, 6,606, 6,591 / 6,322, 6,608, 6,559 |
| new kinds found well, of 18 | 16, 17, 16 | 15, 16, 16 |
| right names of new kinds after cycle 5: engine / *before* | 1,584, 1,813, 1,434 / 1,301, 1,209, 1,334 | 1,532, 1,672, 1,743 / 1,842, 1,694, 1,669 |
| outcome | **fails bar 1** in build 3, by one text (1,029 against half of 2,057) | all bars hold; NO BETTER THAN ORDINARY WAYS TO REFUSE, BUT DOES NOT FIND NEW KINDS SOONER |

- **Price:** about 5% to 6% fewer right names than without the check, at the end too.
- **An ordinary way does about as well** in each set, though not the same one after cycle 4. *nearest* leans on this engine's memory.
- **New kinds are found sooner in one set and not in the other.**
- Bar 2 was loosened from 95% to 90% after the shortened trials, where one set kept 94.8% to just under 95.0%. In rehearsal 2 both sets pass 95% anyway (97.4%, 97.0%, 97.3% and 95.6%, 95.9%, 96.0%); 90% stays the bar. Bar 1 was not softened after its miss.

**Limits known now.** Python only: these programs are not built into the Go copy. Text only. The answers are right and come from us. The two signs were found on the languages of the rehearsals, so those numbers flatter them. A new kind has to be named by our answer; the engine only says that it does not know.
"Never met" means a language of the same field, not a picture or noise. Three builds share one sample. Groups are a guess at the page; a group exists within one language only, so two texts of one group always share the label, and the engine sees groups as owners (as in FILETYPE-8 and 9).

**Prediction**, made after seeing both rehearsals. All bars hold: 70% (bar 1 is the likely miss). BETTER THAN ORDINARY WAYS TO REFUSE: 10%. FINDS NEW KINDS SOONER: 40%. Never-met texts with a wrong name after cycle 8: 7% to 16%, against 40% to 55% without the check. The 78 never-met languages here are mostly large ones.

**Once:** `code10/draw.py --set final`, then `code10/run.py` on it. A crash may be fixed and disclosed before any score is printed; a result is not re-run. **Stop:** report to Lee, whatever the outcome.

**Rev 1** (before the final set was drawn), from the red team (RT-40): the never-met texts that FILETYPE-9 tried are left out.
From CF: the 90% interval named as such, bar 2's loosening told plainly with the 95% reading printed, four-byte sequences, the outcome line's wording.
