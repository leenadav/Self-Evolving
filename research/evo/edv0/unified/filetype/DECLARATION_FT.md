# UNI-FT declaration, rev 3, dated 29 Dec 2026 ~23:20Z, BEFORE any unified run on real data (the reference rule, AMENDMENT_FT10_REFERENCE.md; rev 2 kept as DECLARATION_FT_rev2_091802a1.md, rev 1 as DECLARATION_FT_rev1_28cdcc57.md, rev 0.1 as DECLARATION_FT_rev0.1_98971c1d.md): the FILETYPE adapter for the one engine

29 Dec 2026, Synthesis lane. The coordinator relayed Lee's unify order (18:22Z, 18:28Z) and asked for this adapter on UNI-WAF's terms: a narrow
adapter, the core unchanged, and this declaration to the CF before any replay run. **No run on real data has happened, and none is asked for here.**
The replay spec is REPLAY_FILETYPE.md rev 2.1 (Baselines lane). Rev 1 covered FILETYPE-10. Rev 2 adds the FILETYPE-8/11 harness (section at the end).

## What runs where
- **Core: unchanged.** `unified/tools/freeze.py --check unified/CORE_FROZEN.txt` prints "core identical to the freeze, sha 29df5b38".
- **Adapter** `adapter/filetype_uni/` (new). adapter.py d0059991 holds:
  - reading the sample, the same values as the old load();
  - the label checker, wrapped in the core Checker (answer type str, key = 16 hex of sha256 of the file id).
  It has no copy maker and no rule kinds. config.py 9a544411 holds:
  - CONFIG: flag filetype_loop, combine "averaging", K 0, N_max None. Config sha b80c8793.
  - WEIGHTS (0.5, 1.0) and BUDGET 800 (100 per cycle for 8 cycles).
