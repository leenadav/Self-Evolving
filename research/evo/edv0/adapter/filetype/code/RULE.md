# FILETYPE-2: can rules the engine produces from examples add four formats to mimetype? RULE rev 2

Rev 1 answers the CF's and the red team's (RT-25) reviews of 2f569e67. Rev 2 changes text only. Still nothing drawn.

27 Dec 2026. Lee's card, 12:31Z: "yes, add 4 formats and test". DEV ONLY, not counted, one run. No protocol data, no spending, no upstream change.
Nothing of the test sample has been drawn.

**Goal, changed from FILETYPE-1.** Not "better than simple methods": eight formats were compared and the engine beat simple methods by the 0.05 margin on none.
The question is whether its rules make a real program recognise formats it does not recognise today. mimetype 1.4.17 names Python and Ruby only by a `#!` line,
and has no Go source or TOML at all.

**What runs.** `strings.py` exactly as frozen in FILETYPE-1 (sha 4d6ed942), one rule set per format, trained on the 2,460 files of the screening sample. The four rules become the LAST
children of mimetype's text/plain node, in the fixed order Python, Ruby, Go, TOML. So they are asked only about files that would have been called plain text,
and no answer more specific than that can change.

**How the four were chosen, disclosed.** Five formats were screened on the training sample (held out by package owner). JavaScript was dropped because the engine
found too few. The five were picked before any number was seen; the four were picked after. All five, held out by owner:
Python 176/195 (.903), JavaScript 140/199 (.704), Ruby 188/197 (.954), Go 192/200 (.960), TOML 134/148 (.905). These numbers are optimistic for the four. The test sample is new.
**When the bars were written, disclosed.** After the screening numbers above and before the rehearsal (Python 33/40, TOML 24/29, both under .85). The 85%, 30-point and shuffle
bars did not move after it. After it, on the red team's request, bar 2 and the set bar got a smaller base (plain-text files only) and bar 3 with its floor of 40 was added. All three changes make the
rule stricter than rev 0. The 5% is FILETYPE-1's sibling bar and the 40 was the red team's proposal; both were written into the code before any confuser count had been printed.
.85 was set somewhat below the screening results; it is a statement of what would be useful, not a hard-chosen bar.

**Test data** (`draw.py`, once, after review): 450 packages each from PyPI, RubyGems, npm, the Go proxy and crates.io, in hash order; the newest version, except Go,
where the version is the one the public index lists at a sampled date in 2020-2025. Archives over 4 MB are left out, so small packages are favoured. A package is skipped when it
shares its name, owner or author with a training package. Owner = the account on a code forge (GitHub, GitLab, Bitbucket, Codeberg, Gitee and others), else the project's own domain. At most one file per format and owner, no head equal to a training or earlier test head.
Go and crates.io give no author here, only an owner. A package that names neither is excluded by name alone, so a fork or a copied file under another owner can get in. Recall is
therefore also printed apart, with no bar, for files whose nearest training file has the same format and similarity >= .5 (shared generator boilerplate shows there too). The outcome line
carries the recall on the rest. npm names come from keyword searches, so they lean to popular packages.
Text, csv, html, xml and PostScript files of FILETYPE-1's test sample are added as further negatives; no rule of this run has been scored on them.
**Judge:** each format's own parser ("Python" here means a .py file that Python 3's `ast` parses; `ruby -c`, `gofmt`, `tomllib`, JSON, `node --check`), never running a file. Files of other formats carry their extension's name; a
txt, csv, cfg, ini, conf or properties file that parses as TOML is dropped, the FILETYPE-1 files included, and kept aside; how many of them the TOML rule names is printed. Files that fail their parser are dropped and counted per format, so
recall is over parseable files only (Python 2 files, for example, are out). Input: first 4,096 bytes.

**A format is ADDED if, by the answers of the built Go program:**
1. it names >= 85% of the format's files correctly, and at least 30 points more than mimetype does today (nearly
   automatic for Go and TOML, which it never names: there the gain is the recall);
2. it gives that name to <= 1% of the other files **that mimetype calls plain text today**. The rules are never asked about any other file, so counting those would only
   flatter the figure; the all-files count is printed beside it;
3. it gives that name to <= 5% of the format's confusers that are plain text today: Python: rb, pyx, sh. Ruby: py, erb, ex, exs, sh. Go: rs, c, h, java, kt, swift, cs, proto. TOML: ini, cfg,
   conf, properties, yml;
4. each of 5 label-shuffled runs of the learner finds <= 10%;
5. floor: >= 100 files from >= 100 owners, and >= 40 confusers. Otherwise "undecidable", with no second draw.

ADDED means "named by this isolated copy on this draw", not a general ability of the engine. Because the order is fixed, an earlier format's rule can take a file from a later
one. That counts as a miss for the later format and a false positive for the earlier; the false positives are listed by format.

**The set is usable** only if new names land on <= 2% of the plain-text files that are none of the four, and every one of mimetype's own tests that passes today still passes.
Otherwise the outcome is NOT USABLE TOGETHER, whatever the formats' own verdicts.

**Always printed beside it, no bar:** nearest neighbour, five strings and the random forest on the same files. The outcome line itself says that this is not an advantage over a
simple method. Also printed: recall by registry and, for TOML, by file name (the training TOML is mostly pyproject.toml and Cargo.toml, so a pass would mostly be about
those; if fewer than 30 test files have another name, the outcome says "TOML (pyproject.toml/Cargo.toml)"), and new names on formats that never occurred in training (`unseen`).

**Prediction, restated for the rev 1 bars:** unchanged. Ruby and Go ADDED; Python and TOML about even, because of recall. Set usable: likely. On the training sample, held out by owner (rule
alone, before mimetype's own answers), confusers called by the name: Python 1/295, Ruby 3/316 (all three erb), Go 1/100, TOML 3/198 (all cfg). So bar 3 should hold; Ruby's risk is erb and other embedded
Ruby. The 1% bar is closer: Python had 12 false positives there, Ruby 10, Go 7, TOML 6, against roughly 1,700 plain-text files.

**Frozen** by the commit and sha256 values in the review request. Frozen inputs (sha256, first 8): training rows.json ea89d496, packages.json f16b1738, files.tgz 7751067b, and keys.json 83f08497, the
exclusion list, rebuilt by the committed draw.py (3a3705f7). A host shared by unrelated projects that the code does not list (such as vercel.app) would merge their owners; that only lowers the owner count.
Python and other tools: the versions of the machine that runs it, written in the result. No bar, method or data changes after the draw. A crash may be fixed and disclosed; a result is not re-run.
**Stop:** report to Lee. Nothing goes to the mimetype project; that would be Lee's decision.
