# Plan: no-LLM comparators for Amendment B (similarity order) and Amendment C step 9 (label-decomposed replacement), demo pool

Independently agent-authored, not human-authored. Written and committed before any run. Public demo pool only (`/mnt/project-files/t_public/demo_pool`); no oracle,
claims, INDEX or sealed file; no sealed pool. Zero LLM spend. The frozen scripts `lib_replace.py`, `lib_replace_sim.py`, `lib_replace_d.py`, `lib_replace_rand.py`
are imported or mirrored unchanged in logic; reproduction of their committed demo results (`rnd/two_edit/results/lib_replace*.json`) is a precondition: any
mismatch voids the run. These are demo (seen) data: the output is a reference level for B and C, not evidence for their sealed verdicts.

## Part B: similarity order (task set = the 10 demo tasks that pass training under the frequency order and under the similarity order)
For each, enumerate lib_replace's candidate pairs (library atom x site, `replaced()` not None, in the frequency x site order) and evaluate every candidate on the
training probes, giving the pass set. "Checks" of an order = the 1-based position of its first pass among valid candidates (the frozen scripts' own count).
Orders:
- FREQ, SIM (Jaccard, ties by frequency then site): reproduce the committed `checks`.
- RANDOM: expected log2(first-pass position) over 5000 uniform permutations of the valid candidates (exact distribution via the pass set). This is the
  low-variance form of the frozen seeded control `lib_replace_rand.py`, which is one permutation per task; the frozen control is not re-run.
- SIM-SHUFFLED placebo: the same Jaccard values assigned to the candidate pairs by a random permutation (ties as SIM), mean log2 position over 200 draws.
  Isolates "the similarity values carry information" from "any ordering by a skewed score".
- SIM2: an independent similarity (`difflib.SequenceMatcher` ratio of the two atom texts, ties by frequency then site). Robustness: is the gain specific to the Jaccard token set.
Paired gains per task, in bits: g_sf = log2(FREQ/SIM), g_sr = E[log2 RANDOM] − log2 SIM, g_sh = E[log2 SIM-SHUFFLED] − log2 SIM, g_s2 = log2 SIM2 − log2 SIM
(positive = SIM cheaper). Median, mean and 10000-resample bootstrap 90% interval over tasks (seed 20261130). Also the pass-set size k per task.
Rule (B-style thresholds): the similarity prior is **independently supported on demo** if median g_sr ≥ 1.0 with bootstrap lower bound > 0.5 AND median g_sh ≥ 1.0;
**not supported** if median g_sr < 0 or median g_sh < 0.5; otherwise inconclusive. g_s2 has no threshold: |median g_s2| < 1 reads "the choice of similarity is immaterial".
If median g_rf = E[log2 RANDOM] − log2 FREQ ≥ 2 it is reported (random alone cheaper than frequency, as in B.6).

## Part C: label-decomposed replacement (step 9), the 18 demo tasks that `lib_replace_t` leaves uncovered
Per label, `lib_replace_d.py`'s criterion unchanged (first candidate whose training error set ⊆ E minus the label's errors, label order most errors first, CAP×labels).
Search orders for the per-label candidate list (atom x sites of that label's rule):
- FREQ: the frozen order (reproduce `lib_replace_d.json`: 7 pass training, 5 covered, 119,113 checks; mismatch voids).
- RANDOM: the candidate pairs of each label in a random order, `Random("20261130:<tid>:<seed index>")`, 20 seeds.
- COUNT-SHUFFLED: the library atoms in a random order (sites kept in source order inside each atom), same seeding, 20 seeds. Isolates the frequency counts.
Tasks the frozen FREQ run leaves stuck at the first label with no fix (11 of 18) are open under any order, because that label's whole candidate set was exhausted
below the CAP (capped = 0); they are not re-run and count as open in every draw. The 7 other tasks are re-run per seed.
Readouts: per seed, covers (train and holdout) of 18, train count, holdout pass rate; across seeds the mean, min, max and the number of seeds with covers ≥ 5;
paired per-task log2(checks_comparator / checks_FREQ) over tasks passing training in both (median over tasks of the per-task mean over seeds), bootstrap 90%.
Rule: coverage is **attributable to the decomposition, not to the frequency order** if the mean RANDOM covers ≥ 4 of 18 (within one of FREQ's 5);
frequency order is **needed for coverage** if RANDOM mean covers ≤ 3. Holdout: report RANDOM's mean holdout pass rate beside FREQ's 0.71. Checks: report the paired gain.
Both are reference levels for C step 9's sealed reading; no threshold of C.6 is changed.

## Limits
Demo pool (the operators were designed on it), 10 and 7 tasks, so intervals are wide. Candidates are evaluated on training probes only; the holdout only scores the
first-found fix, as in the frozen scripts.
