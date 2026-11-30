# Addendum E-A1 to Amendment E: E.8, refits by near-miss stratum (secondary, non-verdict)

Math lane, 30 Nov 2026. Text from the Theorist's I3 note (PR #335,
`research/theory/predictions/I3_STRATA_PREDICTION_AND_ADDENDUM_E.md` §1; prediction commit 63944d6b), under the CF's
ruling relayed by the PI. It adds one secondary release to Amendment E (E1, fe1a300a…). It changes no step, arm,
code or reading of E, and E's file is unchanged. **It must be merged before the key holder reads any E output of
pools 13/14.**

## E.8 (stratified anatomy, secondary)
For each pool and pooled, over the tasks where E2 (unguarded refit) accepts a refit, the key holder releases four
integers per stratum. Stratum S0 is |C| < 4, and stratum S1 is |C| ≥ 4, with C as E.1 defines it. For each stratum:
- **accepted** (E2);
- **wrong** (train true, all false).

No other per-task value, no sorted list and no |C| values are released. If a stratum has fewer than 2 accepted over
both pools, its counts are released as "<2". The release is computed before any E total is read, and its sha256 is
recorded in the custody record. It is not part of any E verdict. Reading: the Theorist's file §2.

**Computation.** `e8_strata.py` (sha below) runs on E's outputs:
`env -i python3 -B e8_strata.py --ext refit_ext_P.json --guard refit_guard_P.json --out e8_P.json` per pool. The pooled
run takes both pools' files, and shards are passed together. A task's |C| is the minimum over the labels in E3's guard
log, because E3 evaluates exactly E2's refit atoms. The script asserts that each logged atom equals E2's fix for that
label, and aborts otherwise. Its `unmatched` count (E2 accepted, no E3 log) is released. A nonzero value voids the
E.8 release.

| File | sha256 |
|---|---|
| e8_strata.py | 2653973ceb0eee7514be72e80cbdecaac27c6365ab07f95e584d2024898fec0f |

Shas are restated at this addendum's merge commit. On demo, E2's 7 accepted refits split into S0: 1 accepted, 1 wrong;
S1: 6 accepted, 0 wrong; unmatched 0.
