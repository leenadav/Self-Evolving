# XFER-2 reuse harness (NEXTSRC-XFER)

DEV ONLY, NOT COUNTED. This harness reruns the XFER-2 arm on a new labelled source with one command. The arm is a
leave-one-cluster-out '!' veto, a weighted L2 logistic model fitted on reference-labelled mutants of *other* families,
placed in front of fable-b0's balanced rules. A copy of this file is kept at `edv0/synth_b/xfer2/REUSE.md` in the
project files.

| File | What it is |
|---|---|
| `arm.py` | A standard-library port of the pinned arm `synth_b/xfer2/code/xfer2.py` (sha e591653f, arm RULE rev 6 cf27e319). It has the same features, IRLS, nested C choice, threshold, S0 / S-shift / opportunity stops, permuted-label controls and ablation subsets. CI has no numpy, so the port replaces it. |
| `reuse.py` | The command line: `count`, `run` and `--self-test`. It checks input shas, applies the refusals, writes outputs, a manifest and SHA256SUMS. |
| `tests/test_reuse.py` | Fixed-seed unittest suite on synthetic data. It needs no project data. |

## Equivalence with the pinned arm (checked 22 Dec 2026)

- **On the DATA-3 inputs.** `reuse.py count` reproduces the 21 Dec count (`synth_b/xfer2/count1/count.json` c1a6ab92) with 0 differing fields. Every shared field was compared, including per-fold S0 values, per-family counts and S-shift by feature. The largest float difference is 2.2e-16.
  - S0 = .5863 / .5767
  - S-shift = .3053
  - opportunity = 7
  - decision NOT EXERCISED
  - The run takes about 43 s on one core.
- **On two synthetic tasks** (seed 5 and seed 11 with 30% label noise), the port and the numpy arm give identical results for:
  - the S0 means and the full veto set
  - all 20 permuted-label control veto sets
  - the three ablation veto sets
  - `score()` on 30 random veto sets
  - the 1,000 null draws of seed 777001

  The golden values in `reuse.GOLDEN` are these synthetic results.
- **New output.** `vetoes_by_family` is new; the pinned count did not store it. On DATA-3 it is ba7bfb15 5, d6f84577 2 and 0 elsewhere. It is label-free, because it is computed from veto positions only.

## One command

```
python3 -B reuse.py count --config CONFIG.json --out OUT_DIR
```

This writes `OUT_DIR/count.json`, `manifest.json` and `SHA256SUMS`. The count reads no hit labels. It reports:
- S0: the inner LOFO AUC of kept-! against kept-valid and against real positives; both must be ≥ .70.
- S-shift: the share of hits outside the training min–max; it must be ≤ .50.
- The opportunity count: the arm's vetoes, any label; the window is 6–27.
- The decision: `RUN`, or `NOT EXERCISED (...)`.

Only after a `RUN` decision, a new RULE for the source, and CF and red-team pre-read OKs on the current shas:

```
python3 -B reuse.py run --config CONFIG.json --out OUT_DIR2 --count OUT_DIR/count.json --cf-ok TIME --rt-ok TIME
```

This is the single design run. It scores the arm, the 20 permuted-label controls, the seeded null (1,000 draws) and
the ablations against the gate bars.

It refuses a count.json that is not `RUN`, or that came from a different `arm.py`, different inputs, a different config file, or a different `fable_dev` code tree. count.json, run.json and the manifest all record `config_sha256` and `fable_dev_tree_sha256`, the sha256 over the sorted `path sha` lines of the tree's .py files. It voids the run if the veto count differs from the count's.

`--cf-ok` and `--rt-ok` are labels, not checks: the tool records them but cannot verify them. Pass the sha of each OK message or its ledger sequence number.

`run` is dev-run machinery. A real run needs its own RULE that pins the config sha, a tier-2 review on the exact head, and, for a FINAL read, the SEL_FINAL_LEDGER accounting event. A FINAL read is refused here in any case.

## CONFIG.json

