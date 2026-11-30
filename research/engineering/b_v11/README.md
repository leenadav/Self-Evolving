# B-V11 v1 (traffic-only baseline), PREREG_M1_SYNTH section 8 item 7

- `b_v11.py`: the baseline (reads only a task's traffic and its V5 site list; constants fixed a priori in the file header).
- `bv11_score.py`: the scorer (the only code that reads the key); `gen_bundles.py`: regenerates the 90 Q-M-27 test bundles with the generator at 6875826 (keys kept).
- `tasks84.json`: the 84 Q-M-27 test tasks (seeds 12-14, minus the 6 skipped in `research/rnd/qm27/results/test_eval.json`).
- `RESULT_84_QM27.json`: the first score, run once, no tuning; `RESULT_84_QM27_extended.json`: the same ranking plus the CF-ruled controls (random over 200 salts, g-site chance) and the power numbers; `RULE_V11.md`: the numeric V11 rule, committed before any 200-task run. Reading rule (CF): a method is "above the traffic baseline" only if its lower CI bound on top-10 recall exceeds the baseline's point estimate on the same tasks.
- Tests: `python3 -B -m unittest tests.test_b_v11`.
- `b_v11g.py`: B-V11g, the second named baseline (RULE_V11.md rev 2); `FREEZE_V11.json`: the hashes of the rule, `b_v11.py`, `b_v11g.py` and `bv11_score.py`, to be cleared before the 200-task scoring.
- **Correction (rev 2): do not reuse the v1 `n_tasks_to_exclude_plus_0.10` numbers.** v1 took its design effect (2.79 on the 84 tasks, top-10) from the bootstrap width of the hit rate and divided it by the iid variance of hit minus chance, two different statistics. rev 2 takes both from hit minus chance (about 1.4), so v1 n-needed figures were too high. The CF ruled (30 Nov) that the all-sites leg keeps the all-site chance (B-V11 never uses which sites are g-sites), and that the 84-task first look does not change the rule; the report shows both legs separately.
