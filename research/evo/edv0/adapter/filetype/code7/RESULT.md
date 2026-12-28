# FILETYPE-7 result: does not pass. DEV ONLY, not counted

28 Dec 2026. RULE rev 1 (6e207a2f), code at 5563c874, one draw (12:20Z, seed `filetype7`), one run (13:01Z). CF and the red team (RT-33) approved the head before the draw.

**Outcome line of the run (shortened):** DOES NOT FIND NEW KINDS WELL ENOUGH. Misses: 2 kinds found well, not 3; a simple method with as many answers finds as many: 2, 2, 2, 2, 2.

The engine did find kinds that no rule named, from five answers per group: 5 names from 30 answers, right on 857 of the 872 files that got one. (The starting rules had files of several of these kinds as unnamed
counterexamples, and the names are file endings.) But only two of them, Rust and cfg, were found well, and ordinary grouping finds two as well.
**The same groups and names without the engine's rules** (nearest centre) find the same two well: 779 right of 791. My prediction was a pass with 60%; it was wrong.

| bar | result | holds |
|---|---|---|
| 1. at least 3 kinds found well (90% right, half of them found) | 2: Rust, cfg | no |
| 2. all new names together at least 90% right | 857 of 872, 98.3% | yes |
| 3. every simple method finds fewer kinds well, in 4 of 5 draws | the best finds 2 in all five | no |
| 4. no answer for the four known formats changes | 0 changed | yes |
| 5. mimetype's own tests still pass | all pass | yes |

**What it found**, on 4,568 test files that no rule named (all of its answers were file endings):

| kind | files named | right | there are | found | well |
|---|---|---|---|---|---|
| Rust | 497 | 486 | 531 | 92% | yes |
| cfg | 65 | 65 | 85 | 76% | yes |
| YAML | 169 | 168 | 600 | 28% | no |
| Markdown | 66 | 65 | 549 | 12% | no |
| JavaScript | 75 | 73 | 658 | 11% | no |

Wrong names fell on: Rust on 8 Markdown, 2 JavaScript, 1 Zig; Markdown on 1 txt; YAML on 1 Markdown; JavaScript on 1 CSS, 1 HTML; cfg on none.
Not found, with 50 or more test files: TypeScript 369, txt 362 (not a kind by the rule), CSS 220, C 187, reStructuredText 117, Protobuf 75, shell 58, SCSS 52, SQL 51.

**The steps.** 5,261 files that no rule named, 84 groups, 15 passed the engine's own check, 6 of them were asked about (30 answers), 5 got a name; the sixth was plain text (txt), rightly without a name. Three groups drawn at random: agreement 0.0, none passes.

**Simple methods with 30 answers**, kinds found well in the five draws:

| method | draw 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| nearest file | none | Rust | none | Rust | none |
| logistic regression | SQL | none | Protobuf | none | none |
| ordinary grouping, few groups | Rust, YAML | Rust | Rust | none | Rust |
| ordinary grouping, the tightest groups | Protobuf, SQL | the same | the same | the same | the same |
| the engine's groups, tightest instead of agreeing | Protobuf, SQL | the same (no draw) | the same | the same | the same |

**Seen afterwards, no bar, not a repair.** Three groups were mostly Protobuf (90 of 96 files, 82 of 88, 79 of 84), and the engine's own check refused them: the five rules agreed on 58%, 67% and 60% (70% needed). Two groups with 62 and 60 SQL files were refused
because only 16 files of stream 4 were taken by their rules (20 needed), a third (64 SQL of 108) because the rules agreed on 15%. On this sample the agreement check chose Rust and cfg, and the two tightness methods chose Protobuf and SQL in every draw: they pick different kinds, and neither reached three. Whether a combination works is not tested. Whether a milder check would have done better on new files is not known; changing it now would be tuning on this sample.

**Against the rehearsals.** Four rehearsals of the final method on spent files passed with 3, 3, 4 and 4 kinds against 2 to 3. The fourth (`rehearsal_B2.out`, 4 kinds, 40 answers, simple methods 3, 3, 3, 2, 3) came after RULE rev 1 and used FILETYPE-6's sample
again, so it was no independent check. The method and the bars were set on those two samples; this sample was the first untouched test, and the lead did not repeat.

**Sample.** 22,972 files; 8,619 plain-text files in streams 1 to 3, 3,000 in stream 4, 7,620 in the test part. 6,671 packages dropped for sharing a name, owner or author with earlier files.

**Limits.** One build and one grouping seed; the five draws vary the simple methods only. A kind near a bar can fall on either side. The names come from five answers per group, and the answer is the file ending. The starting rules had files of several of these
kinds as unnamed counterexamples. The mix of files is that of the package registries.

**Files** (`/mnt/project-files/newhost/filetype7/`): result.json e238f03a, run.out 780c350c, sample/rows.json f03880fa, sample/files.tgz 1061d8a9. This sample is spent. No second draw, no second run.
