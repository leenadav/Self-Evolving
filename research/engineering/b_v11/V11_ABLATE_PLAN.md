# V11 diagnostic ablation: plan (written and committed BEFORE the run; EXPLORATORY)

Independently agent-authored, not human-authored. Dev data only: the 200 bundles of `RESULT_V11_200` (seeds 10001 to 10200, `tasks200.json`), no sealed data, no new seeds. Not part of the frozen V11 rule; it changes nothing about V11's FAIL.

**Question.** Which feature group of B-V11's naive Bayes carries the excess recall over chance: length class (F0), byte histogram (F1 to F8) or zero-shape (F9)?

**Method.** `v11_ablate.py` (code hash in the commit of this plan). B-V11's ranking with a feature mask, nothing else changed. Seven variants: FULL, DROP_LEN, DROP_HIST, DROP_SHAPE, ONLY_LEN, ONLY_HIST, ONLY_SHAPE. FULL must reproduce the stored B-V11 and B-V11g ranks exactly (asserted; the run is void if not). For each variant the four V11 tests with the scorer's paired statistic (family bootstrap, 2000 resamples).

**Reading rule, fixed now.** No pass/fail verdict per variant (28 uncorrected tests). A group is called "carrying" if and only if both: its ONLY variant keeps at least half of FULL's point excess on the all-site top-1 and top-10 tests AND its DROP variant loses at least half of it. If no group meets both, the report says "no single group carries it" and shows the table. Point excesses and CIs are reported as they are; no mechanism is claimed beyond the groups tested.

**Limits stated now.** Groups are those of b_v11.py's design and are correlated; the tag byte and the traffic's kind frequencies are not ablated (B-V11's fitting uses the tag to define kinds); a dropped group does not show what a different model would find.
