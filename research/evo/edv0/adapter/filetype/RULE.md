# FILETYPE-1: can the engine learn a file format from examples, better than simple methods? RULE rev 0

27 Dec 2026. Lee's card, 10:15Z: "yes, build and run". DEV ONLY, not counted, one run. No protocol data, no reserved family, no
spending, no upstream change. The test files have not been drawn or looked at.

**What is tested.** `strings.py` (new, generic): rules made of "contains s", "does not contain s" and alternatives, where every s is a byte
sequence taken from the training files. It was written because the frozen protocol learner, carried over unchanged
(`bench.py`, arm `engine_unchanged`), fails on files. So a pass is evidence for *the engine plus this new part*, never for
the engine as it was. The code names no format and holds no signature. The person-made choices are the sequence lengths 3/5/8, at least
4 sites per alternative, 5 alternatives, 8 conditions and a vote of 5; the lengths and the vote were picked on the training sample.

**Training data:** all 1,229 judged files of FILETYPE-0. The method was developed on them, by site-held-out folds:
ppt 139/150, xml 127/142, doc 142/150.
**Test data:** `draw.py`, run once after review. ppt, xml and doc test files come only from sites that gave no training file of that format; at
most 3 files per site; no reused file; no head equal to a training head. The site may have given training files of OTHER formats. Some negative
formats have no unused site left; those files are flagged `same_site` and counted.
**Judge:** as in FILETYPE-0: well-formed XML and its root element, sound zip, LibreOffice's type detection. The judge never sees a rule. Input: first 4,096
bytes (mimetype v1.4.17's default).

**Floor:** a format is decided only with >= 40 judged files from >= 20 sites; for ppt and xml at least 60 sibling files. Otherwise "undecidable".

**A format is a WIN if all hold:**
1. recall >= 0.90, false positives <= 2% of all other files and <= 5% of sibling files;
2. recall at least 0.05 above the best simple method, chosen ON THE TEST FILES among six (one string, OR of three strings, prefix, mask, nearest
   neighbour on 512 and 4,096 bytes), each allowed twice the false positives of line 1. Both choices favour the simple method;
3. the 90% interval of that difference, resampling whole sites, is above 0;
4. each of 5 label-shuffled runs of the same learner has recall <= 0.10.

**Outcome:** ppt and xml both WIN: "works on file types". One: "partly". None: "does not beat simple methods". doc is a check of the
pipeline only, because one string already solves it.

**Prediction:** ppt recall about 0.92, xml about 0.89. So xml is about as likely to miss line 1 as to pass it.

**Then `host.py`, reported, no bar:** the learned rule in an isolated copy of mimetype whose own detector was removed: files named
correctly against the original, answers changed on other formats, Go/Python agreement, upstream's own tests.

Bars, code and data are frozen by the commit and the sha256 values given with the review request. A crash may be fixed and disclosed; a result is not re-run.
**Stop:** after this run the thread reports to Lee. No tuning on the test files and no second draw.
