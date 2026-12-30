# Replay declaration, rev 0: unified engine step 2 vs fable-b0 (protocols, SEL-DESIGN), declared BEFORE any run

29 Dec 2026, Engineer. Goes with REPLAY_PROTOCOL.md rev 2 (e9137364), ADDENDUM_CORE.md and ADDENDUM_PROTOCOL.md (fcd28953, skeleton). **Label: DEV-BURNED, REGRESSION ONLY.**
**Label (word for word, on every result and compare output): replay mode: confirmation off, so this does not show no-harm for the K>0 config**
Status: nothing has been run for step 2. The core is the step-1 core, unchanged: combined sha 29df5b38 (unified/CORE_FROZEN.txt e434cc83), `freeze.py --check` and `--protected` true.

## What this replay shows, and what it does not
It shows that Fable's learner, switched on as a plug-in behind the flag `fable`, run by the one engine through the traffic adapter, writes the same result.json as the old path.
It does NOT exercise the engine's guess/ask/check/correct loop or the question ledger: this learner asks no checker (the field has none here), so the ledger is empty
(questions_asked 0, printed), `candidates()` is empty and the admission check has nothing to admit. Unification claim allowed: "unification: no regression on dev, no new capability
claimed; replay mode: confirmation off; the confirmation stage is new and untested in a field".

## Inputs (all must hash as listed; the runner refuses otherwise)
traffic_dev.jsonl a2e48364 (full sha in adapter/traffic/config.py), SPLIT.md rev 2.1 aa441ff2, old result b0_design_v3/result.json d7127776. The adapter refuses every SEL-FINAL row at load
(77 refused, 722 kept expected); the runner has no final mode; `--final-pass` does not exist in it. No reserve family, no KH rows.

## Files (sha256, first 8)
| file | sha |
|---|---|
| adapter/traffic/config.py | 1ac51f34 |
| adapter/traffic/rows.py (reading only: read_item, digest, tok, check_split, filter_rows, refused_needles) | bd5c9414 |
| adapter/traffic/__init__.py, learners/fable/__init__.py (empty) | e3b0c442 |
| learners/fable/plugin.py (the plug-in) | e880844e |
| learners/fable/run_nested.py (body = fable_b0.run_nested 772bf462, run in its own process: fable_dev's module `core` is not the package `core`) | a3b4294c |
| unified/wire_traffic.py | d46ee85c |
| unified/replay/protocol_replay.py (unified runner) | 34395d57 |
| tests/test_unified_adapter.py (traffic added to UNIFIED_FIELDS; per-field extra: json.loads only; planted cases) | 90d90f25 |
Fable's learner is NOT copied: it is research/evo/edv0/fable_dev at main cb935d2c, used in place. Its three pinned code files are checked by sha before every run (plugin.PINNED):
learn.py bab836f3, core.py a981da45, run.py ba824ca6 (all three equal the files named in REPLAY_PROTOCOL / ADDENDUM). The tree id of fable_dev at cb935d2c is 7f5226ec, not 32872375 (main
67d1ed8): files were added after 67d1ed8. I could not fetch 67d1ed8 (shallow clone). The arbiter is step 1 below: the old path, run on this tree, must give d7127776. Every .py of fable_dev
that gets imported will be listed with its sha in the RESULT. fable_b0.py at main: 772bf462 (the pinned patch, unchanged).

## Config (adapter/traffic/config.py; printed by the runner; sha256 of the Config as_dict)
flags {fable: True} (composition, repair, synthesis, I1, fallback not wired: OFF); combine rules_first (unused by this learner, recorded); K = 0; N_max = None; tolerance 0.0, min_fire 1, check
mostly_accepted: all "not used by fable-b0" (it asks no checker). Config sha cddc7152. Prior-restriction patch of the old comparator (SPLIT rev 2): the same two edits as fable_b0 (traffic file
narrowed to SEL-DESIGN by the adapter's filter_rows; fdata/harness TARGET_TOKENS narrowed in run_nested.py); no other.

## Procedure
1. Old path, once as a check of the setting, twice for noise: `python3 -B fable_b0.py --fable-dev <fable_dev> --traffic traffic_dev.jsonl --split SPLIT.md --out <fresh> --procs 4`
   (fable_b0.py from main, 772bf462). Both must give result.json sha d7127776, else STOP and nothing unified is read.
2. Unified path: `python3 -B unified/replay/protocol_replay.py <fable_dev> traffic_dev.jsonl SPLIT.md <fresh> --procs 4`, same machine, same venv, fresh empty directory.
3. Compare: per-token tp, fpb, fpo, n for the outer points (strict, tight, mid, balanced, wide, loose and the * reference points), the picks, the curve, memorise control and the shuffled control,
   old vs unified. All listed numbers identical; the sum balanced = 109 / 22 / 0 of 189.

## Match criteria (fixed, from REPLAY_PROTOCOL rev 2, no tuning)
1. Old path twice: result.json byte-identical to d7127776 each time.
2. Unified result.json: every listed number identical to d7127776, per token. A byte difference in result.json with all listed numbers equal (key order, floats in `predicted`) is listed and
   does not fail it. Noise: none.
3. scan_hits 0 on the design outputs (no SEL-FINAL token, hex, hash or source id in any non-traffic output).
4. A traced difference makes that run an "explained difference"; the CF decides if step 2 passes; the run is repeated once to show the cause. Nothing is excused by the engine's side.
5. Raw outputs of both paths kept in fresh directories with a manifest of sha256; the manifest's own sha goes into the RESULT. Traffic hex never goes to git (traffic_design.jsonl stays on the mount).
Environment before the first command, in the RESULT: python3 -V, go version, pip freeze of the venv, nproc. Ledger: roles and counts printed beside the result; they change no answer.
