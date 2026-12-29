# FILETYPE-3: retraining the engine's rules on their mistakes and on new formats. RULE rev 1

Rev 1 answers the CF's and the red team's (RT-26) reviews of 4d49ec69. Bars unchanged. Still nothing drawn.

27 Dec 2026. Lee's card, 13:33Z: "fix and test again"; and 13:51Z: the engine should also "know how to correct, following the new knowledge it learned". DEV ONLY, not counted,
one draw, one run. No spending, no protocol data, no change to the real mimetype project. The real test sample has not been drawn.

**Question.** FILETYPE-2's rules recognised four formats but put a wrong name on 32 of 1,402 other plain-text files (limit 28). Does retraining the rules on those mistakes and on files of formats
new to them, with repair of the old alternatives, give fewer wrong names on NEW files and no loss? BEFORE and AFTER are asked about the same new files.

**How it corrects** (`repair.py`, new; it names no format). For each of the five old voters of a format:
an old alternative that now accepts a known wrong file gets more "contains / does not contain" conditions until it accepts none, or is dropped if it cannot; positives that no alternative
covers are learned as new ones. Next to these five, five voters are learned afresh from the same data by the unchanged learner. A strict majority of the ten decides (6 of 10).
Each voter sees four fifths of the owners. The labels of the mistakes are supplied: the engine does not find out by itself that it was wrong.
So AFTER is half repaired old rules and half rules made afresh from more data. CORRECTED alone does not show that the repair helped. Therefore the two halves are also built and scored alone, by the same bars
(3 of 5 each), and the outcome line says "no better than re-learning" unless the 90% interval of (afresh-only minus after) wrong names lies above 0.

**How this method was chosen, disclosed.** On FILETYPE-2's spent test files, split in half by owner, correcting on one half and scoring on the other, wrong names of 1,402 / correct names of 200, 200, 200, 200:

| | wrong | Python | Ruby | Go | TOML |
|---|---|---|---|---|---|
| before | 32 | 184 | 186 | 195 | 184 |
| repair only, 3 of 5 | 30 | 193 | 188 | 196 | 189 |
| learn afresh only, 3 of 5 | 20 | 182 | 181 | 196 | 189 |
| **both, 6 of 10 (chosen)** | **18** | **188** | **184** | **194** | **188** |

Also looked at: both with 5 of 10 (25 wrong), with 7 of 10 (15 wrong, Python 181, Ruby 177), and "each half agrees" (15 wrong, 181, 180). Learning afresh was the first plan; it was changed because a rehearsal on another split of the training files (these included) showed it forgetting
Ruby. So the chosen row is the best of six on these files and is optimistic; only the new draw counts. Majority of all voters is also the learner's existing rule.

**Training** (5,903 files, `draw.py train`): FILETYPE-2's training and test files, plus 700 files of other formats from four more sources (Hackage, CPAN, pub.dev, npm searches for native, editor and template packages).
80 of FILETYPE-2's 82 mistakes (50 misses, 32 wrong names) are in it; the other two are of held-out formats.
**Held out:** 36 of 73 further formats never enter training, chosen by a hash of the format's family (Kotlin, Swift, Haskell, Dart, CMake, Gradle, Elixir and others; list in `sources.py`). Relatives of a format
already in training (Perl, C++, JavaScript, shell) could not be held out. 398 development files of these formats were scored during development: 9 wrong names before, 13 and 0 after with the chosen method (one per half of the training), nearly all Gradle.
These counts stood beside the table above when the method was chosen, and earlier when a stricter vote for the learner was considered and rejected. So these formats are "never trained on", not "never looked at".
**Close relatives.** Some held-out formats have a relative in training: hcl (Terraform), plist (XML), less (CSS), vue and ejs (HTML, JavaScript), eex and heex (embedded Ruby, HTML), conf and properties (INI), bat, ps1, fish
and mk (shell). The never-trained-on line is given with and without them.

