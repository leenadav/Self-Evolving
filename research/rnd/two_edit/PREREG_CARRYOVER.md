# PREREG_CARRYOVER: carry-over of promoted host-refit atoms across cycles (demo pool, mechanism check)

Frozen before the run. Math lane, 30 Nov 2026. Design: the Theorist's `research/theory/CARRYOVER_DESIGN_PUBLIC_POOL.md`.
**Public demo pool only** (`/mnt/project-files/t_public/demo_pool`). No sealed pool, no key. This is a mechanism check:
every operator involved was designed after looking at the demo, so no outcome here is evidence of generalisation.

## Frozen code

| File | sha256 |
|---|---|
| carryover.py | 4fe411ae4d0704779b49a59c17f1489645d5a906b3bcfd7abac7f05ffef3c9a3 |
| host_refit_guard2.py (Carry promotion, E3 logic) | ab486305342473e3eac3d3decb926c6ddbac7c220b6988d96808ba0c374f8f3d |
| host_refit_ext.py (Unguarded promotion, E2 logic) | 7e5448d8974802d3789e23c8f60297777cf0d6a9ccac53a4e256b966cdf4910d |

Command: `python3 -B carryover.py --pool /mnt/project-files/t_public/demo_pool --out results/carryover.json`.

## Design (as in the script's docstring)

- Cycles: the 40 chains sorted by id, 4 blocks of 10. Open set O = the 18 tasks the frozen ladder leaves open
  (`results/lib_replace_t.json`). Block 1: ta5b, tbdea, t379, td73. Block 2: t3ec, t4318, t4d6, t1db, t8b6, tece.
  Block 3: te253, t2e. Block 4: tef9, t614, t142, t781, t68f, t0a5.
- Per cycle: USE first (decomposed clean search over the arm's extra atoms), then PROMOTE (the block's
  false-negative tasks through the arm's host refit; fix atoms of fully covered tasks are added). So cycle 1 has no
  uses in any arm, by construction.
- Arms: Carry (guarded refit), Unguarded (refit without the near-miss guard), Placebo (Carry's atoms with their
  integer literals permuted across atoms, seed "20261130:k"), Base (no extras, 0 uses by construction).

## Disclosures

1. Known from demo results before this prereg: td73 (block 1) and t68f (block 4) share an identical mask atom in
   the host-refit results. The main predicted carry-over is that one.
2. Restriction to the 18-task open set and "extras last" are design choices: a covered task cannot be changed.
3. With few Carry atoms the placebo permutation can reproduce an original atom (for example, one atom whose literals
   are permuted onto themselves). If that happens the placebo row is reported but not interpreted.
4. Primary metrics are `uses_c2_4` and `wrong_c2_4` per arm (a wrong use passes training and fails the holdout).

## Predictions

- **P1.** Carry has at least 1 use in cycles 2 to 4, and t68f in cycle 4 is one of them.
- **P2.** Carry has 0 wrong uses in cycles 2 to 4.
- **P3.** Unguarded has at least as many wrong uses as Carry (weak; the unguarded refit admits the framing offset shift
  of RESULTS_HOST_REFIT_EXT.md, which may or may not be reused).
- **P4.** Placebo has 0 uses (unless disclosure 3 applies).

Misses are reported as misses. No threshold, arm or block is changed after the run.
