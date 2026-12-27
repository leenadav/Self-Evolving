# FILETYPE-3: can the engine correct its own rules from new knowledge? RULE rev 0

27 Dec 2026. Lee's card, 13:33Z: "fix and test again"; and 13:51Z: the engine should also "know how to correct, following the new knowledge it learned". DEV ONLY, not counted,
one draw, one run. No spending, no protocol data, no change to the real mimetype project. The real test sample has not been drawn.

**Question.** FILETYPE-2's rules recognised four formats but put a wrong name on 32 of 1,402 other plain-text files (limit 28). Given those mistakes and files of formats new to it, does the
engine turn its own rules into better ones: fewer wrong names on NEW files, without forgetting what it recognised? BEFORE and AFTER are asked about the same new files.

**How it corrects** (`repair.py`, new; it names no format). For each of the five old voters of a format:
an old alternative that now accepts a known wrong file gets more "contains / does not contain" conditions until it accepts none, or is dropped if it cannot; positives that no alternative
covers are learned as new ones. Next to these five, five voters are learned afresh from the same data by the unchanged learner. A strict majority of the ten decides (6 of 10).
Each voter sees four fifths of the owners. The labels of the mistakes are supplied: the engine does not find out by itself that it was wrong.

**How this method was chosen, disclosed.** On FILETYPE-2's spent test files, split in half by owner, correcting on one half and scoring on the other, wrong names of 1,402 / correct names of 200, 200, 200, 200:

| | wrong | Python | Ruby | Go | TOML |
|---|---|---|---|---|---|
| before | 32 | 184 | 186 | 195 | 184 |
| repair only, 3 of 5 | 30 | 193 | 188 | 196 | 189 |
| learn afresh only, 3 of 5 | 20 | 182 | 181 | 196 | 189 |
| **both, 6 of 10 (chosen)** | **18** | **188** | **184** | **194** | **188** |

Also looked at: both with 5 of 10 (25 wrong), with 7 of 10 (15 wrong, Python 181, Ruby 177), and "each half agrees" (15 wrong, 181, 180). Learning afresh was the first plan; it was changed because a rehearsal showed it forgetting
Ruby. So the chosen row is the best of six on these files and is optimistic; only the new draw counts. Majority of all voters is also the learner's existing rule.

**Training** (5,903 files, `draw.py train`): FILETYPE-2's training and test files, plus 700 files of other formats from four more sources (Hackage, CPAN, pub.dev, npm searches for native, editor and template packages).
80 of FILETYPE-2's 82 mistakes (50 misses, 32 wrong names) are in it; the other two are of held-out formats.
**Held out:** 36 of 73 further formats never enter training, chosen by a hash of the format's family (Kotlin, Swift, Haskell, Dart, CMake, Gradle, Elixir and others; list in `sources.py`). Relatives of a format
already in training (Perl, C++, JavaScript, shell) could not be held out. 398 development files of these formats were scored during development: 9 wrong names before, 13 and 0 after with the chosen method (one per half of the training), nearly all Gradle.

**Test data** (`draw.py test`, once, seed `filetype3`): as FILETYPE-2 (450 packages from each of five registries, same judge, same limits, one file per format and owner), plus new GovDocs text and csv files.
This is the "main" part. A second part takes 450 packages from each of the four further sources, other formats only; a near copy (similarity >= .5) of an earlier file of its format is dropped.
A package sharing a name, owner or author with any earlier sample is skipped. No head equals an earlier one. One trial draw of 6 packages per source under another seed checked that the code works;
no rule was run on it and it is deleted.

**CORRECTED if all hold, by the answers of the built Go programs:**
1. each of the four formats is ADDED by FILETYPE-2's own bars (>= 85% named and 30 points over today, <= 1% wrong on plain text, <= 5% on confusers, 5 shuffled runs <= 10%, >= 100 files and owners, >= 40 confusers);
2. wrong names after <= 2% of the main part's plain-text files that are none of the four. This is the bar FILETYPE-2 failed;
3. wrong names went down: the 90% interval of before minus after, resampling owners, lies above 0;
4. no format loses more than 3 points of recall;
5. every one of mimetype's own tests that passes today still passes.

Otherwise NOT CORRECTED, with every missed bar named. If the old rules happen to make few mistakes on the new files, bar 3 can fail although nothing got worse; that is still NOT CORRECTED.
**Said in the same outcome line, not part of the bars:** wrong names on formats never shown to it, before and after, against a limit of 5% (undecidable under 100 files). Development says a format never shown can still
fool the rules, so a pass is about formats of the kinds it was taught, and this line must be quoted with it.

**Printed, no bar:** a third arm corrected without the 82 mistakes, to show whether the mistakes themselves or just more files made the difference; wrong names on the new formats shown in training; nearest neighbour and the forest taught
the same files (this is no claim to beat them); recall on files not near a training file. The word "learned" is not used for the outcome.

**Other code changes.** `strings.py` counts features through a sieve to save memory; the rules it gives are unchanged (checked on FILETYPE-2's training for Ruby and TOML). `rivals.py` is a memory-saving
nearest neighbour and forest, equal to `simple.py` on 700 training and 60 test files. `code/draw.py` retries on two more kinds of dropped connection.

**Prediction.** CORRECTED about 60%. Expected wrong names after: 1.0 to 1.7%. The likeliest failures are the 2% bar, and Python or TOML under 85%. Forest expected to make fewer wrong names than the engine.

**Frozen inputs** (sha256, first 8; `/mnt/project-files/newhost/filetype3/train/`): rows b1ac705a, keys (exclusions) 3a90b4c2, mistakes 642bd306, files.tgz b06b46a1; rules before = filetype2/result.json 16411bbf;
GovDocs index 318eb890. Code: the commit in the review request. No change of bar, method or data after the draw. A crash may be fixed and disclosed; a result is not re-run.
**Stop:** report to Lee, whatever the outcome.
