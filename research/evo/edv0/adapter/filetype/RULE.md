# FILETYPE-1: can the engine learn a file format from examples, better than simple methods? RULE rev 2

Rev 1 answered the CF's review of 09c030b0, rev 2 the red team's (RT-24) of 79c56e66. Still nothing drawn.

27 Dec 2026. Lee's card, 10:15Z: "yes, build and run". DEV ONLY, not counted, one run. No protocol data, no reserved family, no
spending, no upstream change. The test files have not been drawn or looked at.

**What is tested.** `strings.py` (new, generic): rules made of "contains s", "does not contain s" and alternatives, where every s is a byte
sequence taken from the training files. It was written because the frozen protocol learner, carried over unchanged
(`bench.py`, arm `engine_unchanged`), fails on files. So a pass is evidence for *the engine plus this new part*, never for
the engine as it was. The code names no format and holds no signature. The person-made choices are the sequence lengths 3/5/8, at least
4 sites per alternative, 5 alternatives, 8 conditions and a vote of 5; the lengths and the vote were picked on the training sample.

**Training data:** all 1,229 judged files of FILETYPE-0. The method was developed on them, by site-held-out folds:
ppt 139/150, xml 127/142, doc 142/150.
**Test data:** `draw.py`, run once after review. ppt, xml and doc test files come only from sites that gave no training file of that format, and
first from sites that gave no training file of ANY format (flagged `strict`); at most 3 files per site; no reused file; no head equal to a training head. The site may have given training files of OTHER formats. Some negative
formats have no unused site left; those files are flagged `same_site` and counted.
**Judge:** as in FILETYPE-0: well-formed XML and its root element, sound zip, LibreOffice's type detection. Any file that is well-formed XML is judged by its root
element whatever its extension, so an xml file with another extension is dropped and counted, never a false positive. The judge never sees a rule. Input: first 4,096
bytes (mimetype v1.4.17's default).

Exact-head removal does not exclude near-copies (same template or authoring program on two sites). They can help every
learner here. Two guards: the `memorise` arm below, and recall printed apart for positives whose nearest training file (Jaccard similarity of the
learner's own byte sequences) has the same format and similarity >= 0.5. Recall is also printed apart for `strict` files. Neither split has a bar.

**Floor:** a format is decided only with >= 40 judged files from >= 20 sites; for ppt and xml at least 60 sibling files. Otherwise it is
"undecidable", which is never a WIN, and there is no second draw.

**A format is a WIN if all hold:**
1. recall >= 0.90, false positives <= 2% of all other files and <= 5% of sibling files;
2. recall at least 0.05 above the best simple method, chosen ON THE TEST FILES among eleven (six string methods, three of them
   counting sites as the engine does; prefix; mask; nearest neighbour on 512 and 4,096 bytes; `memorise`, nearest
   neighbour on the learner's own 3/5/8-byte sequences), each allowed twice the false positives of line 1.
   If none stays within that allowance the answer is "no valid rival", not a WIN. The widest simple method at any false-positive level is printed too;
3. the 90% interval of that difference, resampling whole sites, is above 0;
4. each of 5 label-shuffled runs of the same learner has recall <= 0.10.

**Outcome,** computed and printed by `run.py`: BOTH, ONE or NONE of ppt and xml WIN. BOTH reads "a new string-rule learner, added to the engine, beats
the simple methods on ppt and xml (dev, not counted)". A format that wins on recall but misses line 1 or 4 is named as such.
**doc is a check of the pipeline,** never a win, because one string already solves it. If doc misses the floor, the false-positive limits of line 1 or
recall 0.80, the run is INVALID for every format.
**A generic classifier is not in line 2, and is always printed with the outcome:** FILETYPE-0's random forest, same recipe, on the same 4,096 bytes.
It is not a simple method and gives no rule that can be read or placed in mimetype. But a WIN never means "better than machine learning in general", and
the outcome line carries the forest's numbers beside the engine's so that nobody can read it that way.
`engine_unchanged` is reported only, with no bar. It is built from training rows alone.
False positives are also printed for `same_site` negatives alone, so a reader can see whether line 1 rests on them.

**Prediction (rev 2, before any draw): NONE is the most likely outcome.** On the training sample, held out by site, at 4,096 bytes:

| | engine + new part | best simple method | random forest |
|---|---|---|---|
| ppt | 139/150, FP 5 | five strings 145/150, FP 10 | 149/150, FP 7 |
| xml | 127/142, FP 2 | `memorise` 122/142, FP 17 | 128/142, FP 1 |

On ppt a simple method is ahead. On xml the lead over `memorise` is 0.035, below the 0.05 of line 2. The stronger rivals came from the two reviews; the
learner was not changed after seeing them.

**Then `host.py`, reported, no bar:** the learned rule in an isolated copy of mimetype whose own detector was removed: files named
correctly against the original, answers changed on other formats, Go/Python agreement, upstream's own tests.

No bar changes after the draw. Bars, code and data are frozen by the commit and the sha256 values given with the review request. A crash may be fixed and disclosed; a result is not re-run.
**Stop:** after this run the thread reports to Lee. No tuning on the test files and no second draw.
