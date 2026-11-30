# PREREG_LIB_REPLACE_T2: templated replacement without degenerate instances (math lane, M12)

Frozen 2026-11-30T12:00:45Z before any run. Script `lib_replace_t2.py` sha256 `b6e00bbc4b90d4245a719b36f2bd8f64e60c30abb7bcc4e8ce057ed97f77a16c`. It imports lib_replace_t.py (a623397e…)
unchanged and drops one kind of instance. Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data.
Holdout probes only score. Exploratory: a correctness fix named in RESULTS_LIB_REPLACE_T.md, reading 4.

## Question
lib_replace_t's single holdout failure (t2e855136c1cc) came from an instance whose comparison has syntactically
equal sides, a tautology that deletes an atom. With such instances excluded, what does that task do, and does
anything else move?

## Predictions (written before the run)
- P1: the 7 covers of lib_replace_t are reproduced with the **same fix text**. The filter only removes candidates
  that failed training on those tasks, so their first training pass cannot change.
- P2: the holdout pass rate is **1.0**: t2e855136c1cc is either open or covered by a non-degenerate fix.
- P3: no other task changes status (the filter adds no candidates; 0 tasks were capped).
- P4 (the open question, a guess): t2e855136c1cc stays **open**.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
On the three lib_replace_t shard inputs (9, 8, 8 tasks), merged afterwards:
`python3 -B lib_replace_t2.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_replace_t_shardK_in.json --out results/lib_replace_t2_shardK.json`
