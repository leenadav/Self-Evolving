# UNI-FT declaration, rev 0.1 (packaged end-to-end run added): the FILETYPE adapter for the one engine

29 Dec 2026, Synthesis lane. The coordinator relayed Lee's unify order (18:22Z, 18:28Z) and asked for this adapter on UNI-WAF's terms: a narrow
adapter, the core unchanged, and this declaration to the CF before any replay run. **No run on real data has happened, and none is asked for here.**
The replay spec is REPLAY_FILETYPE.md rev 2.1 (Baselines lane). This rev covers FILETYPE-10 only. FILETYPE-11 needs the Go host, and its harness is the
next step.

## What runs where
- **Core: unchanged.** `unified/tools/freeze.py --check unified/CORE_FROZEN.txt` prints "core identical to the freeze, sha 29df5b38".
- **Adapter** `adapter/filetype_uni/` (new). adapter.py d0059991 holds:
  - reading the sample, the same values as the old load();
  - the label checker, wrapped in the core Checker (answer type str, key = 16 hex of sha256 of the file id).
  It has no copy maker and no rule kinds. config.py 9a544411 holds:
  - CONFIG: flag filetype_loop, combine "averaging", K 0, N_max None. Config sha b80c8793.
  - WEIGHTS (0.5, 1.0) and BUDGET 800 (100 per cycle for 8 cycles).
- **Plug-in** `learners/filetype/plugin.py` 8c59dc04, flag `filetype_loop`, kind fallback, candidates [].
  - The old engine's learning code is NOT copied. code8/engine.py b3d7a25f and code10/familiar.py a1a15cad run from the old tree (PR #545 c8b5a0b5).
  - Every old file the harness loads is checked against `unified/filetype/OLD_FILES.sha256` 7f195a29 (35 files), and the run stops on any difference.
  - job() is the old cycle of code10/run.py main() for one arm and build; LOOP_DIFF.txt d442c7ed shows it beside the old text.
- **Harness** `unified/replay/ft10_replay.py` bac4b98d: code10/run.py with the changes in HARNESS_DIFF.txt 373b1cba. Each arm and build is one
  `UnifiedEngine.run` with its own Checker.
  - result.json keeps the old content exactly.
  - The engine's own record goes beside it in `<out>.unified.json`: label "replay mode: confirmation off, so this does not show no-harm for the K>0 config", config and sha, per arm the questions by role, the ledger digest and the number admitted, and the old files' shas.

## Evidence (all on made-up data, dev, nothing counted)
- **End to end:** a made-up sample of 5,000 texts (22 invented kinds, 60 groups; no WiLI text). The generator is in e2e_synthetic.py.
  - The old code10/run.py and ft10_replay.py both ran on it (4 procs, about 10 and 20 minutes): **result.json byte-equal** (sha256 332f3dfd…).
  - Per engine arm, the one-engine run asked 782, 790 and 792 questions. Cycle 1 used role propose (82, 90, 92; the first questions are fewer than 100 when a group has fewer than 5 owners), and cycles 2 to 8 used role repair (700). Nothing was admitted (K = 0).
  - The sample is easy, so the bars come out trivially. This shows the plumbing is equal, not that the engine is good.
  - e2e_synthetic.py packages the same check (exit 0 only if byte-equal). Its own run on a fresh directory: "RESULT: byte-equal", exit 0, the same
    sha 332f3dfd…, and the same questions per arm (782/790/792; the "before" arms asked the same numbers).
- **tests/test_filetype_plugin.py** 66e64587, 5 of 5:
  - together_core (core scoring.combine, AVERAGING, weights 0.5/1) equals the old engine.together **bit for bit**, on 300 random cases with float.hex compared;
  - the reference text equals engine.py's together;
  - labels come only through the Checker, with roles, phases and budget;
  - bind refuses unknown names;
  - the learner offers nothing.
- **tests/test_filetype_adapter.py** 7d227beb: 3 of 3 (reading equals the old load(); answers are counted, keyed and charged; no copy maker or menu).
- **test_unified_adapter**: 3 of 3 with the new field. test_waf_adapter: 5 of 5. Ruff (CI config): clean.

## Points for the CF (D1-D8)
- **D1 allowlist.** FIELD_EXTRA["filetype_uni"] = json.loads only, for rows.json (SUPPLIED reading, U3). The adapter opens files only in read_item ('rb').
- **D2 hosting.** The old engine has its own string rules, but they are used only inside its own second half. They are never offered to the core's
  admission check, so the plug-in is an ordinary learner in the core's sense (kind fallback, candidates []), as UNI-WAF's D2.
- **D3 old code by reference.** The harness runs the old files in place after a sha check. It does not copy them. It therefore needs the old tree: the
  repository's adapter/filetype once #545 merges, or a checkout of c8b5a0b5 given with --old.
- **D4 roles.** Cycle 1 (typical files of new groups) uses role "propose". Cycles 2 to 8 (where the halves disagree, the most doubtful files, unfamiliar texts first) use role "repair". I asked the Engineer to confirm.
- **D5 combine mode b in the core.** The two halves are averaged by scoring.combine(AVERAGING) in place of engine.together. They are equal bit for
  bit, because 0.5·(n/5) = (0.5·n)/5 exactly (0.5 is a power of two) and the sums are taken in the same order.
- **D6 arms one after another.** The old cycle ran six arms side by side, sharing only a process pool. Here each arm is one engine run, and the log is
  put back in the old order (cycle, then arm). The pool still runs every worker function, as before, so the same code runs in the same kind of
  process. The end-to-end equality is the evidence that nothing else moved.
- **D7 core ledger and labels.** The core ledger stores bool(answer), so for string labels it records "answered", not the label. The answers
  themselves are kept in result.json, as before. This is a core limitation that I did not change. It goes to the PI as a core need, if wanted.
- **D8 not covered.**
  - The FILETYPE-11 harness (code8/run.py, Go host build) is not built.
  - The replay itself has not been run. It needs the redraw under rev 2.1 (WiLI stays off the mount and out of git), the addendum naming the core,
    adapter and flag shas, and the runner named by the PI.
  - The 40-minute end-to-end check is not in CI; the unit tests are.
