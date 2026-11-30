# PREREG_HOST_REFIT_MASK: host-typed refit with a low-bit mask (math lane, M12)

Frozen 2026-11-30T12:31:52Z before any run. Script `host_refit_mask.py` sha256 `2e61381f297c81bef2f7d585ca42ff9eee92cecc5253811a05719c0105505afe`; it imports host_refit.py
(PREREG_HOST_REFIT.md) unchanged. Public demo pool only, no library read. LLM off. No oracle, claims, INDEX or sealed
data. Holdout probes only score. Exploratory: designed after RESULTS_HOST_REFIT.md (whose holdout outcomes, and those
of RESULTS_LIB_REPLACE_D.md on the same tasks, are seen). I have not looked at the difference values of the
abstaining tasks.

## Question
Can the mask operation that only borrowing supplied be read off the host's own atom and the training probes, so that
host knowledge alone repairs a masked length field?

## Predictions (written before the run)
- P1: the 2 covers of host_refit are reproduced (the mask branch runs only where host_refit abstained on values).
- P2: at least **2** of the 3 masked length tasks (t614b4cf4bb72, t68f9f1e7cf22, td73e9e529efc) are covered.
- P3: the holdout pass rate on the tasks that pass training is at least **0.7**.
- P4 (a guess): tef9af5901a65 (open after every demo step, a length atom) is covered.
- P5: the constant-right-side tasks (t2e855136c1cc, t4318b25fe890, ta5b03c9d93cf) still abstain.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B host_refit_mask.py run --pool /mnt/project-files/t_public/demo_pool --anatomy results/open_anatomy.json --out results/host_refit_mask.json`
