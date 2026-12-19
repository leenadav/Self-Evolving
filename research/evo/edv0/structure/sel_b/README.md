# SEL-B: per-family operating-point chooser for fable_dev (development study, NOT COUNTED)

Fable's learner (`../../fable_dev`, PR #526) picks ONE configuration per operating point from the other families'
inner scores. SEL-B instead chooses, for each family and outer fold, a configuration from that family's OWN training
groups, with a stated error bound, and abstains when nothing passes the bound.

**Chooser** (`selb.run_family`). For outer family F and outer fold k, using only the fold's training rows:
1. Sequence: Fable's balanced base configuration for F (engine, cover; picked from the other design families' inner
   tables, nothing of F), with tau from 1.0 (strictest) down to 0.005 (loosest). The order is fixed before F is seen.
2. Inner grouped CV on the training rows: F's positive groups dealt round-robin (hash order) into J = min(10, groups)
   sub-folds; every other training group goes to sub-fold hash mod J. A group never spans two sub-folds.
3. For each configuration: held-out positives accepted (tp), held-out negative groups with an accepted row (fg), negative
   groups held out (ng); U = one-sided Clopper-Pearson upper bound of fg/ng at level delta.
4. Fixed-sequence testing: walk from the strict end, stop at the first U > eps; among the certified prefix take the most tp
   (ties: the stricter). Nothing certified, tp = 0, or fewer than 2 training positive groups: abstain.
5. The picked configuration is trained on the whole training fold and scored once on the outer test fold.

**Bound statement.** For every emitted rule, the inner-CV estimate puts its negative-group acceptance rate at <= eps with
confidence 1 - delta, family-wise over the sequence (fixed-sequence testing). Assumptions: held-out groups are
exchangeable with the test fold's groups, and a rule trained on (J-1)/J of the training groups stands for one trained on
all of them. Check: pooled realized rate of accepted negative groups over emitted folds <= eps, and the count of folds
whose realized count is significant against eps (binomial tail < 0.05). Limit: with about 350 negative groups per fold
the smallest certifiable rate is about 0.0085 (0 failures), about 0.8 accepted negative groups per test fold, far above
the FP level of criterion B.

**SEL-SPLIT rules** (`/mnt/project-files/edv0/phase2/sel/SPLIT.md` rev 2). `selb_data.SelData` refuses every row of the 7
SEL-FINAL tokens before grouping unless the run is the one final pass (`final --final-pass <RULE.md sha256> --rule
<RULE.md>`, logged). In design mode the cross-family prior and every inner table come from the loaded universe
(SEL-DESIGN + non-target labels). In the final pass the picks come from the design universe over all 15 design families,
the outer families are the 7 SEL-FINAL ones in the full universe, and the prior excludes every SEL-FINAL label.

**fable-b0** (the frozen comparator) is Fable's unchanged code at #526 0e2b1fa3 (== main for `fable_dev/`) run through this
driver: design mode calls `nested.run` with the refusing loader; the final pass uses `fable_picks` (nested.run's pick logic
on one pooled table; test `test_fable_picks_equals_nested_run`) and Fable's learner per family.

    python3 -I selb_run.py design --traffic <traffic_dev.jsonl> --out <dir> --J 10 --eps 0.01 0.015 0.02 [--control]
    python3 -I selb_compare.py <dir>/design.json

Tests (invented data): `python3 -m unittest discover -s tests -t .`

No traffic row, payload byte or label string is stored here; families appear as 8-hex tokens.
