# FREEZE_M1_SYNTH: the freeze list for PREREG_M1_SYNTH (draft, slots to fill)

DRAFT. Theorist, 2026-11-29, for the PI. Lee approved the design of `PREREG_M1_SYNTH.md` at 20:17 UTC (stage 1; merged as 30e9b8c). **This file is the stage-2 freeze record: it is empty until the gate below is met, then filled slot by slot, then Lee gets the freeze card.** It changes no text of the preregistration; any change to that text from here on is an amendment and goes back to Lee. Slots are the hash-freeze list of PREREG section 10.2 and the seal items of section 10.3, in the same order. Nothing secret goes in this file: for sealed items only a sha256 is recorded (the falsifier keeps the secret, the salt, the tables and the bundles).

Status words: **FILLED** (value recorded and, for a repository file, verified by `freeze_check.py`), **PENDING** (owner has not produced it), **DERIVED** (known now from the merged repository, to be re-verified at freeze).

## 1. The gate before the freeze card (stage 2)

All of these, in this order; the card is posted only when every line is true.

1. Preconditions (a) to (g) of PREREG section 8 are merged (the `docs/constants.md` leak and bundle-scan test, labels from the traffic with n_L fixed by the harness, TASK.md wording, the V5 and V12 criteria, `--family-salt`, relabel-capable recipes with the stratum in the key, M and β′ in the key).
2. V5 (exact, on the sealed tables), V11 (named baseline B-V11) and V12 pass, on D for V11 and V12, re-run after (f).
3. `dev_measure.py` re-run on the D families after (f): n\*_pooled inside [4, 64] **and** relabel share on D at least 0.35. If either fails, PREREG section 2 is amended first (an amendment, back to Lee), then the gate restarts.
4. The adapter audit passes (part-1 token scan, part-2 renamed-engine check on D, adapter developed on D only), and its report is hashed.
5. Every slot of section 2 below is FILLED, and `python3 -I freeze_check.py FREEZE_M1_SYNTH.md` prints `freeze check ok`.
6. Order of events, enforced by the timestamps in the slots: salt hash, tables hash, secret hash and the pinned generator commit **before** the 128-bundle list hash; the bundle-list hash and the section-3 seal items **before** any arm runs; no arm runs before Lee's stage-2 approval.

## 2. Hash-freeze slots (PREREG 10.2)

One slot per line, `SLOT | name | owner | status | value`. A repository-file slot has the path after `file:` in the value and its sha256 after `sha256=`; `freeze_check.py` recomputes it. Slots whose owner is the falsifier hold only a hash.

