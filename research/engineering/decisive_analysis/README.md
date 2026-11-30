# Decisive analysis (post-draw scoring and analysis, G-KO)

`analyse.py` turns what the key holder releases after the draw, plus the arms' public run records, into one result
JSON and a short markdown table. It computes H-M1-a and H-M1-ref (prereg rev 7, section 4) and H-A2-1, H-A2-2 and
H-A2-4 with the kill rule (section 8.4). It reports the ablation lattice descriptively and records what ended each
(gap, system) pair. Python 3.9, standard library only, fixed seed.

This directory is in no arm's `program_include`. Nothing here changes a frozen arm, and the arm tree hashes stay as they
are (A0 `059b6f9a…`, A1 `3ae268ee…`, A2 / A2-P / A2-L `b5554a1e…`). The tool reads `decisive_template/run_arm.py` only
to take the frozen pipeline hashes from its `FROZEN` table.

```
python3 -I -B analyse.py --scores SCORES.json --ledger LEDGER.json --runs RUNS_DIR --config PINNED_CONFIG.json \
    --out result.json --md result.md
```

For the decisive run, add `--decisive`. Decisive mode is refused (exit 2) in three cases:

- the prereg is not the checked-in `PREREG_M1_M2_OUTPUT_AND_SCOPE.md`;
- its sha256 differs from the one in its sidecar;
- its revision is below 9.

Without `--decisive`, a revision below 9 prints a `NOT DECISIVE` warning to stderr and puts it in the JSON
(`warnings`) and at the top of the markdown. The result always records `prereg_sha256`, `prereg_path`,
`prereg_revision` and `decisive_mode`, because `--prereg` lets the caller choose the file. The release record carries
that hash.

It exits with 0 when the records are clean, 3 when the result was written but some records have problems (listed in
`problems`), and 2 when an input is refused (wrong schema, missing tree scores, or a custody path).

## Inputs (only what the key holder releases)

The tool never reads keys, E0, sealed or companion data, `k_control`, `gate_bit.py` or any scoring code. Every score
is a number the key holder releases. It refuses any input path that contains `sealed`, `k_control`,
`baseline_prompts`, `held_out`, `companion`, `.hidden` or `gate_bit`.

**`SCORES.json`, schema `decisive-scores/1`** (the key holder fills it after scoring the stripped reports):

```json
{"schema": "decisive-scores/1", "set": "G-KO",
 "trees": {"T01": {"stratum": "abstain"}, "T02": {"stratum": "relabel"}, "T03": {"stratum": "mixed"}},
 "m1": {"A0": {"T01": {"recall": 1, "site": 1, "precision": 0.5, "D": 2, "matched_gap_id": "g3"}}},
 "m2": {"A0": {"T01": {"accepted": true}}},
 "m1_reference_arms": {"llm": "off", "R-none": {"T01": {"recall": 0}}, "R-all": {"T01": {"recall": 1}}},
 "abstention_baseline": {"T01": {"recall": 1}},
 "ablation": {"c00": {"switches": {"ledger": false, "grammar": false, "precedence": false, "tests": false},
                      "trees": {"T01": {"recall": 1, "D": 0, "accepted": true, "size": 12}}}}}
```

- `m1[arm][tree]` is required for every configured arm and every tree.
  - `recall` is recall at 10 (0 or 1 on G-KO).
  - `site` is the site-accuracy bit of the matched gap, or `null` when nothing matched.
  - `precision` is precision at 10 after deduplication and neutral gaps, or `null` when its denominator is 0.
  - `D` is the declared-limit false-gap count (section 8.3).
  - `matched_gap_id` is the arm's gap that matched the key, or `null`.
  - A list in place of a number is a per-seed list, which is averaged over seeds first (section 4).
- `m2` is optional. Its accept bits are cross-checked against the ledger.
- `m1_reference_arms` holds A0's reference-arm runs for H-M1-ref. It needs `"llm": "off"`. Without it, H-M1-ref is
  "not tested".

**`LEDGER.json`, schema `gate-ledger-counts/1`:** counts only.

```json
{"schema": "gate-ledger-counts/1",
 "pairs": [{"tree": "T01", "system": "A0", "gap": "g3", "ACCEPT": 1, "REJECT": 2, "ERROR": 0, "CLOSED": 0, "CAP": 0,
            "first_accept_rank": 3}]}
```

`first_accept_rank` is optional. Without it, the rank is the number of submissions at the accept.

