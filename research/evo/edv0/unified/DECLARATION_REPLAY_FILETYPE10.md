> **WITHDRAWN (29 Dec): superseded by UNI-FT (PR #551, DECLARATION_FT.md rev 1), which governs FILETYPE-10 through the one engine. Do not use this file as a declaration; kept for the record.**

# Replay declaration, rev 0: unified engine step 3 vs FILETYPE-10 (languages, "I don't know"), declared BEFORE any run

29 Dec 2026, Engineer. Goes with REPLAY_FILETYPE.md rev 2.1, ADDENDUM_CORE.md rev 1 and FILETYPE_VERSIONS.md (f3b1db2c). **Label: DEV-BURNED, REGRESSION ONLY.**
**Label (word for word, on every result and compare output): replay mode: confirmation off, so this does not show no-harm for the K>0 config**
Core: the step-1 core, unchanged, combined sha 29df5b38 (CORE_FROZEN.txt e434cc83), `freeze.py --check` and `--protected` true. Nothing of step 3 has been run.
FILETYPE-11 and the mimetype host are a separate declaration (this one covers FILETYPE-10 only).

## What this replay shows, and what it does not
The pinned FILETYPE-10 run (research/evo/edv0/adapter/filetype at Self-Evolving c8b5a0b, branch claude/project-thread-1x48nf, PR #545), hosted unchanged by the one engine as the plug-in
`filetype10` (generic `learners/process/plugin.py`), in its own process with its own command. It does NOT exercise the engine's loop, ledger or admission check (no checker, questions 0,
candidates empty), and the "combine mode b / logistic half as an ordinary learner" wording of the spec is NOT built here: the old run scores itself. One sentence for the RESULT: "The FILETYPE-10 run
is hosted unchanged behind a flag in the one engine, in a wrapper process, and the wrapper reproduces the old result; the engine's loop, ledger and admission check are not exercised; K>0 and every other learner are untested."

## Files (sha256, first 8)
| file | sha |
|---|---|
| adapter/sample/config.py | 88426614 |
| adapter/sample/rows.py | ebaf9181 |
| learners/process/plugin.py | b129efc2 |
| learners/process/PINS_filetype.json | 6d1115ad |
| unified/wire_sample.py | e2c00902 |
| unified/replay/filetype10_replay.py | 2aafa27d |
| tests/test_unified_adapter.py | 19737267 |
| unified/CORE_FROZEN.txt | e434cc83 |
The old code is NOT copied: it is used in place from a checkout of c8b5a0b. **Every .py file of research/evo/edv0/adapter/filetype (47, any depth, tests included) is pinned by full sha256 in
learners/process/PINS_filetype.json and checked before each run**; the plug-in runs `python3 -B code10/run.py --sample <dir> --out <fresh>/result.json --procs 4` with cwd = that tree, and lists every file of the tree
(with sha256) before and after (`old_tree_unchanged_by_run` in the manifest). Config sha 13c567bd: flags {filetype10 on; filetype11 off; composition, repair, synthesis, I1, fallback not wired}, K = 0, N_max None,
tolerance, min_fire, check, combine "not used by the old run" (it asks no checker and scores itself).

## Inputs (from REPLAY_FILETYPE.md rev 2.1; rebuilt, not on the mount)
WiLI-2018 re-downloaded from Zenodo 841984 (md5 3dc5bd41587811ad6b0d04ae2f235f84, checked); `--known` = whatlanggo v1.0.1 SUPPORTED_LANGUAGES.md (sha256 7b17cbde, checked);
`python3 -B code10/draw.py --wili <wili> --known <that file> --set final --out <fresh>` (the setup step shared by both paths: the old code draws once, both paths read the same directory).
The re-draw counts only if rows.json hashes **9f3c5ff7** and the draw log equals newhost/filetype10/run/f10f.draw byte for byte. The adapter refuses a rows.json whose sha256 does not start with 9f3c5ff7.
No FILETYPE file outside this sample is drawn. WiLI texts and the files/*.bin stay off the mount and git; only hashes, counts and the verdict lines are reported.

## Procedure and match (REPLAY_FILETYPE.md rev 2.1, unchanged)
1. Old path once (twice if the first is not 16733643): `python3 -B code10/run.py --sample <dir> --out <fresh>/result.json --procs 4`. If the result is not the stored one (result.json 16733643): run it a second time; two equal results
   that differ from the stored one = environment moved, no unified reading; two different ones = the observed spread is the declared noise (band = that spread alone, the stored 90% intervals the outer limit).
2. Unified path: `python3 -B unified/replay/filetype10_replay.py <old tree> <dir> <fresh> --procs 4`.
3. Match: same verdict lines word for word ("all five bars hold" and the outcome line); same bar outcomes per build (bars 1-5); every 90% interval statistic inside the stored interval; every count equal (no floor if step 1 was exact):
   bar 5 18.4/17.8/19.0% (no check 36.4/36.0/36.4%), bar 1 814/789/760 of 5,540 (no check 2,439/2,305/2,330), bar 2 96.6/96.5/96.5%, bar 3 10/10/9 of 13, bar 4 97.9/98.8/98.6%, right names 6,287/6,332/6,310 of 7,065.
   Because the unified run is the same command on the same directory, the expected result is a byte-identical result.json (16733643).
4. A traced difference makes the run an "explained difference"; the CF decides; the run is repeated once to show the cause. If the old path does not reproduce 16733643 the replay is "inputs not shown identical" and no no-harm claim is made.
5. Raw outputs of both paths kept in fresh directories with a manifest of sha256; the manifest's own sha goes into the RESULT. Environment before the first command: python3 -V, go version, pip freeze (venv), nproc, cpu model.
   FILETYPE_VERSIONS.md: the Python packages of the original run are inferred (numpy 2.5.3, scipy 1.18.1, scikit-learn 1.10.0, Python 3.13.18). This container's system python has no scipy, so the replay uses a new venv (/home/user/uni/venv_ft) with exactly the inferred versions: Python 3.13.18, numpy 2.5.3, scipy 1.18.1, scikit-learn 1.10.0, joblib 1.6.0, threadpoolctl 3.8.0 (pip freeze sha e420af77); both paths run in it, on the same machine (4 cores, BLAS/CPU may differ from the original machine). Versions are printed before the first command. An environment difference cannot be excluded and is reported with the result.
