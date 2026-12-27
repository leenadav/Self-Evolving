# FILETYPE-2 result: NOT USABLE TOGETHER. Each of the four formats met its own bars; the set missed the shared error limit by 4 files

The four: Python, Ruby, Go and TOML (pyproject.toml/Cargo.toml).

27 Dec 2026. One draw, one run, at commit 0150137a (RULE.md rev 2, 88665e6d; draw.py 3a3705f7; run.py 7a2af1df). DEV ONLY, not counted.
2,834 new files; at most one per format and owner. All figures are the answers of the built Go program.

| named correctly | mimetype today | with the learned rules | false positives (plain-text files, limit 1%) | on confusers (limit 5%) | verdict |
|---|---|---|---|---|---|
| Python | 16/200 | 185 (.925) | 6/1,997 (0.3%) | 3/210 | ADDED |
| Ruby | 5/200 | 186 (.930) | 15/1,986 (0.8%) | 3/216 | ADDED |
| Go | 0/200 | 195 (.975) | 8/1,981 (0.4%) | 3/242 | ADDED |
| TOML (pyproject.toml/Cargo.toml) | 0/200 | 184 (.920) | 5/1,981 (0.3%) | 0/224 | ADDED |

**The set bar failed.** (Its plain-text base was set after the rehearsal, on the red team's request; it makes the bar stricter than rev 0, not looser.) Of 1,402 plain-text files that are none of the four, 32 got a new, wrong name: 2.3%, limit 2% (28 files). By the RULE the outcome is therefore
NOT USABLE TOGETHER, whatever the formats' own verdicts. The other half of that bar holds: all of mimetype's own tests pass with the rules in, and no answer other than plain text changed.
Shuffled-label runs stayed under 10%.

**Where the errors are.** 11 of the 32 fell on the 127 plain-text files of formats that never occurred in training (Swift, Lua, CoffeeScript, Cython and others): 8.7%, against 21 of 1,275 (1.6%) on the rest.
The rate is higher on formats that were not in training, but the counts are small and this is not a controlled test. The set bar was written to include them; leaving them out after the fact would not be a pass.

**Prediction check.** Ruby and Go ADDED: right. Python and TOML "about even": both passed. "Set usable: likely": wrong.

**Not an advantage over a simple method.** Correct names / false positives on plain-text files:

| | engine rules in mimetype | nearest neighbour | five strings | random forest |
|---|---|---|---|---|
| Python | 185 / 6 | 186 / 29 | 192 / 49 | 162 / 5 |
| Ruby | 186 / 15 | 190 / 12 | 183 / 43 | 178 / 3 |
| Go | 195 / 8 | 190 / 20 | 184 / 19 | 194 / 2 |
| TOML | 184 / 5 | 197 / 18 | 191 / 62 | 183 / 0 |

Recall: the 90% intervals of the differences include 0, except that five strings is ahead on Python (.01 to .06) and TOML (.015 to .055), nearest neighbour is ahead on TOML (.04 to .095), and the
engine is ahead of five strings on Go (.025 to .09). No interval was computed against the forest.
False positives: the engine has fewer than nearest neighbour on Python, Go and TOML but more on Ruby, fewer than five strings on all four, and more than the forest on all four.
The rivals were scored alone, not inside mimetype: their false positives are counted on the same plain-text files, their recall on all files. No bar was set on them.

**Scope and disclosures.**
- TOML means pyproject.toml and Cargo.toml: 175 of 181 found. Of the 19 test files with another name only 9 were found, and 0 of 7 TOML files under another extension.
- Away from near-copies of training files (similarity < .5): Python 183/198, Ruby 185/199, Go 195/200, TOML 141/155.
- "Python" is a .py file that Python 3 parses. Recall is over files that pass their own parser. Files dropped by the parser: 2 Ruby, 2 Go, 9 JSON, 3 JavaScript, 0 Python, 0 TOML.
- Of the 2,250 packages asked for, 195 gave no usable archive and 110 were skipped for sharing a name, owner or author with training.
- Four of five screened formats; JavaScript was screened out on the training result.
- Nothing changed after the draw, and there is no second draw. A changed rule would need a new RULE and new files; this result cannot serve as its test.
- Tools: Python 3.13.18, Go 1.27.5, Ruby 3.3.6, Node 22.24.0, mimetype 1.4.17.

sha256 (first 8): result.json 16411bbf, run.out e4fe64c3, draw.out 41ac781f, test rows.json c448fff6, test files.tgz 07686a34, dropped.json 9b89da20.