```json
{"fable_dev": "<dir with harness.py, nested.py, core.py, fdata.py>",
 "design_traffic": {"path": "...jsonl", "sha256": "115086d6"},
 "b0_result":      {"path": "...result.json", "sha256": "d7127776"},
 "source":         {"path": "...jsonl", "sha256": "425600f8"},
 "clusters":       {"path": "...md", "sha256": "5c33e187"},
 "seeds":          {"path": "SEEDS.txt", "sha256": "75a3c73c"},
 "rule_sha": "<the source's RULE sha>", "point": "balanced",
 "sel_design": ["<full traffic labels of the design families>"],
 "sel_final": ["<optional extra held-out sha8 tokens>"],
 "gate": {"tp_min": 104, "bang_max": 16, "other_max": 0, "tpcell_removals_min": 6, "null_share_max": 0.05}}
```

Each `sha256` may be a prefix of at least 8 hex characters. `gate` is optional. Its defaults are the DATA-3 RULE rev 3.2 §6.3 bars, which apply only to the 15 SEL-DESIGN families against fable-b0 balanced (109 / 22 / 0).

A config may only tighten the bars: a looser bar or an unknown bar name is refused. run.json then says "bars differ from DATA-3 §6.3 (stricter only), set by RULE <rule_sha>". Any other source or comparator needs its own bars in its own RULE, and bars can only get stricter once the counts have been seen.

**Source rows** are JSON lines. Each row has these fields:
- `mutant_id` or `id`
- `seed_label` or `family`: the full traffic label of the row's family
- `hex`
- `data3_class` or `class`: `kept-!`, `kept-valid`, or anything else, which is counted but not used
- either `parent_id`, the design-traffic `input_id` of the seed, which must be a positive row of the same family; or `unit`, a lineage group for rows without a seed
- optional `ref_family` and `ref_candidates`: the families the reference attributes the row to

  These two fields feed the A1 cluster drop: a row attributed to a family in F's cluster leaves F's fold.

**Clusters** use the KH `DATA3_CLUSTERS.md` format. Under `## Clusters (N clusters ...)`, each `- name: tok, tok` line is one cluster, and each token on a `- singletons: ...` line is its own cluster.

**Seeds** are 20 control seeds and then 1 null seed, one per line; lines starting with `#` are comments.

## Refusals (all exit non-zero, nothing written)

- An input whose sha does not match its config entry, or a config entry missing.
- A gate bar that is looser than its DATA-3 default, or one with an unknown name.
- An existing `--out` directory.
- A held-out family anywhere. This covers:
  - the seven SPLIT rev 2.1 SEL-FINAL tokens, which are always refused, plus any `sel_final` tokens
  - a held-out family listed as a design family
  - a held-out family in the design traffic labels
  - a held-out family as a source row's family or attribution
- `--final-pass`: a FINAL pass needs its own RULE and code revision first.
- A cluster file whose stated count differs from its parse, a token placed twice, or a design family it does not place.
- A kept-! row whose `ref_family` is not its own family (K8).
- A source row outside the design families, a source row whose parent is not a positive of its family, and a source row with neither parent nor unit.
- Inside the arm, a training fold that holds F, F's cluster or a near-F item, checked in both outer and inner folds. IRLS non-convergence for every C, or in the final fit, voids the run.
- `run` without `--count`, `--cf-ok` and `--rt-ok`.
- `run` whose config file or `fable_dev` tree differs from the count's.

Outputs hold no row ids or payload bytes, and families appear only as sha8 tokens. Do not commit source rows or traffic: raw traffic hex never goes in git.

## Tests

```
python3 -B reuse.py --self-test
cd tests && python3 -B -m unittest -v test_reuse
```

CI runs both through `research/ci/run_suites.py`: `reuse.py` because it parses `--self-test`, and `tests/` as a unittest directory. They run in about 4 s.

## Limits

- The arm is the XFER-2 arm exactly. A new source changes the data, not the method. Any change to features, weights, C grid, threshold or stops is a new arm revision and needs its own RULE.
- The fable-b0 hits come from `fable_dev` at the config's design traffic and b0 result. A source for families outside that traffic needs a matching b0 run first.
- Python 3.9+, standard library only. On DATA-3 the pure-Python IRLS takes 43 s, compared with 32 s for the numpy count of 21 Dec.
