# PREREG_LIB_REPLACE_SIM: similarity order for one-atom replacement (math lane, M12)

Frozen 2026-11-30T11:36:01Z before any run. Script `lib_replace_sim.py` sha256 `93dc458edcff41da6ba29a008dc1950bcfb06dd2c719937fb7eb157989a120a6`. It imports lib_replace.py (76c300fe…) and
lib_lift.py unchanged. Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data. Holdout probes only score.

## Question
RESULTS_LIB_REPLACE_S.md showed that replacement's cost lies in the library dimension. Does a joint order of (site,
library atom) pairs help? The order puts first the pairs where the library atom most resembles the host atom it
replaces (Jaccard index over called functions and integer literals). This is a cost question about an existing
candidate set, and it is exploratory.

## Predictions (written before the run)
- P1: covers between **6 and 9** of the 33 (lib_replace: 8). A different order can find a different
  training-passing fix first.
- P2: on the tasks that both runs fit in training, the median log2(checks lib_replace / checks lib_replace_sim) is
  **at least 2 bits**.
- P3: the holdout pass rate is **at least 0.7**.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
On the three lib_replace shard files, merged afterwards:
`python3 -B lib_replace_sim.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_replace_shardK_in.json --out ...`
