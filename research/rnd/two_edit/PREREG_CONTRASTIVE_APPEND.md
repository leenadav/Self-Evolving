# PREREG_CONTRASTIVE_APPEND: contrastive tightening with abstention (math lane, M12)

Frozen 2026-11-30T12:07:17Z before any run. Script `contrastive_append.py` sha256 `3baa44e4dd0ac139bfc993c4d215455499bf188e0a51e2dcaf225815e509c0cd`. Public demo pool only. LLM off. No
oracle, claims, INDEX or sealed data. Holdout probes only score. Exploratory.

## Motivation (disclosed)
RESULTS_LIB_REPLACE_D.md: all 9 open tasks whose training errors are only false positives stay open under every
library operator. `fp_version_space.py` (training probes only; output results/fp_version_space.txt) counted, per
label, the simple byte atoms that hold on the label's correct probes and fail on all its false positives. Contrary to
my expectation of a large version space, the count is 0 or 1 for every label: exactly 1 for every label of
t0a503a9d6b1a, t142961d38fb2, t1db603b0b542 and t8b6414649190, and 0 for at least one label of the other 5.
No holdout probe was read for this.

## Rule
Append the unique consistent atom to each false-positive label's rule; abstain when any such label has 0 or more than
1 consistent atom (identifiability as an abstention rule, M12 §4c). The candidate grammar is exactly that of
fp_version_space.py.

## Predictions (written before the run)
- P1: **4** tasks are attempted (the four named above) and 5 abstain.
- P2: all 4 attempted tasks pass training (by construction, if the atom grammar matches the count).
- P3 (the open question): at least **2** of the 4 pass the holdout.
- P4 (a guess): t1db603b0b542, where lib_replace's training fix failed the holdout, is covered.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B contrastive_append.py run --pool /mnt/project-files/t_public/demo_pool --anatomy results/open_anatomy.json --out results/contrastive_append.json`
