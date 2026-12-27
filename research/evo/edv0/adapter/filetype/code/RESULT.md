# FILETYPE-2 result: NOT USABLE TOGETHER. Each of the four formats met its own bars; the set missed the shared error limit by 4 files

27 Dec 2026. One draw, one run, at commit 0150137a (RULE.md rev 2, 88665e6d; draw.py 3a3705f7; run.py 7a2af1df). DEV ONLY, not counted.
2,834 new files; at most one per format and owner. All figures are the answers of the built Go program.

| named correctly | mimetype today | with the learned rules | false positives (plain-text files, limit 1%) | on confusers (limit 5%) | verdict |
|---|---|---|---|---|---|
| Python | 16/200 | 185 (.925) | 6/1,997 (0.3%) | 3/210 | ADDED |
| Ruby | 5/200 | 186 (.930) | 15/1,986 (0.8%) | 3/216 | ADDED |
| Go | 0/200 | 195 (.975) | 8/1,981 (0.4%) | 3/242 | ADDED |
| TOML | 0/200 | 184 (.920) | 5/1,981 (0.3%) | 0/224 | ADDED |

**The set bar failed.** Of 1,402 plain-text files that are none of the four, 32 got a new, wrong name: 2.3%, limit 2% (28 files). By the RULE the outcome is therefore
NOT USABLE TOGETHER, whatever the formats' own verdicts. The other half of that bar holds: all of mimetype's own tests pass with the rules in, and no answer other than plain text changed.
Shuffled-label runs stayed under 10%.

**Where the errors are.** 11 of the 32 fell on the 127 plain-text files of formats that never occurred in training (Swift, Lua, CoffeeScript, Cython and others): 8.7%, against 21 of 1,275 (1.6%) on the rest.
So the rules are weakest on formats nobody showed them.

**Prediction check.** Ruby and Go ADDED: right. Python and TOML "about even": both passed. "Set usable: likely": wrong.

**Not an advantage over a simple method.** Correct names / false positives on plain-text files:

| | engine rules in mimetype | nearest neighbour | five strings | random forest |
|---|---|---|---|---|
| Python | 185 / 6 | 186 / 29 | 192 / 49 | 162 / 5 |
| Ruby | 186 / 15 | 190 / 12 | 183 / 43 | 178 / 3 |
| Go | 195 / 8 | 190 / 20 | 184 / 19 | 194 / 2 |
| TOML | 184 / 5 | 197 / 18 | 191 / 62 | 183 / 0 |

These rivals were scored alone, not inside mimetype, and there was no bar on them.

**Scope and disclosures.**
- TOML means pyproject.toml and Cargo.toml. Only 19 test files had another name, and 9 of them were found.
- Away from near-copies of training files (similarity < .5): Python 183/198, Ruby 185/199, Go 195/200, TOML 141/155.
- "Python" is a .py file that Python 3 parses. Recall is over files that pass their own parser. Files dropped by the parser: 2 Ruby, 2 Go, 9 JSON, 3 JavaScript, 0 Python, 0 TOML. 7 files that parse as TOML
  under another name were kept aside; the TOML rule named none of them.
- Of the 2,250 packages asked for, 195 gave no usable archive and 110 were skipped for sharing a name, owner or author with training.
- Four of five screened formats; JavaScript was screened out on the training result.
- Nothing changed after the draw, and there is no second draw.
- Tools: Python 3.13.18, Go 1.27.5, Ruby 3.3.6, Node 22.24.0, mimetype 1.4.17.

sha256 (first 8): result.json 16411bbf, run.out e4fe64c3, draw.out 41ac781f, test rows.json c448fff6, test files.tgz 07686a34, dropped.json 9b89da20.
