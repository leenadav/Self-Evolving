`lib_baseline.py` reads `rnd/two_edit/library.py` unchanged and adds RANDOM, COUNT-SHUFFLED and SHORT-FIRST orders over the same candidates.
Run from `research/rnd/two_edit`: `python3 -I -B ../../baselines/agent_authored/lib_baseline/lib_baseline.py --pool P --prior results/two_edit.json --ref results/library.json --out OUT`.
Plan: `PLAN_LIB_BASELINE.md`; results: `RESULTS_LIB_BASELINE.md`. Takes a few minutes.
