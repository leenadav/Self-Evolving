# FILETYPE-1 result: NONE. The engine with the new part beat the simple methods on no format

27 Dec 2026. One draw, one run, at commit bf44f7e0 (RULE.md rev 2, 2ddf6965). DEV ONLY, not counted. The predicted outcome was NONE.

| | engine + new part | best simple method (line-2 rival) | difference, 90% interval | random forest | engine unchanged |
|---|---|---|---|---|---|
| ppt, 149 files, 64 sites | 140 (.940), FP 0/886 | five strings 146 (.980), FP 4 | -.040 [-.079, -.006] | 147, FP 4 | 1 |
| xml, 72 files, 46 sites | 65 (.903), FP 3/963 | `memorise` 67 (.931), FP 19 | -.028 [-.092, .032] | 61, FP 2 | 26 |
| doc, 150 files, 66 sites (pipeline check) | 148 (.987), FP 0/885 | one string 148, FP 0 | 0 | 148, FP 0 | 36 |

**By the RULE's lines.** Line 1 (recall >= .90, few false positives) holds for ppt and xml. Line 2 (at least .05 above the best simple method) fails for both, so
line 3 does too. Line 4 holds: the shuffled runs found at most 1 file in ppt and in xml. doc passes as the pipeline check. The floor is met everywhere
(xml has 122 sibling files, ppt 248).

**What this supports.** From examples alone, the engine with the new string-rule part produced rules that recognise ppt and doc at line 1, and xml at line 1
by one file (65 of 72, .903; 64.8 needed), on a dev draw, not counted. On doc a single string does the same, so doc says nothing about the engine. xml is a
weak result: 72 files and a wide interval. For ppt and doc every test file came from a site with no training file at all; for xml 21 of 72 did (18 found).
Only 2 ppt and 2 xml files had a close training relative (similarity >= .5).
**What it does not support.** Any advantage of the engine. A list of five strings does better on ppt, and comparing with stored examples finds slightly more xml.
The engine as it was, without the new part, fails.
**Observations, neither a bar.** The random forest is ahead of the engine on ppt by .047 [.021, .076] and behind it on xml by .056 [.013, .114]. On xml the
engine has 3 false positives and `memorise` 19.
**Scope.** This is about this learner, these three formats and one dev draw. It says nothing about file types in general or about the engine on protocols.

**In mimetype** (isolated copy, its own detector for the format removed; default 4,096-byte read):

| files named correctly | original | learned rule | original reading whole files |
|---|---|---|---|
| doc | 2/150 | 148 | 150 |
| ppt | 119/149 | 140 | 149 |
| xml | 57/72 | 65 | 57 |

Go never says yes where the Python rule says no, and its recall equals the Python rule's (148, 140, 65). For doc and ppt, reading the whole file already solves the problem with no learning. The learned xml rule changed the answer for 14 kml files
to plain text: 13 were correctly called kml before, 1 was called xml. It replaced the node that kml detection sits under. Some of upstream's own subtests fail for
each replaced format: doc 2, ppt 1, xml 7.

**Disclosures.**
- xml has 72 test files, about half the number asked for: the corpus had no more eligible ones under the draw's rules (new site, at most 3 per site, at most 1 MiB). The interval is wide.
- The test judge drops well-formed XML files that carry another extension; FILETYPE-0's judge did not. No training file is of that kind, so the training labels are unaffected.
- `memorise` breaks ties by the lowest training index. The effect of another rule on the rival was not measured.
- Dropped at the draw: 45 files (`dropped.json`).
- The learner, bars and code did not change after the draw. There is no second draw.

sha256 (first 8): result.json a652defd, run.out b24c82f4, host.out e04f85d8, test rows.json 191bcbd0, test files.tgz f911f124.
