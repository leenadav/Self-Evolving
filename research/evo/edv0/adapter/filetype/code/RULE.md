# FILETYPE-2: can rules the engine produces from examples add four formats to mimetype? RULE rev 0

27 Dec 2026. Lee's card, 12:31Z: "yes, add 4 formats and test". DEV ONLY, not counted, one run. No protocol data, no spending, no upstream change.
Nothing of the test sample has been drawn.

**Goal, changed from FILETYPE-1.** Not "better than simple methods": eight formats were compared and the engine beat simple methods by the 0.05 margin on none.
The question is whether its rules make a real program recognise formats it does not recognise today. mimetype 1.4.17 names Python and Ruby only by a `#!` line,
and has no Go source or TOML at all.

**What runs.** `strings.py` exactly as frozen in FILETYPE-1 (sha 4d6ed942), one rule set per format, trained on the 2,460 files of the screening sample. The four rules become the LAST
children of mimetype's text/plain node, in the fixed order Python, Ruby, Go, TOML. So they are asked only about files that would have been called plain text,
and no answer more specific than that can change.

**How the four were chosen, disclosed.** Five formats were screened on the training sample (held out by package owner). JavaScript was dropped because the engine
found only 140 of 199. The four kept were seen to do well there, so those numbers are optimistic. The test sample is new.

**Test data** (`draw.py`, once, after review): newest version of 450 packages each from PyPI, RubyGems, npm, the Go proxy and crates.io, in hash order. A package is skipped when it
shares its name, GitHub or GitLab owner, or author with a training package. At most one file per format and owner, no head equal to a training or earlier test head.
crates.io gives no author here, only the owner in Cargo.toml. npm names come from keyword searches, so they lean to popular packages.
Text, csv, html, xml and PostScript files of FILETYPE-1's test sample are added as further negatives; no rule of this run has been scored on them.
**Judge:** each format's own parser (Python 3 `ast`, `ruby -c`, `gofmt`, `tomllib`, JSON, `node --check`), never running a file. Files of other formats carry their extension's name; a
txt, cfg, ini, conf or properties file that parses as TOML is dropped. Files that fail their parser are dropped and counted. Input: first 4,096 bytes.

**A format is ADDED if, by the answers of the built Go program:**
1. it names >= 85% of the format's files correctly, and at least 30 points more than mimetype does today;
2. it gives that name to <= 1% of all other files;
3. each of 5 label-shuffled runs of the learner finds <= 10%;
4. floor: >= 100 files from >= 100 owners. Otherwise "undecidable", with no second draw.

**The set is usable** only if new names land on <= 2% of the files that are none of the four, and every one of mimetype's own tests that passes today still passes.
Otherwise the outcome is NOT USABLE TOGETHER, whatever the formats' own verdicts.

**Always printed beside it, no bar:** nearest neighbour, five strings and the random forest on the same files. The outcome line itself says that this is not an advantage over a
simple method. Also printed: recall by registry and, for TOML, by file name (the training TOML is mostly pyproject.toml and Cargo.toml, so a pass would mostly be about
those), and new names on formats that never occurred in training (`unseen`).

**Prediction:** Ruby and Go ADDED; Python and TOML about even (training sample, rule alone: .903 and .905; in the one-fold rehearsal through mimetype .825 and .828). Set usable: likely.

**Frozen** by the commit and sha256 values in the review request. No bar, method or data changes after the draw. A crash may be fixed and disclosed; a result is not re-run.
**Stop:** report to Lee. Nothing goes to the mimetype project; that would be Lee's decision.
