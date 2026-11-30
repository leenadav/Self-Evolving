# PREREG_HOST_REFIT: host-typed refit of a blocking atom (math lane, M12)

Frozen 2026-11-30T12:30:52Z before any run. Script `host_refit.py` sha256 `f2b2c1cc87dfe503a1e86821e79ede177443f830b8526dbc688593b045dd0f33`. Public demo pool only. LLM off. No oracle,
claims, INDEX, sealed data or library. Holdout probes only score. Exploratory.

## Question (M12 §4c, the identifiability bound)
Probe-only induction failed because a rule has too many free choices for the few near-misses. A host prior over atom
TYPES removes most of them: the host's own blocking atom fixes the form (which fields, which arithmetic), and training
supplies only a constant set. Does that alone close false-negative gaps, with no borrowed atom?

## Targets
The 9 tasks of results/open_anatomy.json with false negatives (the 18 open after lib_replace_t). 5 of them were
covered by label-decomposed replacement (RESULTS_LIB_REPLACE_D.md), and their holdout outcomes under that operator
are seen; 3 (t4318b25fe890, ta5b03c9d93cf, tef9af5901a65) remain open after every demo step; t2e855136c1cc was
covered by RESULTS_LIB_REPLACE_T2.md. open_block.py (training only) showed one blocking atom per missed label.

## Predictions (written before the run)
- P1: at least **5** of the 9 are attempted (not abstained).
- P2: the holdout pass rate on the tasks that pass training is at least **0.7**.
- P3: at least **1** of the 3 tasks open after every demo step is covered.
- P4: at least **3** of the 5 length tasks are covered by refit alone (no library).
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B host_refit.py run --pool /mnt/project-files/t_public/demo_pool --anatomy results/open_anatomy.json --out results/host_refit.json`
