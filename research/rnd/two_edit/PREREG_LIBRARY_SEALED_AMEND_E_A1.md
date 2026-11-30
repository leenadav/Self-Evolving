# Addendum E-A1 to Amendment E: E.8, refits by near-miss stratum (secondary, non-verdict)

Math lane, 30 Nov 2026. Text from the Theorist's I3 note (PR #335,
`research/theory/predictions/I3_STRATA_PREDICTION_AND_ADDENDUM_E.md` §1; prediction commit 63944d6b), under the CF's
ruling relayed by the PI. It adds one secondary release to Amendment E (E1, fe1a300a…). It changes no step, arm,
code or reading of E, and E's file is unchanged. **It must be merged before the key holder reads any E output of
pools 13/14.**

## E.8 (stratified anatomy, secondary)
For each pool and pooled, over the tasks where E2 (unguarded refit) accepts a refit, the key holder releases four
integers per stratum. Stratum S0 is |C| < 4, including |C| = 0, and stratum S1 is |C| ≥ 4, with C as E.1 defines it. A task with no C
computed is in neither stratum and is counted as **no C**, which is released. For each stratum:
- **accepted** (E2);
- **wrong** (train true, all false).

No other per-task value, no sorted list and no |C| values are released. If a stratum has fewer than 2 accepted over
both pools, its counts are shown as "<2". That is a display rule, not a disclosure control, because the other
stratum is the total minus it. The disclosure control is that no per-task value and no |C| value is released. The release is computed before any E total is read, and its sha256 is
recorded in the custody record. **Order, logged in the custody record:** E-A1 is merged and its sha recorded first,
and only then does the key holder read any E output. It is not part of any E verdict. Reading: the Theorist's file §2.

**Computation.** `e8_strata.py` (sha below) runs on E's outputs:
`env -i python3 -B e8_strata.py --ext refit_ext_P.json --guard refit_guard_P.json --out e8_P.json` per pool. The pooled
run takes both pools' files, and shards are passed together. **C of a task = min over its logged labels**: the minimum |C| over the labels in E3's guard log (E3 evaluates exactly
E2's refit atoms). This definition is chosen for this release; it is not E.1's wording, which defines C per label. The script asserts that each logged atom equals E2's fix for that
label, and aborts otherwise. Its `no_c` count (E2 accepted, no E3 log) is released
beside the strata whenever it is nonzero. Such a task may also mean a logging fault, so **if no_c exceeds 25 % of
E2's accepted tasks over both pools, E.8 is reported "not available" and the strata are not read.** This rule is
pinned here, before any E output is read.

| File | sha256 |
|---|---|
| e8_strata.py | 8ebc90989397e5f7dfdb310aba02ce068be3dcbe19ab16885555b1e93dfa5a24 |

The Theorist's prediction hash (commit 63944d6b) is in the custody record before the key holder reads any E output.
Shas are restated at this addendum's merge commit. On demo, E2's 7 accepted refits split into S0: 1 accepted, 1 wrong;
S1: 6 accepted, 0 wrong; no C 0.
