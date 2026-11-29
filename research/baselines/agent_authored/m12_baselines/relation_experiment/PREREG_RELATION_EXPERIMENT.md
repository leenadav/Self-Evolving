# Do learned relations help repair? Pre-registration (v1)

Independently agent-authored (baselines owner). Written and committed before the evaluation run. Request: the PI, 2026-11-29 19:30 UTC. Zero LLM spend, no G-KO, no hidden or held-out data, no file of m1_pipeline, m2_pipeline, m2_a1, a2_m1 or m2_a2 is read or changed. The relation learner (commit 13e9e67) and the M3 generator are imported read-only.

## 1. Question
Do the relations that the relation learner discovers help the M2 candidate search on public M3 development tasks, compared with the same construction without them, and compared with the same construction given shuffled relations?

## 2. Data
- **Learner input (step 1, done before this document):** ordinary inputs of M3 development tasks (condition E1, family part D, task seed 1, 8 tasks per layout, 60 messages each). Result: layouts L2 and L4 each get one admitted length relation (L2: window offset 10, 2 bytes, constant 1012; L4: offset 0, 1 byte, constant -1); L1 and L3 get none. File `results/learned_relations.json`, sha256 `73dc9636bf39a6aafd6327b0f68196a2ce693669e8d08cc5fa8bd13bbe5678dd`.
- **Evaluation tasks:** E1, stage 1, family part D, task seed 7, indices 1, 2, ... until 100 tasks are built (infeasible draws skipped, count reported). The learner never saw these tasks.

## 3. Conditions (same tasks, same candidate space, same gates, same budget, same probe draws)
The program is deterministic and has no LLM. Candidates are every text of the task's own `space()` (site x kind x value rule x offset). Local gates S1 to S5 and the sealed `submit` are the task's own.
- **C0:** the space's own order (descriptive reference only, not in any decision).
- **A (without relations):** for each visible symptom input, 6 neighbour probes by raw mutation (one of: add or subtract 1 or 2 at a random byte after the first; replace a byte; append a byte; delete the last byte; insert a byte). Candidates are ordered by probe score, ties by the space's order. Probe score = number of probes on which the patched engine returns the label that the oracle gave the probe's parent symptom (the visible symptom labels, i.e. what local gate S4 uses). The hidden companion and the key are never read by the program.
- **B (with relations):** the same mutated probes, then every admitted relation of the task's layout is re-applied (length relation: target window = multiplier x length + constant), so a mutated probe stays well formed. Relation types other than length are not applied (none were admitted).
- **P (placebo):** the same mutated probes, then shuffled relations are applied: same type and width, target offset drawn uniformly from 0 to 7 excluding the true offset, constant uniform in [-16, 16].
Probe seeds 0, 1, 2 per task; per-task values are the mean over the 3 seeds.

## 4. Measures (per task)
1. **Primary cost:** log2 of the check calls to the first accepted candidate (the position in the condition's order, counting every candidate checked; the pilot's definition).
2. **Coverage:** share of (task, seed) with an accepted candidate within 100 check calls; and within 20 submits (the plan's cap).
3. **Space size:** N per task (identical in every condition) and the number of candidates that pass S1 to S5; the share of the space checked before acceptance.
4. **Rank of the true fix:** its position in the order (the literal reference candidate; equivalent accepted candidates may precede it).
5. **Harm:** the share of the 4000 hidden companion negatives whose label the first locally passing but sealed-rejected candidate changes (0 if none). Measured on the analysis side only.
6. **Work:** probe evaluations per task, reported beside the check calls, because the probe score is local computation that the check-call count does not charge.

## 5. Decision rule (frozen)
Primary subset: tasks whose layout has an admitted relation (L2, L4), because only there can B differ from A. Secondary: all tasks (L1 and L3 give A = B by construction).
Let d(A,B) be the paired mean of log2(checks A) - log2(checks B) per task, with a 95 % bootstrap CI over tasks (10000 resamples, seed 20261129). Positive means B is cheaper.
- **RELATIONS HELP** if d(A,B) >= 0.5 bits, its CI lower bound > 0, d(P,B) CI lower bound > 0, coverage(B) >= coverage(A) and mean harm(B) <= mean harm(A) + 0.001.
- **RELATIONS HURT** if the CI upper bound of d(A,B) < 0.
- Otherwise **NO DETECTABLE EFFECT**, reported with the smallest effect the sample could detect (about 2.8 x SE). A null is a result and is reported as one.
The analysis is `analyse.py` (self-test included); no other test and no other subset enters the verdict.

## 6. What I already know and what I do not (disclosure)
- Before writing this I ran the program on 3 to 40 tasks of a throwaway seed (999) with 1 probe seed, to time it and to find that local gate S4 leaves only 2 to 6 candidates and that C0 costs hundreds of check calls. I saw that A and B were usually both 1 to 2 checks, that P sometimes collapsed to C0 (a wrong length window makes every probe rejected, so no probe gives information), and that C0 is far costlier. The design above was fixed after those smoke runs; no seed-7 task was run.
- Expected, therefore: a ceiling. The probe score is partly a surrogate for gate S4, so A may already be near 1 check, and d(A,B) may be near 0. If so the verdict is NO DETECTABLE EFFECT, which says the learned relations add nothing to this construction on these tasks, not that relations never help.
- Limits: only two layouts have a relation and both are length relations; the M3 tasks were not built around relations; the probe mechanism is my choice and a different use of relations (for example as value constraints) is not tested here.

## 7. Files and hashes
- `learn_relations.py` `d3c190284c9627518de80522104a03a6c5d038ab284e23e234e2edcd29c7ec9a`
- `relation_experiment.py` `e62b227d5fd574171af03cb8d314f044c173e55f6f01783ad97dc3589ddbba28`
- `analyse.py` `2279a8ba94c17fa917b1b42cfda2ac1c55eef2f2c9fe19f22f1759e7f5f179d0`
- the learner code is read at 13e9e67 (`relation_learner.py` sha256 is in `results/learned_relations.json`)
This document's hash is in the PR body.