**`RUNS_DIR/<tree>/<arm>/`** is the harness v2 log directory of that run. Only these files are opened:

- `summary.json`, for `verdict`, `valid` and `system_id`;
- `out/driver_check.json`;
- `out/m1/report.json`;
- `out/m2/spaces/*.json`, and the `policy_changes` file each space names (lines are counted).

**`PINNED_CONFIG.json`** is the config `pin_config.py` wrote. Only `arms[].name` and `_omitted` are read.

## What it checks in the records

For each (tree, arm), the tool checks:

- the harness `valid` flag;
- `driver_check.json` has no problems and expects the frozen hashes;
- the M1 schema (`m1-report/1` for A0 and A1, `/2` for the A2 arms), `run.system_id` and `run.pipeline_sha256`;
- each space's schema, `run.system_id` and `run.pipeline_sha256`.

It also checks:

- only `end_to_end` spaces count. `component_diagnostic` spaces are counted apart and never scored (section 5.3);
- every accepted key gap has a space with a valid `space.size`;
- every ledger pair belongs to a configured run;
- released accept bits agree with the ledger.

## Rules as implemented

Intervals are **two-sided percentile** bootstraps over trees with 10,000 resamples. A 95 % interval runs from the
2.5th to the 97.5th percentile. A 97.5 % interval runs from the 1.25th to the 98.75th, and that level applies to
H-A2-1, H-A2-2 **and H-A2-4**. Quantiles use linear interpolation between order statistics (type 7). Each statistic draws from its own `random.Random("20261129:<name>")`, so a result does
not depend on evaluation order. A paired difference resamples trees once and takes both arms on the same trees.

| Hypothesis | Level | Supported | Falsified | Otherwise |
| --- | --- | --- | --- | --- |
| H-M1-a, per stratum and pooled (arm A0) | 95 % | lower bounds: recall ≥ 0.6, site ≥ 0.5 and precision ≥ 0.5 | recall upper < 0.3 | inconclusive |
| H-M1-ref relabel (A0, LLM off) | 95 % | R-none upper ≤ 0.2 and R-all lower ≥ 0.6 | R-none lower > 0.2 | inconclusive |
| H-M1-ref abstain | 95 % | "prediction met" when R-none lower ≥ 0.6, with the abstention baseline beside it | | "prediction not met" |
| H-A2-1 (A2 − A0) | 97.5 % | recall-difference lower ≥ −0.05 and mean-D-difference upper < 0 | recall-difference upper < −0.05, or D-difference lower ≥ 0 | inconclusive |
| H-A2-2 (A2 − A1) | 97.5 % | coverage-difference lower ≥ −0.05 and upper of the median of log2(size ratio) < 0 | median lower ≥ 0 | inconclusive |
| H-A2-4 against A2-L (only if H-A2-1 is supported) | 97.5 % | holds: recall-difference lower > 0 (route recall), or D-difference upper < 0 (route D), or both | | fails |
| H-A2-4 against A2-P (only if H-A2-2 is supported) | 97.5 % | holds: upper of the median of log2(size_A2 / size_A2-P) < 0 | | fails |

- **Supply.** A stratum with fewer than 15 trees gives H-M1-a "INCONCLUSIVE (supply)" there. If the relabel stratum
  is short, H-M1-ref is "untested (supply)". If either stratum is short, the pooled H-M1-a is "descriptive only".
  Mixed knockouts are reported apart and count only in the pooled H-M1-a.
- **Coverage.** Coverage counts every key gap, reported or not. An arm with no matched gap on a tree is uncovered
  there. A tree is covered when the ledger shows an ACCEPT for the arm's matched gap.
- **Sizes.** The log2 size medians use only trees that both arms covered, and take `space.size` from the arm's own
  record. A resample with no such tree is left out and counted in `undefined_resamples`. If no tree was covered by
  both arms, H-A2-2 is inconclusive.
- **A1 omitted.** When the pinned config's `_omitted` names A1, H-A2-2 is "not tested", with the recorded reason,
  and H-A2-4 against A2-P is not tested.
- **Kill rule.** A2 gives no knowledge gain when neither H-A2-1 nor H-A2-2 is supported, or when H-A2-4 fails for
  every supported one. An untested H-A2-2 counts as not supported. H-A2-3 is reported as not tested on G-KO.