**Test data** (`draw.py test`, once, seed `filetype3`): as FILETYPE-2 (450 packages from each of five registries, same judge, same limits, one file per format and owner), plus new GovDocs text and csv files.
This is the "main" part. A second part takes 450 packages from each of the four further sources, other formats only; a near copy (similarity >= .5) of an earlier file of its format is dropped.
Held-out files with similarity >= .5 to a training file or to a held-out development file are dropped and counted. For the four formats and the rest of the main part no such filter
applies, as in FILETYPE-2; recall on files not near training is printed.
A package sharing a name, owner or author with any earlier sample is skipped. All 1,109 owners of FILETYPE-2's test files are in the exclusion list from its rows. Their co-authors come from asking the registries again: asked
once more now, the same 2,250 packages give back 965 of the 1,109 owners, so for the others only the owner itself is certainly excluded. No head equals an earlier one. One trial draw of 6 packages per source under another seed checked that the code works;
no rule was run on it and it is deleted.

**CORRECTED if all hold, by the answers of the built Go programs:**
1. each of the four formats is ADDED by FILETYPE-2's own bars (>= 85% named and 30 points over today, <= 1% wrong on plain text, <= 5% on confusers, 5 shuffled runs <= 10%, >= 100 files and owners, >= 40 confusers);
2. wrong names after <= 2% of the main part's plain-text files that are none of the four. This is the bar FILETYPE-2 failed;
3. wrong names went down: the 90% interval of before minus after, resampling owners, lies above 0. This needs a large drop: on the development files 32 to 20 passed and 32 to 25 did not;
4. no format loses more than 3 points of recall;
5. every one of mimetype's own tests that passes today still passes.

Otherwise NOT CORRECTED, with every missed bar named. If the old rules happen to make few mistakes on the new files, bar 3 can fail although nothing got worse; that is still NOT CORRECTED.
**The shuffled runs are a weaker check here than in FILETYPE-2.** They shuffle the labels but start from the old rules, which were made with true labels. So they test the fresh half and the narrowing, not the whole
procedure: a failure would mean the old structure leaks through, and a pass is not a full null.

**Said in the same outcome line, not part of the bars:** wrong names on formats never trained on, before and after, against a limit of 5% (undecidable under 100 files). Development says a format never shown can still
fool the rules, so a pass is about formats of the kinds it was taught, and this line must be quoted with it. Held-out formats that turn up in the main part count both here and in bar 2; main-part and extra-source numbers are also printed apart. The line also gives wrong and correct names of every arm.

**Printed, no bar:** an arm corrected without the 82 mistakes. In the rehearsal on spent files it did as well (8 wrong names against 9, before 15, of 685), so there the gain came from more labelled files, not from the
mistakes themselves; RESULT must state this comparison. Also printed: new GovDocs files from sites in training and from other sites, apart; wrong names on the new formats shown in training; nearest neighbour and the forest taught
the same files (this is no claim to beat them); recall on files not near a training file. The word "learned" is not used for the outcome.

**Other code changes.** `strings.py` counts features through a sieve to save memory; the rules it gives are unchanged (FILETYPE-2's training, old and new code, two hash seeds: identical rule sets, sha256 first 8: Python 3678e26f, Ruby 34571269, Go b467a14b, TOML aa6e9ad2). `rivals.py` is a memory-saving
nearest neighbour and forest, equal to `simple.py` on 700 training and 60 test files. `code/draw.py` retries on two more kinds of dropped connection.

**Prediction.** CORRECTED about 60%. Expected wrong names after: 1.0 to 1.7%. The likeliest failures are the 2% bar, and Python or TOML under 85%. Forest expected to make fewer wrong names than the engine.

**Frozen inputs** (sha256, first 8; `/mnt/project-files/newhost/filetype3/train/`): rows b1ac705a, keys (exclusions) 3a90b4c2, mistakes 642bd306, files.tgz b06b46a1; rules before = filetype2/result.json 16411bbf;
GovDocs index 318eb890. Code: the commit in the review request. No change of bar, method or data after the draw. A crash may be fixed and disclosed; a result is not re-run.
**Stop:** report to Lee, whatever the outcome.
