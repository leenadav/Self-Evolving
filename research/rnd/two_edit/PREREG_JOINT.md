# PREREG_JOINT: joint versus label-decomposed replacement (math lane, M15)

Frozen 2026-11-30T13:29:01Z before the joint run. Script `joint_vs_decomposed.py` sha256 `ca640f96f42480ba2082dac1bebf8fd697d0b9dac706a64ee48b619ea052b45a` (JCAP 120000). Public demo
pool only. Exploratory. The per-label ranks were measured first (`ranks`, results/joint_ranks.json, a
re-measurement of lib_replace_d's search order). The predictions below follow from them by M15 Proposition 1.

## Predictions (written before the joint run)
- P1: the joint search covers **0** of the 5 two-label length tasks, and all 5 hit the cap of 120,000 checks.
  Proposition 1 predicts joint costs of 238,040 / 1.5 M / 27.2 M / 32.8 M / 50.7 M checks, and the per-label search
  needed 75 / 382 / 7,341 / 10,947 / 13,712.
- P2: no joint pair passes training before its predicted rank: under separability, a full pass needs a clean fix of
  label 1. This is checked only through P1.
Any missed prediction is reported as missed.

## Command
One process per task:
`python3 -B joint_vs_decomposed.py run --pool /mnt/project-files/t_public/demo_pool --tasks <task> --out results/joint_<task>.json`