```
SLOT | prereg | Theorist | DERIVED | file:research/experiments/m1_synth/PREREG_M1_SYNTH.md sha256=7ee2e33354816562543772970877ef23be365de2a723e53fa8071106550b15c5
SLOT | amendment_1 | Theorist | PENDING | file:research/experiments/m1_synth/AMENDMENT_1_M1_SYNTH.md sha256=TBD-at-merge  (draft; V12 placebo gap, scope constructs 3 4 5 7 8, V1 on 200 tasks)
SLOT | amendment_2 | Theorist | PENDING | file:research/experiments/m1_synth/AMENDMENT_2_M1_SYNTH.md sha256=TBD-at-merge  (draft; run pattern and container-loss rule)
SLOT | amendment_3 | Theorist | PENDING | file:research/experiments/m1_synth/AMENDMENT_3_M1_SYNTH.md sha256=TBD-at-merge  (draft; V12 leak control binds, old-sampler run diagnostic, mass window 2 to 4, incident note, seeds 4201-4203)
SLOT | power_script | Theorist | DERIVED | file:research/theory/foundations/m1_synth_power.py sha256=90d8d8de9ca5db21042c5831ef687ebea89ee9c00275ef7b665049df3d9871bd
SLOT | math_floor_file | math lane | DERIVED | file:research/theory/math/S_TH_THM2_FLOOR.md sha256=6827e764c046ffcb9dca1254f47c4e1fa77925dab654a9d2921719e4b9cd598b
SLOT | dev_measure_script | Theorist | PENDING | file:research/experiments/m1_synth/dev_measure.py sha256=TBD-after-(f)  (provisional now: 58228f6e47035656f095ae24cba44e595126fc56996a8deb940ece8beec22c28)
SLOT | dev_measure_result | Theorist | PENDING | file:research/experiments/m1_synth/dev_measure_result.txt sha256=TBD-after-(f)  (provisional now: b647bcdeb2d75c3575a32af41490dd1b190d4edcb74e1b75cd276c0c76d136d7; the pre-(f) result, to be replaced)
SLOT | generator_commit | Engineer | PENDING | the pinned commit of research/engineering/m3_generator after (a) to (g) (today's discovery variant: f9ba4e1, not frozen)
SLOT | generator_tree_sha256 | Engineer | PENDING | sha256 of the generator tree at that commit
SLOT | adapter | adapter author | PENDING | sha256 of the adapter (developed on D only)
SLOT | harness_tree | harness owner | PENDING | sha256 of the harness tree
SLOT | pipeline_A0 | arm owner | PENDING | sha256 of the frozen A0 pipeline (M1 + M2)
SLOT | pipeline_A1 | arm owner | PENDING | sha256 of A1
SLOT | pipeline_A2 | arm owner | PENDING | sha256 of A2
SLOT | pipeline_A2P | arm owner | PENDING | sha256 of A2-P
SLOT | pipeline_A2L | arm owner | PENDING | sha256 of A2-L
SLOT | baseline_BV11 | Engineer | PENDING | sha256 of the fixed traffic-only baseline B-V11 (hashed with the generator build)
SLOT | scoring_script | protocol falsifier | PENDING | sha256 of the scoring script; its header names the one-sided 95 % percentile convention and its bootstrap seed hash
SLOT | pilot_report | Theorist | PENDING | sha256 of the pilot report (D families, public seeds, runtime parameters a to d, readings only)
SLOT | salt_hash | protocol falsifier | PENDING | sha256 of the family salt (the salt itself never in the repository)
SLOT | h_family_list_hash | protocol falsifier | PENDING | sha256 of the ordered H family list (64 families)
SLOT | tables_hash | protocol falsifier | PENDING | sha256 of the sealed tables P_k
SLOT | secret_hash | protocol falsifier | PENDING | sha256 of the HMAC secret
SLOT | bundle_list_hash | protocol falsifier | PENDING | sha256 of the ordered list of the 128 bundle hashes
SLOT | adapter_audit_report | contract falsifier | PENDING | sha256 of the part-1 scan and part-2 renamed-engine report
SLOT | v5_computation | protocol falsifier | PENDING | sha256 of the exact V5 computation on the sealed tables, with the result
SLOT | v12_report | Engineer | PENDING | sha256 of the V12 report (D, 200 or more tasks, type-agnostic and with type bytes)
SLOT | v11_report | Engineer | PENDING | sha256 of the V11 report (B-V11, D)
SLOT | seal_list | protocol falsifier | PENDING | sha256 of the section-3 seal list below, filled
```

## 3. Seal items (PREREG 10.3), computed by the falsifier before any arm runs

Each is a mechanical function of the sealed bundles and keys. Record the value, the UTC time it was computed, and the bundle-list hash it applies to. Nothing here is decided after an arm result exists, and a reading the list calls NOT TESTED is reported NOT TESTED whatever the arms did.

```
SEAL | 1 | v4_v11_exclusion_list | PENDING | excluded bundles with reasons (never replaced); computed at <UTC>; applies to bundle_list_hash
SEAL | 2 | v5_call | PENDING | pass or fail on the sealed tables (fail makes S-c and S-ref NOT TESTED); with the V12 and V11 report hashes
SEAL | 3 | stratum_counts | PENDING | abstain, relabel, mixed counts of the valid bundles; each stratum reading "read" (30 or more valid tasks) or "NOT TESTED"
SEAL | 4 | n_star_pooled | PENDING | geometric mean of n*_task = max(log2 M / h(beta'), ln 2 / beta) from the keys; S-th "read" or "NOT TESTED" (below 4 or above 64)
SEAL | 5 | decoys_present | PENDING | yes or no for declared-limit decoys in the frozen build; S-c "read" or "NOT TESTED"
SEAL | 6 | n_after_exclusions | PENDING | N out of 128 and whether the floor of 90 is met
```

## 4. Who fills what, and what is not in this file

- **Theorist:** the DERIVED slots, the provisional `dev_measure` slots (finalised after the (f) re-measure), the pilot report, the `freeze_check.py` run.
- **Engineer:** generator commit and tree, B-V11, V11 and V12 reports.
- **Protocol falsifier:** salt, H family list, tables, secret and bundle-list hashes, scoring script, V5 computation, the seal list. Only hashes enter the repository.
- **Contract falsifier:** the adapter audit report.
- **Not in this file:** the salt, the secret, the tables, the H family or word lists, any sealed bundle, key or arm result. A value that looks like one of these is a defect and the file is not committed.
