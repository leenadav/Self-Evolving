# PREREG_HOST_REFIT_GUARD: host-typed refit with a contrastive guard (math lane, M14 §5)

Frozen 2026-11-30T12:55:45Z before any run. Script `host_refit_guard.py` sha256 `3ab0d9b69aca1b8e070693517a5dee1f665eb69df4f253fd789d95e0ff3b089a`. It imports host_refit.py,
host_refit_mask.py and host_refit_ext.py unchanged and adds one admission test, with RATE 1/16 set before the run.
Public demo pool only, no library. Holdout probes only score. Exploratory. It was designed after the offset-shift
holdout failure in RESULTS_HOST_REFIT_EXT.md. I have not computed the contrast sets before this run.

## Question
M14 §5 says a refit is evidence only in proportion to what it excludes. Does a guard on the near-misses (training
probes of other labels that pass every other atom of the rule) reject the framing-constant offset shift and keep the
6 correct refits?

## Predictions (written before the run)
- P1: all 6 host_refit_mask covers are kept, with the same fixes. Their atoms exclude the near-misses.
- P2: the offset shift on t2e855136c1cc is rejected by the guard, or its contrast set is empty. In either case the
  task is not a holdout failure under this script.
- P3: the holdout pass rate is **1.0**.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B host_refit_guard.py run --pool /mnt/project-files/t_public/demo_pool --anatomy results/open_anatomy.json --out results/host_refit_guard.json`
