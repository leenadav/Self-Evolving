# PREREG_CARRYOVER_HM22: use-time near-miss guard on carried atoms (demo pool, H-M-22)

Frozen before the run. Math lane, 30 Nov 2026. Hypothesis and predictions are the Theorist's (PR #325, 946df8c6),
taken unchanged. **Demo pool only, and the hypothesis was formed after seeing the one wrong use it targets**
(RESULTS_CARRYOVER.md), so this is a consistency check, not evidence. Evidence needs a fresh-pool amendment after E.

## Frozen code

| File | sha256 |
|---|---|
| carryover_usetime.py | 32dc712099059d7a59115959979fe685b672412d17a4dd7d4058547b3168aafd |
| carryover.py (imported unchanged) | 4fe411ae4d0704779b49a59c17f1489645d5a906b3bcfd7abac7f05ffef3c9a3 |
| host_refit_guard2.py (contrast(), CMIN 4, RATE 1/16) | ab486305342473e3eac3d3decb926c6ddbac7c220b6988d96808ba0c374f8f3d |

Command: `python3 -B carryover_usetime.py --pool /mnt/project-files/t_public/demo_pool --out results/carryover_hm22.json`.

## Rule (H-M-22)

A carried atom at site (r, a) of label L's rule on target t is admitted only if |C_t| ≥ 4 and it holds on at most 1/16
of C_t, where C_t = t's training probes not labelled L that pass every other atom of rule r. A rejected candidate is
skipped and the search continues. Everything else (blocks, promotion, arms, placebo) is carryover.py unchanged.

## Predictions (Theorist, with stated confidence)

- **Q1 (0.65).** The wrong use on t2e855136c1cc (cycle 3, Carry) is removed: no wrong cover on t2e in the Carry arm.
- **Q2 (0.55).** Both correct uses are kept: te253fe94fe1b (cycle 3) and t68f9f1e7cf22 (cycle 4) are still covered
  in the Carry arm.
- **Q3 (mine, no confidence given).** Placebo stays at 0 uses.

Q1 and Q2 are scored jointly and separately. A use removed with |C_t| < 4 counts as removed by the size condition, and
it is reported as such: an abstention, not evidence of discrimination.
