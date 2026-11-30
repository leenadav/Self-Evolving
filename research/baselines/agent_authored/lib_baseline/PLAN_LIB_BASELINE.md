# Plan: no-LLM comparators for the primitive-library frequency gain (independently agent-authored, not human-authored)

Written before any run. Public demo pool only (`/mnt/project-files/t_public/demo_pool`); no oracle, claims, INDEX or sealed pool
is read; `two_edit/library.py` and `results/two_edit.json` are used unchanged (read-only import). Zero LLM spend.

Question: the library result reports gain = log2(plain rank) - log2(freq rank), median 3.36 bits on the 13 covered demo tasks.
"Plain" is first-appearance order over sorted donor ids, which is deterministic but not a stated null. Is the gain against a
proper uninformed order the same, and how much of it is cross-chain frequency rather than any cheap ordering?

Same candidate set and same train-probe pass test per task as `library.run_task` (the 13+ tasks where freq/plain cover on holdout
are reported separately; the headline set is the tasks both frequency and plain cover, as in M12).
Orders (rank of the first train-pass candidate, CAP 30000):
- PLAIN, FREQ: as M12 (reproduced; must equal results/library.json ranks, else the run is void).
- RANDOM (uniform prior): uniform random permutation. Expected log2 rank over 5000 permutations (seed 20261130), computed from the
  pass set (k passing of N: rank = min position among the k).
- COUNT-SHUFFLED placebo: same count multiset, assigned to candidates by random permutation, ties by index (200 draws, mean log2 rank).
  Isolates "the counts carry information" from "any ordering by a skewed key".
- SHORT-FIRST: ascending edit length (len of added source), ties by index. A cheap no-LLM heuristic.
- ORACLE-BEST: rank 1 of the pass set under the best of the above is not used; instead report log2(N/k) (the RANDOM expectation
  bound) for scale.
Statistic: per-task gain vs each comparator = log2(comparator rank) - log2(FREQ rank); median and mean with 10000-resample bootstrap
90% interval over tasks (seed 20261130).
Decision rule (stated now): the 3.36-bit claim is "independently supported" if the FREQ-vs-RANDOM median >= 2 bits with bootstrap
lower bound > 1 bit AND FREQ-vs-COUNT-SHUFFLED median >= 1 bit. If PLAIN is better than RANDOM by > 1 bit the M12 headline
overstates the gain against an uninformed order, and the RANDOM figure replaces it. Pools 5/6 are sealed; this script is
runnable on them by the key holder with the same arguments (--pool P --prior two_edit_P.json); I run it only on the demo pool.