- **Plug-in** `learners/filetype/plugin.py` 19f8daf2 (was 8c59dc04 in rev 1; job8() and the `which` switch added, job() unchanged), flag `filetype_loop`, kind fallback, candidates [].
  - The old engine's learning code is NOT copied. code8/engine.py b3d7a25f and code10/familiar.py a1a15cad run from the old tree (PR #545 c8b5a0b5).
  - Every old file the harness loads is checked against `unified/filetype/OLD_FILES.txt` 7f195a29 (35 files; renamed from OLD_FILES.sha256 because CI's pin check reads every *.sha256 as a sidecar of tracked files), and the run stops on any difference.
  - job() is the old cycle of code10/run.py main() for one arm and build; LOOP_DIFF.txt d442c7ed shows it beside the old text.
- **Harness** `unified/replay/ft10_replay.py` fece6e85: code10/run.py with the changes in HARNESS_DIFF.txt 10ab4a5b. Each arm and build is one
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
- **tests/test_filetype_plugin.py** 308f1ef0, 5 of 5 (the reference text is now also checked by the sha of together()'s source, 3f53dcdf, so the test never skips in CI):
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
  repository's adapter/filetype once #545 merges, or a checkout of c8b5a0b5 given with --old. The run record carries the shas of every loaded old
  file and the tree claim "PR #545 c8b5a0b5"; a tree with any other content is refused (CF condition).
- **D4 roles.** Cycle 1 (typical files of new groups) uses role "propose". Cycles 2 to 8 (where the halves disagree, the most doubtful files, unfamiliar texts first) use role "repair". The Engineer confirmed (21:00Z), and also confirmed that calling scoring.combine per item from the harness is the intended use.
- **D5 combine mode b in the core.** The two halves are averaged by scoring.combine(AVERAGING) in place of engine.together. They are equal bit for
  bit, because 0.5·(n/5) = (0.5·n)/5 exactly (0.5 is a power of two) and the sums are taken in the same order.
- **D6 arms one after another.** The old cycle ran six arms side by side, sharing only a process pool. Here each arm is one engine run, and the log is
  put back in the old order (cycle, then arm). The pool still runs every worker function, as before, so the same code runs in the same kind of
  process. The end-to-end equality is the evidence that nothing else moved.
  **Rule (CF):** that evidence is one easy made-up sample. On real data the unified result is read against the old path, run twice first:
  - both old-path runs equal the stored result.json 16733643: every unified count must be equal;
  - both equal each other but not 16733643: the environment moved, the replay is "not reproducible on this machine", and there is NO unified reading and no substitute (PI, design rev 1.5.1);
  - they differ from each other: their spread is the band, per number, with the stored 90% intervals as the outer limit (spec rev 2.1, CF 4).
  The Engineer's old-path run 1 on another machine already gave 33526b84, not 16733643, so the first branch is not expected.
  **Rev 3: for FILETYPE-10 this rule is REPLACED by the reference rule below (PI decision e4b422b1, CF conditions), which was fixed AFTER two machines
  were seen not to reproduce 16733643.** For FILETYPE-11 the same reference procedure applies; its reference run is not yet made, and so it is not named.
- **D7 core ledger and labels.** The core ledger stores bool(answer), so for string labels it records "answered", not the label. The answers
  themselves are kept in result.json, as before, and the harness also writes them in the run log `<out>.unified.json` (per arm, in the order asked). This is a core
  limitation that I did not change; the PI logged it for the batched core v2 change. Core v2 now has the flag full_labels (M1); the FT replays keep it OFF. At K = 0 nothing depends on it. **For any K > 0 field with string answers it
  would matter**, because the confirmation stage would read the ledger's bool.
- **D8 not covered.**
  - The replay itself has not been run. It needs the redraw under rev 2.1 (WiLI stays off the mount and out of git), the addendum naming the core,
    adapter and flag shas, and the runner named by the PI.
  - The 40-minute end-to-end check is not in CI; the unit tests are.

## Which declaration governs FILETYPE-10 (CF question a)
This one, for the replay through the one engine. The PI moved FILETYPE to this lane at 20:50Z, and the Engineer dropped the work at 21:00Z. The
Engineer's uni3 declaration DECLARATION_REPLAY_FILETYPE10.md (eb8c6654) hosts the pinned run unchanged in a wrapper process: it exercises none of the
engine's loop, ledger or combine. I asked the Engineer to withdraw it in writing, so there is one replay per spec. Its setup facts are reused here:
- WiLI redraw: rows.json 9f3c5ff7, draw log byte-equal to f10f.draw, files manifest 644f6e84;
- its old-path run 1: 33526b84.

## Runner (PI 21:16Z)
This lane runs the FT replays, and the CF re-runs them. The order is: (1) the two old-path runs, to establish whether the old path reproduces here at all; (2) the unified path only if the old-path branch allows a reading. Nothing runs before the CF clears it.

## FILETYPE-8/11 harness (rev 2)
- `unified/replay/ft11_replay.py` 9cb5ca94: code8/run.py (36576b51) with the changes in HARNESS_DIFF_FT11.txt 3cd438d4. Plug-in job8() is the engine arm's
  cycle, beside the old text in LOOP_DIFF_FT11.txt 12879534.
- Only the three ENGINE arms run through the one engine, each as one UnifiedEngine.run with its own Checker. The answer is kind(y), as the old
  answer() gave it. The rivals stay in the harness as they were: the ordinary learner asking where in doubt, the one asking at random, and the
  guesser alone and the forest, which hear what the engine hears. They are ordinary baselines, not the engine, and they hear labels from the rows as before.
  I declare this split: the core Checker counts the engine's questions only.
- The Go build, the Go detection of the test files after the last cycle, and mimetype's own tests are unchanged (host.build and install from the old tree).
- **Evidence (made-up data):** `e2e_synthetic.py --ft 11` 89f5136b, on a made-up 5,900-file sample with mimetype v1.4.17 (Go module cache) and the local Go:
  - old code8/run.py vs ft11_replay.py: **result.json byte-equal** (sha256 bbe78602…), exit 0;
  - per engine arm 800/799/800 questions (propose 100/99/100, repair 700);
  - Go equals Python on 1,500 of 1,500 test files in each build; mimetype's own tests have no failures in any build;
  - the outcome is "UNDECIDABLE (dev, not counted): a cycle has under 500 plain-text files". That floor is the made-up sample's size. The whole pipeline still ran, including the Go builds.
- **Not covered:**
  - The FILETYPE-11 replay itself is not run. It needs the Speech Commands redraw under rev 2.1 (code11/draw.py; rows.json 8662fde1 and f11f.draw byte-equal), then code11/beside.py and code11/verdict.py, which do not change.
  - The Go used here is go1.24.7. FILETYPE-11's run used go1.27.5 (FILETYPE_VERSIONS.md), so a replay must use go1.27.5 and record it.
  - The same old-path rule (D6) applies to FILETYPE-11: two old-path runs first.

## Rev 3: the replay reference (FILETYPE-10 now; FILETYPE-11 by the same procedure later)
- **Reference:** the old code's output ON THIS MACHINE, not the stored result. For FILETYPE-10, two old-path runs here (container Xeon 2.30 GHz, 4 cores)
  gave result.json 33526b84ce26f595… both times. That is equal to the Engineer's two runs on a 2.1 GHz machine, and not the stored 16733643. The
  reference was fixed after the stored result was seen not to reproduce on two machines.
- **Labels, word for word, on every record:** "environment moved: the stored FILETYPE-10 result 16733643 was not reproduced (33526b84 here, twice)";
  "reference = old code on this machine; this says nothing about the stored FILETYPE-10 numbers"; and the replay-mode label.
- **Conditions:**
  - same machine, session, sample (9f3c5ff7, files 644f6e84), venv (numpy 2.5.3, scipy 1.18.1, scikit-learn 1.10.0) and threads (OpenBLAS 4, no thread variables), and 4 procs;
  - the record prints the CPU model, BLAS threads and library versions;
  - ONE unified run, no retry. A mismatch is reported as found, with the first differing JSON leaf, and the claim then stays "not reproduced".
- **Claim, if it matches:** "the one engine reproduces the old code's output on this machine". This is a same-machine reproduction of old code. It says nothing about learning, the stored numbers, K > 0 or any gain.
- **Core:** the one run is made on core v1.1 (PI 23:11Z: Engineer PR #552, the confirm-rng fix), once it is frozen. Its sha goes in an addendum before the run, so that one run counts for the v1.1 re-run too. Until then nothing runs.
- **Runner:** this lane runs it; the CF re-derives the shas and the comparison from the files on the mount (hashes, counts and verdict lines only; the data stays local).
- **FILETYPE-11:** two old-path runs here first, with go1.27.5 and the Speech Commands redraw (rows 8662fde1, f11f.draw). Their sha becomes the named reference in a later dated amendment, before its one unified run.
