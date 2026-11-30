# PREREG_HOST_REFIT_GUARD2: the near-miss guard with |C| >= 4, and its placebo (math lane, M14 §6)

Frozen 2026-11-30T13:03:34Z before any run. Script `host_refit_guard2.py` sha256 `ab486305342473e3eac3d3decb926c6ddbac7c220b6988d96808ba0c374f8f3d` (CMIN 4, RATE 1/16, seed 20261130).
Public demo pool only, no library. Holdout probes only score. Exploratory and **post hoc**: the rule was read off
RESULTS_HOST_REFIT_GUARD.md on these same tasks, so the guarded run is a consistency check, not evidence. It gives
Amendment E its disclosed demo baseline. The placebo run is new information: it uses a random contrast set of the
same size.

## Predictions (written before the runs)
- Guarded: 6 covered, 0 wrong refits (a wrong refit passes training and fails the holdout); this follows from the
  logged contrast sets.
- Placebo: at least 1 wrong refit. A random sample of other-label probes is excluded by almost any atom, so the
  placebo guard admits the t2e855136c1cc offset shift (|C| = 0 there, so placebo |C| = 0 too). It should then abstain
  under |C| >= 4. So, more exactly: placebo **0 wrong refits on t2e855136c1cc** and the same 6 covers, with the
  t4318b25fe890 shift (true |C| = 1) also abstaining. The placebo differs from the guard only where true |C| >= 4.
  Prediction: no difference on this demo (placebo = guarded).
Any missed prediction is reported as missed.

## Commands
`python3 -B host_refit_guard2.py run --pool /mnt/project-files/t_public/demo_pool --anatomy results/open_anatomy.json --out results/host_refit_guard2.json`
`python3 -B host_refit_guard2.py run --placebo --pool /mnt/project-files/t_public/demo_pool --anatomy results/open_anatomy.json --out results/host_refit_guard2_placebo.json`