- **Stop reason per (gap, system)**, for the key gap:
  - `accept`;
  - `query_cap`: CAP in the ledger, or 20 submissions;
  - `wall_time` or `cpu_time`: the harness verdict was `wall budget` or `cpu budget` before the pair reached either;
  - `space_exhausted`: the run finished and fewer than 20 submissions were made;
  - `no_matched_gap`;
  - `no_submission`: no ledger row for a matched gap.
- **Ablation lattice.** Each cell gets its mean recall, mean D, coverage and median accepted size. The report also
  lists which of the 16 switch settings are missing. No verdict is read on any cell.

Beside the bootstraps the tool also gives these, which are descriptive only:

- **Clopper–Pearson.** Exact two-sided intervals at the same level, for every metric that is 0 or 1 on each tree
  where it is defined: recall, site, H-M1-ref recall and each arm's coverage. Precision is not such a metric, so it
  gets none. They are marked `"descriptive": true`, and no verdict reads them.
- **`n_defined`.** Every macro-average gives the number of trees where its value is defined.
- **Sensitivity reading.** Each H-M1-a entry also carries a reading where an undefined site or precision counts as
  0 (`sensitivity_undefined_as_0`). When the two readings give different verdicts, `convention` says "depends on
  convention".

**[R9] floor rule (#210).**

- The tool reads the highest `**Revision N**` heading in the checked-in prereg. It applies rev 9 only from N ≥ 9,
  that is, once #210 is merged. Until then it applies the literal rule. The result names the rule it used
  (`"rule"`).
- Under rev 9, when D(A0) is 0 on every tree (`D_A0_floor`):
  - the mechanism check reads "floor, not testable";
  - H-A2-1 can be falsified only through its recall clause, and is otherwise inconclusive.
- When mean D(A0) > 0, the literal rule applies.
- H-A2-2 stays literal under both revisions.

## Readings for the contract falsifier to confirm

These choices are where the prereg text admits more than one reading. They are flagged here and not decided.

1. **Site and precision when undefined.** A tree with no matched gap has no site bit, and a report with no counted
   gap has no precision. Both are left out of the macro-average (mean over trees where the value is defined). The
   other reading counts them as 0. Both are now reported, with `n_defined`, and a verdict that differs between them
   is marked "depends on convention".
2. **D = 0 everywhere.** If D is 0 for A2 and A0 on every tree, the bootstrap interval of the D difference is
   [0, 0]. Its lower bound 0 is "at least 0", so the rule as written says H-A2-1 is **falsified**. The power note in
   section 8.4 says "With D near 0 for both arms, H-A2-1 can only come out inconclusive". Before rev 9 the tool
   applies the rule as written, and `test_D_zero_everywhere_reads_falsified_literally` pins that. Rev 9 (#210)
   resolves it, as described above. The same holds for H-A2-2
   when the sizes are equal on every tree: the median is [0, 0], so it reads falsified.
3. **Level of H-A2-4.** The 97.5 % level in the opening sentence of section 8.4 applies to H-A2-4 too. The contract
   falsifier has confirmed this reading.

## Tests

```
cd research/engineering/decisive_analysis && python3 -B -m unittest discover -s tests
```

The suite has 56 tests and takes about 140 s, because every bootstrap uses 10,000 resamples. All data is synthetic.

- Golden cases with a known answer:
  - H-M1-a: supported, falsified, inconclusive, site blocks support, supply;
  - H-M1-ref: supported, falsified, inconclusive, untested (supply), LLM on, baseline;
  - H-A2-1: supported, falsified by recall, falsified by D, inconclusive, D = 0, Bonferroni level;
  - H-A2-2: supported, falsified, inconclusive on coverage, unreported key gap;
  - H-A2-4: route both, route recall, route D, placebo equal (fails, kill), A2-P holds;
  - kill rule when nothing is supported.
  - [R9]: the floor case gives "floor, not testable" and inconclusive; with D(A0) > 0 the literal D clause applies;
    recall still falsifies at the floor; one positive tree lifts the floor; the revision is read from the headings;
  - decisive mode: the hash is recorded and a warning is given below rev 9; refused below rev 9, off the checked-in
    file, or with a sidecar mismatch; runs at rev 9;
  - conventions: `n_defined`, Clopper–Pearson known values (5/10 gives [0.1871, 0.8129]), a verdict that depends on
    the convention, and one that does not.
- **A1 omitted gives H-A2-2 "not tested"** (`test_A1_omitted_is_not_tested`).
- Stop reasons, record checks (a wrong pipeline hash, a diagnostic space, a ledger disagreement), missing lattice
  cells, custody-path refusal, missing scores, and a byte-identical repeat CLI run.
