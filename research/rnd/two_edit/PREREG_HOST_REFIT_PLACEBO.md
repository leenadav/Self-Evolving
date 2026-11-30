# PREREG_HOST_REFIT_PLACEBO: label-shuffled placebo for the host mask refit (math lane, M12)

Frozen 2026-11-30T12:33:18Z before any run. Script `host_refit_placebo.py` sha256 `bc247d707dab5d1753286ebae0dda6850caf255a06505f353afb67d82aa2e8b3` (imports host_refit.py and
host_refit_mask.py unchanged). Public demo pool only, no library. Exploratory; the control the PI asked for in
Amendment D, run once on demo to give D a disclosed demo baseline.

## Predictions (written before the run)
- P1: the placebo covers at most **1** of the 9 false-negative tasks (host_refit_mask: 6).
- P2: it attempts at most **3** (shuffled labels rarely give at most 3 values or 4 shared low zero bits, and an
  unclean refit abstains).
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B host_refit_placebo.py run --pool /mnt/project-files/t_public/demo_pool --anatomy results/open_anatomy.json --out results/host_refit_placebo.json`
