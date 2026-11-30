# B-V11 v1 (traffic-only baseline), PREREG_M1_SYNTH section 8 item 7

- `b_v11.py`: the baseline (reads only a task's traffic and its V5 site list; constants fixed a priori in the file header).
- `bv11_score.py`: the scorer (the only code that reads the key); `gen_bundles.py`: regenerates the 90 Q-M-27 test bundles with the generator at 6875826 (keys kept).
- `tasks84.json`: the 84 Q-M-27 test tasks (seeds 12-14, minus the 6 skipped in `research/rnd/qm27/results/test_eval.json`).
- `RESULT_84_QM27.json`: the first score, run once, no tuning; `RESULT_84_QM27_extended.json`: the same ranking plus the CF-ruled controls (random over 200 salts, g-site chance) and the power numbers; `RULE_V11.md`: the numeric V11 rule, committed before any 200-task run. Reading rule (CF): a method is "above the traffic baseline" only if its lower CI bound on top-10 recall exceeds the baseline's point estimate on the same tasks.
- Tests: `python3 -B -m unittest tests.test_b_v11`.
- `b_v11g.py`: B-V11g, the second named baseline (RULE_V11.md rev 2); `FREEZE_V11.json`: the hashes of the rule, `b_v11.py`, `b_v11g.py` and `bv11_score.py`, to be cleared before the 200-task scoring.
