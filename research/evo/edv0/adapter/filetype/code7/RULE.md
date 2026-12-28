# FILETYPE-7: can the engine find kinds of files that nobody told it about? RULE rev 1

28 Dec 2026. Lee's card, 10:18Z: "yes, check self-discovery" (the engine looks for an unknown group of files, asks one question about it and adds it; first on old files, then one run). DEV ONLY, not counted.
No spending, no protocol data, no change to the real mimetype project. Nothing of the sample has been drawn. One trial draw of 8 packages per registry under another seed checks the code; no rule is run on it and it is deleted.

**The method** (`discover.py`, `run.py`), starting from FILETYPE-6's final rules for Python, Ruby, Go and TOML:
1. *Group.* Take the plain-text files of streams 1 to 3 that none of the four rules names. No label is used. Group them by their characters (2- to 4-grams, SVD, k-means) four times: into 12, 16, 24 and 32 groups, 84 in all.
2. *Write rules.* For each of the 84 groups, five rules (each from other owners) that take the group and not the files clearly outside it, in the engine's own rule language.
3. *Check itself without labels.* Try the rules on stream 4. A group counts as a kind if at least 20 files there are taken by any of its five rules and all five agree on at least 70% of those. Best agreement first; a group is skipped if
   over half of its files are taken by an earlier one.
4. *Ask.* For each group left, ask what its five most typical files are (five owners). The group gets a name only if all five answers are the same and not "txt". These are the only answers the engine gets in this run.
5. *Add.* The rules of the named groups go into the Go program behind the four known formats, and the program answers for the test part.

"The judge" for these kinds is mostly the file's ending in its package (a parser confirms some kinds only). `.h/.cpp/.cc/.hpp` count as c, `.mjs` as js.

**Compared with**, for as many answers as the engine used, five draws each:
nearest labelled file; logistic regression on character n-grams (both on files drawn at random); **ordinary grouping**, two ways: as many groups as the engine asked about, all of them asked about; and 32 groups, the tightest ones asked about. The same five
typical files and the same naming rule, and a new file gets the name of the nearest centre if it is as near as nine tenths of the group; and **tightness instead of agreement**: the engine's own 84 groups, as many of them as it asked about, but the tightest
(same rule for overlaps, on the files in the groups), then as ordinary grouping (no draw: the same in all five). The best of the five counts in each draw, chosen after seeing the test, which favours the simple methods.

**A kind is found well** if the test part has at least 50 of its files that no known rule names, the new name is right on at least 90% of the files that get it, and it reaches at least 50% of them.

**Verdict, by the answers of the built Go program on the test part.** FINDS NEW KINDS BY ITSELF if all hold:
1. at least 3 kinds are found well;
2. all new names together are right on at least 90% of the files that get one;
3. in at least 4 of the 5 draws every simple method finds fewer kinds well than the engine;
4. no answer for the four known formats changes;
5. mimetype's own tests that pass today still pass.

Otherwise: DOES NOT FIND NEW KINDS WELL ENOUGH, with the bars missed. Undecidable if a part has under 1,000 plain-text files or fewer than 4 unknown kinds have 50 test files. No second draw.

**What spent files showed, disclosed.** All of it on FILETYPE-5's (A) and FILETYPE-6's (B) samples, which also shaped the method:
- With about 250 to 270 answers, logistic regression or the nearest file does as well as the engine or better. Any lead is only with few answers. So the claim is about few answers.
- One question per group gave a wrong name (a licence group became "md"); five typical files, all equal, replaced it.
- First full rehearsal, one grouping into 16 and agreement 60%: 25 answers, one kind found well (Rust; YAML 197 right of 198 but only a third of them found), and it **failed the bars of that time** (2 kinds). Several groupings and 70% came after it, chosen from
  55, 60, 65 and 70% on two splits.
- The bar was then raised from 2 to 3 kinds. Ordinary grouping was added as a rival after the A rehearsal had already passed against the other two, which were too weak; that rehearsal was then repeated against all four (the first row). The method and the bars were set on A and B, so the new sample is their first untouched test.

The outputs are in `newhost/filetype7/rehearsal_*.out`.

| rehearsal of the present method | answers | kinds found well | new names right | simple methods, kinds found well in 5 draws | tightness instead of agreement (added after, rev 1) |
|---|---|---|---|---|---|
| A, stream 1 tries | 35 | cfg, Protobuf, Rust | 1,238 of 1,308 | 2, 2, 2, 2, 2 | 2 |
| A, stream 3 tries | 35 | cfg (55 of 108, just over the bar), Protobuf, Rust | 1,173 of 1,245 | 2, 2, 2, 2, 2 | 2 |
| B, stream 1 tries | 45 | cfg, Markdown, Protobuf, Rust | 1,715 of 1,818 | 2, 2, 3, 3, 2 | 2 |

The A rows share one test part. So the lead is one kind, sometimes two, and thin: ordinary grouping finds other kinds (TypeScript, SQL) that the engine misses, and both of its forms together would cover as many kinds as the engine.

- **The engine's groups and names without its rules** (nearest centre instead) find as many kinds well (3, 3 and 4). So what gives the lead is the choice of groups, made by the agreement of the rules, not the rules as detectors; the rules are what can be put into the Go program.
- Groups drawn at random never pass step 3 (agreement 0.0 for all three, in every rehearsal).

**The result line itself says** which kinds the same groups find without the engine's rules, and all counts of the simple methods.

**Printed, no bar:** every group asked about, its answers and what was in it; the engine's groups without its rules; three groups drawn at random; what the wrong names fell on; the kinds with 50 or more test files that were not found.

**Limits known now.** The engine is one build with one seed of grouping; the five draws vary the simple methods only. A kind near a bar can fall on either side. It finds only kinds that are frequent and look alike: TypeScript, CSS and most of JavaScript and YAML are missed in rehearsals. A name covers a part of a kind when the group was a part. "Nobody told it" means: no name and no group. The four starting rules were
trained with files of several of these kinds as counterexamples ("none of the four"), and the same registries give the sample, so the kinds are not new to the project, only to the rules. The mix of files is the registries', not a user's.
Grouping and the agreement of several models as a check without labels are both known methods; what is tested is whether they work together in this engine. The kinds likely to be found are known from the rehearsals; a pass confirms them on new packages.

**Sample** (`draw.py`, once, seed `filetype7`): as FILETYPE-5 and -6: same lists, judge, limits, linked groups, four streams (three fifths of the groups) and test part (two fifths). No name, owner or author of any earlier sample, FILETYPE-6's included; no equal head.

**Rev 1** (before any draw), from the red team (RT-33): the fifth rival, tightness instead of agreement. From CF: the kinds found without the rules are in the result line; two more limits. The method of the engine is unchanged.

**Prediction.** FINDS NEW KINDS BY ITSELF: 60%. Likeliest miss: bar 3 (an ordinary grouping finds as many).

**Frozen inputs** (sha256, first 8): starting rules = filetype6/result.json c3820522; exclusions: filetype3/train keys 3a90b4c2, filetype3/test rows b777703e, filetype4/sample rows 645a29f1, filetype5/sample rows 3ffa7303, filetype6/sample rows e43438c7.
Code: the commit in the review request. No change of bar, method or data after the draw. A crash may be fixed and disclosed; a result is not re-run. **Stop:** report to Lee, whatever the outcome.
