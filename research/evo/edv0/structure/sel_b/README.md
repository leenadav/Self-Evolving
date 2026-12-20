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
(SEL-DESIGN + non-target labels). The final pass uses the universe of the pinned fable-b0 (PINS.md P1, PR #528): for each
SEL-FINAL family F separately, the design rows plus F's rows (the other six refused), targets SEL-DESIGN + F, Fable's
nested.run unchanged (picks for F from the 15 design families, prior without F), then SEL-B on F. Only F's entries are
kept. The final pass refuses to run when its output folder exists (it runs once).

**fable-b0.** The comparator is PINS.md P1 (fable_b0.py 9375bd67, PR #528). This driver also runs Fable's unchanged
`nested.run` on the same filtered universes, as a cross-check that must equal P1 family by family.

    python3 -I selb_run.py design --traffic <traffic_dev.jsonl> --out <dir> --J 10 --eps 0.01 0.015 0.02 [--control]
    python3 -I selb_compare.py <dir>/design.json

Tests (invented data): `python3 -m unittest discover -s tests -t .`

No traffic row, payload byte or label string is stored here; families appear as 8-hex tokens.
